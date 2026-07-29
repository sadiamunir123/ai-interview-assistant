import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.interview import Interview, InterviewTurn
from app.models.resume import JobDescription, Resume
from app.models.user import User
from app.schemas.interview import (
    AnswerSubmit,
    InterviewOut,
    InterviewStart,
    InterviewSummaryOut,
    QuestionOut,
    TurnEvaluationOut,
    VisionSnapshotIn,
    VisionSnapshotOut,
)
from app.services import communication, evaluation, interview_engine, speech, vision
from app.services.ai_provider import get_ai_provider
from app.services.recommendations import check_and_award_badges

router = APIRouter(prefix="/interview", tags=["interview"])
settings = get_settings()

# In-memory per-turn vision frame buffer: {turn_id: [frame_result, ...]}
# A dict is sufficient for a single-process deployment; for horizontal scaling
# this would move to Redis (noted in README Phase 2).
_VISION_BUFFER: dict[int, list[dict]] = {}


def _update_streak(user: User):
    today = date.today().isoformat()
    if user.last_practice_date == today:
        return  # already practiced today
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    if user.last_practice_date == yesterday:
        user.current_streak += 1
    else:
        user.current_streak = 1
    user.longest_streak = max(user.longest_streak, user.current_streak)
    user.last_practice_date = today


