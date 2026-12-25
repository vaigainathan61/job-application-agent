import io

import fitz
import pytest
from docx import Document
from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)

USER = {"email": "jane@example.com", "password": "secret123", "full_name": "Jane Doe"}
RESUME_TEXT = "Jane Doe\nPython Developer\nSkills: Python, FastAPI, SQL"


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


def make_docx() -> bytes:
    document = Document()
    for line in RESUME_TEXT.split("\n"):
        document.add_paragraph(line)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def auth_headers(email: str = USER["email"]) -> dict:
    client.post(
        "/auth/register",
        json={"email": email, "password": "secret123", "full_name": "Test User"},
    )
    response = client.post(
        "/auth/login", data={"username": email, "password": "secret123"}
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_upload_pdf_resume():
    headers = auth_headers()
    response = client.post(
        "/resumes/upload",
        files={"file": ("resume.pdf", make_pdf(), "application/pdf")},
        headers=headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert body["file_type"] == "pdf"
    assert body["original_filename"] == "resume.pdf"
    assert "Python Developer" in body["extracted_text"]


def test_upload_docx_resume():
    headers = auth_headers()
    response = client.post(
        "/resumes/upload",
        files={
            "file": (
                "resume.docx",
                make_docx(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
        headers=headers,
    )
    assert response.status_code == 201
    assert response.json()["file_type"] == "docx"
    assert "FastAPI" in response.json()["extracted_text"]


def test_upload_rejects_unsupported_type():
    headers = auth_headers()
    response = client.post(
        "/resumes/upload",
        files={"file": ("resume.txt", b"plain text", "text/plain")},
        headers=headers,
    )
    assert response.status_code == 400


def test_upload_requires_authentication():
    response = client.post(
        "/resumes/upload",
        files={"file": ("resume.pdf", make_pdf(), "application/pdf")},
    )
    assert response.status_code == 401


def test_list_and_get_resumes():
    headers = auth_headers()
    client.post(
        "/resumes/upload",
        files={"file": ("resume.pdf", make_pdf(), "application/pdf")},
        headers=headers,
    )
    list_response = client.get("/resumes/me", headers=headers)
    assert list_response.status_code == 200
    assert len(list_response.json()) == 1
    resume_id = list_response.json()[0]["id"]
    detail = client.get(f"/resumes/me/{resume_id}", headers=headers)
    assert detail.status_code == 200
    assert "Python Developer" in detail.json()["extracted_text"]


def test_resume_not_accessible_by_other_user():
    headers = auth_headers()
    upload = client.post(
        "/resumes/upload",
        files={"file": ("resume.pdf", make_pdf(), "application/pdf")},
        headers=headers,
    )
    resume_id = upload.json()["id"]
    other_headers = auth_headers(email="other@example.com")
    response = client.get(f"/resumes/me/{resume_id}", headers=other_headers)
    assert response.status_code == 404


def test_delete_resume_removes_file_and_record():
    from pathlib import Path

    from backend.database.session import SessionLocal
    from backend.models.resume import Resume

    headers = auth_headers()
    upload = client.post(
        "/resumes/upload",
        files={"file": ("resume.pdf", make_pdf(), "application/pdf")},
        headers=headers,
    )
    resume_id = upload.json()["id"]
    db = SessionLocal()
    stored_file = Path(db.query(Resume).filter(Resume.id == resume_id).first().file_path)
    db.close()
    assert stored_file.exists()
    delete_response = client.delete(f"/resumes/me/{resume_id}", headers=headers)
    assert delete_response.status_code == 204
    assert not stored_file.exists()
    get_response = client.get(f"/resumes/me/{resume_id}", headers=headers)
    assert get_response.status_code == 404
