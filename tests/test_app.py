import io
import json
import os
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import AsyncMock, patch

from docx import Document
from pptx import Presentation
from PyPDF2 import PdfReader
from quart.datastructures import FileStorage

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "Flask Apps"))

import flask_master  # noqa: E402


MOCK_QUIZ_JSON = json.dumps(
    {
        "exam": "JEE Main",
        "subject": "Physics",
        "difficulty": "medium",
        "questions": [
            {
                "question": "What is the SI unit of electric flux?",
                "options": ["N m^2 / C", "N / C", "V / m", "J / C"],
                "answer": "A",
                "explanation": "Electric flux is E * A, which has units (N/C) * m^2.",
            }
        ],
    }
)

MOCK_WEIGHTAGE_JSON = json.dumps(
    {
        "exam": "JEE Main",
        "subject": "Physics",
        "summary": "Mechanics and Electrostatics carry the highest weightage.",
        "chapter_breakdown": [
            {
                "Electrostatics": [
                    {
                        "topic": "Gauss's Law",
                        "weightage": "High",
                        "percentage": 20,
                        "subtopics": [{"subtopic": "Electric Flux", "percentage": 10}],
                    }
                ]
            }
        ],
        "question_type_breakdown": {
            "theoretical": 30,
            "numerical": 45,
            "case_study": 5,
            "long_answer": 5,
            "short_answer": 10,
            "practical_application": 5,
        },
    }
)

MOCK_ROADMAP_JSON = json.dumps(
    {
        "exam": "JEE Main",
        "subject": "Physics",
        "exam_date": (date.today() + timedelta(days=30)).isoformat(),
        "days_until_exam": 30,
        "strategy_summary": "Focus on high-weightage mechanics and electromagnetism first.",
        "high_priority_topics": ["Electrostatics", "Current Electricity"],
        "phases": [
            {
                "phase_name": "Phase 1: Core Concepts",
                "days_range": "Days 1 - 15",
                "focus_areas": ["Electrostatics"],
                "daily_tasks": ["Solve 25 PYQs", "Review derivations"],
                "milestone": "Complete Electrostatics mock test",
            }
        ],
        "weekly_tips": ["Attempt timed mock tests every Sunday."],
    }
)

MOCK_SLIDES_JSON = json.dumps(
    {
        "slides": [
            {
                "title": "Introduction to Gauss's Law",
                "paragraph": "Gauss's Law relates electric flux through a closed surface to enclosed charge.",
                "points": [
                    {"text": "Closed Surface Flux", "secondaries": ["Phi = Q_enc / epsilon_0"]},
                    {"text": "Symmetry Applications", "secondaries": ["Spherical and cylindrical cases"]},
                ],
            }
        ]
    }
)


class EduGenAppTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.client = flask_master.app.test_client()
        self.future_date = (date.today() + timedelta(days=30)).isoformat()

    async def test_frontend_spa_served(self):
        res = await self.client.get("/")
        self.assertEqual(res.status_code, 200)
        html = (await res.get_data()).decode("utf-8")
        self.assertIn("EduGen AI", html)

    async def test_health_and_exams_endpoints(self):
        res = await self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        body = await res.get_json()
        self.assertEqual(body["status"], "ok")
        self.assertIn("ai_configured", body)

        exams_res = await self.client.get("/api/exams")
        self.assertEqual(exams_res.status_code, 200)
        exams_body = await exams_res.get_json()
        names = {e["name"] for e in exams_body["exams"]}
        self.assertIn("JEE Main", names)
        self.assertIn("NEET", names)

    async def test_missing_api_key_returns_503_json(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}, clear=False):
            res = await self.client.post(
                "/api/quiz/generate_mcqs_manual_json",
                json={"class": "12", "course": "Physics", "chapter": "Optics"},
            )
            self.assertEqual(res.status_code, 503)
            data = await res.get_json()
            self.assertIn("GEMINI_API_KEY", data["error"])

    async def test_validation_errors(self):
        # Past exam date -> 400
        past_date = (date.today() - timedelta(days=1)).isoformat()
        res = await self.client.post(
            "/api/roadmap/roadmap_gen_json",
            form={"exam": "JEE Main", "subject": "Physics", "exam_date": past_date, "language": "English"},
        )
        self.assertEqual(res.status_code, 400)

        # Custom exam without uploaded files -> 400
        res2 = await self.client.post(
            "/api/paper/generate_paper",
            form={"exam": "Custom", "language": "English"},
        )
        self.assertEqual(res2.status_code, 400)

    async def test_quiz_routes_json_docx_pptx(self):
        with patch("teacher_quiz_combined_flask.generate_text", new=AsyncMock(return_value=MOCK_QUIZ_JSON)):
            res = await self.client.post(
                "/api/quiz/generate_mcqs_manual_json",
                json={"class": "12", "course": "Physics", "chapter": "Electrostatics", "num_questions": 1},
            )
            self.assertEqual(res.status_code, 200)
            data = await res.get_json()
            self.assertEqual(len(data["questions"]), 1)

            ppt_res = await self.client.post(
                "/api/quiz/generate_mcqs_manual_ppt",
                json={"grade": "12", "subject": "Physics", "chapter": "Electrostatics", "num_questions": 1},
            )
            self.assertEqual(ppt_res.status_code, 200)
            prs = Presentation(io.BytesIO(await ppt_res.get_data()))
            self.assertGreaterEqual(len(prs.slides), 3)

        upload = FileStorage(stream=io.BytesIO(b"Gauss law describes electric flux."), filename="notes.txt")
        with patch("teacher_quiz_combined_flask.generate_text", new=AsyncMock(return_value=MOCK_QUIZ_JSON)):
            doc_json = await self.client.post(
                "/api/quiz/generate_mcqs_document_json",
                form={"num_mcqs": "1", "difficulty": "medium"},
                files={"file": upload},
            )
            self.assertEqual(doc_json.status_code, 200)
            self.assertIn("questions", await doc_json.get_json())

        upload_docx = FileStorage(stream=io.BytesIO(b"Wave optics notes."), filename="optics.txt")
        with patch("teacher_quiz_combined_flask.generate_text", new=AsyncMock(return_value="1. What is interference?\nA) Superposition\nAnswer: A")):
            doc_res = await self.client.post(
                "/api/quiz/generate_mcqs_document_docx",
                form={"num_mcqs": "1", "difficulty": "easy"},
                files={"file": upload_docx},
            )
            self.assertEqual(doc_res.status_code, 200)
            docx_file = Document(io.BytesIO(await doc_res.get_data()))
            self.assertGreater(len(docx_file.paragraphs), 0)

    async def test_weightage_json_and_pdf(self):
        with patch("Weightage_and_quiz_flask.generate_text", new=AsyncMock(return_value=MOCK_WEIGHTAGE_JSON)):
            res = await self.client.post(
                "/api/weightage/weightage_analysis_json",
                form={"exam": "JEE Main", "subject": "Physics", "language": "English", "generate_quiz": "false"},
            )
            self.assertEqual(res.status_code, 200)
            data = await res.get_json()
            self.assertIn("chapter_breakdown", data)
            self.assertIn("question_type_breakdown", data)

        with patch(
            "Weightage_and_quiz_flask.generate_text",
            new=AsyncMock(
                return_value=(
                    "# Weightage Summary\n"
                    "| Chapter | Weightage | Share |\n"
                    "|---|---|---|\n"
                    "| Electrostatics | High | 20% |\n"
                    "- **Electrostatics**: High (20%)\n"
                    "  - Flux & $P-V$ diagrams < 10 & > 5\n"
                    "---"
                )
            ),
        ):
            pdf_res = await self.client.post(
                "/api/weightage/weightage_analysis_pdf",
                form={"exam": "JEE Main", "subject": "Physics", "language": "English"},
            )
            self.assertEqual(pdf_res.status_code, 200)
            reader = PdfReader(io.BytesIO(await pdf_res.get_data()))
            self.assertGreaterEqual(len(reader.pages), 1)
            extracted = reader.pages[0].extract_text()
            self.assertIn("Electrostatics", extracted)
            self.assertNotIn("$P-V$", extracted)
            self.assertNotIn("---", extracted)

    async def test_roadmap_json_docx_pdf(self):
        with patch("Roadmap_flask.generate_text", new=AsyncMock(return_value=MOCK_ROADMAP_JSON)):
            res = await self.client.post(
                "/api/roadmap/roadmap_gen_json",
                form={"exam": "JEE Main", "subject": "Physics", "exam_date": self.future_date, "language": "English"},
            )
            self.assertEqual(res.status_code, 200)
            data = await res.get_json()
            self.assertIn("phases", data)

        with patch("Roadmap_flask.generate_text", new=AsyncMock(return_value="## Phase 1\n- Revise Electrostatics")):
            docx_res = await self.client.post(
                "/api/roadmap/roadmap_gen_docx",
                form={"exam": "NEET", "subject": "Biology", "exam_date": self.future_date, "language": "English"},
            )
            self.assertEqual(docx_res.status_code, 200)
            doc = Document(io.BytesIO(await docx_res.get_data()))
            self.assertGreater(len(doc.paragraphs), 0)

            pdf_res = await self.client.post(
                "/api/roadmap/roadmap_gen_pdf",
                form={"exam": "NEET", "subject": "Biology", "exam_date": self.future_date, "language": "English"},
            )
            self.assertEqual(pdf_res.status_code, 200)
            reader = PdfReader(io.BytesIO(await pdf_res.get_data()))
            self.assertGreaterEqual(len(reader.pages), 1)

    async def test_paper_generation_docx(self):
        with patch(
            "paper_accurate_flask_modular.generate_text",
            new=AsyncMock(
                return_value="## Section A\n1. Test question?\nA) Option 1\nB) Option 2\n---\nAnswer: A"
            ),
        ):
            res = await self.client.post(
                "/api/paper/generate_paper",
                form={"exam": "Class 12th CBSE Physics", "language": "English", "mode": "quick"},
            )
            self.assertEqual(res.status_code, 200)
            doc = Document(io.BytesIO(await res.get_data()))
            texts = [p.text for p in doc.paragraphs]
            self.assertNotIn("---", texts)
            opt_para = next(p for p in doc.paragraphs if p.text.startswith("A)"))
            self.assertIsNotNone(opt_para.paragraph_format.left_indent)
            self.assertGreater(opt_para.paragraph_format.left_indent, 0)

    async def test_slides_manual_and_pdf(self):
        with patch("ppt_manual_dalle_flask.generate_text", new=AsyncMock(return_value=MOCK_SLIDES_JSON)):
            res = await self.client.post(
                "/api/ppt_manual/generate_manual_slides",
                json={"grade": "12", "subject": "Physics", "chapter": "Electrostatics", "topic": "Gauss Law", "slides_num": 2},
            )
            self.assertEqual(res.status_code, 200)
            prs = Presentation(io.BytesIO(await res.get_data()))
            self.assertEqual(len(prs.slides), 2)
            self.assertAlmostEqual(prs.slide_width.inches, 13.333, places=1)
            title_sh = prs.slides[1].shapes.title
            body_sh = prs.slides[1].shapes[1]
            self.assertLess(title_sh.top.inches + title_sh.height.inches, 2.02)
            self.assertGreaterEqual(body_sh.top.inches, 2.15)
            self.assertEqual(round(title_sh.left.inches, 2), 1.59)
            self.assertEqual(round(body_sh.left.inches, 2), 1.59)
            body_paras = body_sh.text_frame.paragraphs
            self.assertTrue(any(p.level == 1 for p in body_paras))

        pdf_upload = FileStorage(stream=io.BytesIO(b"Electromagnetic induction summary notes."), filename="emi.txt")
        with patch("PPT_pdf_dalle_flask.generate_text", new=AsyncMock(return_value=MOCK_SLIDES_JSON)):
            res_pdf = await self.client.post(
                "/api/ppt_pdf/generate_pdf_slides",
                form={"topic": "EMI", "slides_num": "2", "template_number": "1"},
                files={"file": pdf_upload},
            )
            self.assertEqual(res_pdf.status_code, 200)
            prs2 = Presentation(io.BytesIO(await res_pdf.get_data()))
            self.assertEqual(len(prs2.slides), 2)

    async def test_chatbot_validation_and_grounded_chat(self):
        # Empty message -> 400
        empty_res = await self.client.post("/api/chat/ask", json={"message": "   "})
        self.assertEqual(empty_res.status_code, 400)

        # Multi-turn JSON chat with preset exam
        with patch(
            "chatbot_flask.generate_text",
            new=AsyncMock(return_value="**Gauss's Law**: Total flux equals Q_enc / epsilon_0."),
        ):
            res = await self.client.post(
                "/api/chat/ask",
                json={
                    "message": "Explain Gauss's Law briefly.",
                    "exam": "JEE Main",
                    "subject": "Physics",
                    "mode": "tutor",
                    "history": [{"role": "user", "content": "Hi"}, {"role": "assistant", "content": "Hello!"}],
                },
            )
            self.assertEqual(res.status_code, 200)
            body = await res.get_json()
            self.assertIn("Gauss's Law", body["reply"])
            self.assertTrue(body["sources_used"])

        # Multipart chat with uploaded notes
        note_upload = FileStorage(stream=io.BytesIO(b"Brewster angle: tan(i_p) = mu."), filename="optics_notes.txt")
        with patch(
            "chatbot_flask.generate_text",
            new=AsyncMock(return_value="According to your notes, tan(i_p) = mu."),
        ):
            res_doc = await self.client.post(
                "/api/chat/ask",
                form={"message": "What is Brewster's angle?", "exam": "General", "history": "[]"},
                files={"files": note_upload},
            )
            self.assertEqual(res_doc.status_code, 200)
            doc_body = await res_doc.get_json()
            self.assertTrue(doc_body["sources_used"])
            self.assertIn("mu", doc_body["reply"])


if __name__ == "__main__":
    unittest.main()
