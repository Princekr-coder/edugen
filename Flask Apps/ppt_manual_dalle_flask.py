import asyncio
from quart import Blueprint, request, send_file

from ai_utils import AIError, TEMPLATES_DIR, generate_text, parse_json_response
from doc_utils import build_pptx_from_slides

ppt_manual_blueprint = Blueprint("ppt_manual_dalle_quart", __name__)


def _parse_text_slides(content: str):
    slides = []
    current_slide = None
    current_primary = None

    for raw_line in content.splitlines():
        line = raw_line.strip()
        if line.startswith("Slide"):
            if current_slide:
                slides.append(current_slide)
            current_slide = {"title": "", "paragraph": "", "points": []}
            current_primary = None
        elif line.startswith("Title:") and current_slide is not None:
            current_slide["title"] = line.split(":", 1)[-1].strip()
        elif line.startswith("Paragraph:") and current_slide is not None:
            current_slide["paragraph"] = line.split(":", 1)[-1].strip()
        elif line.startswith("Primary Point") and current_slide is not None:
            current_primary = {"text": line.split(":", 1)[-1].strip(), "secondaries": []}
            current_slide["points"].append(current_primary)
        elif line.startswith("Secondary Point") and current_primary is not None:
            current_primary["secondaries"].append(line.split(":", 1)[-1].strip())

    if current_slide:
        slides.append(current_slide)
    return slides


@ppt_manual_blueprint.route("/generate_manual_slides", methods=["POST"])
async def generate_slides():
    data = await request.get_json(silent=True) or (await request.form)

    try:
        slides_num = max(2, min(15, int(data.get("slides_num", 5))))
    except (TypeError, ValueError):
        slides_num = 5

    grade = (data.get("grade") or "High School").strip()
    subject = (data.get("subject") or "").strip()
    chapter = (data.get("chapter") or "").strip()
    topic = (data.get("topic") or chapter or subject).strip()

    try:
        template_number = int(data.get("template_number", 1))
    except (TypeError, ValueError):
        template_number = 1

    if not subject or not topic:
        raise AIError(400, "Please provide both subject and topic/chapter.")

    prompt = f"""
Create a clear, engaging PowerPoint presentation of exactly {slides_num} content slides for {grade} students in {subject}.
Chapter: {chapter or topic}
Topic: {topic}

Return STRICT JSON ONLY with this schema:
{{
  "slides": [
    {{
      "title": "Concise Slide Title",
      "paragraph": "Short 2-3 sentence introduction explaining the slide concept clearly.",
      "points": [
        {{
          "text": "First key point",
          "secondaries": ["Supporting detail or example"]
        }},
        {{
          "text": "Second key point",
          "secondaries": ["Supporting detail or example"]
        }}
      ]
    }}
  ]
}}
"""

    raw_output = await generate_text(
        "You are a helpful assistant that creates structured educational presentations.\n" + prompt,
        temperature=0.7,
        response_mime_type="application/json",
    )

    try:
        parsed = parse_json_response(raw_output)
        slides = parsed.get("slides", []) if isinstance(parsed, dict) else []
    except AIError:
        slides = _parse_text_slides(raw_output)

    if not slides:
        raise AIError(502, "Failed to generate structured slides. Please try again.")

    candidate = TEMPLATES_DIR / f"Template{template_number}.pptx"
    template_path = candidate if candidate.is_file() else (TEMPLATES_DIR / "Template1.pptx")

    ppt_stream = await asyncio.to_thread(
        build_pptx_from_slides,
        topic,
        slides,
        template_path=template_path,
        subtitle=f"{grade} • {subject}" + (f" • {chapter}" if chapter and chapter != topic else ""),
    )

    safe_topic = topic.replace(" ", "_").replace("/", "-")
    return await send_file(
        ppt_stream,
        as_attachment=True,
        attachment_filename=f"{safe_topic}_Presentation.pptx",
        mimetype="application/vnd.openxmlformats-officedocument.presentationml.presentation",
    )
