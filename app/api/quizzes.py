from fastapi import APIRouter, HTTPException
from app.schemas.quiz import QuizGenerateRequest, QuizResponse
from app.services.ai_service import generate_ai_material

router = APIRouter(prefix="/quiz", tags=["Quizzes & MCQs"])

@router.post("/generate", response_model=QuizResponse, summary="Generate Quiz & MCQ Test")
async def generate_quiz(req: QuizGenerateRequest):
    prompt = f"""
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
    data = await generate_ai_material(prompt, provider=req.provider, model_name=req.model_name)
    return QuizResponse(**data)
