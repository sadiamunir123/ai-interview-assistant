"""
Adaptive interview engine.

Responsible for:
  - Generating the opening question for a session (grounded in resume/JD context if available)
  - Deciding, after each answer, whether to ask a follow-up or move to a new topic
  - Keeping question difficulty/category mix aligned with interview_type + difficulty

Design: rather than pre-generating a fixed question list, each question is generated
just-in-time using the running conversation history — this is what makes the
interviewer "adaptive" instead of a static quiz.
"""
from app.models.interview import Interview, InterviewTurn
from app.services.ai_provider import AIProvider

QUESTION_GEN_SYSTEM_PROMPT = """You are an experienced {interview_type} interviewer conducting a
{difficulty}-difficulty mock interview. Ask ONE question at a time, the way a real interviewer would:
natural phrasing, no numbering, no meta-commentary.

Interview type guidance:
- hr: role fit, motivation, salary/logistics-style questions, company/culture fit
- technical: role-relevant technical knowledge, grounded in the candidate's resume/skills if provided
- behavioural: STAR-style questions about past experiences (conflict, leadership, failure, teamwork)
- aptitude: logical reasoning, quantitative, and problem-solving questions
- coding: a specific, well-scoped coding problem statement (algorithmic)

Use the candidate's resume/JD context (if given) to make questions specific and relevant rather than
generic. Do not repeat a question topic already covered in the conversation history.

Return JSON: {{"question": "...", "category": "short_snake_case_category"}}"""

FOLLOWUP_DECISION_SYSTEM_PROMPT = """You are an experienced {interview_type} interviewer. You just asked
a question and received the candidate's answer. Decide whether a natural follow-up question is warranted
(e.g. the answer was vague, surface-level, mentioned something worth probing deeper, or contradicted
earlier context) or whether it's better to move to a new topic.

Return JSON:
{{"ask_followup": true/false, "followup_question": "..." (empty string if false), "category": "..."}}"""


def _history_summary(turns: list[InterviewTurn]) -> str:
    if not turns:
        return "(This is the first question — no history yet.)"
    lines = []
    for t in turns:
        lines.append(f"Q: {t.question_text}")
        if t.answer_text:
            lines.append(f"A: {t.answer_text[:500]}")
    return "\n".join(lines)


def generate_next_question(
    ai: AIProvider,
    interview: Interview,
    previous_turns: list[InterviewTurn],
    resume_context: str = "",
    jd_context: str = "",
) -> dict:
    system = QUESTION_GEN_SYSTEM_PROMPT.format(
        interview_type=interview.interview_type, difficulty=interview.difficulty
    )
    user_prompt = (
        f"Conversation so far:\n{_history_summary(previous_turns)}\n\n"
        f"Candidate resume context:\n{resume_context[:2000] or '(none provided)'}\n\n"
        f"Target job description context:\n{jd_context[:2000] or '(none provided)'}\n\n"
        "Generate the next question now."
    )
    result = ai.generate_json(system, user_prompt, max_tokens=400)
    return {
        "question_text": result.get("question", "Tell me about a challenging project you worked on."),
        "question_category": result.get("category", "general"),
    }


def decide_followup(ai: AIProvider, interview: Interview, last_turn: InterviewTurn) -> dict:
    system = FOLLOWUP_DECISION_SYSTEM_PROMPT.format(interview_type=interview.interview_type)
    user_prompt = f"Question: {last_turn.question_text}\nCandidate answer: {last_turn.answer_text}"
    result = ai.generate_json(system, user_prompt, max_tokens=300)
    return {
        "ask_followup": bool(result.get("ask_followup", False)),
        "followup_question": result.get("followup_question", ""),
        "category": result.get("category", last_turn.question_category),
    }
