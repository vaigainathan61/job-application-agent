from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.database.session import get_db
from backend.models.application import Application
from backend.models.job import Job
from backend.models.user import User
from backend.routes.jobs import get_job_or_404
from backend.schemas.application import ApplicationCreate, ApplicationResponse
from backend.utils.deps import get_current_user

router = APIRouter()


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


@router.get("/{application_id}", response_model=ApplicationResponse)
def get_application(
    application_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_owned_application(application_id, current_user.id, db)
