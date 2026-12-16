import os
import re
from PyPDF2 import PdfReader
from docx import Document


def extract_text_from_file(file_path: str, max_chars: int = 120_000) -> str:
    """Extract clean plain text from PDF, DOCX, or text-based files."""
    ext = os.path.splitext(file_path)[1].lower()
    chunks = []

    try:
        if ext == ".pdf":
            reader = PdfReader(file_path)
            for page in reader.pages:
                extracted = page.extract_text()
                if extracted:
                    chunks.append(extracted)
                if sum(len(c) for c in chunks) >= max_chars:
                    break
        elif ext in {".doc", ".docx"}:
            doc = Document(file_path)
            for para in doc.paragraphs:
                if para.text.strip():
                    chunks.append(para.text)
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                    if row_text:
                        chunks.append(row_text)
        else:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                chunks.append(f.read(max_chars))
    except Exception as exc:
        print(f"Error extracting text from {file_path}: {exc}")
        return ""

    text = "\n".join(chunks)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text[:max_chars]
