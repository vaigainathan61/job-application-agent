from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    company_name: str
    job_title: str
    location: Optional[str] = None
    job_url: str
    salary: Optional[str] = None
    job_type: Optional[str] = None
    work_mode: Optional[str] = None
    source: Optional[str] = None
    created_at: datetime


class JobSearchRequest(BaseModel):
    source: str = "remotive"
    role: Optional[str] = None
    location: Optional[str] = None
    job_type: Optional[str] = None
    limit: int = 10


class JobImportRequest(BaseModel):
    url: str
    description_text: str
