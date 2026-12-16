import asyncio
import json
import os
import re
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from werkzeug.utils import secure_filename

import shared_vars
from extract_text import extract_text_from_file

BASE_DIR = Path(__file__).resolve().parent.parent
QP_PARAMS_DIR = BASE_DIR / "QP Params"
TEMPLATES_DIR = BASE_DIR / "Templates"

EXAM_CONFIGS: Dict[str, Dict[str, Any]] = {
    "Class 12th CBSE Physics": {
        "folder": QP_PARAMS_DIR / "Phy Class 12th" / "Phy 12th Inputs",
        "default_subject": "Physics",
        "sections": {
            "Section A1": {"type": "Multiple Choice Questions (MCQs)", "count": 12},
            "Section A2": {"type": "Assertion Reasoning", "count": 4},
            "Section B": {"type": "Very Short Answer Type", "count": 5},
            "Section C": {"type": "Short Answer Type", "count": 7},
            "Section D": {"type": "Case-Based Questions", "count": 2},
            "Section E": {"type": "Long Answer Type", "count": 3},
        },
    },
    "Class 12th CBSE Chemistry": {
        "folder": QP_PARAMS_DIR / "Chem Class 12th" / "Chem 12th Inputs",
        "default_subject": "Chemistry",
        "sections": {
            "Section A": {"type": "Multiple Choice Questions (MCQs)", "count": 16},
            "Section B": {"type": "Very Short Answer Type", "count": 5},
            "Section C": {"type": "Short Answer Type", "count": 7},
            "Section D": {"type": "Case-Based Questions", "count": 2},
            "Section E": {"type": "Long Answer Type", "count": 3},
        },
    },
    "JEE Main": {
        "folder": QP_PARAMS_DIR / "JEE" / "JEE Inputs",
        "default_subject": "Physics, Chemistry, Mathematics",
        "sections": {
            "Section A1": {"type": "Multiple Choice Questions (MCQs) - Physics", "count": 20},
            "Section B1": {"type": "Numerical Type Questions - Physics", "count": 10},
            "Section A2": {"type": "Multiple Choice Questions (MCQs) - Chemistry", "count": 20},
            "Section B2": {"type": "Numerical Type Questions - Chemistry", "count": 10},
            "Section A3": {"type": "Multiple Choice Questions (MCQs) - Mathematics", "count": 20},
            "Section B3": {"type": "Numerical Type Questions - Mathematics", "count": 10},
        },
    },
    "NEET": {
        "folder": QP_PARAMS_DIR / "NEET" / "NEET Inputs",
        "default_subject": "Physics, Chemistry, Biology",
        "sections": {
            "Section A1": {"type": "Multiple Choice Questions (MCQs) - Physics", "count": 35},
            "Section B1": {"type": "Numerical / Section B Questions - Physics", "count": 15},
            "Section A2": {"type": "Multiple Choice Questions (MCQs) - Chemistry", "count": 35},
            "Section B2": {"type": "Numerical / Section B Questions - Chemistry", "count": 15},
            "Section A3": {"type": "Multiple Choice Questions (MCQs) - Biology", "count": 50},
            "Section B3": {"type": "Section B Questions - Biology", "count": 20},
        },
    },
    "Class 10th CBSE Science": {
        "folder": QP_PARAMS_DIR / "Science 10th" / "Science 10th Inputs",
        "default_subject": "Science",
        "sections": {
            "Section A": {"type": "Multiple Choice Questions (MCQs)", "count": 15},
            "Section B": {"type": "Short Answer Type I", "count": 7},
            "Section C": {"type": "Short Answer Type II", "count": 5},
            "Section D": {"type": "Case-Based Questions", "count": 3},
        },
    },
    "GATE CSE": {
        "folder": QP_PARAMS_DIR / "GATE CSE" / "GATE CSE Inputs",
        "default_subject": "Computer Science & Engineering",
        "sections": {
            "Section A": {"type": "General Aptitude", "count": 10},
            "Section B": {"type": "Core Subject (Technical Questions)", "count": 55},
        },
    },
    "UPSC Prelims": {
        "folder": QP_PARAMS_DIR / "UPSC Prelims" / "UPSC Prelims Inputs",
        "default_subject": "General Studies & CSAT",
        "sections": {
            "Section A": {"type": "General Studies I (MCQs)", "count": 100},
            "Section B": {"type": "CSAT (MCQs)", "count": 80},
        },
    },
    "CAT": {
        "folder": QP_PARAMS_DIR / "CAT" / "CAT Inputs",
        "default_subject": "VARC, DILR & QA",
        "sections": {
            "Section A": {"type": "Verbal Ability and Reading Comprehension (VARC)", "count": 24},
            "Section B": {"type": "Data Interpretation and Logical Reasoning (DILR)", "count": 20},
            "Section C": {"type": "Quantitative Ability (QA)", "count": 22},
        },
    },
    "Bank PO Prelims": {
        "folder": QP_PARAMS_DIR / "Bank PO Prelims" / "Bank PO Prelims Inputs",
        "default_subject": "English, Quantitative Aptitude & Reasoning",
        "sections": {
            "Section A": {"type": "English Language", "count": 30},
            "Section B": {"type": "Quantitative Aptitude", "count": 35},
            "Section C": {"type": "Reasoning Ability", "count": 35},
        },
    },
}


