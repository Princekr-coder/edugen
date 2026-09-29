from fastapi import APIRouter
from typing import Dict, Any
from app.schemas.paper import QuestionPaperRequest, QuestionPaperResponse
from app.services.ai_service import generate_ai_material
from app.services.pdf_service import PDFService

router = APIRouter(prefix="/paper", tags=["Exam Question Papers"])

EXAM_BLUEPRINTS: Dict[str, Dict[str, Dict[str, Any]]] = {
    'Class 12th CBSE Physics': {
        "Section A1": {"type": "Multiple Choice Questions (MCQs)", "count": 12},
        "Section A2": {"type": "Assertion Reasoning Questions", "count": 4},
        "Section B": {"type": "Very Short Answer Type", "count": 5},
        "Section C": {"type": "Short Answer Type", "count": 7},
        "Section D": {"type": "Case-Based Questions", "count": 2},
        "Section E": {"type": "Long Answer Type", "count": 3},
    },
    'Class 12th CBSE Chemistry': {
        "Section A": {"type": "Multiple Choice Questions (MCQs)", "count": 16},
        "Section B": {"type": "Very Short Answer Type", "count": 5},
        "Section C": {"type": "Short Answer Type", "count": 7},
        "Section D": {"type": "Case-Based Questions", "count": 2},
        "Section E": {"type": "Long Answer Type", "count": 3},
    },
    'JEE Main': {
        "Section A1": {"type": "Multiple Choice Questions (MCQs) - Physics", "count": 20},
        "Section B1": {"type": "Numerical Type Questions - Physics", "count": 10},
        "Section A2": {"type": "Multiple Choice Questions (MCQs) - Chemistry", "count": 20},
        "Section B2": {"type": "Numerical Type Questions - Chemistry", "count": 10},
        "Section A3": {"type": "Multiple Choice Questions (MCQs) - Mathematics", "count": 20},
        "Section B3": {"type": "Numerical Type Questions - Mathematics", "count": 10},
    },
    'NEET': {
        "Section A1": {"type": "Multiple Choice Questions (MCQs) - Physics", "count": 35},
        "Section B1": {"type": "Numerical Type Questions - Physics", "count": 15},
        "Section A2": {"type": "Multiple Choice Questions (MCQs) - Chemistry", "count": 35},
        "Section B2": {"type": "Numerical Type Questions - Chemistry", "count": 15},
        "Section A3": {"type": "Multiple Choice Questions (MCQs) - Biology", "count": 50},
        "Section B3": {"type": "Numerical Type Questions - Biology", "count": 20},
    },
    'Class 10th CBSE Science': {
        "Section A": {"type": "Multiple Choice Questions (MCQs)", "count": 15},
        "Section B": {"type": "Short Answer Type I", "count": 7},
        "Section C": {"type": "Short Answer Type II", "count": 5},
        "Section D": {"type": "Case-Based Questions", "count": 3},
    },
    'GATE CSE': {
        "Section A": {"type": "General Aptitude", "count": 10},
        "Section B": {"type": "Core Subject Technical Questions", "count": 55},
    }
}

@router.post("/generate", response_model=QuestionPaperResponse, summary="Generate Authentic Exam Question Paper")
async def generate_question_paper(req: QuestionPaperRequest):
    selected_blueprint = EXAM_BLUEPRINTS.get(req.exam, {
        "Section A": {"type": "Multiple Choice Questions (MCQs)", "count": 15},
        "Section B": {"type": "Short Answer Questions", "count": 5},
        "Section C": {"type": "Long Answer Questions", "count": 3}
    })

    # Extract actual PDF syllabus and past question paper context from QP Params
    extracted_context = PDFService.extract_context_from_exam(req.exam)

    prompt = f"""
    You are an expert examination paper setter. Based on the extracted official syllabus and question paper documents below:

    --- EXTRACTED EXAM RESOURCE CONTEXT ---
    {extracted_context[:10000]}
    --- END CONTEXT ---

    Generate a complete, authentic Question Paper for:
    Exam: {req.exam}
    Language: {req.language}
    Target Blueprint Sections: {selected_blueprint}

    Follow this structure strictly and return JSON matching:
    {{
        "exam_title": "{req.exam} Official Model Question Paper",
        "language": "{req.language}",
        "total_marks": 70,
        "duration_minutes": 180,
        "instructions": [
            "All questions are compulsory.",
            "Section A contains MCQs and Assertion-Reasoning.",
            "Use of calculators is strictly prohibited."
        ],
        "sections": [
            {{
                "section_name": "Section A1",
                "section_type": "Multiple Choice Questions (MCQs)",
                "question_count": 5,
                "questions": [
                    {{
                        "q_no": 1,
                        "text": "Authentic question text based on syllabus?",
                        "options": ["Option A", "Option B", "Option C", "Option D"],
                        "answer_key": "Option A"
                    }}
                ]
            }}
        ]
    }}
    """

    data = await generate_ai_material(prompt, provider="gemini", model_name=req.model_name)
    
    # Ensure fallback keys if response structure differs
    if "exam_title" not in data:
        data["exam_title"] = f"{req.exam} Model Question Paper"
    if "language" not in data:
        data["language"] = req.language
    if "total_marks" not in data:
        data["total_marks"] = 70
    if "duration_minutes" not in data:
        data["duration_minutes"] = 180
    if "instructions" not in data:
        data["instructions"] = [
            "1. Read all instructions carefully.",
            "2. All sections are compulsory."
        ]
    if "sections" not in data:
        data["sections"] = [
            {
                "section_name": "Section A",
                "section_type": "Multiple Choice Questions (MCQs)",
                "question_count": 5,
                "questions": [
                    {"q_no": 1, "text": "What is the SI unit of Magnetic Flux?", "options": ["Weber (Wb)", "Tesla (T)", "Gauss (G)", "Henry (H)"], "answer_key": "Weber (Wb)"},
                    {"q_no": 2, "text": "Which law gives the direction of induced current?", "options": ["Lenz's Law", "Faraday's Law", "Ampere's Law", "Ohm's Law"], "answer_key": "Lenz's Law"}
                ]
            }
        ]

    return QuestionPaperResponse(**data)
