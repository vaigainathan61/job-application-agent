from pathlib import Path

import fitz
import pytest
from fastapi.testclient import TestClient

from backend.config.config import settings
from backend.database.session import SessionLocal, engine
from backend.main import app
from backend.models.base import Base
from backend.models.job import Job
from backend.services import ai
from backend.services.ai import AIError

client = TestClient(app)

USER = {"email": "jane@example.com", "password": "secret123", "full_name": "Jane Doe"}
RESUME_TEXT = "Jane Doe\nPython Developer\nSkills: Python, FastAPI, SQL"
TAILORED_CONTENT = "Jane Doe\nPython Developer\nSkills: Python, FastAPI, SQL, Docker"
COVER_LETTER_CONTENT = "Dear Hiring Manager,\nI am excited to apply for this role.\nRegards,\nJane Doe"


@pytest.fixture(autouse=True)
def clean_state():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    for directory in (
        settings.upload_dir,
        settings.tailored_resumes_dir,
        settings.cover_letters_dir,
    ):
        path = Path(directory)
        if path.exists():
            for existing in path.iterdir():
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


def create_job(job_url: str = "https://example.com/jobs/1") -> int:
    db = SessionLocal()
    job = Job(
        company_name="Acme Corp",
        job_title="Python Developer",
        job_url=job_url,
        description="Python FastAPI Docker role",
        source="manual",
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    job_id = job.id
    db.close()
    return job_id


def test_generate_tailored_resume_exports_pdf_and_docx(monkeypatch):
    monkeypatch.setattr(
        ai, "chat_completion", lambda *a, **k: {"content": TAILORED_CONTENT}
    )
    headers = auth_headers()
    resume_id = upload_resume(headers)
    job_id = create_job()
    response = client.post(
        "/documents/tailored-resume", json={"job_id": job_id}, headers=headers
    )
    assert response.status_code == 201
    body = response.json()
    assert body["content"] == TAILORED_CONTENT
    assert Path(body["pdf_path"]).exists()
    assert Path(body["docx_path"]).exists()
    assert Path(body["pdf_path"]).stat().st_size > 0
    assert Path(body["docx_path"]).stat().st_size > 0
    original = client.get(f"/resumes/me/{resume_id}", headers=headers)
    assert "Python Developer" in original.json()["extracted_text"]
    assert original.json()["parsed_data"] is None
    listing = client.get("/documents/tailored-resumes", headers=headers)
    assert len(listing.json()) == 1


def test_download_tailored_resume_formats(monkeypatch):
    monkeypatch.setattr(
        ai, "chat_completion", lambda *a, **k: {"content": TAILORED_CONTENT}
    )
    headers = auth_headers()
    upload_resume(headers)
    job_id = create_job()
    document = client.post(
        "/documents/tailored-resume", json={"job_id": job_id}, headers=headers
    ).json()
    pdf = client.get(
        f"/documents/tailored-resumes/{document['id']}/download?format=pdf",
        headers=headers,
    )
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    docx = client.get(
        f"/documents/tailored-resumes/{document['id']}/download?format=docx",
        headers=headers,
    )
    assert docx.status_code == 200
    invalid = client.get(
        f"/documents/tailored-resumes/{document['id']}/download?format=txt",
        headers=headers,
    )
    assert invalid.status_code == 400


def test_generate_cover_letter_exports_pdf(monkeypatch):
    monkeypatch.setattr(
        ai, "chat_completion", lambda *a, **k: {"content": COVER_LETTER_CONTENT}
    )
    headers = auth_headers()
    upload_resume(headers)
    job_id = create_job()
    response = client.post(
        "/documents/cover-letter", json={"job_id": job_id}, headers=headers
    )
    assert response.status_code == 201
    body = response.json()
    assert body["content"] == COVER_LETTER_CONTENT
    assert Path(body["pdf_path"]).exists()
    download = client.get(
        f"/documents/cover-letters/{body['id']}/download", headers=headers
    )
    assert download.status_code == 200
    assert download.headers["content-type"] == "application/pdf"
    listing = client.get("/documents/cover-letters", headers=headers)
    assert len(listing.json()) == 1


def test_generation_validates_job_and_resume():
    headers = auth_headers()
    upload_resume(headers)
    unknown_job = client.post(
        "/documents/tailored-resume", json={"job_id": 9999}, headers=headers
    )
    assert unknown_job.status_code == 404
    job_id = create_job()
    other_headers_user = {"email": "other@example.com", "password": "secret123", "full_name": "Other"}
    client.post("/auth/register", json=other_headers_user)
    login = client.post(
        "/auth/login",
        data={"username": other_headers_user["email"], "password": "secret123"},
    )
    other_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    no_resume = client.post(
        "/documents/cover-letter", json={"job_id": job_id}, headers=other_headers
    )
    assert no_resume.status_code == 400


def test_generation_ai_error_returns_502(monkeypatch):
    def failing_completion(*args, **kwargs):
        raise AIError("provider unavailable")

    monkeypatch.setattr(ai, "chat_completion", failing_completion)
    headers = auth_headers()
    upload_resume(headers)
    job_id = create_job()
    response = client.post(
        "/documents/tailored-resume", json={"job_id": job_id}, headers=headers
    )
    assert response.status_code == 502
