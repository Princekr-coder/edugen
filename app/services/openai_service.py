import os
import json
import logging
from typing import Dict, Any, Optional
from app.config import settings

logger = logging.getLogger(__name__)

class OpenAIService:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.OPENAI_API_KEY
        self.client = None
        if self.api_key:
            try:
                import openai
                self.client = openai.OpenAI(api_key=self.api_key)
                logger.info("OpenAI SDK client initialized successfully.")
            except Exception as e:
                logger.warning(f"Could not initialize OpenAI SDK: {e}")

    async def generate_json(self, prompt: str, model_name: Optional[str] = None) -> Dict[str, Any]:
        target_model = model_name or settings.DEFAULT_OPENAI_MODEL

        if self.client:
            try:
                response = self.client.chat.completions.create(
                    model=target_model,
                    response_format={"type": "json_object"},
                    messages=[
                        {"role": "system", "content": "You are an expert AI Study Material Generator. Respond strictly in valid JSON format."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.7
                )
                content = response.choices[0].message.content
                return json.loads(content)
            except Exception as e:
                logger.error(f"OpenAI API call failed: {e}. Falling back to Gemini service.")

        # Fallback to Gemini Service generator if OpenAI key is missing
        from app.services.gemini_service import GeminiService
        gemini_fallback = GeminiService()
        return await gemini_fallback.generate_json(prompt)
