from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Interview(Base):
    __tablename__ = "interviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    resume_id: Mapped[int | None] = mapped_column(ForeignKey("resumes.id"), nullable=True)
    jd_id: Mapped[int | None] = mapped_column(ForeignKey("job_descriptions.id"), nullable=True)

    interview_type: Mapped[str] = mapped_column(String(20))  # hr | technical | behavioural | aptitude | coding
    difficulty: Mapped[str] = mapped_column(String(20), default="medium")  # easy | medium | hard
    planned_duration_minutes: Mapped[int] = mapped_column(Integer, default=30)
    status: Mapped[str] = mapped_column(String(20), default="in_progress")  # in_progress | completed | abandoned

    # Aggregate scores (0-100), filled in when the interview is finalized
    overall_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    technical_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    communication_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    confidence_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    behaviour_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    coding_score: Mapped[float | None] = mapped_column(Float, nullable=True)

    started_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    user = relationship("User", back_populates="interviews")
    turns = relationship("InterviewTurn", back_populates="interview", cascade="all, delete-orphan",
                          order_by="InterviewTurn.sequence")
    report = relationship("Report", back_populates="interview", uselist=False, cascade="all, delete-orphan")


class InterviewTurn(Base):
    """One question + candidate answer + evaluation, in sequence within an interview."""
    __tablename__ = "interview_turns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    interview_id: Mapped[int] = mapped_column(ForeignKey("interviews.id"), index=True)
    sequence: Mapped[int] = mapped_column(Integer)

    question_text: Mapped[str] = mapped_column(Text)
    question_category: Mapped[str] = mapped_column(String(30))  # e.g. dsa, system_design, hr, behavioural
    is_followup: Mapped[bool] = mapped_column(default=False)

    answer_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    answer_audio_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    answer_duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)

    # AI evaluation
    correctness_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    clarity_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    completeness_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    relevance_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    strengths: Mapped[list] = mapped_column(JSON, default=list)
    weaknesses: Mapped[list] = mapped_column(JSON, default=list)
    ideal_answer: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Communication analysis for this turn
    speaking_wpm: Mapped[float | None] = mapped_column(Float, nullable=True)
    filler_word_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    pause_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fluency_score: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Vision analysis for this turn (aggregated from snapshot frames client sends during the answer)
    eye_contact_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    looked_away_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    posture_notes: Mapped[str | None] = mapped_column(String(255), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    interview = relationship("Interview", back_populates="turns")


class QuestionBankItem(Base):
    """Reusable question bank, seedable by admins, used as fallback/seed material for generation."""
    __tablename__ = "question_bank"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    interview_type: Mapped[str] = mapped_column(String(20))
    category: Mapped[str] = mapped_column(String(50))
    difficulty: Mapped[str] = mapped_column(String(20))
    question_text: Mapped[str] = mapped_column(Text)
    ideal_answer_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    tags: Mapped[list] = mapped_column(JSON, default=list)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)


class InterviewTemplate(Base):
    """Admin-defined templates that pre-configure an interview (type/difficulty/duration/question mix)."""
    __tablename__ = "interview_templates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    interview_type: Mapped[str] = mapped_column(String(20))
    difficulty: Mapped[str] = mapped_column(String(20))
    duration_minutes: Mapped[int] = mapped_column(Integer)
    category_mix: Mapped[dict] = mapped_column(JSON, default=dict)  # e.g. {"dsa": 3, "system_design": 2}
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
