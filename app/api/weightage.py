from fastapi import APIRouter
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from app.services.ai_service import generate_ai_material
from app.services.pdf_service import PDFService

router = APIRouter(prefix="/weightage", tags=["Weightage & Syllabus Analysis"])

class WeightageAnalysisRequest(BaseModel):
    exam: str = Field(..., json_schema_extra={"example": "Class 12th CBSE Physics"})
    subject: str = Field(..., json_schema_extra={"example": "Physics"})
    language: str = Field(default="English", json_schema_extra={"example": "English"})
    has_outcomes: bool = False
    outcomes: Optional[List[str]] = None

class TopicWeightage(BaseModel):
    topic: str
    weightage: str # High, Medium, Low
    percentage: float
    subtopics: List[Dict[str, Any]]

class WeightageAnalysisResponse(BaseModel):
    exam: str
    subject: str
    language: str
    chapter_breakdown: List[Dict[str, List[TopicWeightage]]]
    question_type_breakdown: Dict[str, float]
    outcome_breakdown: Optional[Dict[str, float]] = None

@router.post("/analysis_json", response_model=WeightageAnalysisResponse, summary="Perform Syllabus Weightage Analysis")
async def analyze_weightage(req: WeightageAnalysisRequest):
    pdf_context = PDFService.extract_context_from_exam(req.exam, max_chars=12000)

    prompt = f"""
    Analyze the provided syllabus and previous year question paper resources for {req.exam} ({req.subject}):

    --- RESOURCE CONTEXT ---
    {pdf_context[:8000]}
    --- END CONTEXT ---

    Generate a detailed weightage and exam pattern breakdown JSON in {req.language} language strictly matching:
    {{
        "exam": "{req.exam}",
        "subject": "{req.subject}",
        "language": "{req.language}",
        "chapter_breakdown": [
            {{
                "Electromagnetism": [
                    {{
                        "topic": "Faraday's Law",
                        "weightage": "High",
                        "percentage": 15.5,
                        "subtopics": [
                            {{"subtopic": "Induced EMF", "percentage": 8.0}},
                            {{"subtopic": "Lenz's Law", "percentage": 7.5}}
                        ]
                    }}
                ]
            }}
        ],
        "question_type_breakdown": {{
            "theoretical": 35.0,
            "numerical": 30.0,
            "case_study": 15.0,
            "short_answer": 10.0,
            "long_answer": 10.0
        }},
        "outcome_breakdown": {{
            "Conceptual Knowledge": 40.0,
            "Problem Solving": 35.0,
            "Application": 25.0
        }}
    }}
    """
    data = await generate_ai_material(prompt, provider="gemini")
    
    if "exam" not in data: data["exam"] = req.exam
    if "subject" not in data: data["subject"] = req.subject
    if "language" not in data: data["language"] = req.language
    if "chapter_breakdown" not in data:
        data["chapter_breakdown"] = [{
            "Core Unit": [
                {
                    "topic": "Foundational Principles",
                    "weightage": "High",
                    "percentage": 25.0,
                    "subtopics": [{"subtopic": "Definitions", "percentage": 15.0}, {"subtopic": "Applications", "percentage": 10.0}]
                }
            ]
        }]
    if "question_type_breakdown" not in data:
        data["question_type_breakdown"] = {"theoretical": 40.0, "numerical": 30.0, "short_answer": 20.0, "long_answer": 10.0}

    return WeightageAnalysisResponse(**data)
