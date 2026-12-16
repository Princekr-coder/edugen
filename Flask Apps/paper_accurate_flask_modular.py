import asyncio
from quart import Blueprint, jsonify, request, send_file

from ai_utils import (
    AIError,
    EXAM_CONFIGS,
    generate_text,
    parse_json_response,
    resolve_exam_documents,
)
from doc_utils import build_docx_from_text

paper_accurate_blueprint = Blueprint("paper_accurate_quart", __name__)


@paper_accurate_blueprint.route("/generate_paper", methods=["POST", "OPTIONS"])
async def generate_paper():
    if request.method == "OPTIONS":
        return jsonify({"message": "CORS preflight successful"}), 200

    form = await request.form
    files = await request.files

    exam = (form.get("exam") or "Custom").strip()
    language = (form.get("language") or "English").strip()
    subject_override = (form.get("subject") or "").strip()
    paper_mode = (form.get("mode") or "full").strip().lower()
    include_answers = form.get("include_answers", "true").lower() == "true"

    doc_chunks, _ = await resolve_exam_documents(exam, files, require_for_custom=True)

    if exam in EXAM_CONFIGS:
        sections = dict(EXAM_CONFIGS[exam]["sections"])
    else:
        structure_prompt = """
Analyze the provided exam documents and syllabus to infer a realistic question paper section blueprint.
Return STRICT JSON ONLY with this format:
{
  "Section A": {"type": "Multiple Choice Questions (MCQs)", "count": 15},
  "Section B": {"type": "Short Answer Type", "count": 8},
  "Section C": {"type": "Long Answer Type", "count": 4}
}
"""
        raw_sections = await generate_text(
            [structure_prompt] + doc_chunks,
            response_mime_type="application/json",
        )
        try:
            parsed_sections = parse_json_response(raw_sections)
            if not isinstance(parsed_sections, dict) or not parsed_sections:
                raise ValueError("Invalid sections object")
            sections = parsed_sections
        except (AIError, ValueError):
            sections = {
                "Section A": {"type": "Multiple Choice Questions (MCQs)", "count": 15},
                "Section B": {"type": "Short Answer Type", "count": 8},
                "Section C": {"type": "Long Answer Type", "count": 4},
            }

    # Quick mode caps per-section question count so demos run in 1-2 fast calls without hitting rate limits
    if paper_mode == "quick":
        scaled_sections = {}
        for sec_name, sec_info in sections.items():
            raw_count = int(sec_info.get("count", 5))
            scaled_sections[sec_name] = {
                "type": sec_info.get("type", "Mixed Questions"),
                "count": max(2, min(5, round(raw_count / 5))),
            }
        sections = scaled_sections

    # Build a single structured prompt when total questions <= 45, or batch per section for large full papers
    total_q = sum(int(s.get("count", 0)) for s in sections.values())
    subject_note = f" focusing on {subject_override}" if subject_override else ""
    answer_instruction = (
        "At the end of each section, include a concise 'Answer Key' listing the question number and correct answer."
        if include_answers
        else "Do NOT include an answer key."
    )

    doc_sections = []

    if total_q <= 45:
        blueprint_lines = "\n".join(
            f"- {name}: {details.get('count', 5)} questions ({details.get('type', 'Standard')})"
            for name, details in sections.items()
        )
        prompt = f"""
Generate a complete, exam-accurate mock question paper for {exam}{subject_note} in {language}.
Follow the exact section structure and question counts below, matching historical topic weightage and difficulty from the reference materials:
{blueprint_lines}

Formatting Rules:
- Use '## Section Name' headings for each section.
- Number questions continuously starting from 1 within each section.
- For MCQs, list options cleanly as A), B), C), D).
- For numerical MCQs, verify calculations so exactly one option is mathematically correct.
- Do NOT use LaTeX ($...$) or Markdown horizontal rules (---). Use plain-text math notation (e.g., x^2, a/b, sqrt(x)).
- {answer_instruction}
- Output only the formatted question paper without introductory filler.
"""
        generated_paper = await generate_text([prompt] + doc_chunks)
        doc_sections.append({"heading": "", "content": generated_paper})
    else:
        for sec_name, sec_details in sections.items():
            sec_count = int(sec_details.get("count", 10))
            sec_type = sec_details.get("type", "Mixed Questions")
            # Chunk very large sections (> 50 questions) into batches of 50
            start_idx = 1
            remaining = sec_count
            sec_text_parts = []
            while remaining > 0:
                batch = min(50, remaining)
                prompt = f"""
Generate {batch} questions for "{sec_name}" of {exam}{subject_note} in {language}.
Question Type: {sec_type}
Number the questions starting from {start_idx} up to {start_idx + batch - 1}.
Match the topic weightage, numerical-to-theory ratio, and difficulty level of past {exam} papers.
- For MCQs, provide 4 options (A, B, C, D) and verify numerical accuracy.
- Do NOT use LaTeX ($...$); use plain-text math notation (e.g., x^2, a/b).
- {answer_instruction}
- Output ONLY the numbered questions (and Answer Key if requested), with no intro or outro text.
"""
                part_text = await generate_text([prompt] + doc_chunks)
                sec_text_parts.append(part_text)
                start_idx += batch
                remaining -= batch

            doc_sections.append(
                {
                    "heading": sec_name,
                    "meta": f"Type: {sec_type} | Questions: {sec_count}",
                    "content": "\n\n".join(sec_text_parts),
                }
            )

    docx_stream = await asyncio.to_thread(
        build_docx_from_text,
        f"{exam} — Mock Question Paper",
        sections=doc_sections,
        subtitle=f"Language: {language} | Mode: {paper_mode.title()} ({total_q} Questions)",
    )

    safe_exam = exam.replace(" ", "_").replace("/", "-")
    return await send_file(
        docx_stream,
        as_attachment=True,
        attachment_filename=f"{safe_exam}_Question_Paper.docx",
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
