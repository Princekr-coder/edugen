from pydantic import BaseModel, Field
from typing import List, Optional

class StudyMaterialRequest(BaseModel):
    subject: str = Field(..., json_schema_extra={"example": "Physics"})
    chapter: str = Field(..., json_schema_extra={"example": "Electromagnetism"})
    topic: Optional[str] = Field(None, json_schema_extra={"example": "Faraday's Law of Induction"})
    target_exam: str = Field(default="CBSE Class 12", json_schema_extra={"example": "CBSE Class 12"})
    language: str = Field(default="English", json_schema_extra={"example": "English"})
    provider: str = Field(default="gemini", json_schema_extra={"example": "gemini"})
    model_name: Optional[str] = None

class ConceptNote(BaseModel):
    title: str
    key_takeaways: List[str]
    content_markdown: str
    formulas_or_key_points: List[str]
    real_world_applications: List[str]

class RevisionSummary(BaseModel):
    subject: str
    chapter: str
    quick_recap: List[str]
    bullet_points: List[str]
    common_pitfalls: List[str]
    formulas_cheat_sheet: List[str]

class FlashcardItem(BaseModel):
    id: int
    question: str
    answer: str
    category: str

class FlashcardSetResponse(BaseModel):
    subject: str
    chapter: str
    total_cards: int
    flashcards: List[FlashcardItem]
