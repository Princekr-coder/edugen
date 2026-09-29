from fastapi import APIRouter, Response
from app.schemas.presentation import PresentationRequest, PresentationResponse
from app.services.ai_service import generate_ai_material
from app.services.ppt_service import PPTService

router = APIRouter(prefix="/presentation", tags=["PPT Presentations"])

@router.post("/generate", response_model=PresentationResponse, summary="Generate Presentation Slide Deck JSON")
async def generate_presentation_json(req: PresentationRequest):
    prompt = f"""
    Generate a presentation slide outline with {req.num_slides} slides for:
    Topic: {req.topic}
    Subject: {req.subject}

    Output format:
    JSON matching:
    {{
        "topic": "{req.topic}",
        "subject": "{req.subject}",
        "total_slides": {req.num_slides},
        "slides": [
            {{
                "slide_number": 1,
                "title": "Slide Title",
                "bullet_points": ["Bullet 1", "Bullet 2", "Bullet 3"],
                "speaker_notes": "Notes for speaker..."
            }}
        ]
    }}
    """
    data = await generate_ai_material(prompt, provider=req.provider, model_name=req.model_name)
    
    if "topic" not in data:
        data["topic"] = req.topic
    if "subject" not in data:
        data["subject"] = req.subject
    if "total_slides" not in data:
        data["total_slides"] = req.num_slides
    if "slides" not in data:
        data["slides"] = [
            {"slide_number": 1, "title": "Overview", "bullet_points": ["Key introduction"], "speaker_notes": "Welcome."}
        ]

    return PresentationResponse(**data)

@router.post("/download", summary="Download Generated Presentation (.pptx)")
async def download_presentation(req: PresentationRequest):
    data = await generate_presentation_json(req)
    slides_dict = [slide.model_dump() for slide in data.slides]
    
    buffer = PPTService.create_presentation(req.topic, slides_dict)
    
    filename = f"{req.topic.replace(' ', '_')}_presentation.pptx"
    headers = {
        "Content-Disposition": f"attachment; filename={filename}"
    }
    return Response(
        content=buffer.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        headers=headers
    )
