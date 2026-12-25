import json
from typing import Optional

from sqlalchemy.orm import Session

from backend.models.application import Application
from backend.models.document import CoverLetter, TailoredResume
from backend.models.profile import UserProfile
from backend.models.resume import Resume
from backend.models.user import User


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
