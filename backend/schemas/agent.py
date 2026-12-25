from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class AgentConfigResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    enabled: bool
    paused: bool
    search_time: str
    daily_application_limit: int
    auto_apply_enabled: bool
    generate_documents: bool
    email_notifications: bool
    sources: Optional[list[str]] = None
    roles: Optional[list[str]] = None
    locations: Optional[list[str]] = None
    job_types: Optional[list[str]] = None
    last_run_at: Optional[datetime] = None


class AgentConfigUpdate(BaseModel):
    enabled: Optional[bool] = None
    paused: Optional[bool] = None
    search_time: Optional[str] = None
    daily_application_limit: Optional[int] = None
    auto_apply_enabled: Optional[bool] = None
    generate_documents: Optional[bool] = None
    email_notifications: Optional[bool] = None
    sources: Optional[list[str]] = None
    roles: Optional[list[str]] = None
    locations: Optional[list[str]] = None
    job_types: Optional[list[str]] = None
