from datetime import datetime, timezone
from pathlib import Path

from backend.automation.application_agent import submit_application
from backend.config.config import settings
from backend.models.agent_config import AgentConfig
from backend.models.application import Application
from backend.models.job import Job
from backend.models.profile import UserProfile
from backend.models.resume import Resume
from backend.models.user import User
from backend.services.application_fill import build_profile_payload, resolve_document_paths
from backend.services.ats_scorer import keyword_score
from backend.services.email_service import (
    EmailError,
    notify_application_submitted,
    send_daily_report,
)
from backend.services.job_sources import JobSourceError, get_source

MATCH_THRESHOLD = 60.0


def run_daily_agent(db, config: AgentConfig) -> dict:
    user = db.query(User).filter(User.id == config.user_id).first()
    report = {
        "jobs_saved": 0,
        "jobs_queued": 0,
        "applications_submitted": 0,
        "errors": [],
    }
    resume = (
        db.query(Resume)
        .filter(Resume.user_id == config.user_id)
        .order_by(Resume.created_at.desc())
        .first()
    )
    for source_name in config.sources or ["remotive"]:
        try:
            source = get_source(source_name)
            role = config.roles[0] if config.roles else None
            items = source.fetch(role, 20)
        except (JobSourceError, ValueError) as exc:
            report["errors"].append(str(exc))
            continue
        for item in items:
            if not item.get("job_url"):
                continue
            existing_job = db.query(Job).filter(Job.job_url == item["job_url"]).first()
            if existing_job:
                continue
            job = Job(**item)
            db.add(job)
            db.flush()
            report["jobs_saved"] += 1
            if resume is None:
                continue
            score = keyword_score(
                resume.extracted_text or "",
                f"{job.job_title} {job.description or ''}",
            )["score"]
            if score < MATCH_THRESHOLD:
                continue
            existing_application = (
                db.query(Application)
                .filter(
                    Application.user_id == config.user_id,
                    Application.job_id == job.id,
                )
                .first()
            )
            if existing_application is None:
                db.add(
                    Application(
                        user_id=config.user_id,
                        job_id=job.id,
                        status="Saved",
                        ats_score=score,
                        notes="Queued by daily agent",
                    )
                )
                report["jobs_queued"] += 1
    db.commit()
    if config.auto_apply_enabled and user:
        apply_approved_applications(db, config, user, report)
    if config.email_notifications and user and user.email:
        try:
            send_daily_report(user.email, report)
        except EmailError as exc:
            report["errors"].append(str(exc))
    return report


def apply_approved_applications(db, config: AgentConfig, user: User, report: dict) -> None:
    today_start = datetime.now(timezone.utc).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    applied_today = (
        db.query(Application)
        .filter(
            Application.user_id == config.user_id,
            Application.applied_at >= today_start,
        )
        .count()
    )
    profile = (
        db.query(UserProfile).filter(UserProfile.user_id == config.user_id).first()
    )
    if profile is None:
        return
    approved = (
        db.query(Application)
        .filter(
            Application.user_id == config.user_id,
            Application.status == "Ready to Apply",
        )
        .all()
    )
    artifacts_dir = Path(settings.artifacts_dir)
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    for application in approved:
        if applied_today >= config.daily_application_limit:
            break
        job = db.query(Job).filter(Job.id == application.job_id).first()
        if job is None:
            continue
        resume_path, cover_path = resolve_document_paths(
            application, config.user_id, db
        )
        screenshot = artifacts_dir / f"auto_submit_{application.id}.png"
        try:
            result = submit_application(
                job.job_url,
                build_profile_payload(user, profile),
                resume_path,
                cover_path,
                str(screenshot),
            )
        except Exception as exc:
            report["errors"].append(str(exc))
            continue
        if result["submitted"]:
            application.status = "Applied"
            application.applied_at = datetime.now(timezone.utc)
            application.notes = result.get("confirmation") or "Application submitted"
            applied_today += 1
            report["applications_submitted"] += 1
            if config.email_notifications and user.email:
                try:
                    notify_application_submitted(
                        user.email, job.job_title, job.company_name
                    )
                except EmailError:
                    pass
        else:
            application.notes = "; ".join(result["blockers"])
    db.commit()
