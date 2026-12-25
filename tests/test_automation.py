from datetime import datetime

import pytest
from fastapi.testclient import TestClient

import backend.routes.automation as automation_routes
from backend.automation.application_agent import classify_field, detect_captcha
from backend.database.session import SessionLocal, engine
from backend.main import app
from backend.models.base import Base
from backend.models.job import Job

client = TestClient(app)

USER = {"email": "jane@example.com", "password": "secret123", "full_name": "Jane Doe"}


@pytest.fixture(autouse=True)
def clean_state():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


def auth_headers() -> dict:
    client.post("/auth/register", json=USER)
    response = client.post(
        "/auth/login", data={"username": USER["email"], "password": USER["password"]}
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def create_job(job_url: str = "https://example.com/jobs/1") -> int:
    db = SessionLocal()
    job = Job(
        company_name="Acme Corp",
        job_title="Python Developer",
        job_url=job_url,
        description="Python role",
        source="manual",
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    job_id = job.id
    db.close()
    return job_id


def setup_application(headers: dict) -> int:
    client.patch(
        "/users/me/profile",
        json={"phone": "9999999999", "skills": ["Python", "FastAPI"]},
        headers=headers,
    )
    job_id = create_job()
    response = client.post("/applications", json={"job_id": job_id}, headers=headers)
    return response.json()["id"]


def test_classify_field():
    assert classify_field("email", "email", "") == "email"
    assert classify_field("user_phone", "tel", "") == "phone"
    assert classify_field("first_name", "text", "") == "first_name"
    assert classify_field("lastName", "text", "") == "last_name"
    assert classify_field("full_name", "text", "") == "full_name"
    assert classify_field("highest_qualification", "text", "") == "education"
    assert classify_field("years_of_experience", "text", "") == "experience"
    assert classify_field("skills", "text", "") == "skills"
    assert classify_field("linkedin_url", "url", "") == "links"
    assert classify_field("country", "text", "") is None


def test_detect_captcha():
    assert detect_captcha('<div class="g-recaptcha" data-sitekey="x"></div>') is True
    assert detect_captcha("<html><body><form></form></body></html>") is False


def test_profile_endpoints():
    headers = auth_headers()
    response = client.patch(
        "/users/me/profile",
        json={
            "phone": "9999999999",
            "education": "B.E. Computer Science",
            "experience": "1 year",
            "skills": ["Python", "SQL"],
            "links": {"linkedin": "https://linkedin.com/in/jane"},
        },
        headers=headers,
    )
    assert response.status_code == 200
    profile = client.get("/users/me/profile", headers=headers)
    assert profile.json()["phone"] == "9999999999"
    assert profile.json()["skills"] == ["Python", "SQL"]


def test_create_application_deduplicates():
    headers = auth_headers()
    job_id = create_job()
    first = client.post("/applications", json={"job_id": job_id}, headers=headers)
    assert first.status_code == 201
    assert first.json()["status"] == "Saved"
    duplicate = client.post("/applications", json={"job_id": job_id}, headers=headers)
    assert duplicate.status_code == 409
    listing = client.get("/applications", headers=headers)
    assert len(listing.json()) == 1


def test_preview_success_marks_ready_to_apply(monkeypatch):
    monkeypatch.setattr(
        automation_routes,
        "preview_application",
        lambda *a, **k: {
            "fields_filled": ["full_name", "email"],
            "missing_fields": [],
            "files_uploaded": [],
            "blockers": [],
            "screenshot": "shot.png",
            "url": "https://example.com/jobs/1",
        },
    )
    headers = auth_headers()
    application_id = setup_application(headers)
    response = client.post(
        f"/automation/applications/{application_id}/preview", headers=headers
    )
    assert response.status_code == 200
    assert response.json()["blockers"] == []
    application = client.get(f"/applications/{application_id}", headers=headers)
    assert application.json()["status"] == "Ready to Apply"


def test_preview_with_blockers_keeps_status(monkeypatch):
    monkeypatch.setattr(
        automation_routes,
        "preview_application",
        lambda *a, **k: {
            "fields_filled": ["email"],
            "missing_fields": ["country"],
            "files_uploaded": [],
            "blockers": ["Required fields need manual input: country"],
            "screenshot": "shot.png",
            "url": "https://example.com/jobs/1",
        },
    )
    headers = auth_headers()
    application_id = setup_application(headers)
    response = client.post(
        f"/automation/applications/{application_id}/preview", headers=headers
    )
    assert response.status_code == 200
    application = client.get(f"/applications/{application_id}", headers=headers)
    assert application.json()["status"] == "Saved"
    assert "country" in application.json()["notes"]


def test_submit_requires_preview():
    headers = auth_headers()
    application_id = setup_application(headers)
    response = client.post(
        f"/automation/applications/{application_id}/submit", headers=headers
    )
    assert response.status_code == 400


def test_submit_success_marks_applied(monkeypatch):
    monkeypatch.setattr(
        automation_routes,
        "preview_application",
        lambda *a, **k: {
            "fields_filled": [],
            "missing_fields": [],
            "files_uploaded": [],
            "blockers": [],
            "screenshot": "shot.png",
            "url": "https://example.com/jobs/1",
        },
    )
    monkeypatch.setattr(
        automation_routes,
        "submit_application",
        lambda *a, **k: {
            "submitted": True,
            "confirmation": "Application received",
            "screenshot": "shot.png",
        },
    )
    headers = auth_headers()
    application_id = setup_application(headers)
    client.post(f"/automation/applications/{application_id}/preview", headers=headers)
    response = client.post(
        f"/automation/applications/{application_id}/submit", headers=headers
    )
    assert response.status_code == 200
    assert response.json()["submitted"] is True
    application = client.get(f"/applications/{application_id}", headers=headers).json()
    assert application["status"] == "Applied"
    assert application["applied_at"] is not None
    datetime.fromisoformat(application["applied_at"])
    repeat = client.post(
        f"/automation/applications/{application_id}/submit", headers=headers
    )
    assert repeat.status_code == 409


def test_submit_with_blockers_does_not_mark_applied(monkeypatch):
    monkeypatch.setattr(
        automation_routes,
        "preview_application",
        lambda *a, **k: {
            "fields_filled": [],
            "missing_fields": [],
            "files_uploaded": [],
            "blockers": [],
            "screenshot": "shot.png",
            "url": "https://example.com/jobs/1",
        },
    )
    monkeypatch.setattr(
        automation_routes,
        "submit_application",
        lambda *a, **k: {
            "submitted": False,
            "blockers": ["CAPTCHA appeared after submission"],
            "screenshot": "shot.png",
        },
    )
    headers = auth_headers()
    application_id = setup_application(headers)
    client.post(f"/automation/applications/{application_id}/preview", headers=headers)
    response = client.post(
        f"/automation/applications/{application_id}/submit", headers=headers
    )
    assert response.json()["submitted"] is False
    application = client.get(f"/applications/{application_id}", headers=headers).json()
    assert application["status"] == "Ready to Apply"
    assert application["applied_at"] is None


def test_automation_requires_authentication():
    assert (
        client.post("/automation/applications/1/preview").status_code == 401
    )
