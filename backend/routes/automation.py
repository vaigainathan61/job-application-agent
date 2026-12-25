import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.automation.application_agent import preview_application, submit_application
from backend.config.config import settings
from backend.database.session import get_db
from backend.models.application import Application
from backend.models.job import Job
from backend.models.profile import UserProfile
from backend.models.user import User
from backend.routes.agent import get_or_create_config
from backend.routes.applications import get_owned_application
from backend.services.application_fill import build_profile_payload, resolve_document_paths
from backend.services.email_service import EmailError, notify_application_submitted
from backend.utils.deps import get_current_user

router = APIRouter()


def get_profile_or_404(user_id: int, db: Session):
    profile = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Complete your profile (PATCH /users/me/profile) first",
        )
    return profile


def check_daily_limit(current_user: User, db: Session) -> None:
    config = get_or_create_config(db, current_user.id)
    today_start = datetime.now(timezone.utc).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    applied_today = (
        db.query(Application)
        .filter(
            Application.user_id == current_user.id,
            Application.applied_at >= today_start,
        )
        .count()
    )
    if applied_today >= config.daily_application_limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Daily application limit ({config.daily_application_limit}) reached",
        )
    return config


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
    config = check_daily_limit(current_user, db)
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
        if config.email_notifications:
            try:
                notify_application_submitted(
                    current_user.email, job.job_title, job.company_name
                )
            except EmailError:
                pass
    else:
        application.notes = "; ".join(result["blockers"])
    db.commit()
    return result
