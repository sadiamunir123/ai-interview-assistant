from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_role
from app.models.interview import Interview, InterviewTemplate, QuestionBankItem
from app.models.user import User

router = APIRouter(prefix="/admin", tags=["admin"])

admin_only = require_role("admin")


@router.get("/users")
def list_users(db: Session = Depends(get_db), _: User = Depends(admin_only)):
    users = db.query(User).all()
    return [
        {
            "id": u.id, "full_name": u.full_name, "email": u.email, "role": u.role,
            "is_active": u.is_active, "total_interviews": u.total_interviews,
        }
        for u in users
    ]


@router.patch("/users/{user_id}/deactivate")
def deactivate_user(user_id: int, db: Session = Depends(get_db), _: User = Depends(admin_only)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = False
    db.commit()
    return {"ok": True}


@router.patch("/users/{user_id}/role")
def change_user_role(user_id: int, role: str, db: Session = Depends(get_db), _: User = Depends(admin_only)):
    if role not in ("candidate", "admin"):
        raise HTTPException(status_code=400, detail="role must be 'candidate' or 'admin'")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.role = role
    db.commit()
    return {"ok": True}


@router.post("/question-bank", status_code=201)
def add_question(
    interview_type: str, category: str, difficulty: str, question_text: str,
    ideal_answer_notes: str | None = None,
    db: Session = Depends(get_db), admin: User = Depends(admin_only),
):
    item = QuestionBankItem(
        interview_type=interview_type, category=category, difficulty=difficulty,
        question_text=question_text, ideal_answer_notes=ideal_answer_notes, created_by=admin.id,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"id": item.id}


@router.get("/question-bank")
def list_question_bank(db: Session = Depends(get_db), _: User = Depends(admin_only)):
    return db.query(QuestionBankItem).all()


@router.post("/templates", status_code=201)
def create_template(
    name: str, interview_type: str, difficulty: str, duration_minutes: int, category_mix: dict,
    db: Session = Depends(get_db), admin: User = Depends(admin_only),
):
    template = InterviewTemplate(
        name=name, interview_type=interview_type, difficulty=difficulty,
        duration_minutes=duration_minutes, category_mix=category_mix, created_by=admin.id,
    )
    db.add(template)
    db.commit()
    db.refresh(template)
    return {"id": template.id}


@router.get("/templates")
def list_templates(db: Session = Depends(get_db), _: User = Depends(admin_only)):
    return db.query(InterviewTemplate).all()


@router.get("/analytics")
def platform_analytics(db: Session = Depends(get_db), _: User = Depends(admin_only)):
    total_users = db.query(func.count(User.id)).scalar()
    total_interviews = db.query(func.count(Interview.id)).scalar()
    completed_interviews = db.query(func.count(Interview.id)).filter(Interview.status == "completed").scalar()
    avg_overall = db.query(func.avg(Interview.overall_score)).filter(Interview.overall_score.isnot(None)).scalar()

    by_type = dict(
        db.query(Interview.interview_type, func.count(Interview.id)).group_by(Interview.interview_type).all()
    )

    return {
        "total_users": total_users,
        "total_interviews": total_interviews,
        "completed_interviews": completed_interviews,
        "average_overall_score": round(avg_overall, 1) if avg_overall else None,
        "interviews_by_type": by_type,
    }
