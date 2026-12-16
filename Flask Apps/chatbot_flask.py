import json
from quart import Blueprint, jsonify, request

from ai_utils import (
    AIError,
    EXAM_CONFIGS,
    generate_text,
    resolve_exam_documents,
    save_and_extract_uploaded_files,
)

chat_blueprint = Blueprint("chatbot_quart", __name__)

_STYLE_INSTRUCTIONS = {
    "tutor": (
        "Explain concepts clearly step-by-step, include formulas in plain-text math notation "
        "(e.g., F = k*q1*q2 / r^2, x^2, sqrt(2gH)), and highlight common exam mistakes."
    ),
    "concise": (
        "Give crisp, high-yield bullet-point revision notes and key formulas without unnecessary filler."
    ),
    "socratic": (
        "Guide the student with intuition and a helpful hint or checkpoint question before giving the full final answer."
    ),
}


@chat_blueprint.route("/ask", methods=["POST"])
async def chat_ask():
    json_body = await request.get_json(silent=True)
    if json_body is not None:
        message = (json_body.get("message") or "").strip()
        exam = (json_body.get("exam") or "General").strip()
        subject = (json_body.get("subject") or "").strip()
        style = (json_body.get("mode") or "tutor").strip().lower()
        raw_history = json_body.get("history") or []
        files = None
    else:
        form = await request.form
        files = await request.files
        message = (form.get("message") or "").strip()
        exam = (form.get("exam") or "General").strip()
        subject = (form.get("subject") or "").strip()
        style = (form.get("mode") or "tutor").strip().lower()
        history_str = form.get("history") or "[]"
        try:
            raw_history = json.loads(history_str)
        except json.JSONDecodeError:
            raw_history = []

    if not message:
        raise AIError(400, "Please enter a question or message.")

    if len(message) > 6000:
        raise AIError(400, "Message is too long. Please keep questions under 6,000 characters.")

    if not isinstance(raw_history, list):
        raw_history = []

    # Keep the most recent 12 turns to bound prompt size
    recent_history = []
    for item in raw_history[-12:]:
        if not isinstance(item, dict):
            continue
        role = item.get("role", "user")
        content = str(item.get("content", "")).strip()
        if content:
            speaker = "Student" if role == "user" else "Tutor"
            recent_history.append(f"{speaker}: {content[:2000]}")

    doc_chunks = []
    sources_used = False
    if files:
        uploaded_chunks = await save_and_extract_uploaded_files(files, max_total_chars=60_000)
        if uploaded_chunks:
            doc_chunks = uploaded_chunks
            sources_used = True

    if not doc_chunks and exam in EXAM_CONFIGS:
        doc_chunks, _ = await resolve_exam_documents(exam, None, require_for_custom=False, max_total_chars=50_000)
        sources_used = bool(doc_chunks)

    style_guide = _STYLE_INSTRUCTIONS.get(style, _STYLE_INSTRUCTIONS["tutor"])
    context_label = exam if exam and exam != "General" else "General Academics"
    if subject:
        context_label += f" ({subject})"

    system_prompt = f"""
You are EduGen AI Tutor, a helpful, accurate academic study assistant.
Current Study Context: {context_label}
Teaching Style: {style_guide}

Formatting Rules:
- Use clean Markdown headings, bullet points, and **bold** key terms.
- Avoid raw LaTeX dollar signs ($...$); write readable math expressions (e.g., x^2, a/b, sqrt(x), pi).
- When reference documents or syllabus excerpts are provided below, ground your answer in them accurately.
"""

    prompt_parts = [system_prompt]
    if doc_chunks:
        prompt_parts.append("Reference Study Material:\n" + "\n".join(doc_chunks))
    if recent_history:
        prompt_parts.append("Conversation History:\n" + "\n".join(recent_history))
    prompt_parts.append(f"Student Question:\n{message}\n\nTutor Response:")

    reply = await generate_text(prompt_parts, temperature=0.5)
    return jsonify(
        {
            "reply": reply.strip(),
            "exam": exam,
            "sources_used": sources_used,
        }
    )
