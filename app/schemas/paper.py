from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class QuestionPaperRequest(BaseModel):
    exam: str = Field(..., json_schema_extra={"example": "Class 12th CBSE Physics"})
    language: str = Field(default="English", json_schema_extra={"example": "English"})
    num_questions: int = Field(default=25, json_schema_extra={"example": 25})
    provider: str = Field(default="gemini", json_schema_extra={"example": "gemini"})
    model_name: Optional[str] = None

class PaperSectionItem(BaseModel):
    section_name: str
    section_type: str
    question_count: int
    questions: List[Dict[str, Any]]

class QuestionPaperResponse(BaseModel):
    exam_title: str
    language: str
    total_marks: int
    duration_minutes: int
    instructions: List[str]
    sections: List[PaperSectionItem]
