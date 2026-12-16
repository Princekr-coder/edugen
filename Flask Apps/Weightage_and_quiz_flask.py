import asyncio
import json
from quart import Blueprint, jsonify, request, send_file

from ai_utils import AIError, generate_text, parse_json_response, resolve_exam_documents
from doc_utils import build_pdf_from_markdown

weightage_blueprint = Blueprint("weightage_and_quiz_quart", __name__)


@weightage_blueprint.route("/weightage_analysis_json", methods=["POST"])
async def weightage_analysis_json():
    form = await request.form
    files = await request.files

    language = (form.get("language") or "English").strip()
    exam = (form.get("exam") or "Custom").strip()
    subject = (form.get("subject") or "").strip()
    has_outcomes = form.get("has_outcomes", "false").lower() == "true"
    generate_quiz = form.get("generate_quiz", "false").lower() == "true"

    outcomes = []
    if has_outcomes:
        outcomes_raw = form.get("outcomes", "[]")
        try:
            outcomes = json.loads(outcomes_raw)
            if not isinstance(outcomes, list):
                raise ValueError
        except (json.JSONDecodeError, ValueError):
            raise AIError(400, "Invalid 'outcomes' format. Provide a JSON array of strings.")

    try:
        num_quiz = max(1, min(30, int(form.get("num_quiz", 10))))
    except ValueError:
        num_quiz = 10
    quiz_difficulty = (form.get("quiz_difficulty") or "medium").strip()

    doc_chunks, _ = await resolve_exam_documents(exam, files, require_for_custom=True)
    subject_clause = subject or exam

    if generate_quiz:
        detailed_prompt = f"""
You are an expert exam analyst and quiz generator. Analyze the provided syllabus and past question papers in detail.
Generate a {quiz_difficulty}-difficulty multiple-choice quiz of {num_quiz} questions in {language}, weighted by topic importance and question-type trends in the reference materials.

Specifications:
- Exam: {exam}
- Subject: {subject_clause}
- Number of Questions: {num_quiz}
- Difficulty: {quiz_difficulty}
- Do NOT use markdown bold/italics (** or *) or LaTeX ($). Use plain text math notation (e.g. x^2, a/b).
- Ensure numerical problems are solved accurately and have exactly one correct option.

Return STRICT JSON with this exact schema:
{{
  "exam": "{exam}",
  "subject": "{subject_clause}",
  "difficulty": "{quiz_difficulty}",
  "questions": [
    {{
      "question": "Question text?",
      "options": ["Option A text", "Option B text", "Option C text", "Option D text"],
      "answer": "A",
      "explanation": "Brief 1-2 sentence explanation of why this option is correct."
    }}
  ]
}}
"""
    else:
        outcome_instruction = ""
        outcome_schema = ""
        if has_outcomes and outcomes:
            outcome_str = ", ".join(outcomes)
            outcome_instruction = f"3. Outcome-wise percentage breakdown for: {outcome_str}."
            outcome_schema = ',\n  "outcome_breakdown": {"Outcome 1": 35, "Outcome 2": 65}'

        detailed_prompt = f"""
Analyze the provided syllabus and past question papers for {exam} (Subject: {subject_clause}) in {language}.
Create a comprehensive topic weightage and question-type analysis:
1. Chapter-wise breakdown into topics and subtopics with weightage level ("Low", "Medium", or "High") and percentage share.
2. Question type breakdown across six categories (numbers should represent percentages).
{outcome_instruction}

Return STRICT JSON with this exact schema:
{{
  "exam": "{exam}",
  "subject": "{subject_clause}",
  "summary": "2-3 sentence executive summary of exam trends and highest-yield areas.",
  "chapter_breakdown": [
    {{
      "Chapter Name 1": [
        {{
          "topic": "Major Topic 1",
          "weightage": "High",
          "percentage": 25,
          "subtopics": [
            {{"subtopic": "Sub Topic 1", "percentage": 15}},
            {{"subtopic": "Sub Topic 2", "percentage": 10}}
          ]
        }}
      ]
    }}
  ],
  "question_type_breakdown": {{
    "theoretical": 30,
    "numerical": 35,
    "case_study": 10,
    "long_answer": 10,
    "short_answer": 10,
    "practical_application": 5
  }}{outcome_schema}
}}
"""

    raw_output = await generate_text(
        ["You are an expert in exam preparation and structured JSON output.\n" + detailed_prompt] + doc_chunks,
        response_mime_type="application/json",
    )
    parsed = parse_json_response(raw_output)
    return jsonify(parsed)


@weightage_blueprint.route("/weightage_analysis_pdf", methods=["POST"])
async def weightage_analysis_pdf():
    form = await request.form
    files = await request.files

    language = (form.get("language") or "English").strip()
    exam = (form.get("exam") or "Custom").strip()
    subject = (form.get("subject") or exam).strip()
    has_outcomes = form.get("has_outcomes", "false").lower() == "true"

    outcomes = []
    if has_outcomes:
        outcomes_raw = form.get("outcomes", "[]")
        try:
            outcomes = json.loads(outcomes_raw)
        except json.JSONDecodeError:
            raise AIError(400, "Invalid 'outcomes' format. Please provide a valid JSON array.")

    doc_chunks, _ = await resolve_exam_documents(exam, files, require_for_custom=True)
    outcome_line = (
        f"3. Outcome-wise percentage breakdown for: {', '.join(outcomes)}."
        if has_outcomes and outcomes
        else ""
    )

    detailed_prompt = f"""
Analyze the provided syllabus and question papers for {exam} focusing on {subject} in {language}.
Produce a clear, structured Markdown report covering:
1. Executive Summary of exam weightage trends and high-yield chapters.
2. Chapter-wise breakdown (topics and subtopics) with weightage level (High, Medium, Low) and estimated percentage.
3. Question-type breakdown (Theoretical, Numerical, Case Study, Long Answer, Short Answer, Practical Application).
{outcome_line}
4. Key preparation recommendations based on historical patterns.

Use clean Markdown headings (#, ##, ###), bullet points, tables, and bold labels. Do NOT use LaTeX ($...$) or horizontal rule lines (---). Do NOT output JSON.
"""

    report_text = await generate_text(
        ["You are an expert in exam preparation.\n" + detailed_prompt] + doc_chunks
    )

    pdf_stream = await asyncio.to_thread(
        build_pdf_from_markdown,
        f"Weightage Analysis Report — {exam}",
        report_text,
        f"Subject: {subject} | Language: {language}",
    )

    return await send_file(
        pdf_stream,
        as_attachment=True,
        attachment_filename=f"{exam.replace(' ', '_')}_Weightage_Report.pdf",
        mimetype="application/pdf",
    )
