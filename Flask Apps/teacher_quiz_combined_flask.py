import asyncio
from quart import Blueprint, jsonify, request, send_file

from ai_utils import (
    AIError,
    TEMPLATES_DIR,
    generate_text,
    parse_json_response,
    save_and_extract_uploaded_files,
)
from doc_utils import build_docx_from_text, build_quiz_pptx

quiz_combined_blueprint = Blueprint("quiz_combined_quart", __name__)


async def _extract_manual_params():
    if request.method == "POST":
        json_data = await request.get_json(silent=True)
        if json_data:
            src = json_data
        else:
            src = await request.form
    else:
        src = request.args

    selected_class = (src.get("class") or src.get("grade") or "").strip()
    selected_course = (src.get("course") or src.get("subject") or "").strip()
    selected_chapter = (src.get("chapter") or "").strip()
    selected_topic = (src.get("topic") or "").strip()
    difficulty = (src.get("difficulty") or "medium").strip()
    try:
        num_questions = max(1, min(30, int(src.get("num_questions", 5))))
    except ValueError:
        num_questions = 5

    if not all([selected_class, selected_course, selected_chapter]):
        raise AIError(400, "Missing required parameters: class/grade, course/subject, and chapter.")

    return selected_class, selected_course, selected_chapter, selected_topic, difficulty, num_questions


@quiz_combined_blueprint.route("/generate_mcqs_manual_json", methods=["GET", "POST"])
async def generate_mcqs_manual_json():
    selected_class, selected_course, selected_chapter, selected_topic, difficulty, num_questions = (
        await _extract_manual_params()
    )

    topic_line = f"Topic: {selected_topic}\n" if selected_topic else ""
    quiz_prompt = f"""
Generate a {difficulty}-difficulty quiz with {num_questions} multiple-choice questions for:
Class / Grade: {selected_class}
Subject / Course: {selected_course}
Chapter: {selected_chapter}
{topic_line}
Rules:
- Include numerical or conceptual questions as appropriate; verify every calculation so exactly one option is correct.
- Do NOT use Markdown formatting (** or *) or LaTeX ($). Use plain text math notation (e.g. x^2, a/b).
- Return STRICT JSON matching this schema:
{{
  "questions": [
    {{
      "question": "Question text?",
      "options": ["Option A text", "Option B text", "Option C text", "Option D text"],
      "answer": "A",
      "explanation": "Concise 1-2 sentence explanation."
    }}
  ]
}}
"""
    raw_output = await generate_text(
        "You are an expert quiz generation assistant.\n" + quiz_prompt,
        response_mime_type="application/json",
    )
    return jsonify(parse_json_response(raw_output))


@quiz_combined_blueprint.route("/generate_mcqs_manual_docx", methods=["GET", "POST"])
async def generate_mcqs_manual_docx():
    selected_class, selected_course, selected_chapter, selected_topic, difficulty, num_questions = (
        await _extract_manual_params()
    )

    topic_line = f"Topic: {selected_topic}\n" if selected_topic else ""
    quiz_prompt = f"""
Generate a {difficulty}-difficulty quiz with {num_questions} multiple-choice questions for:
Class / Grade: {selected_class}
Subject / Course: {selected_course}
Chapter: {selected_chapter}
{topic_line}
Format each question cleanly:
1. Question text?
   A) Option 1
   B) Option 2
   C) Option 3
   D) Option 4
   Answer: A (include a brief 1-line explanation)

Do NOT use LaTeX ($); use plain text math notation (e.g. x^2, a/b).
"""
    content = await generate_text("You are an expert quiz generation assistant.\n" + quiz_prompt)

    subtitle = f"Class: {selected_class} | Subject: {selected_course} | Chapter: {selected_chapter}"
    if selected_topic:
        subtitle += f" | Topic: {selected_topic}"

    docx_stream = await asyncio.to_thread(
        build_docx_from_text,
        f"Practice Quiz — {selected_chapter}",
        body_text=content,
        subtitle=subtitle,
    )

    return await send_file(
        docx_stream,
        as_attachment=True,
        attachment_filename=f"{selected_chapter.replace(' ', '_')}_Quiz.docx",
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )


