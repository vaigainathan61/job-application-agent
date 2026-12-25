from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.agents.job_import_agent import extract_job_details
from backend.database.session import get_db
from backend.models.job import Job
from backend.models.user import User
from backend.schemas.job import JobImportRequest, JobResponse, JobSearchRequest
from backend.services.ai import AIError
from backend.services.job_sources import (
    JobSourceError,
    get_source,
    matches_filters,
)
from backend.utils.deps import get_current_user

router = APIRouter()


@router.post(
    "/search",
    response_model=list[JobResponse],
    status_code=status.HTTP_201_CREATED,
)
def search_jobs(
    search: JobSearchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        source = get_source(search.source)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        )
    try:
        items = source.fetch(search.role, search.limit)
    except JobSourceError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)
        )
    saved = []
    for item in items:
        if not matches_filters(item, search.role, search.location, search.job_type):
            continue
        if not item.get("job_url"):
            continue
        existing = db.query(Job).filter(Job.job_url == item["job_url"]).first()
        if existing:
            continue
        job = Job(**item)
        db.add(job)
        saved.append(job)
    db.commit()
    for job in saved:
        db.refresh(job)
    return saved


@router.post(
    "/import",
    response_model=JobResponse,
    status_code=status.HTTP_201_CREATED,
)
def import_job(
    import_in: JobImportRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = db.query(Job).filter(Job.job_url == import_in.url).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Job with this URL has already been imported",
        )
    try:
        details = extract_job_details(import_in.url, import_in.description_text)
    except AIError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)
        )
    job = Job(
        company_name=details.get("company_name") or "Unknown",
        job_title=details.get("job_title") or "Unknown",
        location=details.get("location"),
        job_url=import_in.url,
        salary=details.get("salary"),
        job_type=details.get("job_type"),
        work_mode=details.get("work_mode"),
        description=import_in.description_text,
        source="manual",
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


@router.get("", response_model=list[JobResponse])
def list_jobs(
    q: str | None = None,
    source: str | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Job)
    if q:
        pattern = f"%{q}%"
        query = query.filter(
            (Job.job_title.ilike(pattern)) | (Job.company_name.ilike(pattern))
        )
    if source:
        query = query.filter(Job.source == source)
    return query.order_by(Job.created_at.desc()).all()


@router.get("/{job_id}", response_model=JobResponse)
def get_job(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.query(Job).filter(Job.id == job_id).first()
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Job not found"
        )
    return job
