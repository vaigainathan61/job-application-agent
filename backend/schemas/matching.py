from typing import Optional

from pydantic import BaseModel


class JobMatchRequest(BaseModel):
    resume_id: Optional[int] = None


class JobMatchAllRequest(JobMatchRequest):
    only_unmatched: bool = True


class JobMatchResponse(BaseModel):
    analysis_id: int
    job_id: int
    job_title: str
    company_name: str
    ats_score: Optional[float] = None
    result: Optional[dict] = None


class KeywordScoreResponse(BaseModel):
    job_id: int
    score: float
    matched_keywords: list[str]
    missing_keywords: list[str]
