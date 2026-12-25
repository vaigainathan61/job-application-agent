from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.database.session import get_db
from backend.models.analysis import Analysis
from backend.models.resume import Resume
from backend.models.user import User
from backend.routes.resumes import get_owned_resume
from backend.schemas.analysis import AnalysisResponse, JobAnalysisRequest
from backend.services.ai import AIError
from backend.services.resume_analyzer import (
    analyze_resume_against_job,
    parse_resume_profile,
)
from backend.utils.deps import get_current_user

router = APIRouter()


def get_resume_text(resume_id: int, current_user: User, db: Session) -> Resume:
    if resume_id is not None:
        return get_owned_resume(resume_id, current_user.id, db)
    resume = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.created_at.desc())
        .first()
    )
    if resume is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Upload a resume first or provide resume_id",
        )
    return resume


@router.post("/parse-resume/{resume_id}")
def parse_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = get_owned_resume(resume_id, current_user.id, db)
    try:
        profile = parse_resume_profile(resume.extracted_text or "")
    except AIError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)
        )
    resume.parsed_data = profile
    db.commit()
    return {"resume_id": resume.id, "profile": profile}


@router.post(
    "/analyze",
    response_model=AnalysisResponse,
    status_code=status.HTTP_201_CREATED,
)
def analyze_job(
    job_in: JobAnalysisRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = get_resume_text(job_in.resume_id, current_user, db)
    try:
        result = analyze_resume_against_job(
            resume.extracted_text or "", job_in.job_title, job_in.job_description
        )
    except AIError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)
        )
    analysis = Analysis(
        user_id=current_user.id,
        resume_id=resume.id,
        job_title=job_in.job_title,
        job_description=job_in.job_description,
        ats_score=result.get("ats_score"),
        result=result,
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    return analysis


@router.get("/analyses", response_model=list[AnalysisResponse])
def list_analyses(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    return (
        db.query(Analysis)
        .filter(Analysis.user_id == current_user.id)
        .order_by(Analysis.created_at.desc())
        .all()
    )
