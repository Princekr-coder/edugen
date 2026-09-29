from fastapi import APIRouter
from app.schemas.quiz import QuizGenerateRequest, QuizResponse
from app.services.ai_service import generate_ai_material
from app.services.pdf_service import PDFService

router = APIRouter(prefix="/quiz", tags=["Quizzes & MCQs"])

@router.post("/generate", response_model=QuizResponse, summary="Generate Quiz & MCQ Test")
async def generate_quiz(req: QuizGenerateRequest):
    pdf_context = PDFService.extract_context_from_exam(req.target_class or "Class 12th CBSE Physics", max_chars=8000)

    prompt = f"""
    Using the curriculum resource text context:
    --- RESOURCE CONTEXT ---
    {pdf_context[:4000]}
    --- END CONTEXT ---

    Generate a quiz with {req.num_questions} multiple choice questions (MCQs) of difficulty {req.difficulty} based on:
    Subject: {req.subject}
    Chapter: {req.chapter}
    Topic: {req.topic or 'Entire Chapter'}
    Target Class: {req.target_class or 'Class 12th'}

    Output format:
    JSON matching:
    {{
        "title": "{req.chapter} Quiz",
        "subject": "{req.subject}",
        "chapter": "{req.chapter}",
        "difficulty": "{req.difficulty}",
        "total_questions": {req.num_questions},
        "questions": [
            {{
                "id": 1,
                "question": "Question text?",
                "options": ["Option A", "Option B", "Option C", "Option D"],
                "correct_answer": "Option A",
                "explanation": "Detailed explanation of why Option A is correct."
            }}
        ]
    }}
    """
    data = await generate_ai_material(prompt, provider="gemini", model_name=req.model_name)
    return QuizResponse(**data)
