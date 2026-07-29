from datetime import datetime

from pydantic import BaseModel


class ResumeOut(BaseModel):
    id: int
    original_filename: str
    skills: list[str]
    education: list[dict]
    experience: list[dict]
    projects: list[dict]
    created_at: datetime

    class Config:
        from_attributes = True


class JobDescriptionIn(BaseModel):
    title: str
    raw_text: str


class JobDescriptionOut(BaseModel):
    id: int
    title: str
    required_skills: list[str]
    created_at: datetime

    class Config:
        from_attributes = True


class MatchResult(BaseModel):
    ats_score: float
    matched_skills: list[str]
    missing_skills: list[str]
    semantic_similarity: float
    suggested_question_focus: list[str]
