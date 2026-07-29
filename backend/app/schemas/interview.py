from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

InterviewType = Literal["hr", "technical", "behavioural", "aptitude", "coding"]
Difficulty = Literal["easy", "medium", "hard"]


class InterviewStart(BaseModel):
    interview_type: InterviewType
    difficulty: Difficulty = "medium"
    duration_minutes: int = Field(default=30, ge=5, le=120)
    resume_id: int | None = None
    jd_id: int | None = None


class InterviewOut(BaseModel):
    id: int
    interview_type: str
    difficulty: str
    planned_duration_minutes: int
    status: str
    overall_score: float | None
    technical_score: float | None
    communication_score: float | None
    confidence_score: float | None
    behaviour_score: float | None
    coding_score: float | None
    started_at: datetime
    completed_at: datetime | None

    class Config:
        from_attributes = True


class QuestionOut(BaseModel):
    turn_id: int
    interview_id: int
    sequence: int
    question_text: str
    question_category: str
    is_followup: bool


class AnswerSubmit(BaseModel):
    turn_id: int
    answer_text: str
    answer_duration_seconds: float | None = None


class TurnEvaluationOut(BaseModel):
    turn_id: int
    correctness_score: float
    clarity_score: float
    completeness_score: float
    relevance_score: float
    strengths: list[str]
    weaknesses: list[str]
    ideal_answer: str
    speaking_wpm: float | None = None
    filler_word_count: int | None = None
    fluency_score: float | None = None
    next_question: QuestionOut | None = None


class TurnDetailOut(BaseModel):
    id: int
    sequence: int
    question_text: str
    question_category: str
    is_followup: bool
    answer_text: str | None
    correctness_score: float | None
    clarity_score: float | None
    completeness_score: float | None
    relevance_score: float | None
    strengths: list[str]
    weaknesses: list[str]
    ideal_answer: str | None
    speaking_wpm: float | None
    filler_word_count: int | None
    fluency_score: float | None
    eye_contact_pct: float | None
    looked_away_count: int | None

    class Config:
        from_attributes = True


class VisionSnapshotIn(BaseModel):
    turn_id: int
    image_base64: str  # single JPEG/PNG frame, data URI stripped


class VisionSnapshotOut(BaseModel):
    face_detected: bool
    looking_at_camera: bool
    head_pose: str  # "centered" | "looking_away" | "tilted"


class InterviewSummaryOut(BaseModel):
    interview: InterviewOut
    turns: list[TurnDetailOut]
