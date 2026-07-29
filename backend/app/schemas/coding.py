from pydantic import BaseModel


class CodingProblemOut(BaseModel):
    id: int
    title: str
    prompt: str
    difficulty: str
    starter_code: str
    tags: list[str]

    class Config:
        from_attributes = True


class CodeSubmitIn(BaseModel):
    interview_id: int
    problem_id: int
    code: str
    language: str = "python"


class CodeSubmitOut(BaseModel):
    passed_tests: int
    total_tests: int
    runtime_errors: list[str]
    quality_notes: list[str]
    time_complexity_estimate: str | None
    score: float


class DashboardOut(BaseModel):
    total_interviews: int
    average_overall_score: float | None
    average_technical_score: float | None
    average_communication_score: float | None
    average_confidence_score: float | None
    average_behaviour_score: float | None
    average_coding_score: float | None
    score_trend: list[dict]  # [{date, overall_score}]
    current_streak: int
    longest_streak: int
    badges: list[str]


class LearningRoadmapOut(BaseModel):
    weak_topics: list[str]
    recommended_questions: list[str]
    roadmap_steps: list[dict]  # [{step, topic, resources: []}]
