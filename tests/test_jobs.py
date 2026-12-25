import httpx
import pytest
from fastapi.testclient import TestClient

import backend.services.job_sources as job_sources_module
from backend.main import app
from backend.services import ai

client = TestClient(app)

USER = {"email": "jane@example.com", "password": "secret123", "full_name": "Jane Doe"}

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
            "description": "Python and FastAPI role",
        },
        {
            "id": 2,
            "url": "https://remotive.com/jobs/2",
            "title": "DevOps Engineer",
            "company_name": "Beta Industries",
            "candidate_required_location": "USA",
            "job_type": "full_time",
            "publication_date": "2025-01-02T00:00:00Z",
            "description": "Kubernetes and Terraform",
        },
    ]
}

IMPORTED_DETAILS = {
    "company_name": "Infosys",
    "job_title": "Junior Data Analyst",
    "location": "Bengaluru",
    "salary": "3-6 LPA",
    "job_type": "Full-time",
    "work_mode": "Hybrid",
}


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        pass

    def json(self):
        return self.payload


@pytest.fixture(autouse=True)
def clean_state():
    from backend.database.session import engine
    from backend.models.base import Base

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


def install_fake_httpx(monkeypatch, payload=None, error=None):
    class FakeClient:
        def __init__(self, timeout=None):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, url, params=None):
            if error is not None:
                raise error
            return FakeResponse(payload)

    class FakeHttpx:
        Client = FakeClient
        HTTPError = httpx.HTTPError

    monkeypatch.setattr(job_sources_module, "httpx", FakeHttpx)


def mock_remotive(monkeypatch):
    install_fake_httpx(monkeypatch, payload=REMOTIVE_PAYLOAD)


def test_search_remotive_saves_and_filters_jobs(monkeypatch):
    mock_remotive(monkeypatch)
    headers = auth_headers()
    response = client.post(
        "/jobs/search", json={"source": "remotive", "role": "Python"}, headers=headers
    )
    assert response.status_code == 201
    body = response.json()
    assert len(body) == 1
    assert body[0]["job_title"] == "Python Developer"
    assert body[0]["company_name"] == "Acme Corp"
    assert body[0]["work_mode"] == "Remote"
    assert body[0]["source"] == "remotive"


def test_search_deduplicates_jobs(monkeypatch):
    mock_remotive(monkeypatch)
    headers = auth_headers()
    first = client.post(
        "/jobs/search", json={"source": "remotive"}, headers=headers
    )
    assert len(first.json()) == 2
    second = client.post(
        "/jobs/search", json={"source": "remotive"}, headers=headers
    )
    assert second.status_code == 201
    assert second.json() == []


def test_search_unknown_source_fails():
    headers = auth_headers()
    response = client.post(
        "/jobs/search", json={"source": "nonexistent"}, headers=headers
    )
    assert response.status_code == 400


def test_search_source_error_returns_502(monkeypatch):
    install_fake_httpx(monkeypatch, error=httpx.ConnectError("connection failed"))
    headers = auth_headers()
    response = client.post(
        "/jobs/search", json={"source": "remotive"}, headers=headers
    )
    assert response.status_code == 502


def test_import_job_with_ai(monkeypatch):
    monkeypatch.setattr(ai, "chat_completion", lambda *a, **k: IMPORTED_DETAILS)
    headers = auth_headers()
    response = client.post(
        "/jobs/import",
        json={
            "url": "https://www.naukri.com/job-listing-123",
            "description_text": "Infosys is hiring a Junior Data Analyst in Bengaluru.",
        },
        headers=headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert body["company_name"] == "Infosys"
    assert body["job_title"] == "Junior Data Analyst"
    assert body["location"] == "Bengaluru"
    assert body["source"] == "manual"


def test_import_duplicate_url_fails(monkeypatch):
    monkeypatch.setattr(ai, "chat_completion", lambda *a, **k: IMPORTED_DETAILS)
    headers = auth_headers()
    payload = {
        "url": "https://www.naukri.com/job-listing-123",
        "description_text": "Infosys is hiring a Junior Data Analyst in Bengaluru.",
    }
    assert client.post("/jobs/import", json=payload, headers=headers).status_code == 201
    duplicate = client.post("/jobs/import", json=payload, headers=headers)
    assert duplicate.status_code == 400


def test_list_jobs_with_filters(monkeypatch):
    mock_remotive(monkeypatch)
    headers = auth_headers()
    client.post("/jobs/search", json={"source": "remotive"}, headers=headers)
    response = client.get("/jobs?q=python", headers=headers)
    assert len(response.json()) == 1
    assert response.json()[0]["job_title"] == "Python Developer"
    all_jobs = client.get("/jobs?source=remotive", headers=headers)
    assert len(all_jobs.json()) == 2
    detail = client.get(f"/jobs/{all_jobs.json()[0]['id']}", headers=headers)
    assert detail.status_code == 200


def test_jobs_endpoints_require_authentication():
    assert client.get("/jobs").status_code == 401
    assert (
        client.post("/jobs/search", json={"source": "remotive"}).status_code == 401
    )
