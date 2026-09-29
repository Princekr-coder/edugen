from pydantic import BaseModel, Field
from typing import List, Optional

class QuizGenerateRequest(BaseModel):
    subject: str = Field(..., json_schema_extra={"example": "Chemistry"})
    chapter: str = Field(..., json_schema_extra={"example": "Chemical Kinetics"})
    topic: Optional[str] = Field(None, json_schema_extra={"example": "Order of Reaction"})
    target_class: Optional[str] = Field("Class 12th", json_schema_extra={"example": "Class 12th"})
    difficulty: str = Field(default="Medium", json_schema_extra={"example": "Medium"})
    num_questions: int = Field(default=5, ge=1, le=50)
    provider: str = Field(default="gemini", json_schema_extra={"example": "gemini"})
    model_name: Optional[str] = None

class MCQQuestion(BaseModel):
    id: int
    question: str
    options: List[str]
    correct_answer: str
    explanation: str

class QuizResponse(BaseModel):
    title: str
    subject: str
    chapter: str
    difficulty: str
    total_questions: int
    questions: List[MCQQuestion]
