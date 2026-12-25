import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.config.config import settings
from backend.database.session import get_db
from backend.models.document import CoverLetter, TailoredResume
from backend.models.user import User
from backend.routes.ai import get_resume_text
from backend.routes.jobs import get_job_or_404
from backend.schemas.document import (
    CoverLetterRequest,
    CoverLetterResponse,
    TailoredResumeRequest,
    TailoredResumeResponse,
)
from backend.services.ai import AIError
from backend.services.document_exporter import text_to_docx, text_to_pdf
from backend.services.document_generator import (
    generate_cover_letter,
    generate_tailored_resume,
)
from backend.utils.deps import get_current_user

router = APIRouter()


def get_owned_document(model, document_id: int, user_id: int, db: Session):
    document = (
        db.query(model)
        .filter(model.id == document_id, model.user_id == user_id)
        .first()
    )
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Document not found"
        )
    return document


def file_response(path: str, download_name: str) -> FileResponse:
    if not Path(path).exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="File not found on server"
        )
    return FileResponse(path, filename=download_name)


@router.post(
    "/tailored-resume",
    response_model=TailoredResumeResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_tailored_resume(
    request: TailoredResumeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = get_job_or_404(request.job_id, db)
    resume = get_resume_text(request.resume_id, current_user, db)
    try:
        content = generate_tailored_resume(
            resume.extracted_text or "",
            job.job_title,
            job.company_name,
            job.description or "",
        )
    except AIError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)
        )
    output_dir = Path(settings.tailored_resumes_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    stem = uuid.uuid4().hex
    pdf_path = output_dir / f"{stem}.pdf"
    docx_path = output_dir / f"{stem}.docx"
    text_to_pdf(content, str(pdf_path))
    text_to_docx(content, str(docx_path))
    document = TailoredResume(
        user_id=current_user.id,
        job_id=job.id,
        resume_id=resume.id,
        content=content,
        pdf_path=str(pdf_path),
        docx_path=str(docx_path),
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


@router.post(
    "/cover-letter",
    response_model=CoverLetterResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_cover_letter(
    request: CoverLetterRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = get_job_or_404(request.job_id, db)
    resume = get_resume_text(request.resume_id, current_user, db)
    try:
        content = generate_cover_letter(
            current_user.full_name,
            resume.extracted_text or "",
            job.job_title,
            job.company_name,
            job.description or "",
        )
    except AIError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)
        )
    output_dir = Path(settings.cover_letters_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = output_dir / f"{uuid.uuid4().hex}.pdf"
    text_to_pdf(content, str(pdf_path))
    document = CoverLetter(
        user_id=current_user.id,
        job_id=job.id,
        resume_id=resume.id,
        content=content,
        pdf_path=str(pdf_path),
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


@router.get("/tailored-resumes", response_model=list[TailoredResumeResponse])
def list_tailored_resumes(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    return (
        db.query(TailoredResume)
        .filter(TailoredResume.user_id == current_user.id)
        .order_by(TailoredResume.created_at.desc())
        .all()
    )


@router.get("/cover-letters", response_model=list[CoverLetterResponse])
def list_cover_letters(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    return (
        db.query(CoverLetter)
        .filter(CoverLetter.user_id == current_user.id)
        .order_by(CoverLetter.created_at.desc())
        .all()
    )


@router.get("/tailored-resumes/{document_id}/download")
def download_tailored_resume(
    document_id: int,
    format: str = "pdf",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    document = get_owned_document(TailoredResume, document_id, current_user.id, db)
    if format == "pdf":
        return file_response(document.pdf_path, f"tailored_resume_{document_id}.pdf")
    if format == "docx":
        return file_response(document.docx_path, f"tailored_resume_{document_id}.docx")
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Format must be 'pdf' or 'docx'",
    )


@router.get("/cover-letters/{document_id}/download")
def download_cover_letter(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    document = get_owned_document(CoverLetter, document_id, current_user.id, db)
    return file_response(document.pdf_path, f"cover_letter_{document_id}.pdf")
