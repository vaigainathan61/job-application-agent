import fitz
import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.services import ai
from backend.services.ai import AIError

client = TestClient(app)

USER = {"email": "jane@example.com", "password": "secret123", "full_name": "Jane Doe"}
RESUME_TEXT = "Jane Doe\nPython Developer\nSkills: Python, FastAPI, SQL"
JOB_DESCRIPTION = (
    "Junior Python Developer wanted. Requirements: Python, FastAPI, SQL, Docker, AWS."
)

PROFILE = {
    "skills": ["Python", "FastAPI", "SQL"],
    "education": [{"degree": "B.Sc. Computer Science", "institution": "Example University"}],
    "projects": [],
    "experience": [],
    "certifications": [],
    "summary": "Python developer with FastAPI and SQL experience.",
}

ANALYSIS = {
    "ats_score": 87,
    "required_skills_match": 90,
    "experience_match": 95,
    "matched_skills": ["Python", "FastAPI", "SQL"],
    "missing_keywords": ["Docker", "AWS"],
    "recommendation": "suitable",
    "reasoning": "Core required skills are present; Docker and AWS are missing.",
}


@pytest.fixture(autouse=True)
def clean_state():
    from pathlib import Path

    from backend.config.config import settings
    from backend.database.session import engine
    from backend.models.base import Base

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    upload_dir = Path(settings.upload_dir)
    if upload_dir.exists():
        for existing in upload_dir.iterdir():
            existing.unlink()
    yield


def make_pdf() -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), RESUME_TEXT)
    return doc.tobytes()


def auth_headers() -> dict:
    client.post("/auth/register", json=USER)
    response = client.post(
        "/auth/login", data={"username": USER["email"], "password": USER["password"]}
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def upload_resume(headers: dict) -> int:
    response = client.post(
        "/resumes/upload",
        files={"file": ("resume.pdf", make_pdf(), "application/pdf")},
        headers=headers,
    )
    return response.json()["id"]


def test_parse_resume_profile(monkeypatch):
    monkeypatch.setattr(ai, "chat_completion", lambda *a, **k: PROFILE)
    headers = auth_headers()
    resume_id = upload_resume(headers)
    response = client.post(f"/ai/parse-resume/{resume_id}", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["resume_id"] == resume_id
    assert body["profile"]["skills"] == ["Python", "FastAPI", "SQL"]
    detail = client.get(f"/resumes/me/{resume_id}", headers=headers)
    assert detail.json()["parsed_data"]["summary"] == PROFILE["summary"]


def test_analyze_job_against_resume(monkeypatch):
    monkeypatch.setattr(ai, "chat_completion", lambda *a, **k: ANALYSIS)
    headers = auth_headers()
    resume_id = upload_resume(headers)
    response = client.post(
        "/ai/analyze",
        json={
            "job_title": "Junior Python Developer",
            "job_description": JOB_DESCRIPTION,
            "resume_id": resume_id,
        },
        headers=headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert body["ats_score"] == 87
    assert body["result"]["missing_keywords"] == ["Docker", "AWS"]
    assert body["result"]["recommendation"] == "suitable"
    analyses = client.get("/ai/analyses", headers=headers)
    assert len(analyses.json()) == 1


def test_analyze_uses_latest_resume_when_id_not_given(monkeypatch):
    monkeypatch.setattr(ai, "chat_completion", lambda *a, **k: ANALYSIS)
    headers = auth_headers()
    upload_resume(headers)
    response = client.post(
        "/ai/analyze",
        json={"job_title": "Junior Python Developer", "job_description": JOB_DESCRIPTION},
        headers=headers,
    )
    assert response.status_code == 201


def test_analyze_without_resume_fails():
    headers = auth_headers()
    response = client.post(
        "/ai/analyze",
        json={"job_title": "Junior Python Developer", "job_description": JOB_DESCRIPTION},
        headers=headers,
    )
    assert response.status_code == 400


def test_ai_provider_error_returns_502(monkeypatch):
    def failing_completion(*args, **kwargs):
        raise AIError("provider unavailable")

    monkeypatch.setattr(ai, "chat_completion", failing_completion)
    headers = auth_headers()
    resume_id = upload_resume(headers)
    response = client.post(
        "/ai/analyze",
        json={
            "job_title": "Junior Python Developer",
            "job_description": JOB_DESCRIPTION,
            "resume_id": resume_id,
        },
        headers=headers,
    )
    assert response.status_code == 502
    assert response.json()["detail"] == "provider unavailable"


def test_ai_endpoints_require_authentication():
    response = client.post(
        "/ai/analyze",
        json={"job_title": "Junior Python Developer", "job_description": JOB_DESCRIPTION},
    )
    assert response.status_code == 401
