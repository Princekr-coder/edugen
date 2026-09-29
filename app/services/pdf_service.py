import os
from pathlib import Path
from typing import List

class PDFService:
    @staticmethod
    def list_available_exam_datasets(data_dir: str = "data") -> List[str]:
        base_path = Path(data_dir) / "QP Params"
        if not base_path.exists():
            return ["Class 12th CBSE Physics", "Class 12th CBSE Chemistry", "JEE Main", "NEET"]
        
        exams = []
        for item in base_path.iterdir():
            if item.is_dir():
                exams.append(item.name)
        return exams or ["Class 12th CBSE Physics", "Class 12th CBSE Chemistry", "JEE Main", "NEET"]
