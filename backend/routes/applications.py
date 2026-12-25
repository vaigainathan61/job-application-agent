from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.database.session import get_db
from backend.models.application import Application
from backend.models.job import Job
from backend.models.user import User
from backend.routes.jobs import get_job_or_404
from backend.schemas.application import ApplicationCreate, ApplicationResponse
from backend.utils.deps import get_current_user

router = APIRouter()


class ApplicationStatusUpdate(BaseModel):
    status: Optional[str] = None
    interview_date: Optional[datetime] = None
    notes: Optional[str] = None


def get_owned_application(application_id: int, user_id: int, db: Session) -> Application:
    application = (
        db.query(Application)
        .filter(Application.id == application_id, Application.user_id == user_id)
        .first()
    )
    if application is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Application not found"
        )
    return application


@router.post(
    "", response_model=ApplicationResponse, status_code=status.HTTP_201_CREATED
)
def create_application(
    request: ApplicationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_job_or_404(request.job_id, db)
    existing = (
        db.query(Application)
        .filter(
            Application.user_id == current_user.id,
            Application.job_id == request.job_id,
        )
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An application for this job already exists",
        )
    application = Application(
        user_id=current_user.id, job_id=request.job_id, status="Saved"
    )
    db.add(application)
    db.commit()
    db.refresh(application)
    return application


@router.get("", response_model=list[ApplicationResponse])
def list_applications(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    return (
        db.query(Application)
        .filter(Application.user_id == current_user.id)
        .order_by(Application.created_at.desc())
        .all()
    )


@router.patch("/{application_id}", response_model=ApplicationResponse)
def update_application(
    application_id: int,
    update: ApplicationStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from backend.routes.agent import get_or_create_config
    from backend.services.email_service import EmailError, notify_status_change

    application = get_owned_application(application_id, current_user.id, db)
    old_status = application.status
    for field, value in update.model_dump(exclude_unset=True).items():
        setattr(application, field, value)
    db.commit()
    db.refresh(application)
    if application.status != old_status and application.status in (
        "Assessment",
        "Interview",
        "Offer",
        "Rejected",
    ):
        config = get_or_create_config(db, current_user.id)
        if config.email_notifications:
            job = db.query(Job).filter(Job.id == application.job_id).first()
            try:
                notify_status_change(
                    current_user.email,
                    job.job_title if job else f"Job #{application.job_id}",
                    application.status,
                )
            except EmailError:
                pass
    return application


@router.get("/{application_id}", response_model=ApplicationResponse)
def get_application(
    application_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_owned_application(application_id, current_user.id, db)