@quiz_combined_blueprint.route("/generate_mcqs_document_json", methods=["POST"])
async def generate_mcqs_document_json():
    form = await request.form
    files = await request.files

    doc_chunks = await save_and_extract_uploaded_files(files)
    if not doc_chunks:
        raise AIError(400, "Please upload at least one document (PDF, DOCX, or TXT).")

    try:
        num_mcqs = max(1, min(30, int(form.get("num_mcqs") or form.get("num_quiz") or 10)))
    except ValueError:
        num_mcqs = 10
    difficulty = (form.get("difficulty") or request.args.get("difficulty") or "medium").strip()
    language = (form.get("language") or "English").strip()

    detailed_prompt = f"""
Generate {num_mcqs} multiple-choice questions of {difficulty} difficulty in {language} based strictly on the uploaded document content.
Rules:
- Ensure each question has 4 clear options and exactly one correct answer.
- Do NOT use Markdown formatting (** or *) or LaTeX ($). Use plain text math notation (e.g. x^2, a/b).
- Return STRICT JSON matching this exact schema:
{{
  "questions": [
    {{
      "question": "Question text?",
      "options": ["Option A text", "Option B text", "Option C text", "Option D text"],
      "answer": "A",
      "explanation": "Brief 1-2 sentence explanation referencing the document."
    }}
  ]
}}
"""
    raw_output = await generate_text(
        ["You are a content expert.\n" + detailed_prompt] + doc_chunks,
        response_mime_type="application/json",
    )
    return jsonify(parse_json_response(raw_output))


@quiz_combined_blueprint.route("/generate_mcqs_document_docx", methods=["POST"])
async def generate_mcqs_document_docx():
    form = await request.form
    files = await request.files

    doc_chunks = await save_and_extract_uploaded_files(files)
    if not doc_chunks:
        raise AIError(400, "Please upload at least one document (PDF, DOCX, or TXT).")

    try:
        num_mcqs = max(1, min(30, int(form.get("num_mcqs") or form.get("num_quiz") or 10)))
    except ValueError:
        num_mcqs = 10
    difficulty = (form.get("difficulty") or request.args.get("difficulty") or "medium").strip()
    language = (form.get("language") or "English").strip()

    detailed_prompt = f"""
Generate {num_mcqs} multiple-choice questions of {difficulty} difficulty in {language} based on the uploaded document content.
Format cleanly:
1. Question text?
   A) Option 1
   B) Option 2
   C) Option 3
   D) Option 4
   Answer: Correct Option Letter (A, B, C, D)

Do NOT use LaTeX ($); use plain text math notation (e.g. x^2, a/b).
"""
    content = await generate_text(["You are a content expert.\n" + detailed_prompt] + doc_chunks)

    docx_stream = await asyncio.to_thread(
        build_docx_from_text,
        "Document-Based Practice Quiz",
        body_text=content,
        subtitle=f"Difficulty: {difficulty.title()} | Questions: {num_mcqs}",
    )

    return await send_file(
        docx_stream,
        as_attachment=True,
        attachment_filename="Document_Quiz.docx",
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )


@quiz_combined_blueprint.route("/generate_mcqs_manual_ppt", methods=["POST"])
async def generate_quiz_ppt():
    data = await request.get_json(silent=True) or (await request.form)
    grade = (data.get("grade") or data.get("class") or "").strip()
    subject = (data.get("subject") or data.get("course") or "").strip()
    topic = (data.get("topic") or "").strip()
    chapter = (data.get("chapter") or "").strip()
    difficulty = (data.get("difficulty") or "medium").strip()
    try:
        num_questions = max(1, min(20, int(data.get("num_questions", 5))))
    except (TypeError, ValueError):
        num_questions = 5

    if not all([grade, subject, chapter]):
        raise AIError(400, "Missing required fields: grade, subject, and chapter.")

    focus_topic = topic or chapter
    prompt = f"""
Create a quiz with {num_questions} multiple-choice questions of {difficulty} difficulty for {grade} students in {subject}, chapter "{chapter}", focusing on "{focus_topic}".
Return STRICT JSON ONLY:
{{
  "questions": [
    {{
      "question": "Question text?",
      "options": ["Option A text", "Option B text", "Option C text", "Option D text"],
      "answer": "A",
      "explanation": "Brief explanation."
    }}
  ]
}}
"""
    raw_output = await generate_text(
        "You are a helpful assistant that creates structured quizzes.\n" + prompt,
        temperature=0.7,
        response_mime_type="application/json",
    )
    parsed = parse_json_response(raw_output)
    questions = parsed.get("questions", []) if isinstance(parsed, dict) else []
    if not questions:
        raise AIError(502, "No quiz questions were generated. Please try again.")

    template_path = TEMPLATES_DIR / "Template1.pptx"
    ppt_stream = await asyncio.to_thread(
        build_quiz_pptx,
        f"{focus_topic} — Quiz",
        questions,
        template_path=template_path,
    )

    return await send_file(
        ppt_stream,
        as_attachment=True,
        attachment_filename=f"{focus_topic.replace(' ', '_')}_Quiz.pptx",
        mimetype="application/vnd.openxmlformats-officedocument.presentationml.presentation",
    )
