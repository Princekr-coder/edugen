from fastapi import APIRouter
from app.api.notes import router as notes_router
from app.api.quizzes import router as quizzes_router
from app.api.roadmaps import router as roadmaps_router
from app.api.papers import router as papers_router
from app.api.presentations import router as presentations_router
from app.api.weightage import router as weightage_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(notes_router)
api_router.include_router(quizzes_router)
api_router.include_router(roadmaps_router)
api_router.include_router(papers_router)
api_router.include_router(presentations_router)
api_router.include_router(weightage_router)
