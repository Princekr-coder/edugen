from pydantic import BaseModel, Field
from typing import List, Optional

class PresentationRequest(BaseModel):
    topic: str = Field(..., json_schema_extra={"example": "Quantum Physics Fundamentals"})
    subject: str = Field(..., json_schema_extra={"example": "Physics"})
    num_slides: int = Field(default=5, ge=3, le=20)
    provider: str = Field(default="gemini", json_schema_extra={"example": "gemini"})
    model_name: Optional[str] = None

class SlideItem(BaseModel):
    slide_number: int
    title: str
    bullet_points: List[str]
    speaker_notes: Optional[str] = None

class PresentationResponse(BaseModel):
    topic: str
    subject: str
    total_slides: int
    slides: List[SlideItem]
