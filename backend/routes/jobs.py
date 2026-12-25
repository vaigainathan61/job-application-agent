from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.agents.job_import_agent import extract_job_details
from backend.database.session import get_db
from backend.models.analysis import Analysis
from backend.models.job import Job
from backend.models.user import User
from backend.routes.ai import get_resume_text
from backend.schemas.analysis import AnalysisResponse
from backend.schemas.job import JobImportRequest, JobResponse, JobSearchRequest
from backend.schemas.matching import (
    JobMatchAllRequest,
    JobMatchRequest,
    JobMatchResponse,
    KeywordScoreResponse,
)
from backend.services.ai import AIError
from backend.services.ats_scorer import keyword_score
from backend.services.job_sources import (
    JobSourceError,
    get_source,
    matches_filters,
)
from backend.services.resume_analyzer import analyze_resume_against_job
from backend.utils.deps import get_current_user

router = APIRouter()


def get_job_or_404(job_id: int, db: Session) -> Job:
    job = db.query(Job).filter(Job.id == job_id).first()
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Job not found"
        )
    return job


def run_ai_match(job: Job, resume, current_user: User, db: Session) -> Analysis:
    try:
        result = analyze_resume_against_job(
            resume.extracted_text or "", job.job_title, job.description or ""
        )
    except AIError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)
        )
    analysis = Analysis(
        user_id=current_user.id,
        resume_id=resume.id,
        job_id=job.id,
        job_title=job.job_title,
        job_description=job.description or "",
        ats_score=result.get("ats_score"),
        result=result,
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    return analysis


def to_match_response(analysis: Analysis, job: Job) -> dict:
    return {
        "analysis_id": analysis.id,
        "job_id": job.id,
        "job_title": job.job_title,
        "company_name": job.company_name,
        "ats_score": analysis.ats_score,
        "result": analysis.result,
    }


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


@router.post("/match-all", response_model=list[JobMatchResponse])
def match_all_jobs(
    match_in: JobMatchAllRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = get_resume_text(match_in.resume_id, current_user, db)
    jobs = db.query(Job).order_by(Job.created_at.desc()).all()
    if match_in.only_unmatched:
        analyzed_rows = (
            db.query(Analysis.job_id)
            .filter(
                Analysis.user_id == current_user.id,
                Analysis.job_id.isnot(None),
            )
            .all()
        )
        analyzed_job_ids = {row[0] for row in analyzed_rows}
        jobs = [job for job in jobs if job.id not in analyzed_job_ids]
    results = [
        to_match_response(run_ai_match(job, resume, current_user, db), job)
        for job in jobs
    ]
    results.sort(key=lambda item: -(item["ats_score"] or 0))
    return results


@router.post("/{job_id}/match", response_model=JobMatchResponse)
def match_job(
    job_id: int,
    match_in: JobMatchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = get_job_or_404(job_id, db)
    resume = get_resume_text(match_in.resume_id, current_user, db)
    analysis = run_ai_match(job, resume, current_user, db)
    return to_match_response(analysis, job)


@router.post("/{job_id}/score", response_model=KeywordScoreResponse)
def score_job(
    job_id: int,
    score_in: JobMatchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = get_job_or_404(job_id, db)
    resume = get_resume_text(score_in.resume_id, current_user, db)
    job_text = f"{job.job_title} {job.description or ''}"
    score = keyword_score(resume.extracted_text or "", job_text)
    return {"job_id": job.id, **score}


@router.get("/{job_id}/matches", response_model=list[AnalysisResponse])
def list_job_matches(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_job_or_404(job_id, db)
    return (
        db.query(Analysis)
        .filter(Analysis.job_id == job_id, Analysis.user_id == current_user.id)
        .order_by(Analysis.created_at.desc())
        .all()
    )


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
    return get_job_or_404(job_id, db)
