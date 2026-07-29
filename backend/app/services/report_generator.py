"""
Generates a downloadable PDF interview report: candidate info, resume summary,
question/answer history, AI feedback, score charts, and improvement suggestions.
"""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.models.interview import Interview, InterviewTurn
from app.models.user import User


def _score_table(interview: Interview) -> Table:
    rows = [
        ["Category", "Score"],
        ["Overall", f"{interview.overall_score or 0:.1f}"],
        ["Technical", f"{interview.technical_score or 0:.1f}"],
        ["Communication", f"{interview.communication_score or 0:.1f}"],
        ["Confidence", f"{interview.confidence_score or 0:.1f}"],
        ["Behaviour", f"{interview.behaviour_score or 0:.1f}"],
        ["Coding", f"{interview.coding_score or 0:.1f}"],
    ]
    table = Table(rows, colWidths=[8 * cm, 4 * cm])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    return table


def generate_interview_pdf(
    output_path: str,
    user: User,
    interview: Interview,
    turns: list[InterviewTurn],
    improvement_areas: list[str],
    recommended_topics: list[str],
    roadmap_steps: list[dict],
) -> str:
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    styles = getSampleStyleSheet()
    heading = styles["Heading1"]
    subheading = styles["Heading2"]
    body = styles["BodyText"]
    small = ParagraphStyle("small", parent=body, fontSize=9, textColor=colors.grey)

    doc = SimpleDocTemplate(output_path, pagesize=A4, topMargin=2 * cm, bottomMargin=2 * cm)
    story = []

    story.append(Paragraph("AI Interview Assistant — Performance Report", heading))
    story.append(Paragraph(f"Candidate: {user.full_name} ({user.email})", body))
    story.append(
        Paragraph(
            f"Interview type: {interview.interview_type.title()} &nbsp;|&nbsp; "
            f"Difficulty: {interview.difficulty.title()} &nbsp;|&nbsp; "
            f"Date: {interview.started_at.strftime('%Y-%m-%d')}",
            body,
        )
    )
    story.append(Spacer(1, 0.5 * cm))

    story.append(Paragraph("Score Summary", subheading))
    story.append(_score_table(interview))
    story.append(Spacer(1, 0.5 * cm))

    story.append(Paragraph("Improvement Areas", subheading))
    for area in improvement_areas or ["No specific weak areas identified — solid performance overall."]:
        story.append(Paragraph(f"• {area}", body))
    story.append(Spacer(1, 0.3 * cm))

    story.append(Paragraph("Recommended Topics to Study", subheading))
    for topic in recommended_topics or ["No specific topics flagged."]:
        story.append(Paragraph(f"• {topic}", body))
    story.append(Spacer(1, 0.3 * cm))

    story.append(Paragraph("Suggested Learning Roadmap", subheading))
    for step in roadmap_steps:
        story.append(Paragraph(f"<b>{step.get('step')}. {step.get('topic')}</b>", body))
        for resource in step.get("resources", []):
            story.append(Paragraph(f"&nbsp;&nbsp;- {resource}", small))

    story.append(PageBreak())
    story.append(Paragraph("Question & Answer Transcript", subheading))
    for turn in turns:
        story.append(Paragraph(f"<b>Q{turn.sequence}. {turn.question_text}</b>", body))
        story.append(Paragraph(f"<i>Category: {turn.question_category}</i>", small))
        story.append(Paragraph(turn.answer_text or "(no answer recorded)", body))
        if turn.correctness_score is not None:
            story.append(
                Paragraph(
                    f"Correctness: {turn.correctness_score:.0f} | Clarity: {turn.clarity_score:.0f} | "
                    f"Completeness: {turn.completeness_score:.0f} | Relevance: {turn.relevance_score:.0f}",
                    small,
                )
            )
        if turn.strengths:
            story.append(Paragraph("Strengths: " + "; ".join(turn.strengths), small))
        if turn.weaknesses:
            story.append(Paragraph("Weaknesses: " + "; ".join(turn.weaknesses), small))
        if turn.ideal_answer:
            story.append(Paragraph(f"<i>Ideal answer:</i> {turn.ideal_answer}", small))
        story.append(Spacer(1, 0.4 * cm))

    doc.build(story)
    return output_path