class AIError(Exception):
    """Domain error with an HTTP status code for clean JSON API responses."""

    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.message = message


def list_supported_exams() -> List[Dict[str, Any]]:
    exams = []
    for name, cfg in EXAM_CONFIGS.items():
        folder: Path = cfg["folder"]
        has_local_docs = folder.is_dir() and any(
            f.suffix.lower() in {".pdf", ".doc", ".docx", ".txt"} for f in folder.iterdir() if f.is_file()
        )
        exams.append(
            {
                "name": name,
                "default_subject": cfg["default_subject"],
                "has_local_docs": has_local_docs,
                "sections": cfg["sections"],
            }
        )
    return exams


async def save_and_extract_uploaded_files(
    uploaded_files: Any,
    field_prefix: Optional[str] = None,
    max_total_chars: int = 120_000,
) -> List[str]:
    """Save Quart uploaded files to an isolated temporary dir, extract text, and clean up."""
    matched_files = []
    if uploaded_files:
        for key, uploaded_file in uploaded_files.items():
            if field_prefix and not key.startswith(field_prefix):
                continue
            if getattr(uploaded_file, "filename", ""):
                matched_files.append(uploaded_file)

    if not matched_files:
        return []

    per_file_budget = max(10_000, max_total_chars // len(matched_files))
    extracted_chunks: List[str] = []

    with tempfile.TemporaryDirectory(prefix="edugen_upload_") as tmp_dir:
        for idx, uploaded_file in enumerate(matched_files):
            safe_name = secure_filename(uploaded_file.filename) or f"upload_{idx}.txt"
            save_path = os.path.join(tmp_dir, f"{idx}_{safe_name}")
            await uploaded_file.save(save_path)
            text = await asyncio.to_thread(extract_text_from_file, save_path, per_file_budget)
            if text:
                extracted_chunks.append(f"\n\n--- Document: {safe_name} ---\n{text}")

    return extracted_chunks


async def resolve_exam_documents(
    exam: Optional[str],
    uploaded_files: Any,
    require_for_custom: bool = True,
    max_total_chars: int = 120_000,
) -> Tuple[List[str], bool]:
    """
    Resolve reference document text chunks for an exam.
    Returns (document_chunks, used_uploaded_files).
    """
    # Prefer user-uploaded files whenever provided (even if a preset exam is selected).
    uploaded_chunks = await save_and_extract_uploaded_files(uploaded_files, max_total_chars=max_total_chars)
    if uploaded_chunks:
        return uploaded_chunks, True

    if exam in EXAM_CONFIGS:
        folder: Path = EXAM_CONFIGS[exam]["folder"]
        if folder.is_dir():
            paths = [
                p
                for p in sorted(folder.iterdir())
                if p.is_file() and p.suffix.lower() in {".pdf", ".doc", ".docx", ".txt"}
            ]
            if paths:
                # Prioritize syllabi / outcomes before large textbooks/past papers
                paths.sort(
                    key=lambda p: (
                        0 if any(k in p.name.lower() for k in ("syllabus", "outcome", "approved")) else 1,
                        p.stat().st_size,
                    )
                )
                per_file_budget = max(8_000, max_total_chars // len(paths))
                chunks: List[str] = []
                total_chars = 0
                for p in paths:
                    remaining = max_total_chars - total_chars
                    if remaining <= 2_000:
                        break
                    budget = min(per_file_budget, remaining)
                    text = await asyncio.to_thread(extract_text_from_file, str(p), budget)
                    if text:
                        chunks.append(f"\n\n--- Reference File: {p.name} ---\n{text}")
                        total_chars += len(text)
                if chunks:
                    return chunks, False

        # Known preset without local QP Params folder: guide Gemini with official syllabus knowledge.
        return [
            f"\n\nNote: No local reference PDFs were attached. Use official, up-to-date {exam} syllabus and historical exam patterns."
        ], False

    if require_for_custom:
        raise AIError(
            400,
            "Please upload at least one reference document (PDF, DOCX, or TXT) when using Custom mode.",
        )
    return [], False


def _extract_retry_seconds(error_text: str) -> Optional[float]:
    match = re.search(r"retry in (\d+(?:\.\d+)?)s", error_text, re.IGNORECASE)
    if match:
        return float(match.group(1))
    return None


async def generate_text(
    contents: Any,
    temperature: Optional[float] = None,
    response_mime_type: Optional[str] = None,
    model_name: Optional[str] = None,
) -> str:
    """Call Gemini safely in a worker thread with clean error mapping."""
    if not shared_vars.is_ai_configured():
        raise AIError(
            503,
            "GEMINI_API_KEY is not configured on the server. Please add it to your environment or .env file.",
        )

    shared_vars.configure_client()
    chosen_model = model_name or shared_vars.DEFAULT_MODEL

    def _call() -> str:
        fallback_models = [chosen_model, "gemini-3.5-flash-lite", "gemini-flash-lite-latest"]
        # Preserve order while deduplicating
        models_to_try = list(dict.fromkeys(fallback_models))

        gen_config_kwargs: Dict[str, Any] = {}
        if temperature is not None:
            gen_config_kwargs["temperature"] = temperature
        if response_mime_type is not None:
            gen_config_kwargs["response_mime_type"] = response_mime_type

        gen_config = (
            shared_vars.client.types.GenerationConfig(**gen_config_kwargs)
            if gen_config_kwargs and hasattr(shared_vars.client, "types")
            else None
        )

        last_exc: Optional[Exception] = None
        for active_model in models_to_try:
            model = shared_vars.client.GenerativeModel(active_model)
            for attempt in range(2):
                try:
                    response = model.generate_content(contents, generation_config=gen_config)
                    text = getattr(response, "text", None)
                    if not text:
                        raise AIError(502, "AI model returned an empty response. Please try again.")
                    return text
                except AIError:
                    raise
                except Exception as exc:
                    last_exc = exc
                    err_str = str(exc)
                    if "404" in err_str or "no longer available" in err_str.lower() or "not found" in err_str.lower():
                        break  # Try next fallback model
                    if "429" in err_str or "quota" in err_str.lower() or "rate" in err_str.lower():
                        retry_sec = _extract_retry_seconds(err_str)
                        if attempt == 0 and retry_sec is not None and retry_sec <= 4:
                            time.sleep(retry_sec + 0.5)
                            continue
                        raise AIError(
                            429,
                            "Gemini API rate limit or quota exceeded. Please wait a moment and try again, or check your API billing/quota.",
                        )
                    if "API_KEY_INVALID" in err_str or "API key not valid" in err_str:
                        raise AIError(401, "Invalid GEMINI_API_KEY configured on the server.")
                    if attempt == 0 and ("503" in err_str or "500" in err_str or "unavailable" in err_str.lower()):
                        time.sleep(1.5)
                        continue
                    raise AIError(502, f"AI generation failed: {err_str}")

        raise AIError(502, f"AI generation failed: {last_exc}")

    return await asyncio.to_thread(_call)


def parse_json_response(raw_text: str) -> Any:
    """Robustly parse JSON from an LLM response, stripping markdown fences or surrounding prose."""
    cleaned = raw_text.strip()

    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned, re.IGNORECASE)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    # Fallback: find outermost JSON object or array
    obj_start, obj_end = cleaned.find("{"), cleaned.rfind("}")
    arr_start, arr_end = cleaned.find("["), cleaned.rfind("]")

    candidates = []
    if obj_start != -1 and obj_end > obj_start:
        candidates.append((obj_start, cleaned[obj_start : obj_end + 1]))
    if arr_start != -1 and arr_end > arr_start:
        candidates.append((arr_start, cleaned[arr_start : arr_end + 1]))

    candidates.sort(key=lambda item: item[0])
    for _, candidate in candidates:
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            continue

    raise AIError(502, "AI returned malformed JSON output. Please try generating again.")
