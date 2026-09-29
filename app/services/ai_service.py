from typing import Dict, Any, Optional
from app.services.gemini_service import GeminiService
from app.services.openai_service import OpenAIService
from app.config import settings

def get_ai_service(provider: Optional[str] = None):
    selected_provider = (provider or settings.DEFAULT_PROVIDER).lower()
    
    if selected_provider == "openai":
        return OpenAIService()
    else:
        return GeminiService()

async def generate_ai_material(prompt: str, provider: str = "gemini", model_name: Optional[str] = None) -> Dict[str, Any]:
    service = get_ai_service(provider)
    return await service.generate_json(prompt, model_name=model_name)
