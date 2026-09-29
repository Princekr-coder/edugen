import os
from pathlib import Path
from typing import List, Dict, Any
from pypdf import PdfReader

class PDFService:
    @staticmethod
    def get_exam_folder_mapping() -> Dict[str, Path]:
        base = Path("data/QP Params")
        return {
            'Class 12th CBSE Physics': base / "Phy Class 12th" / "Phy 12th Inputs",
            'Class 12th CBSE Chemistry': base / "Chem Class 12th" / "Chem 12th Inputs",
            'JEE Main': base / "JEE" / "JEE Inputs",
            'NEET': base / "NEET" / "NEET Inputs",
            'Class 10th CBSE Science': base / "Science 10th" / "Science 10th Inputs",
            'GATE CSE': base / "GATE CSE" / "GATE CSE Inputs",
            'UPSC Prelims': base / "UPSC Prelims" / "UPSC Prelims Inputs",
            'CAT': base / "CAT" / "CAT Inputs",
            'Bank PO Prelims': base / "Bank PO Prelims" / "Bank PO Prelims Inputs",
        }

    @staticmethod
    def extract_context_from_exam(exam_name: str, max_chars: int = 40000) -> str:
        mapping = PDFService.get_exam_folder_mapping()
        folder_path = mapping.get(exam_name)
        
        if not folder_path or not folder_path.exists():
            return f"Curriculum guidelines and syllabus parameters for {exam_name}."

        extracted_texts = []
        for file_path in folder_path.glob("*.pdf"):
            try:
                reader = PdfReader(str(file_path))
                text = ""
                for page in reader.pages[:10]: # Extract first 10 pages per PDF for performance
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
                extracted_texts.append(f"--- DOCUMENT: {file_path.name} ---\n{text}")
            except Exception as e:
                continue

        combined_text = "\n\n".join(extracted_texts)
        if len(combined_text) > max_chars:
            return combined_text[:max_chars] + "\n...[truncated for context size]"
        return combined_text or f"Standard curriculum context for {exam_name}."
