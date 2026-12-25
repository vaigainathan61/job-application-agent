from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class JobAnalysisRequest(BaseModel):
    job_title: str
    job_description: str
    resume_id: Optional[int] = None


class AnalysisResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_title: str
    ats_score: Optional[float] = None
    result: Optional[dict] = None
    created_at: datetime
