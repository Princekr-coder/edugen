from fastapi import APIRouter
from app.schemas.paper import QuestionPaperRequest, QuestionPaperResponse
from app.services.ai_service import generate_ai_material

router = APIRouter(prefix="/paper", tags=["Exam Question Papers"])

@router.post("/generate", response_model=QuestionPaperResponse, summary="Generate Complete Exam Question Paper")
async def generate_question_paper(req: QuestionPaperRequest):
    prompt = f"""
    Generate a full structured exam paper based on official syllabus for:
    Exam: {req.exam}
    Language: {req.language}
    Target Questions: {req.num_questions}

    Output format:
    JSON matching:
    {{
        "exam_title": "{req.exam} Model Question Paper",
        "language": "{req.language}",
        "total_marks": 70,
        "duration_minutes": 180,
        "instructions": [
            "1. Read all questions carefully before answering.",
            "2. Section A contains MCQs."
        ],
        "sections": [
            {{
                "section_name": "Section A",
                "section_type": "Multiple Choice Questions",
                "question_count": 5,
                "questions": [
                    {{"q_no": 1, "text": "Question text?", "options": ["A", "B", "C", "D"]}}
                ]
            }}
        ]
    }}
    """
    data = await generate_ai_material(prompt, provider=req.provider, model_name=req.model_name)
    return QuestionPaperResponse(**data)
