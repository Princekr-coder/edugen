# AI Study Material Generator (FastAPI + Gemini API + OpenAI)

[![FastAPI](https://img.shields.io/badge/FastAPI-0.110.0-009688.svg?style=flat&logo=FastAPI&logoColor=white)](https://fastapi.tiangolo.com)
[![Google Gemini API](https://img.shields.io/badge/Google_Gemini_API-2.5_Flash-4285F4.svg?style=flat&logo=google&logoColor=white)](https://ai.google.dev)
[![OpenAI API](https://img.shields.io/badge/OpenAI_API-GPT--4o_Mini-412991.svg?style=flat&logo=openai&logoColor=white)](https://platform.openai.com)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED.svg?style=flat&logo=docker&logoColor=white)](https://www.docker.com)
[![Python 3.11](https://img.shields.io/badge/Python-3.11+-3776AB.svg?style=flat&logo=python&logoColor=white)](https://www.python.org)

An **industry-ready, production-grade AI Study Material Generator** backend and web application built with **FastAPI**, **Google Gemini API**, and **OpenAI API**.

Generates comprehensive concept notes, quick revision summaries, Q&A flashcards, MCQ quizzes with answer explanations, personalized study roadmaps, complete exam question papers (CBSE Class 12, JEE Main, NEET), and downloadable PowerPoint slide presentations (`.pptx`).

---

## 🌟 Key Features

- ⚡ **High-Performance FastAPI Core**: Asynchronous routes, Pydantic v2 schemas, CORS middleware, and automatic OpenAPI / Swagger interactive API docs (`/docs`).
- 🤖 **Dual AI Engine Provider**: Switch seamlessly between **Google Gemini API** (`gemini-2.5-flash`, `gemini-1.5-pro`) and **OpenAI API** (`gpt-4o-mini`, `gpt-4o`).
- 📝 **Notes & Revision Summaries**: Markdown concept notes with key takeaways, formulas, and real-world applications.
- 🎯 **Quizzes & MCQs Generator**: Dynamic quiz questions with options, correct answer keys, and step-by-step explanations.
- 🗺️ **Personalized Revision Roadmaps**: Custom revision schedules based on days remaining and daily target study hours.
- 📄 **Official Exam Question Papers**: Generates exam papers adhering to official CBSE Class 12th Physics/Chemistry, JEE Main, and NEET patterns.
- 📊 **PowerPoint Presentation Generator**: Generates and downloads widescreen `.pptx` presentation slide decks directly.
- 🐳 **Docker & Production Ready**: Pre-configured `Dockerfile`, `docker-compose.yml`, health checks (`/health`, `/ready`), and `pydantic-settings` environment configuration.
- 🎨 **Modern Interactive Web UI**: Single page responsive dashboard built with Tailwind CSS.

---

## 🚀 Quick Start Guide

### 1. Prerequisites
- Python 3.10+
- Pip / Virtualenv
- (Optional) Docker & Docker Compose

### 2. Local Installation

```bash
# Clone repository
git clone https://github.com/Princekr-coder/zortus-ml.git
cd ai-study-material-generator

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Environment Setup

Copy `.env.example` to `.env` and insert your API keys:

```bash
cp .env.example .env
```

Edit `.env`:
```env
PROJECT_NAME="AI Study Material Generator API"
PORT=8000
DEBUG=True

# Insert your API keys
GEMINI_API_KEY="your_google_gemini_api_key"
OPENAI_API_KEY="your_openai_api_key"

DEFAULT_PROVIDER="gemini"
```

### 4. Running the Application

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- **Interactive Web Dashboard**: [http://localhost:8000](http://localhost:8000)
- **Interactive Swagger API Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc API Documentation**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

---

## 🐳 Docker Deployment

To run using Docker Compose:

```bash
docker-compose up -d --build
```

Access the service at `http://localhost:8000`.

---

## 🧪 Running Automated Tests

Run the test suite using `pytest`:

```bash
pytest -v
```

---

## 📑 API Endpoints Summary

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Web Dashboard UI |
| `GET` | `/health` | Application Health Status |
| `GET` | `/ready` | Readiness check & API keys validation |
| `POST` | `/api/v1/notes_summary/notes` | Generate Markdown Study Notes |
| `POST` | `/api/v1/notes_summary/summary` | Generate Quick Revision Cheat-sheet |
| `POST` | `/api/v1/notes_summary/flashcards` | Generate Q&A Flashcard Deck |
| `POST` | `/api/v1/quiz/generate` | Generate MCQ Quiz with Explanations |
| `POST` | `/api/v1/roadmap/generate` | Generate Personalized Study Plan |
| `POST` | `/api/v1/paper/generate` | Generate Full Model Question Paper |
| `POST` | `/api/v1/presentation/generate` | Generate Presentation Slides JSON |
| `POST` | `/api/v1/presentation/download` | Download `.pptx` Presentation File |

---

## 📂 Project Structure

```
ai-study-material-generator/
├── app/
│   ├── main.py                  # FastAPI Entrypoint & Middleware
│   ├── config.py                # Pydantic Settings
│   ├── api/                     # REST API Routers
│   │   ├── notes.py
│   │   ├── quizzes.py
│   │   ├── roadmaps.py
│   │   ├── papers.py
│   │   ├── presentations.py
│   │   └── router.py
│   ├── schemas/                 # Pydantic Models & Schemas
│   ├── services/                # Gemini & OpenAI Service Integrations
│   ├── static/                  # Static UI Assets
│   └── templates/               # Jinja2 HTML Templates
├── data/                        # Exam Syllabus & PDF Data
├── tests/                       # Automated Pytest Test Suite
├── Dockerfile                   # Multi-stage Containerfile
├── docker-compose.yml           # Compose Orchestration
├── requirements.txt             # Dependency Definitions
└── README.md                    # Project Documentation
```

---

## 🛡️ License

This project is open-source and available under the [MIT License](LICENSE).