@router.post("/start", response_model=QuestionOut, status_code=201)
def start_interview(
    payload: InterviewStart,
    ai_provider: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    resume, jd = None, None
    if payload.resume_id:
        resume = db.query(Resume).filter(Resume.id == payload.resume_id, Resume.user_id == user.id).first()
        if not resume:
            raise HTTPException(status_code=404, detail="Resume not found")
    if payload.jd_id:
        jd = db.query(JobDescription).filter(JobDescription.id == payload.jd_id, JobDescription.user_id == user.id).first()
        if not jd:
            raise HTTPException(status_code=404, detail="Job description not found")

    interview = Interview(
        user_id=user.id,
        resume_id=payload.resume_id,
        jd_id=payload.jd_id,
        interview_type=payload.interview_type,
        difficulty=payload.difficulty,
        planned_duration_minutes=payload.duration_minutes,
    )
    db.add(interview)
    db.commit()
    db.refresh(interview)

    ai = get_ai_provider(ai_provider)
    q = interview_engine.generate_next_question(
        ai,
        interview,
        previous_turns=[],
        resume_context=resume.raw_text if resume else "",
        jd_context=jd.raw_text if jd else "",
    )

    turn = InterviewTurn(
        interview_id=interview.id,
        sequence=1,
        question_text=q["question_text"],
        question_category=q["question_category"],
    )
    db.add(turn)
    db.commit()
    db.refresh(turn)

    return QuestionOut(
        turn_id=turn.id, interview_id=interview.id, sequence=turn.sequence,
        question_text=turn.question_text, question_category=turn.question_category,
        is_followup=turn.is_followup,
    )


@router.post("/answer/audio")
async def upload_answer_audio(
    turn_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Upload a recorded answer as audio; transcribes it and pre-fills the transcript
    (candidate can review/edit before final submission via /answer)."""
    turn = db.query(InterviewTurn).join(Interview).filter(
        InterviewTurn.id == turn_id, Interview.user_id == user.id
    ).first()
    if not turn:
        raise HTTPException(status_code=404, detail="Interview turn not found")

    upload_dir = Path(settings.UPLOAD_DIR) / "audio"
    upload_dir.mkdir(parents=True, exist_ok=True)
    ext = Path(file.filename).suffix or ".webm"
    saved_path = upload_dir / f"{uuid.uuid4().hex}{ext}"
    saved_path.write_bytes(await file.read())

    transcript = speech.transcribe_audio(str(saved_path))
    comm_stats = communication.analyze_communication(
        transcript["text"], transcript["segments"], transcript["duration_seconds"]
    )

    turn.answer_audio_path = str(saved_path)
    turn.answer_text = transcript["text"]
    turn.answer_duration_seconds = transcript["duration_seconds"]
    turn.speaking_wpm = comm_stats["speaking_wpm"]
    turn.filler_word_count = comm_stats["filler_word_count"]
    turn.pause_count = comm_stats["pause_count"]
    turn.fluency_score = comm_stats["fluency_score"]
    db.commit()

    return {
        "turn_id": turn.id,
        "transcript": transcript["text"],
        "duration_seconds": transcript["duration_seconds"],
        **comm_stats,
    }


@router.post("/vision/snapshot", response_model=VisionSnapshotOut)
def submit_vision_snapshot(
    payload: VisionSnapshotIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    turn = db.query(InterviewTurn).join(Interview).filter(
        InterviewTurn.id == payload.turn_id, Interview.user_id == user.id
    ).first()
    if not turn:
        raise HTTPException(status_code=404, detail="Interview turn not found")

    result = vision.analyze_frame(payload.image_base64)
    _VISION_BUFFER.setdefault(payload.turn_id, []).append(result)
    return VisionSnapshotOut(**result)


@router.post("/answer", response_model=TurnEvaluationOut)
def submit_answer(
    payload: AnswerSubmit,
    ai_provider: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    turn = db.query(InterviewTurn).join(Interview).filter(
        InterviewTurn.id == payload.turn_id, Interview.user_id == user.id
    ).first()
    if not turn:
        raise HTTPException(status_code=404, detail="Interview turn not found")
    interview = db.query(Interview).filter(Interview.id == turn.interview_id).first()
    if interview.status != "in_progress":
        raise HTTPException(status_code=400, detail="This interview has already ended.")

    turn.answer_text = payload.answer_text
    if payload.answer_duration_seconds is not None:
        turn.answer_duration_seconds = payload.answer_duration_seconds

    # Fold in vision stats buffered for this turn, if any snapshots were sent
    vision_stats = vision.aggregate_turn_vision_stats(_VISION_BUFFER.pop(payload.turn_id, []))
    turn.eye_contact_pct = vision_stats["eye_contact_pct"]
    turn.looked_away_count = vision_stats["looked_away_count"]
    turn.posture_notes = vision_stats["posture_notes"]

    ai = get_ai_provider(ai_provider)
    eval_result = evaluation.evaluate_answer(ai, turn.question_text, turn.answer_text, turn.question_category)
    turn.correctness_score = eval_result["correctness_score"]
    turn.clarity_score = eval_result["clarity_score"]
    turn.completeness_score = eval_result["completeness_score"]
    turn.relevance_score = eval_result["relevance_score"]
    turn.strengths = eval_result["strengths"]
    turn.weaknesses = eval_result["weaknesses"]
    turn.ideal_answer = eval_result["ideal_answer"]
    db.commit()

    # Decide adaptively: follow-up, or move to next fresh topic
    elapsed_minutes = (datetime.now(timezone.utc) - interview.started_at.replace(tzinfo=timezone.utc)).total_seconds() / 60
    time_remaining = elapsed_minutes < interview.planned_duration_minutes
    all_turns = db.query(InterviewTurn).filter(InterviewTurn.interview_id == interview.id).order_by(InterviewTurn.sequence).all()

    next_question = None
    if time_remaining:
        followup_decision = interview_engine.decide_followup(ai, interview, turn)
        if followup_decision["ask_followup"] and followup_decision["followup_question"]:
            next_q_text = followup_decision["followup_question"]
            next_q_category = followup_decision["category"]
            is_followup = True
        else:
            resume = db.query(Resume).filter(Resume.id == interview.resume_id).first() if interview.resume_id else None
            jd = db.query(JobDescription).filter(JobDescription.id == interview.jd_id).first() if interview.jd_id else None
            generated = interview_engine.generate_next_question(
                ai, interview, all_turns,
                resume_context=resume.raw_text if resume else "",
                jd_context=jd.raw_text if jd else "",
            )
            next_q_text, next_q_category, is_followup = generated["question_text"], generated["question_category"], False

        next_turn = InterviewTurn(
            interview_id=interview.id,
            sequence=turn.sequence + 1,
            question_text=next_q_text,
            question_category=next_q_category,
            is_followup=is_followup,
        )
        db.add(next_turn)
        db.commit()
        db.refresh(next_turn)
        next_question = QuestionOut(
            turn_id=next_turn.id, interview_id=interview.id, sequence=next_turn.sequence,
            question_text=next_turn.question_text, question_category=next_turn.question_category,
            is_followup=next_turn.is_followup,
        )

    return TurnEvaluationOut(
        turn_id=turn.id,
        correctness_score=turn.correctness_score,
        clarity_score=turn.clarity_score,
        completeness_score=turn.completeness_score,
        relevance_score=turn.relevance_score,
        strengths=turn.strengths,
        weaknesses=turn.weaknesses,
        ideal_answer=turn.ideal_answer,
        speaking_wpm=turn.speaking_wpm,
        filler_word_count=turn.filler_word_count,
        fluency_score=turn.fluency_score,
        next_question=next_question,
    )


@router.post("/{interview_id}/complete", response_model=InterviewOut)
def complete_interview(interview_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    interview = db.query(Interview).filter(Interview.id == interview_id, Interview.user_id == user.id).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")

    turns = db.query(InterviewTurn).filter(
        InterviewTurn.interview_id == interview.id, InterviewTurn.answer_text.isnot(None)
    ).all()

    def _avg(values: list[float]) -> float | None:
        clean = [v for v in values if v is not None]
        return round(sum(clean) / len(clean), 1) if clean else None

    technical_score = _avg([t.correctness_score for t in turns if t.question_category not in ("hr", "behavioural")])
    behaviour_score = _avg([t.correctness_score for t in turns if t.question_category in ("hr", "behavioural")])
    communication_score = _avg([t.fluency_score for t in turns] + [t.clarity_score for t in turns])
    confidence_score = _avg([t.eye_contact_pct for t in turns])

    overall_components = [s for s in [technical_score, behaviour_score, communication_score, confidence_score] if s is not None]
    overall_score = round(sum(overall_components) / len(overall_components), 1) if overall_components else None

    interview.technical_score = technical_score
    interview.behaviour_score = behaviour_score
    interview.communication_score = communication_score
    interview.confidence_score = confidence_score
    interview.overall_score = overall_score
    interview.status = "completed"
    interview.completed_at = datetime.now(timezone.utc)

    user.total_interviews += 1
    _update_streak(user)
    db.commit()
    db.refresh(interview)

    check_and_award_badges(db, user)
    return interview


@router.get("/{interview_id}", response_model=InterviewSummaryOut)
def get_interview(interview_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    interview = db.query(Interview).filter(Interview.id == interview_id, Interview.user_id == user.id).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
    turns = db.query(InterviewTurn).filter(InterviewTurn.interview_id == interview.id).order_by(InterviewTurn.sequence).all()
    return InterviewSummaryOut(interview=interview, turns=turns)


@router.get("", response_model=list[InterviewOut])
def list_interviews(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(Interview).filter(Interview.user_id == user.id).order_by(Interview.started_at.desc()).all()
