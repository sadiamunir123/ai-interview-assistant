from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.coding import Report
from app.models.interview import Interview, InterviewTurn
from app.models.user import User
from app.schemas.coding import DashboardOut, LearningRoadmapOut
from app.services.ai_provider import get_ai_provider
from app.services.recommendations import build_learning_roadmap, compute_dashboard
from app.services.report_generator import generate_interview_pdf

router = APIRouter(tags=["dashboard"])
settings = get_settings()


@router.get("/dashboard", response_model=DashboardOut)
def get_dashboard(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return compute_dashboard(db, user)


@router.get("/interview/{interview_id}/roadmap", response_model=LearningRoadmapOut)
def get_learning_roadmap(
    interview_id: int, ai_provider: str | None = None,
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    interview = db.query(Interview).filter(Interview.id == interview_id, Interview.user_id == user.id).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
    turns = db.query(InterviewTurn).filter(InterviewTurn.interview_id == interview.id).all()

    ai = get_ai_provider(ai_provider)
    return build_learning_roadmap(ai, interview, turns)


@router.post("/interview/{interview_id}/report", status_code=201)
def create_report(
    interview_id: int, ai_provider: str | None = None,
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    interview = db.query(Interview).filter(Interview.id == interview_id, Interview.user_id == user.id).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
    if interview.status != "completed":
        raise HTTPException(status_code=400, detail="Complete the interview before generating a report.")

    turns = db.query(InterviewTurn).filter(InterviewTurn.interview_id == interview.id).order_by(InterviewTurn.sequence).all()

    ai = get_ai_provider(ai_provider)
    roadmap = build_learning_roadmap(ai, interview, turns)
    improvement_areas = sorted({w for t in turns for w in (t.weaknesses or [])})[:10]

    output_path = str(Path(settings.UPLOAD_DIR) / "reports" / f"interview_{interview.id}.pdf")
    generate_interview_pdf(
        output_path=output_path,
        user=user,
        interview=interview,
        turns=turns,
        improvement_areas=improvement_areas,
        recommended_topics=roadmap["weak_topics"],
        roadmap_steps=roadmap["roadmap_steps"],
    )

    existing = db.query(Report).filter(Report.interview_id == interview.id).first()
    if existing:
        existing.pdf_path = output_path
        existing.strengths_summary = sorted({s for t in turns for s in (t.strengths or [])})[:10]
        existing.improvement_areas = improvement_areas
        existing.recommended_topics = roadmap["weak_topics"]
        existing.learning_roadmap = roadmap["roadmap_steps"]
        existing.recommended_resources = [r for step in roadmap["roadmap_steps"] for r in step.get("resources", [])]
    else:
        db.add(Report(
            interview_id=interview.id,
            pdf_path=output_path,
            strengths_summary=sorted({s for t in turns for s in (t.strengths or [])})[:10],
            improvement_areas=improvement_areas,
            recommended_topics=roadmap["weak_topics"],
            learning_roadmap=roadmap["roadmap_steps"],
            recommended_resources=[r for step in roadmap["roadmap_steps"] for r in step.get("resources", [])],
        ))
    db.commit()

    return {"report_ready": True, "download_url": f"/api/v1/interview/{interview.id}/report/download"}


@router.get("/interview/{interview_id}/report/download")
def download_report(interview_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    interview = db.query(Interview).filter(Interview.id == interview_id, Interview.user_id == user.id).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
    report = db.query(Report).filter(Report.interview_id == interview.id).first()
    if not report or not Path(report.pdf_path).exists():
        raise HTTPException(status_code=404, detail="Report not generated yet. POST to /report first.")
    return FileResponse(report.pdf_path, media_type="application/pdf", filename=f"interview_report_{interview.id}.pdf")
