"""
Personalized learning recommendations, derived from an interview's weakest-scoring
turns using the configured LLM, plus plain-statistics dashboard aggregation.
"""
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.interview import Interview, InterviewTurn
from app.models.user import Badge, User
from app.services.ai_provider import AIProvider

ROADMAP_SYSTEM_PROMPT = """You are a career coach creating a study plan for a candidate preparing for
interviews, based on the weak points identified in their most recent mock interview.

Return JSON:
{
  "weak_topics": ["...", "..."],
  "recommended_questions": ["practice question 1", "practice question 2", ...],
  "roadmap_steps": [
    {"step": 1, "topic": "...", "resources": ["resource or link description", "..."]},
    ...
  ]
}
Keep roadmap_steps to 3-6 steps, ordered from foundational to advanced. Resources should be
named generically (e.g. "official docs", "a project-based course on X") — do not invent
fake URLs."""


def build_learning_roadmap(ai: AIProvider, interview: Interview, turns: list[InterviewTurn]) -> dict:
    weak_turns = [
        t for t in turns
        if t.weaknesses or (t.correctness_score is not None and t.correctness_score < 60)
    ]
    weakness_summary = "\n".join(
        f"- Q: {t.question_text}\n  Weaknesses: {', '.join(t.weaknesses) or 'low score'}"
        for t in weak_turns
    ) or "No major weaknesses identified — candidate performed well overall."

    user_prompt = (
        f"Interview type: {interview.interview_type}, difficulty: {interview.difficulty}\n\n"
        f"Weak areas from this interview:\n{weakness_summary}"
    )
    result = ai.generate_json(ROADMAP_SYSTEM_PROMPT, user_prompt, max_tokens=1000)
    return {
        "weak_topics": result.get("weak_topics", []),
        "recommended_questions": result.get("recommended_questions", []),
        "roadmap_steps": result.get("roadmap_steps", []),
    }


def compute_dashboard(db: Session, user: User) -> dict:
    completed = db.query(Interview).filter(
        Interview.user_id == user.id, Interview.status == "completed"
    ).all()

    def _avg(attr: str) -> float | None:
        values = [getattr(i, attr) for i in completed if getattr(i, attr) is not None]
        return round(sum(values) / len(values), 1) if values else None

    trend = [
        {"date": i.completed_at.strftime("%Y-%m-%d") if i.completed_at else "", "overall_score": i.overall_score}
        for i in sorted(completed, key=lambda x: x.started_at)
    ]

    badges = db.query(Badge).filter(Badge.user_id == user.id).all()

    return {
        "total_interviews": len(completed),
        "average_overall_score": _avg("overall_score"),
        "average_technical_score": _avg("technical_score"),
        "average_communication_score": _avg("communication_score"),
        "average_confidence_score": _avg("confidence_score"),
        "average_behaviour_score": _avg("behaviour_score"),
        "average_coding_score": _avg("coding_score"),
        "score_trend": trend,
        "current_streak": user.current_streak,
        "longest_streak": user.longest_streak,
        "badges": [b.title for b in badges],
    }


BADGE_DEFINITIONS = [
    {"code": "first_interview", "title": "First Steps", "condition": lambda u: u.total_interviews == 1},
    {"code": "5_interviews", "title": "Getting Serious", "condition": lambda u: u.total_interviews == 5},
    {"code": "25_interviews", "title": "Interview Veteran", "condition": lambda u: u.total_interviews == 25},
    {"code": "7_day_streak", "title": "7-Day Streak", "condition": lambda u: u.current_streak == 7},
    {"code": "30_day_streak", "title": "30-Day Streak", "condition": lambda u: u.current_streak == 30},
]


def check_and_award_badges(db: Session, user: User) -> list[Badge]:
    existing_codes = {b.code for b in db.query(Badge).filter(Badge.user_id == user.id).all()}
    awarded = []
    for definition in BADGE_DEFINITIONS:
        if definition["code"] not in existing_codes and definition["condition"](user):
            badge = Badge(user_id=user.id, code=definition["code"], title=definition["title"])
            db.add(badge)
            awarded.append(badge)
    if awarded:
        db.commit()
    return awarded
