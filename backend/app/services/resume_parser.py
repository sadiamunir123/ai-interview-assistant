"""
Resume parsing: extract raw text from PDF/DOCX, then use the configured
LLM to structure it into skills / education / experience / projects.
"""
import io

import docx
from pypdf import PdfReader

from app.services.ai_provider import AIProvider

STRUCTURE_SYSTEM_PROMPT = """You are a resume parsing engine used inside an interview-prep platform.
Extract structured information from the candidate's resume text. Be precise and only use
information that is actually present in the text — never invent skills or experience.

Return JSON with exactly this shape:
{
  "skills": ["Python", "React", ...],
  "education": [{"degree": "...", "institution": "...", "year": "..."}],
  "experience": [{"title": "...", "company": "...", "duration": "...", "highlights": ["..."]}],
  "projects": [{"name": "...", "description": "...", "technologies": ["..."]}]
}"""


def extract_text_from_pdf(file_bytes: bytes) -> str:
    reader = PdfReader(io.BytesIO(file_bytes))
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def extract_text_from_docx(file_bytes: bytes) -> str:
    document = docx.Document(io.BytesIO(file_bytes))
    return "\n".join(p.text for p in document.paragraphs)


def extract_raw_text(filename: str, file_bytes: bytes) -> str:
    lower = filename.lower()
    if lower.endswith(".pdf"):
        return extract_text_from_pdf(file_bytes)
    if lower.endswith(".docx"):
        return extract_text_from_docx(file_bytes)
    raise ValueError("Unsupported resume format. Please upload a .pdf or .docx file.")


def structure_resume(ai: AIProvider, raw_text: str) -> dict:
    truncated = raw_text[:12000]  # guard against pathologically long resumes
    result = ai.generate_json(
        STRUCTURE_SYSTEM_PROMPT,
        f"Resume text:\n---\n{truncated}\n---",
        max_tokens=1500,
    )
    # Defensive defaults in case the model omits a key
    return {
        "skills": result.get("skills", []),
        "education": result.get("education", []),
        "experience": result.get("experience", []),
        "projects": result.get("projects", []),
    }
