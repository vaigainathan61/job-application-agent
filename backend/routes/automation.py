import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.automation.application_agent import preview_application, submit_application
from backend.config.config import settings
from backend.database.session import get_db
from backend.models.application import Application
from backend.models.document import CoverLetter, TailoredResume
from backend.models.job import Job
from backend.models.profile import UserProfile
from backend.models.resume import Resume
from backend.models.user import User
from backend.routes.applications import get_owned_application
from backend.utils.deps import get_current_user

router = APIRouter()


def get_profile_or_404(user_id: int, db: Session) -> UserProfile:
    profile = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Complete your profile (PATCH /users/me/profile) first",
        )
    return profile


def build_profile_payload(user: User, profile: UserProfile) -> dict:
    parts = user.full_name.split()
    return {
        "full_name": user.full_name,
        "first_name": parts[0] if parts else "",
        "last_name": " ".join(parts[1:]) if len(parts) > 1 else "",
        "email": user.email,
        "phone": profile.phone or "",
        "education": profile.education or "",
        "experience": profile.experience or "",
        "skills": ", ".join(profile.skills or []),
        "links": json.dumps(profile.links or {}),
    }


def resolve_document_paths(
    application: Application, user_id: int, db: Session
) -> tuple[Optional[str], Optional[str]]:
    resume_path = application.resume_path
    cover_path = application.cover_letter_path
    if not resume_path:
        tailored = (
            db.query(TailoredResume)
            .filter(
                TailoredResume.user_id == user_id,
                TailoredResume.job_id == application.job_id,
            )
            .order_by(TailoredResume.created_at.desc())
            .first()
        )
        if tailored:
            resume_path = tailored.pdf_path
    if not resume_path:
        resume = (
            db.query(Resume)
            .filter(Resume.user_id == user_id)
            .order_by(Resume.created_at.desc())
            .first()
        )
        if resume:
            resume_path = resume.file_path
    if not cover_path:
        cover = (
            db.query(CoverLetter)
            .filter(
                CoverLetter.user_id == user_id,
                CoverLetter.job_id == application.job_id,
            )
            .order_by(CoverLetter.created_at.desc())
            .first()
        )
        if cover:
            cover_path = cover.pdf_path
    return resume_path, cover_path


@router.post("/applications/{application_id}/preview")
def preview(
    application_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    application = get_owned_application(application_id, current_user.id, db)
    if application.status == "Applied":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This job has already been applied to",
        )
    job = db.query(Job).filter(Job.id == application.job_id).first()
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    profile = get_profile_or_404(current_user.id, db)
    resume_path, cover_path = resolve_document_paths(application, current_user.id, db)
    artifacts_dir = Path(settings.artifacts_dir)
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    screenshot = artifacts_dir / f"preview_{application_id}_{uuid.uuid4().hex}.png"
    try:
        report = preview_application(
            job.job_url,
            build_profile_payload(current_user, profile),
            resume_path,
            cover_path,
            str(screenshot),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Automation failed: {exc}",
        )
    if report["blockers"]:
        application.notes = "; ".join(report["blockers"])
    else:
        application.status = "Ready to Apply"
        application.notes = "Form filled successfully. Review and approve submission."
    db.commit()
    return report


@router.post("/applications/{application_id}/submit")
def submit(
    application_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    application = get_owned_application(application_id, current_user.id, db)
    if application.status == "Applied":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This job has already been applied to",
        )
    if application.status != "Ready to Apply":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Run the preview step first and resolve any blockers",
        )
    job = db.query(Job).filter(Job.id == application.job_id).first()
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    profile = get_profile_or_404(current_user.id, db)
    resume_path, cover_path = resolve_document_paths(application, current_user.id, db)
    artifacts_dir = Path(settings.artifacts_dir)
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    screenshot = artifacts_dir / f"submit_{application_id}_{uuid.uuid4().hex}.png"
    try:
        result = submit_application(
            job.job_url,
            build_profile_payload(current_user, profile),
            resume_path,
            cover_path,
            str(screenshot),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Automation failed: {exc}",
        )
    if result["submitted"]:
        application.status = "Applied"
        application.applied_at = datetime.now(timezone.utc)
        application.notes = result.get("confirmation") or "Application submitted"
    else:
        application.notes = "; ".join(result["blockers"])
    db.commit()
    return result
