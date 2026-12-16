import asyncio
from datetime import datetime
from quart import Blueprint, jsonify, request, send_file

from ai_utils import AIError, generate_text, parse_json_response, resolve_exam_documents
from doc_utils import build_docx_from_text, build_pdf_from_markdown

roadmap_blueprint = Blueprint("roadmap_quart", __name__)


def _parse_exam_days(exam_date_str: str) -> int:
    if not exam_date_str:
        raise AIError(400, "Please provide a valid exam_date in YYYY-MM-DD format.")
    try:
        exam_date = datetime.strptime(exam_date_str.strip(), "%Y-%m-%d").date()
    except ValueError:
        raise AIError(400, "Invalid exam_date format. Expected YYYY-MM-DD.")

    days_left = (exam_date - datetime.now().date()).days
    if days_left <= 0:
        raise AIError(400, "The exam date must be in the future.")
    return days_left


@roadmap_blueprint.route("/roadmap_gen_json", methods=["POST"])
async def study_roadmap_json():
    form = await request.form
    files = await request.files

    exam = (form.get("exam") or "Custom").strip()
    language = (form.get("language") or "English").strip()
    subject = (form.get("subject") or exam).strip()
    exam_date_str = (form.get("exam_date") or "").strip()
    daily_hours = (form.get("daily_hours") or "4").strip()

    days_until_exam = _parse_exam_days(exam_date_str)
    doc_chunks, _ = await resolve_exam_documents(exam, files, require_for_custom=True)

    detailed_prompt = f"""
Create a detailed, realistic study roadmap for the {exam} exam focusing on {subject}.
Exam Date: {exam_date_str} ({days_until_exam} days remaining)
Target Study Hours per Day: {daily_hours}
Language: {language}

Prioritize high-weightage chapters and past paper trends from the reference documents.
Return STRICT JSON with this exact schema:
{{
  "exam": "{exam}",
  "subject": "{subject}",
  "exam_date": "{exam_date_str}",
  "days_until_exam": {days_until_exam},
  "strategy_summary": "2-3 sentence overview of the preparation strategy.",
  "high_priority_topics": ["Topic 1", "Topic 2", "Topic 3"],
  "phases": [
    {{
      "phase_name": "Phase 1: Core Foundations",
      "days_range": "Days 1 - 10",
      "focus_areas": ["Chapter / Topic A", "Chapter / Topic B"],
      "daily_tasks": [
        "Specific actionable study task 1",
        "Specific actionable practice task 2"
      ],
      "milestone": "Measurable checkpoint at the end of this phase."
    }}
  ],
  "weekly_tips": ["Tip 1", "Tip 2", "Tip 3"]
}}
"""

    raw_output = await generate_text(
        ["You are an expert academic coach.\n" + detailed_prompt] + doc_chunks,
        response_mime_type="application/json",
    )
    return jsonify(parse_json_response(raw_output))


@roadmap_blueprint.route("/roadmap_gen_docx", methods=["POST"])
async def study_roadmap_docx():
    form = await request.form
    files = await request.files

    exam = (form.get("exam") or "Custom").strip()
    language = (form.get("language") or "English").strip()
    subject = (form.get("subject") or exam).strip()
    exam_date_str = (form.get("exam_date") or "").strip()
    daily_hours = (form.get("daily_hours") or "4").strip()

    days_until_exam = _parse_exam_days(exam_date_str)
    doc_chunks, _ = await resolve_exam_documents(exam, files, require_for_custom=True)

    prompt = f"""
Create a comprehensive, day-by-day/phase-by-phase study roadmap for {exam} focusing on {subject} in {language}.
Exam Date: {exam_date_str} ({days_until_exam} days remaining, ~{daily_hours} hours/day).
Prioritize high-weightage chapters from the provided materials, include practice/mock-test milestones, and format cleanly with Markdown headings (#, ##, ###) and bullet points.
"""
    roadmap_text = await generate_text(["You are an expert academic coach.\n" + prompt] + doc_chunks)

    docx_stream = await asyncio.to_thread(
        build_docx_from_text,
        f"Study Roadmap — {exam}",
        body_text=roadmap_text,
        subtitle=f"Subject: {subject} | Target Date: {exam_date_str} ({days_until_exam} days left)",
    )

    return await send_file(
        docx_stream,
        as_attachment=True,
        attachment_filename=f"{exam.replace(' ', '_')}_Study_Roadmap.docx",
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )


@roadmap_blueprint.route("/roadmap_gen_pdf", methods=["POST"])
async def study_roadmap_pdf():
    form = await request.form
    files = await request.files

    exam = (form.get("exam") or "Custom").strip()
    language = (form.get("language") or "English").strip()
    subject = (form.get("subject") or exam).strip()
    exam_date_str = (form.get("exam_date") or "").strip()
    daily_hours = (form.get("daily_hours") or "4").strip()

    days_until_exam = _parse_exam_days(exam_date_str)
    doc_chunks, _ = await resolve_exam_documents(exam, files, require_for_custom=True)

    prompt = f"""
Create a comprehensive, well-structured study roadmap for {exam} focusing on {subject} in {language}.
Exam Date: {exam_date_str} ({days_until_exam} days remaining, ~{daily_hours} hours/day).
Prioritize high-weightage topics from the provided materials, organize into clear phases with actionable daily targets, revision blocks, and mock tests.
Use clean Markdown headings (#, ##, ###), bold text, and bullet points. Return only the roadmap document.
"""
    roadmap_text = await generate_text(["You are an expert academic coach.\n" + prompt] + doc_chunks)

    pdf_stream = await asyncio.to_thread(
        build_pdf_from_markdown,
        f"Study Roadmap — {exam}",
        roadmap_text,
        f"Subject: {subject} | Exam Date: {exam_date_str} ({days_until_exam} days left)",
    )

    return await send_file(
        pdf_stream,
        as_attachment=True,
        attachment_filename=f"{exam.replace(' ', '_')}_Study_Roadmap.pdf",
        mimetype="application/pdf",
    )
