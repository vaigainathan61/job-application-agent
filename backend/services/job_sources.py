from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Optional

import httpx


class JobSourceError(Exception):
    pass


def parse_date(value) -> Optional[datetime]:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value, tz=timezone.utc)
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


class JobSource(ABC):
    name: str

    @abstractmethod
    def fetch(self, role: Optional[str], limit: int) -> list[dict]:
        pass


class RemotiveSource(JobSource):
    name = "remotive"
    API_URL = "https://remotive.com/api/remote-jobs"

    def fetch(self, role: Optional[str], limit: int) -> list[dict]:
        params = {"limit": limit}
        if role:
            params["search"] = role
        try:
            with httpx.Client(timeout=30) as client:
                response = client.get(self.API_URL, params=params)
                response.raise_for_status()
            jobs = response.json().get("jobs", [])
        except (httpx.HTTPError, ValueError) as exc:
            raise JobSourceError(f"Remotive request failed: {exc}")
        return [normalize_remote_job(job) for job in jobs]


class ArbeitnowSource(JobSource):
    name = "arbeitnow"
    API_URL = "https://www.arbeitnow.com/api/job-board-api"

    def fetch(self, role: Optional[str], limit: int) -> list[dict]:
        params = {"page": 1}
        if role:
            params["search"] = role
        try:
            with httpx.Client(timeout=30) as client:
                response = client.get(self.API_URL, params=params)
                response.raise_for_status()
            jobs = response.json().get("data", [])[:limit]
        except (httpx.HTTPError, ValueError) as exc:
            raise JobSourceError(f"Arbeitnow request failed: {exc}")
        return [normalize_arbeitnow_job(job) for job in jobs]


def normalize_remote_job(job: dict) -> dict:
    return {
        "company_name": job.get("company_name") or "Unknown",
        "job_title": job.get("title") or "Unknown",
        "location": job.get("candidate_required_location"),
        "job_url": job.get("url"),
        "salary": None,
        "job_type": job.get("job_type"),
        "work_mode": "Remote",
        "description": job.get("description"),
        "source": RemotiveSource.name,
        "posted_at": parse_date(job.get("publication_date")),
    }


def normalize_arbeitnow_job(job: dict) -> dict:
    job_types = job.get("job_types") or []
    return {
        "company_name": job.get("company_name") or "Unknown",
        "job_title": job.get("title") or "Unknown",
        "location": job.get("location"),
        "job_url": job.get("url"),
        "salary": None,
        "job_type": ", ".join(job_types) if job_types else None,
        "work_mode": "Remote" if job.get("remote") else None,
        "description": job.get("description"),
        "source": ArbeitnowSource.name,
        "posted_at": parse_date(job.get("created_at")),
    }


SOURCES = {
    RemotiveSource.name: RemotiveSource,
    ArbeitnowSource.name: ArbeitnowSource,
}


def get_source(name: str) -> JobSource:
    source_class = SOURCES.get(name)
    if source_class is None:
        raise ValueError(f"Unknown job source: {name}. Available: {sorted(SOURCES)}")
    return source_class()


def matches_filters(
    item: dict, role: Optional[str], location: Optional[str], job_type: Optional[str]
) -> bool:
    if role:
        haystack = f"{item.get('job_title') or ''} {item.get('description') or ''}".lower()
        if role.lower() not in haystack:
            return False
    if location:
        if location.lower() not in (item.get("location") or "").lower():
            return False
    if job_type:
        if job_type.lower() not in (item.get("job_type") or "").lower():
            return False
    return True
