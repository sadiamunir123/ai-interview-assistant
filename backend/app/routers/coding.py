from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.coding import CodingProblem, CodingSubmission
from app.models.interview import Interview
from app.models.user import User
from app.schemas.coding import CodeSubmitIn, CodeSubmitOut, CodingProblemOut
from app.services.code_executor import basic_quality_notes, estimate_time_complexity, run_against_test_cases

router = APIRouter(prefix="/coding", tags=["coding"])


@router.get("/problems", response_model=list[CodingProblemOut])
def list_problems(difficulty: str | None = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    query = db.query(CodingProblem)
    if difficulty:
        query = query.filter(CodingProblem.difficulty == difficulty)
    return query.all()


@router.get("/problems/{problem_id}", response_model=CodingProblemOut)
def get_problem(problem_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    problem = db.query(CodingProblem).filter(CodingProblem.id == problem_id).first()
    if not problem:
        raise HTTPException(status_code=404, detail="Problem not found")
    return problem


@router.post("/submit", response_model=CodeSubmitOut)
def submit_code(payload: CodeSubmitIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    interview = db.query(Interview).filter(Interview.id == payload.interview_id, Interview.user_id == user.id).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
    problem = db.query(CodingProblem).filter(CodingProblem.id == payload.problem_id).first()
    if not problem:
        raise HTTPException(status_code=404, detail="Problem not found")
    if payload.language != "python":
        raise HTTPException(status_code=400, detail="Only Python execution is supported currently.")

    # Function name convention: problems store the expected entry-point name in tags[0]
    # (e.g. tags=["two_sum", "arrays"]) — kept simple rather than adding a dedicated column.
    function_name = problem.tags[0] if problem.tags else "solution"

    result = run_against_test_cases(payload.code, function_name, problem.test_cases)
    quality_notes = basic_quality_notes(payload.code)
    complexity = estimate_time_complexity(payload.code) if not result["errors"] else None

    score = round((result["passed"] / result["total"]) * 100, 1) if result["total"] else 0.0

    submission = CodingSubmission(
        interview_id=interview.id,
        problem_id=problem.id,
        code=payload.code,
        language=payload.language,
        passed_tests=result["passed"],
        total_tests=result["total"],
        runtime_errors=result["errors"],
        quality_notes=quality_notes,
        time_complexity_estimate=complexity,
        score=score,
    )
    db.add(submission)

    # Roll the best coding score for this interview into the interview record
    interview.coding_score = max(interview.coding_score or 0, score)
    db.commit()

    return CodeSubmitOut(
        passed_tests=result["passed"],
        total_tests=result["total"],
        runtime_errors=result["errors"],
        quality_notes=quality_notes,
        time_complexity_estimate=complexity,
        score=score,
    )
