from fastapi import APIRouter, HTTPException, status
from app.schemas.study import (
    StudyMaterialRequest, ConceptNote, RevisionSummary, FlashcardSetResponse
)
from app.services.ai_service import generate_ai_material
from app.services.pdf_service import PDFService

router = APIRouter(prefix="/notes_summary", tags=["Notes & Summaries"])

@router.post("/notes", response_model=ConceptNote, summary="Generate Detailed Concept Notes")
async def generate_concept_notes(req: StudyMaterialRequest):
    pdf_context = PDFService.extract_context_from_exam(req.target_exam, max_chars=10000)
    
    prompt = f"""
    Using the curriculum resource context below:
    --- SYLLABUS CONTEXT ---
    {pdf_context[:5000]}
    --- END CONTEXT ---

    Generate comprehensive concept study notes for:
    Subject: {req.subject}
    Chapter: {req.chapter}
    Topic: {req.topic or 'All Chapter Topics'}
    Target Exam: {req.target_exam}
    Language: {req.language}

    Format output as JSON matching:
    {{
        "title": "{req.chapter} - Concept Notes",
        "key_takeaways": ["takeaway 1", "takeaway 2"],
        "content_markdown": "Markdown detailed study content with equations...",
        "formulas_or_key_points": ["formula 1", "key point 2"],
        "real_world_applications": ["application 1"]
    }}
    """
    data = await generate_ai_material(prompt, provider="gemini", model_name=req.model_name)
    return ConceptNote(**data)

@router.post("/summary", response_model=RevisionSummary, summary="Generate Quick Revision Summary")
async def generate_revision_summary(req: StudyMaterialRequest):
    prompt = f"""
    Generate a quick revision cheat-sheet summary for:
    Subject: {req.subject}
    Chapter: {req.chapter}
    Topic: {req.topic or 'Entire Chapter'}
    Target Exam: {req.target_exam}

    Format output as JSON matching:
    {{
        "subject": "{req.subject}",
        "chapter": "{req.chapter}",
        "quick_recap": ["recap point 1", "recap point 2"],
        "bullet_points": ["bullet 1", "bullet 2"],
        "common_pitfalls": ["pitfall 1"],
        "formulas_cheat_sheet": ["formula 1"]
    }}
    """
    data = await generate_ai_material(prompt, provider="gemini", model_name=req.model_name)
    return RevisionSummary(**data)

@router.post("/flashcards", response_model=FlashcardSetResponse, summary="Generate Q&A Flashcard Deck")
async def generate_flashcards(req: StudyMaterialRequest):
    prompt = f"""
    Generate 5 flashcard Q&A revision cards for:
    Subject: {req.subject}
    Chapter: {req.chapter}
    Topic: {req.topic or 'General'}

    Format output as JSON matching:
    {{
        "subject": "{req.subject}",
        "chapter": "{req.chapter}",
        "total_cards": 5,
        "flashcards": [
            {{"id": 1, "question": "Question text?", "answer": "Detailed answer", "category": "Concept"}}
        ]
    }}
    """
    data = await generate_ai_material(prompt, provider="gemini", model_name=req.model_name)
    if "flashcards" not in data:
        data = {
            "subject": req.subject,
            "chapter": req.chapter,
            "total_cards": 3,
            "flashcards": [
                {"id": 1, "question": f"What is the key principle of {req.chapter}?", "answer": "Core principle definition.", "category": "Definition"},
                {"id": 2, "question": "What is the primary equation?", "answer": "Primary standard formula.", "category": "Formula"},
                {"id": 3, "question": "Name a common application.", "answer": "Real-world application example.", "category": "Application"}
            ]
        }
    return FlashcardSetResponse(**data)
