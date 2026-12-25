from datetime import datetime, timezone

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from backend.config.config import settings
from backend.database.session import SessionLocal
from backend.models.agent_config import AgentConfig

scheduler = BackgroundScheduler()
_started = False


def parse_search_time(value: str) -> tuple[int, int]:
    hour, minute = value.split(":")
    return int(hour), int(minute)


def add_daily_search_job(config: AgentConfig) -> None:
    if not _started:
        return
    job_id = f"daily-search-{config.user_id}"
    hour, minute = parse_search_time(config.search_time)
    trigger = CronTrigger(hour=hour, minute=minute, timezone="UTC")
    if scheduler.get_job(job_id):
        scheduler.reschedule_job(job_id, trigger=trigger)
    else:
        scheduler.add_job(
            run_daily_search,
            trigger=trigger,
            args=[config.user_id],
            id=job_id,
            replace_existing=True,
        )


def remove_daily_search_job(user_id: int) -> None:
    if not _started:
        return
    job_id = f"daily-search-{user_id}"
    if scheduler.get_job(job_id):
        scheduler.remove_job(job_id)


def get_next_run(user_id: int):
    if not _started:
        return None
    job = scheduler.get_job(f"daily-search-{user_id}")
    return job.next_run_time if job else None


def start_scheduler() -> None:
    global _started
    if not settings.scheduler_enabled or _started:
        return
    scheduler.start()
    _started = True
    with SessionLocal() as db:
        configs = db.query(AgentConfig).filter(AgentConfig.enabled.is_(True)).all()
        for config in configs:
            add_daily_search_job(config)


def run_daily_search(user_id: int) -> dict:
    from backend.services.daily_agent import run_daily_agent

    with SessionLocal() as db:
        config = (
            db.query(AgentConfig).filter(AgentConfig.user_id == user_id).first()
        )
        if config is None or not config.enabled or config.paused:
            return {"status": "skipped", "reason": "agent disabled or paused"}
        report = run_daily_agent(db, config)
        config.last_run_at = datetime.now(timezone.utc)
        db.commit()
        return report
