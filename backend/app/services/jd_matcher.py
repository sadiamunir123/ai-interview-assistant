"""
Resume <-> Job Description matching.

Combines two signals into an ATS-style compatibility score:
  1. Semantic similarity (sentence-transformer embeddings, cosine similarity)
  2. Explicit skill overlap (extracted skill lists, case-insensitive)

Weighted 60% skill overlap / 40% semantic similarity — skill overlap is what
real ATS systems key on, semantic similarity catches paraphrased skills
("built REST APIs" ~ "API development") that a naive keyword match would miss.
"""
from functools import lru_cache

from app.services.ai_provider import AIProvider

JD_SKILLS_SYSTEM_PROMPT = """Extract the required/preferred technical and soft skills from this job
description. Return JSON: {"required_skills": ["Python", "AWS", "Communication", ...]}"""


@lru_cache(maxsize=1)
def _get_embedding_model():
    # Imported lazily — sentence-transformers + torch are heavy, only load when first needed.
    from sentence_transformers import SentenceTransformer

    from app.core.config import get_settings

    return SentenceTransformer(get_settings().EMBEDDING_MODEL)


def extract_jd_skills(ai: AIProvider, jd_text: str) -> list[str]:
    result = ai.generate_json(JD_SKILLS_SYSTEM_PROMPT, jd_text[:6000], max_tokens=500)
    return result.get("required_skills", [])


def semantic_similarity(text_a: str, text_b: str) -> float:
    model = _get_embedding_model()
    embeddings = model.encode([text_a[:3000], text_b[:3000]], normalize_embeddings=True)
    score = float(embeddings[0] @ embeddings[1])
    return max(0.0, min(1.0, score))


def match_resume_to_jd(resume_skills: list[str], resume_text: str,
                        jd_skills: list[str], jd_text: str) -> dict:
    resume_skills_lower = {s.lower().strip() for s in resume_skills}
    jd_skills_lower = {s.lower().strip() for s in jd_skills}

    matched = sorted(jd_skills_lower & resume_skills_lower)
    missing = sorted(jd_skills_lower - resume_skills_lower)

    skill_overlap_score = (len(matched) / len(jd_skills_lower)) * 100 if jd_skills_lower else 0.0
    sim = semantic_similarity(resume_text, jd_text)

    ats_score = round(0.6 * skill_overlap_score + 0.4 * (sim * 100), 1)

    return {
        "ats_score": ats_score,
        "matched_skills": matched,
        "missing_skills": missing,
        "semantic_similarity": round(sim, 3),
        "suggested_question_focus": missing[:8],  # gaps become interview question targets
    }
