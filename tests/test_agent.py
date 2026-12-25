import fitz
import httpx
import pytest
from fastapi.testclient import TestClient

import backend.routes.automation as automation_routes
import backend.services.job_sources as job_sources_module
from backend.main import app
from backend.services import email_service
from backend.services.email_service import is_configured

client = TestClient(app)

USER = {"email": "jane@example.com", "password": "secret123", "full_name": "Jane Doe"}
RESUME_TEXT = "Jane Doe\nPython Developer\nSkills: Python, FastAPI, SQL"

REMOTIVE_PAYLOAD = {
    "jobs": [
        {
            "id": 1,
            "url": "https://remotive.com/jobs/1",
            "title": "Python Developer",
            "company_name": "Acme Corp",
            "candidate_required_location": "Worldwide",
            "job_type": "full_time",
            "publication_date": "2025-01-01T00:00:00Z",
            "description": "Python FastAPI SQL developer role",
        }
    ]
}

CLEAN_PREVIEW_REPORT = {
    "fields_filled": [],
    "missing_fields": [],
    "files_uploaded": [],
    "blockers": [],
    "screenshot": "shot.png",
    "url": "https://example.com/jobs/1",
}


class FakeResponse:
    def raise_for_status(self):
        pass

    def json(self):
        return REMOTIVE_PAYLOAD


def install_fake_httpx(monkeypatch):
    class FakeClient:
        def __init__(self, timeout=None):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, url, params=None):
            return FakeResponse()

    class FakeHttpx:
        Client = FakeClient
        HTTPError = httpx.HTTPError

    monkeypatch.setattr(job_sources_module, "httpx", FakeHttpx)


@pytest.fixture(autouse=True)
def clean_state():
    from pathlib import Path

    from backend.config.config import settings
    from backend.database.session import engine
    from backend.models.base import Base

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    for directory in (settings.upload_dir, settings.artifacts_dir):
        path = Path(directory)
        if path.exists():
            for existing in path.iterdir():
                existing.unlink()
    yield


def auth_headers() -> dict:
    client.post("/auth/register", json=USER)
    response = client.post(
        "/auth/login", data={"username": USER["email"], "password": USER["password"]}
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def upload_resume(headers: dict) -> None:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), RESUME_TEXT)
    client.post(
        "/resumes/upload",
        files={"file": ("resume.pdf", doc.tobytes(), "application/pdf")},
        headers=headers,
    )


def create_job_direct() -> int:
    from backend.database.session import SessionLocal
    from backend.models.job import Job

    db = SessionLocal()
    job = Job(
        company_name="Acme Corp",
        job_title="Python Developer",
        job_url="https://example.com/jobs/1",
        description="Python FastAPI SQL developer role",
        source="manual",
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    job_id = job.id
    db.close()
    return job_id


def setup_ready_application(headers: dict, monkeypatch) -> int:
    monkeypatch.setattr(
        automation_routes, "preview_application", lambda *a, **k: CLEAN_PREVIEW_REPORT
    )
    client.patch("/users/me/profile", json={"phone": "9999999999"}, headers=headers)
    job_id = create_job_direct()
    application_id = client.post(
        "/applications", json={"job_id": job_id}, headers=headers
    ).json()["id"]
    client.post(f"/automation/applications/{application_id}/preview", headers=headers)
    return application_id


def test_agent_settings_defaults_and_update():
    headers = auth_headers()
    settings_response = client.get("/agent/settings", headers=headers)
    assert settings_response.status_code == 200
    assert settings_response.json()["enabled"] is False
    assert settings_response.json()["daily_application_limit"] == 5
    updated = client.patch(
        "/agent/settings",
        json={"daily_application_limit": 3, "search_time": "10:30"},
        headers=headers,
    )
    assert updated.json()["daily_application_limit"] == 3
    assert updated.json()["search_time"] == "10:30"


def test_agent_start_pause_stop_and_status():
    headers = auth_headers()
    started = client.post("/agent/start", headers=headers)
    assert started.json()["enabled"] is True
    assert started.json()["paused"] is False
    paused = client.post("/agent/pause", headers=headers)
    assert paused.json()["paused"] is True
    status_response = client.get("/agent/status", headers=headers)
    assert status_response.json()["paused"] is True
    assert status_response.json()["next_run_at"] is None
    stopped = client.post("/agent/stop", headers=headers)
    assert stopped.json()["enabled"] is False


def test_manual_search_saves_and_queues_matching_jobs(monkeypatch):
    install_fake_httpx(monkeypatch)
    headers = auth_headers()
    upload_resume(headers)
    response = client.post("/agent/search", headers=headers)
    assert response.status_code == 200
    report = response.json()
    assert report["jobs_saved"] == 1
    assert report["jobs_queued"] == 1
    applications = client.get("/applications", headers=headers).json()
    assert len(applications) == 1
    assert applications[0]["ats_score"] == 80.0
    assert applications[0]["status"] == "Saved"
    second = client.post("/agent/search", headers=headers)
    assert second.json()["jobs_saved"] == 0


def test_manual_search_without_resume_does_not_queue(monkeypatch):
    install_fake_httpx(monkeypatch)
    headers = auth_headers()
    response = client.post("/agent/search", headers=headers)
    assert response.json()["jobs_saved"] == 1
    assert response.json()["jobs_queued"] == 0


def test_daily_limit_blocks_submit(monkeypatch):
    monkeypatch.setattr(
        automation_routes,
        "submit_application",
        lambda *a, **k: {"submitted": True, "confirmation": "ok", "screenshot": "s"},
    )
    headers = auth_headers()
    client.patch("/agent/settings", json={"daily_application_limit": 0}, headers=headers)
    application_id = setup_ready_application(headers, monkeypatch)
    response = client.post(
        f"/automation/applications/{application_id}/submit", headers=headers
    )
    assert response.status_code == 429


def test_email_service_noop_when_not_configured():
    assert is_configured() is False
    email_service.send_email("user@example.com", "Subject", "Body")


def test_application_status_update_with_notifications_enabled(monkeypatch):
    headers = auth_headers()
    client.patch(
        "/agent/settings", json={"email_notifications": True}, headers=headers
    )
    application_id = setup_ready_application(headers, monkeypatch)
    response = client.patch(
        f"/applications/{application_id}",
        json={"status": "Interview", "interview_date": "2025-06-01T10:00:00Z"},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["status"] == "Interview"
    assert response.json()["interview_date"] is not None
