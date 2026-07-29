import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.resume import JobDescription, Resume, ResumeJDMatch
from app.models.user import User
from app.schemas.resume import JobDescriptionIn, JobDescriptionOut, MatchResult, ResumeOut
from app.services.ai_provider import get_ai_provider
from app.services.jd_matcher import extract_jd_skills, match_resume_to_jd
from app.services.resume_parser import extract_raw_text, structure_resume

router = APIRouter(prefix="/resume", tags=["resume"])
settings = get_settings()

ALLOWED_EXTENSIONS = {".pdf", ".docx"}


@router.post("/upload", response_model=ResumeOut, status_code=201)
async def upload_resume(
    file: UploadFile = File(...),
    ai_provider: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Only .pdf and .docx resumes are supported.")

    contents = await file.read()
    if len(contents) > settings.MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail=f"File exceeds {settings.MAX_UPLOAD_MB}MB limit.")

    upload_dir = Path(settings.UPLOAD_DIR) / "resumes"
    upload_dir.mkdir(parents=True, exist_ok=True)
    saved_name = f"{uuid.uuid4().hex}{ext}"
    saved_path = upload_dir / saved_name
    saved_path.write_bytes(contents)

    try:
        raw_text = extract_raw_text(file.filename, contents)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if not raw_text.strip():
        raise HTTPException(status_code=422, detail="Could not extract any text from this file.")

    ai = get_ai_provider(ai_provider)
    structured = structure_resume(ai, raw_text)

    resume = Resume(
        user_id=user.id,
        original_filename=file.filename,
        file_path=str(saved_path),
        raw_text=raw_text,
        **structured,
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)
    return resume


@router.get("", response_model=list[ResumeOut])
def list_resumes(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(Resume).filter(Resume.user_id == user.id).order_by(Resume.created_at.desc()).all()


@router.post("/job-description", response_model=JobDescriptionOut, status_code=201)
def create_job_description(
    payload: JobDescriptionIn,
    ai_provider: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ai = get_ai_provider(ai_provider)
    skills = extract_jd_skills(ai, payload.raw_text)
    jd = JobDescription(user_id=user.id, title=payload.title, raw_text=payload.raw_text, required_skills=skills)
    db.add(jd)
    db.commit()
    db.refresh(jd)
    return jd


@router.post("/{resume_id}/match/{jd_id}", response_model=MatchResult)
def match_resume_jd(
    resume_id: int, jd_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == user.id).first()
    jd = db.query(JobDescription).filter(JobDescription.id == jd_id, JobDescription.user_id == user.id).first()
    if not resume or not jd:
        raise HTTPException(status_code=404, detail="Resume or job description not found")

    result = match_resume_to_jd(resume.skills, resume.raw_text, jd.required_skills, jd.raw_text)

    match_record = ResumeJDMatch(
        resume_id=resume.id,
        jd_id=jd.id,
        ats_score=result["ats_score"],
        matched_skills=result["matched_skills"],
        missing_skills=result["missing_skills"],
        semantic_similarity=result["semantic_similarity"],
    )
    db.add(match_record)
    db.commit()
    return result
