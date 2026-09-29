import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_generate_notes():
    payload = {
        "subject": "Physics",
        "chapter": "Electromagnetism",
        "topic": "Faraday's Law",
        "target_exam": "Class 12th CBSE Physics",
        "provider": "gemini"
    }
    response = client.post("/api/v1/notes_summary/notes", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "title" in data
    assert "key_takeaways" in data
    assert "content_markdown" in data

def test_generate_quiz():
    payload = {
        "subject": "Chemistry",
        "chapter": "Kinetics",
        "difficulty": "Medium",
        "num_questions": 3,
        "provider": "gemini"
    }
    response = client.post("/api/v1/quiz/generate", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["total_questions"] >= 1
    assert len(data["questions"]) > 0

def test_generate_roadmap():
    payload = {
        "exam": "JEE Main",
        "subject": "Mathematics",
        "days_available": 30,
        "hours_per_day": 4,
        "provider": "gemini"
    }
    response = client.post("/api/v1/roadmap/generate", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["total_days"] == 30

def test_generate_presentation_download():
    payload = {
        "topic": "Quantum Computing",
        "subject": "Physics",
        "num_slides": 4,
        "provider": "gemini"
    }
    response = client.post("/api/v1/presentation/download", json=payload)
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/vnd.openxmlformats-officedocument.presentationml.presentation"
