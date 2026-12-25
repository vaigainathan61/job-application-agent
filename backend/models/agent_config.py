from sqlalchemy import JSON, Boolean, Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.sql import func

from backend.models.base import Base


class AgentConfig(Base):
    __tablename__ = "agent_configs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    enabled = Column(Boolean, default=False)
    paused = Column(Boolean, default=False)
    search_time = Column(String, default="09:00")
    daily_application_limit = Column(Integer, default=5)
    auto_apply_enabled = Column(Boolean, default=False)
    generate_documents = Column(Boolean, default=False)
    email_notifications = Column(Boolean, default=False)
    sources = Column(JSON)
    roles = Column(JSON)
    locations = Column(JSON)
    job_types = Column(JSON)
    last_run_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
