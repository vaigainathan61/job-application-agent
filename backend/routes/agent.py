from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database.session import get_db
from backend.models.agent_config import AgentConfig
from backend.models.user import User
from backend.schemas.agent import AgentConfigResponse, AgentConfigUpdate
from backend.services.scheduler import (
    add_daily_search_job,
    get_next_run,
    remove_daily_search_job,
)
from backend.utils.deps import get_current_user

router = APIRouter()


def get_or_create_config(db: Session, user_id: int) -> AgentConfig:
    config = db.query(AgentConfig).filter(AgentConfig.user_id == user_id).first()
    if config is None:
        config = AgentConfig(user_id=user_id, sources=["remotive"])
        db.add(config)
        db.commit()
        db.refresh(config)
    return config


@router.get("/settings", response_model=AgentConfigResponse)
def get_settings(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    return get_or_create_config(db, current_user.id)


@router.patch("/settings", response_model=AgentConfigResponse)
def update_settings(
    update: AgentConfigUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    config = get_or_create_config(db, current_user.id)
    for field, value in update.model_dump(exclude_unset=True).items():
        setattr(config, field, value)
    db.commit()
    db.refresh(config)
    if config.enabled and not config.paused:
        add_daily_search_job(config)
    else:
        remove_daily_search_job(current_user.id)
    return config


@router.post("/start", response_model=AgentConfigResponse)
def start_agent(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    config = get_or_create_config(db, current_user.id)
    config.enabled = True
    config.paused = False
    db.commit()
    db.refresh(config)
    add_daily_search_job(config)
    return config


@router.post("/pause", response_model=AgentConfigResponse)
def pause_agent(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    config = get_or_create_config(db, current_user.id)
    config.paused = True
    db.commit()
    db.refresh(config)
    return config


@router.post("/stop", response_model=AgentConfigResponse)
def stop_agent(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    config = get_or_create_config(db, current_user.id)
    config.enabled = False
    config.paused = False
    db.commit()
    db.refresh(config)
    remove_daily_search_job(current_user.id)
    return config


@router.post("/search")
def manual_search(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    from backend.services.daily_agent import run_daily_agent

    config = get_or_create_config(db, current_user.id)
    report = run_daily_agent(db, config)
    config.last_run_at = datetime.now(timezone.utc)
    db.commit()
    return report


@router.get("/status")
def agent_status(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    config = get_or_create_config(db, current_user.id)
    next_run = get_next_run(current_user.id)
    return {
        "enabled": config.enabled,
        "paused": config.paused,
        "last_run_at": config.last_run_at,
        "next_run_at": next_run.isoformat() if next_run else None,
    }
