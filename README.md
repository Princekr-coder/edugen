# EduGen AI — AI Study Material Generator

**Live Demo:** [https://edugen-lilac.vercel.app](https://edugen-lilac.vercel.app) *(Vercel)* · [https://edugen-ai-study-generator.onrender.com](https://edugen-ai-study-generator.onrender.com) *(Render Free Tier — first load after idle may take ~30–50s to wake up)*

A full-stack, syllabus-aware **AI Study Material Generator** built with **Quart (async Python ASGI)**, **Vite**, and the **Google Gemini API**. It transforms official exam syllabi, past-year question papers, and user-uploaded PDFs/DOCX files into interactive quizzes, mock exam papers, weightage analytics, phased study roadmaps, PowerPoint slide decks, and multi-turn AI tutoring.

---

## Features

- **AI Study Tutor Chatbot** (`/api/chat/ask`)
  - Multi-turn conversational tutor supporting Step-by-Step, Quick Revision, and Socratic Hint modes, grounded in exam syllabi (`QP Params`) or uploaded PDF/DOCX/TXT study notes.
- **Smart Quiz Generator** (`/api/quiz/*`, `/api/weightage/weightage_analysis_json`)
  - Interactive MCQ player with live score tracking, immediate answer feedback, and step-by-step explanations.
  - Supports **Exam & Past-Paper Weighted**, **Topic/Chapter Drill**, and **Uploaded PDF/DOCX** modes, plus `.docx` and `.pptx` export.
- **Exam-Accurate Question Paper Generator** (`/api/paper/generate_paper`)
  - Generates sectioned mock papers matching official exam blueprints (`JEE Main`, `NEET`, `Class 12th CBSE Physics`, `Class 12th CBSE Chemistry`, `Class 10th CBSE Science`, `GATE CSE`, `UPSC Prelims`, `CAT`, `Bank PO Prelims`) or dynamically inferred structures from uploaded documents.
  - Exports formatted `.docx` papers with optional answer keys in Quick Practice or Full Pattern modes.
- **Syllabus & Weightage Analyzer** (`/api/weightage/*`)
  - Breaks down chapters, topics, subtopics, importance tiers (`High` / `Medium` / `Low`), and question-type distributions (Theoretical, Numerical, Case Study, etc.), with interactive charts and downloadable ReportLab PDF reports.
- **Personalized Study Roadmap Planner** (`/api/roadmap/*`)
  - Generates phase-by-phase preparation schedules tailored to target exam date and daily study hours—rendered as an interactive timeline or exported to `.pdf` / `.docx`.
- **AI Slide Deck Studio** (`/api/ppt_manual/*`, `/api/ppt_pdf/*`)
  - Builds structured widescreen PowerPoint (`.pptx`) decks from either a topic prompt or an uploaded study document.

---

## Tech Stack

- **Backend**: Python, Quart (ASGI), Hypercorn, `google-generativeai`, `PyPDF2`, `python-docx`, `python-pptx`, `reportlab`
- **Frontend**: Vite, Vanilla ES Modules, Lucide Icons, Motion
- **Deployment**: Multi-stage Docker build (Node builds `frontend/dist`, Python/Hypercorn serves both API and SPA), Render (`render.yaml`), and Docker Compose.

---

## Quick Start (Local Development)

### 1. Configure Environment Variables
```bash
cp .env.example .env
# Add your GEMINI_API_KEY to .env
```

### 2. Backend Setup
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Frontend Setup & Build
```bash
cd frontend
npm install
npm run build
cd ..
```

### 4. Run the Application
**Single-server production mode** (serves API + built UI on `http://127.0.0.1:5000`):
```bash
./run.sh
```

**Hot-reload development mode** (two terminals):
```bash
# Terminal 1: Backend
source .venv/bin/activate
cd "Flask Apps" && hypercorn flask_master:app --reload --bind 127.0.0.1:5000

# Terminal 2: Frontend
cd frontend && npm run dev
```

---

## Running Tests

```bash
.venv/bin/python -m unittest discover -s tests -v
```

---

## Deployment

### Docker / Docker Compose
```bash
cp .env.example .env  # Set GEMINI_API_KEY
docker compose up --build
```
The app will be available at `http://localhost:5000` with health check at `/api/health`.

### Vercel (Container Image)
This repository includes `Dockerfile.vercel` and `.vercelignore` for zero-config container deployment on Vercel. Import the repo in Vercel (or run `vercel --prod` locally) and set `GEMINI_API_KEY` in the project environment variables.

### Render (One-Click Blueprint)
Push this repository to GitHub and connect it in Render using the included `render.yaml`, then set `GEMINI_API_KEY` in the Render environment dashboard.
