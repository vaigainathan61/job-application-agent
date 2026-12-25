from sqlalchemy import Column, DateTime, Integer, String, Text
from sqlalchemy.sql import func

from backend.models.base import Base


class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    company_name = Column(String, index=True, nullable=False)
    job_title = Column(String, nullable=False)
    location = Column(String)
    job_url = Column(String, unique=True, nullable=False)
    salary = Column(String)
    job_type = Column(String)
    work_mode = Column(String)
    description = Column(Text)
    source = Column(String)
    posted_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
