from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class TailoredResumeRequest(BaseModel):
    job_id: int
    resume_id: Optional[int] = None


class TailoredResumeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: Optional[int] = None
    resume_id: Optional[int] = None
    content: str
    pdf_path: str
    docx_path: str
    created_at: datetime


class CoverLetterRequest(BaseModel):
    job_id: int
    resume_id: Optional[int] = None


class CoverLetterResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: Optional[int] = None
    resume_id: Optional[int] = None
    content: str
    pdf_path: str
    created_at: datetime
