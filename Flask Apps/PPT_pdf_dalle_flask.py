import asyncio
import json
from quart import Blueprint, request, send_file

from ai_utils import (
    AIError,
    TEMPLATES_DIR,
    generate_text,
    parse_json_response,
    save_and_extract_uploaded_files,
)
from doc_utils import build_pptx_from_slides

ppt_pdf_blueprint = Blueprint("ppt_pdf_dalle_quart", __name__)


@ppt_pdf_blueprint.route("/generate_pdf_slides", methods=["POST"])
async def generate_slides_doc():
    form = await request.form
    files = await request.files

    doc_chunks = await save_and_extract_uploaded_files(files)
    if not doc_chunks:
        raise AIError(400, "Please upload a PDF, DOCX, or TXT document.")

    # Support either JSON string in `data` or direct form fields
    data_str = form.get("data")
    if data_str:
        try:
            data = json.loads(data_str)
        except json.JSONDecodeError:
            raise AIError(400, "Invalid JSON in 'data' field.")
    else:
        data = form

    topic = (data.get("topic") or "Document Summary").strip()
    try:
        slides_num = max(2, min(15, int(data.get("slides_num", 5))))
    except (TypeError, ValueError):
        slides_num = 5
    try:
        template_number = int(data.get("template_number", 1))
    except (TypeError, ValueError):
        template_number = 1

    prompt = f"""
Create a PowerPoint presentation of exactly {slides_num} content slides on the topic "{topic}" based on the uploaded document.
Focus on making each slide concise, well-structured, and easy to study from.

Return STRICT JSON ONLY with this schema:
{{
  "slides": [
    {{
      "title": "Concise Slide Title",
      "paragraph": "Short 2-3 sentence summary introducing the concept.",
      "points": [
        {{
          "text": "First primary takeaway",
          "secondaries": ["Supporting detail from the document"]
        }},
        {{
          "text": "Second primary takeaway",
          "secondaries": ["Supporting detail from the document"]
        }}
      ]
    }}
  ]
}}
"""

    raw_output = await generate_text(
        ["You are an expert educational presentation designer.\n" + prompt] + doc_chunks,
        temperature=0.5,
        response_mime_type="application/json",
    )

    parsed = parse_json_response(raw_output)
    slides = parsed.get("slides", []) if isinstance(parsed, dict) else []
    if not slides:
        raise AIError(502, "Failed to generate slides from document. Please try again.")

    candidate = TEMPLATES_DIR / f"Template{template_number}.pptx"
    template_path = candidate if candidate.is_file() else (TEMPLATES_DIR / "Template1.pptx")

    ppt_stream = await asyncio.to_thread(
        build_pptx_from_slides,
        topic,
        slides,
        template_path=template_path,
        subtitle="Generated from Uploaded Study Material • EduGen AI",
    )

    safe_topic = topic.replace(" ", "_").replace("/", "-")
    return await send_file(
        ppt_stream,
        as_attachment=True,
        attachment_filename=f"{safe_topic}_Slides.pptx",
        mimetype="application/vnd.openxmlformats-officedocument.presentationml.presentation",
    )
