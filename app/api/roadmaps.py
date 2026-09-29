from fastapi import APIRouter
from app.schemas.roadmap import RoadmapRequest, RoadmapResponse
from app.services.ai_service import generate_ai_material

router = APIRouter(prefix="/roadmap", tags=["Study Roadmaps"])

@router.post("/generate", response_model=RoadmapResponse, summary="Generate Personalized Study Plan")
async def generate_study_roadmap(req: RoadmapRequest):
    prompt = f"""
    Create a personalized study plan roadmap for:
    Target Exam: {req.exam}
    Subject: {req.subject}
    Available Revision Days: {req.days_available} days
    Daily Study Hours: {req.hours_per_day} hours/day

    Output format:
    JSON matching:
    {{
        "exam": "{req.exam}",
        "subject": "{req.subject}",
        "total_days": {req.days_available},
        "daily_hours": {req.hours_per_day},
        "overview": "Roadmap overview text...",
        "weekly_breakdown": [
            {{
                "day_range": "Days 1-7",
                "focus_topics": ["Topic 1", "Topic 2"],
                "action_items": ["Action 1", "Action 2"],
                "practice_goals": "Goal description"
            }}
        ],
        "tips_for_success": ["Tip 1", "Tip 2"]
    }}
    """
    data = await generate_ai_material(prompt, provider=req.provider, model_name=req.model_name)
    return RoadmapResponse(**data)
