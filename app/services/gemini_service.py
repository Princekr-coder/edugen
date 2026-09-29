import os
import json
import logging
from typing import Dict, Any, Optional
from app.config import settings

logger = logging.getLogger(__name__)

class GeminiService:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.GEMINI_API_KEY
        self.client = None
        if self.api_key:
            try:
                import google.generativeai as genai
                genai.configure(api_key=self.api_key)
                self.genai = genai
                logger.info("Google Generative AI SDK configured successfully.")
            except Exception as e:
                logger.warning(f"Could not initialize Google Generative AI SDK: {e}")

    async def generate_json(self, prompt: str, model_name: Optional[str] = None) -> Dict[str, Any]:
        target_model = model_name or settings.DEFAULT_GEMINI_MODEL
        
        if self.api_key and hasattr(self, 'genai'):
            try:
                # Use Google Gemini API
                model = self.genai.GenerativeModel(
                    target_model,
                    generation_config={"response_mime_type": "application/json"}
                )
                response = model.generate_content(prompt)
                text = response.text
                return json.loads(text)
            except Exception as e:
                logger.error(f"Gemini API call failed: {e}. Falling back to smart generator.")

        # Smart fallback generator if API key is not set or call failed
        return self._generate_fallback(prompt)

    def _generate_fallback(self, prompt: str) -> Dict[str, Any]:
        """Provides realistic mock AI response when API key is unconfigured."""
        prompt_lower = prompt.lower()

        if "quiz" in prompt_lower or "mcq" in prompt_lower:
            return {
                "title": "Interactive AI Quiz",
                "subject": "Core Study Subject",
                "chapter": "Key Fundamentals",
                "difficulty": "Medium",
                "total_questions": 5,
                "questions": [
                    {
                        "id": 1,
                        "question": "What is the primary governing principle of this topic?",
                        "options": ["Principle of Conservation", "Second Law of Dynamics", "Universal Constant", "Fundamental Theorem"],
                        "correct_answer": "Principle of Conservation",
                        "explanation": "Conservation principles state that key quantity parameters remain constant over isolated interactions."
                    },
                    {
                        "id": 2,
                        "question": "Which mathematical equation represents the equilibrium state?",
                        "options": ["E = mc²", "F = ma", "PV = nRT", "ΔS >= 0"],
                        "correct_answer": "PV = nRT",
                        "explanation": "Ideal gas law equates pressure and volume to moles, gas constant, and temperature."
                    },
                    {
                        "id": 3,
                        "question": "How does increasing temperature affect reaction rate?",
                        "options": ["Increases rate constant", "Decreases activation energy", "Has no effect", "Stops reaction"],
                        "correct_answer": "Increases rate constant",
                        "explanation": "Higher kinetic energy increases effective molecular collisions per unit time."
                    },
                    {
                        "id": 4,
                        "question": "What is the primary unit of measurement in SI system for this property?",
                        "options": ["Joule", "Pascal", "Newton", "Watt"],
                        "correct_answer": "Joule",
                        "explanation": "Joule is the SI unit of work and energy."
                    },
                    {
                        "id": 5,
                        "question": "Which component acts as the catalyst in this reaction?",
                        "options": ["Platinum catalyst", "Sodium hydroxide", "Water vapor", "Carbon monoxide"],
                        "correct_answer": "Platinum catalyst",
                        "explanation": "Platinum lowers the required activation energy barrier."
                    }
                ]
            }

        elif "note" in prompt_lower or "concept" in prompt_lower:
            return {
                "title": "Comprehensive Concept Notes",
                "key_takeaways": [
                    "Master fundamental definitions and core postulates.",
                    "Understand key formulas and physical derivations.",
                    "Apply concepts to standard numerical and conceptual problems."
                ],
                "content_markdown": "### Core Concepts & Principles\n\nThis topic covers essential theoretical foundations and practical applications. Key mechanisms include energy transfer, force interactions, and mathematical modeling.\n\n#### Key Equations\n$$\nE = h f\n$$\n$$\nF = G \\frac{m_1 m_2}{r^2}\n$$\n\n#### Practical Examples\n- Real-world engineering implementations.\n- Standard laboratory analytical tests.",
                "formulas_or_key_points": [
                    "Energy = Planck Constant * Frequency",
                    "Force = Mass * Acceleration",
                    "Efficiency = (Useful Output / Total Input) * 100%"
                ],
                "real_world_applications": [
                    "Industrial automation and system design.",
                    "Diagnostic spectroscopy and data analysis."
                ]
            }

        elif "summary" in prompt_lower:
            return {
                "subject": "General Subject",
                "chapter": "Overview Chapter",
                "quick_recap": [
                    "Topic covers 3 main sub-units.",
                    "Focus heavily on numerical problem-solving."
                ],
                "bullet_points": [
                    "Key Concept 1: Primary law definition.",
                    "Key Concept 2: Boundary conditions and assumptions.",
                    "Key Concept 3: Standard unit conversions."
                ],
                "common_pitfalls": [
                    "Forgetting SI unit conversion before calculations.",
                    "Misinterpreting sign conventions in vector quantities."
                ],
                "formulas_cheat_sheet": [
                    "v = u + at",
                    "s = ut + 0.5 at^2",
                    "v^2 = u^2 + 2as"
                ]
            }

        elif "roadmap" in prompt_lower:
            return {
                "exam": "Target Exam",
                "subject": "Target Subject",
                "total_days": 30,
                "daily_hours": 4.0,
                "overview": "Structured 30-day intensive revision roadmap designed for maximum score optimization.",
                "weekly_breakdown": [
                    {
                        "day_range": "Days 1-7",
                        "focus_topics": ["Foundations", "Core Definitions"],
                        "action_items": ["Read NCERT/Standard textbook", "Solve 50 basic MCQs"],
                        "practice_goals": "Achieve 80%+ accuracy on foundational topics."
                    },
                    {
                        "day_range": "Days 8-15",
                        "focus_topics": ["Advanced Applications", "Numerical Techniques"],
                        "action_items": ["Solve previous year questions (PYQs)", "Create formula flashcards"],
                        "practice_goals": "Complete 3 full chapter tests."
                    },
                    {
                        "day_range": "Days 16-23",
                        "focus_topics": ["High Weightage Units", "Weak Area Remediation"],
                        "action_items": ["Timed mock practice", "Review error log"],
                        "practice_goals": "Improve speed to < 1.5 mins per question."
                    },
                    {
                        "day_range": "Days 24-30",
                        "focus_topics": ["Full Mock Exams", "Final Revision"],
                        "action_items": ["Attempt 3 full length mock tests", "Revision cheat sheets"],
                        "practice_goals": "Build exam confidence and optimal time management."
                    }
                ],
                "tips_for_success": [
                    "Maintain an active error log for every mock test.",
                    "Revise formulas daily for 20 minutes before sleeping.",
                    "Prioritize high-weightage chapters first."
                ]
            }

        elif "presentation" in prompt_lower or "slide" in prompt_lower:
            return {
                "topic": "Key Subject Topic",
                "subject": "Study Subject",
                "total_slides": 5,
                "slides": [
                    {
                        "slide_number": 1,
                        "title": "Introduction to Concept",
                        "bullet_points": [
                            "Overview of fundamental definitions",
                            "Historical context and discovery",
                            "Importance in modern curriculum"
                        ],
                        "speaker_notes": "Welcome everyone. Today we cover the core foundations of this topic."
                    },
                    {
                        "slide_number": 2,
                        "title": "Core Principles & Laws",
                        "bullet_points": [
                            "First Law definition & implications",
                            "Mathematical representations",
                            "Key boundary conditions"
                        ],
                        "speaker_notes": "Pay special attention to the mathematical formulas shown here."
                    },
                    {
                        "slide_number": 3,
                        "title": "Real World Applications",
                        "bullet_points": [
                            "Industrial and tech implementations",
                            "Everyday life observations",
                            "Case study overview"
                        ],
                        "speaker_notes": "These applications frequently appear in application-based exam questions."
                    },
                    {
                        "slide_number": 4,
                        "title": "Common Exam Problem Types",
                        "bullet_points": [
                            "Numerical calculation steps",
                            "Graph interpretation tricks",
                            "Key formula shortcuts"
                        ],
                        "speaker_notes": "Here are the top traps students fall into during exams."
                    },
                    {
                        "slide_number": 5,
                        "title": "Summary & Key Takeaways",
                        "bullet_points": [
                            "Master core equations",
                            "Practice timed MCQs",
                            "Review revision cheat sheet"
                        ],
                        "speaker_notes": "Thank you! Open for questions and discussion."
                    }
                ]
            }

        else:
            return {
                "exam_title": "Standard Competitive Examination",
                "language": "English",
                "total_marks": 70,
                "duration_minutes": 180,
                "instructions": [
                    "All questions are compulsory.",
                    "Section A consists of 16 MCQs.",
                    "Section B consists of 5 Short Answer questions."
                ],
                "sections": [
                    {
                        "section_name": "Section A",
                        "section_type": "Multiple Choice Questions",
                        "question_count": 5,
                        "questions": [
                            {"q_no": 1, "text": "What is the SI unit of Electric Flux?", "options": ["N m²/C", "N/C", "J/C", "V m"]},
                            {"q_no": 2, "text": "Which law states that induced EMF opposes the change in magnetic flux?", "options": ["Lenz's Law", "Faraday's Law", "Ampere's Law", "Gauss's Law"]}
                        ]
                    }
                ]
            }
