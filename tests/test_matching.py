import fitz
import pytest
from fastapi.testclient import TestClient

from backend.database.session import SessionLocal, engine
from backend.main import app
from backend.models.base import Base
from backend.models.job import Job
from backend.services import ai
from backend.services.ai import AIError

client = TestClient(app)

USER = {"email": "jane@example.com", "password": "secret123", "full_name": "Jane Doe"}
RESUME_TEXT = "Jane Doe\nPython Developer\nSkills: Python, FastAPI, SQL"

ANALYSIS = {
    "ats_score": 87,
    "required_skills_match": 90,
    "experience_match": 95,
    "matched_skills": ["Python", "FastAPI", "SQL"],
    "missing_keywords": ["Docker", "AWS"],
    "recommendation": "suitable",
    "reasoning": "Core skills present.",
}


@pytest.fixture(autouse=True)
def clean_state():
    from pathlib import Path

    from backend.config.config import settings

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


def create_job(job_url: str, title: str = "Python Developer", description: str = "") -> int:
    db = SessionLocal()
    job = Job(
        company_name="Acme Corp",
        job_title=title,
        job_url=job_url,
        description=description,
        source="manual",
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    job_id = job.id
    db.close()
    return job_id


def test_ai_match_persists_analysis(monkeypatch):
    monkeypatch.setattr(ai, "chat_completion", lambda *a, **k: ANALYSIS)
    headers = auth_headers()
    upload_resume(headers)
    job_id = create_job("https://example.com/jobs/1")
    response = client.post(f"/jobs/{job_id}/match", json={}, headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["job_id"] == job_id
    assert body["ats_score"] == 87
    assert body["company_name"] == "Acme Corp"
    history = client.get(f"/jobs/{job_id}/matches", headers=headers)
    assert len(history.json()) == 1
    assert history.json()[0]["ats_score"] == 87


def test_match_all_skips_already_analyzed_jobs(monkeypatch):
    monkeypatch.setattr(ai, "chat_completion", lambda *a, **k: ANALYSIS)
    headers = auth_headers()
    upload_resume(headers)
    job_one = create_job("https://example.com/jobs/1", title="Python Developer")
    create_job("https://example.com/jobs/2", title="Data Analyst")
    client.post(f"/jobs/{job_one}/match", json={}, headers=headers)
    response = client.post("/jobs/match-all", json={}, headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["job_id"] != job_one
    all_matches = client.post(
        "/jobs/match-all", json={"only_unmatched": False}, headers=headers
    )
    assert len(all_matches.json()) == 2


def test_keyword_score_needs_no_ai():
    headers = auth_headers()
    upload_resume(headers)
    job_id = create_job(
        "https://example.com/jobs/1",
        description="Python FastAPI developer wanted. Docker and AWS experience required.",
    )
    response = client.post(f"/jobs/{job_id}/score", json={}, headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert 0 <= body["score"] <= 100
    assert "python" in body["matched_keywords"]
    assert "fastapi" in body["matched_keywords"]
    assert "docker" in body["missing_keywords"]
    assert "aws" in body["missing_keywords"]


def test_match_without_resume_fails():
    headers = auth_headers()
    job_id = create_job("https://example.com/jobs/1")
    response = client.post(f"/jobs/{job_id}/match", json={}, headers=headers)
    assert response.status_code == 400


def test_match_unknown_job_fails():
    headers = auth_headers()
    upload_resume(headers)
    response = client.post("/jobs/9999/match", json={}, headers=headers)
    assert response.status_code == 404


def test_match_ai_error_returns_502(monkeypatch):
    def failing_completion(*args, **kwargs):
        raise AIError("provider unavailable")

    monkeypatch.setattr(ai, "chat_completion", failing_completion)
    headers = auth_headers()
    upload_resume(headers)
    job_id = create_job("https://example.com/jobs/1")
    response = client.post(f"/jobs/{job_id}/match", json={}, headers=headers)
    assert response.status_code == 502
