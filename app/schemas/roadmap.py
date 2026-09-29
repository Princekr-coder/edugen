from pydantic import BaseModel, Field
from typing import List, Optional

class RoadmapRequest(BaseModel):
    exam: str = Field(..., json_schema_extra={"example": "JEE Main"})
    subject: str = Field(..., json_schema_extra={"example": "Physics"})
    days_available: int = Field(..., ge=1, le=365, json_schema_extra={"example": 30})
    hours_per_day: float = Field(default=4.0, ge=1.0, le=16.0)
    provider: str = Field(default="gemini", json_schema_extra={"example": "gemini"})
    model_name: Optional[str] = None

class MilestoneTask(BaseModel):
    day_range: str
    focus_topics: List[str]
    action_items: List[str]
    practice_goals: str

class RoadmapResponse(BaseModel):
    exam: str
    subject: str
    total_days: int
    daily_hours: float
    overview: str
    weekly_breakdown: List[MilestoneTask]
    tips_for_success: List[str]
