from fastapi import APIRouter, UploadFile, File, Form, Response
from typing import Optional
from io import BytesIO
from docx import Document
from pypdf import PdfReader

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

@router.post("/generate_document_json", response_model=QuizResponse, summary="Generate Quiz from Uploaded Document")
async def generate_quiz_from_document(
    file: UploadFile = File(...),
    num_mcqs: int = Form(5),
    difficulty: str = Form("Medium"),
    subject: str = Form("General Subject")
):
    extracted_text = ""
    contents = await file.read()
    
    if file.filename.endswith(".pdf"):
        pdf_reader = PdfReader(BytesIO(contents))
        for page in pdf_reader.pages[:10]:
            extracted_text += page.extract_text() or ""
    elif file.filename.endswith(".docx"):
        doc = Document(BytesIO(contents))
        for para in doc.paragraphs:
            extracted_text += para.text + "\n"
    else:
        extracted_text = contents.decode("utf-8", errors="ignore")

    prompt = f"""
    Based on the uploaded document content below:
    --- DOCUMENT CONTENT ---
    {extracted_text[:10000]}
    --- END DOCUMENT ---

    Generate {num_mcqs} multiple-choice questions (MCQs) of difficulty {difficulty}.

    Format output as JSON matching:
    {{
        "title": "Document Quiz - {file.filename}",
        "subject": "{subject}",
        "chapter": "Uploaded Material",
        "difficulty": "{difficulty}",
        "total_questions": {num_mcqs},
        "questions": [
            {{
                "id": 1,
                "question": "Question text?",
                "options": ["Option A", "Option B", "Option C", "Option D"],
                "correct_answer": "Option A",
                "explanation": "Detailed explanation."
            }}
        ]
    }}
    """
    data = await generate_ai_material(prompt, provider="gemini")
    return QuizResponse(**data)

@router.post("/download_docx", summary="Download Quiz as Word Document (.docx)")
async def download_quiz_docx(req: QuizGenerateRequest):
    quiz_data = await generate_quiz(req)
    
    doc = Document()
    doc.add_heading(f'Quiz: {quiz_data.title}', level=1)
    doc.add_paragraph(f'Subject: {quiz_data.subject} | Chapter: {quiz_data.chapter} | Difficulty: {quiz_data.difficulty}')
    doc.add_paragraph('--------------------------------------------------')

    for q in quiz_data.questions:
        doc.add_heading(f'Q{q.id}. {q.question}', level=2)
        for opt in q.options:
            doc.add_paragraph(f'   • {opt}')
        doc.add_paragraph(f'Correct Answer: {q.correct_answer}')
        doc.add_paragraph(f'Explanation: {q.explanation}\n')

    buffer = BytesIO()
    doc.save(buffer)
    buffer.seek(0)

    filename = f"{quiz_data.chapter.replace(' ', '_')}_quiz.docx"
    return Response(
        content=buffer.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
