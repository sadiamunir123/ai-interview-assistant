"""
AI-based answer evaluation: correctness, clarity, completeness, relevance,
strengths/weaknesses, and an ideal-answer suggestion.
"""
from app.services.ai_provider import AIProvider

EVALUATION_SYSTEM_PROMPT = """You are a strict but fair technical/behavioural interview evaluator.
Score the candidate's answer to the given question on four 0-100 scales:
- correctness: factual/technical accuracy (for HR/behavioural questions, judge coherence & appropriateness instead)
- clarity: how clearly the answer was structured and communicated
- completeness: whether the answer fully addressed the question
- relevance: how directly the answer addressed what was actually asked

Also provide 2-4 specific strengths, 2-4 specific weaknesses, and a concise ideal answer
(3-6 sentences) the candidate could learn from.

Return JSON exactly:
{
  "correctness_score": 0-100,
  "clarity_score": 0-100,
  "completeness_score": 0-100,
  "relevance_score": 0-100,
  "strengths": ["...", "..."],
  "weaknesses": ["...", "..."],
  "ideal_answer": "..."
}"""


def evaluate_answer(ai: AIProvider, question: str, answer: str, category: str) -> dict:
    if not answer or not answer.strip():
        return {
            "correctness_score": 0.0,
            "clarity_score": 0.0,
            "completeness_score": 0.0,
            "relevance_score": 0.0,
            "strengths": [],
            "weaknesses": ["No answer was provided."],
            "ideal_answer": "N/A",
        }

    user_prompt = f"Question category: {category}\nQuestion: {question}\nCandidate answer: {answer}"
    result = ai.generate_json(EVALUATION_SYSTEM_PROMPT, user_prompt, max_tokens=800)

    def _score(key: str) -> float:
        try:
            return max(0.0, min(100.0, float(result.get(key, 0))))
        except (TypeError, ValueError):
            return 0.0

    return {
        "correctness_score": _score("correctness_score"),
        "clarity_score": _score("clarity_score"),
        "completeness_score": _score("completeness_score"),
        "relevance_score": _score("relevance_score"),
        "strengths": result.get("strengths", []),
        "weaknesses": result.get("weaknesses", []),
        "ideal_answer": result.get("ideal_answer", ""),
    }
