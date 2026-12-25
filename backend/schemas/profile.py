from typing import Optional

from pydantic import BaseModel, ConfigDict


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    phone: Optional[str] = None
    education: Optional[str] = None
    experience: Optional[str] = None
    skills: Optional[list[str]] = None
    links: Optional[dict] = None


class ProfileUpdate(BaseModel):
    phone: Optional[str] = None
    education: Optional[str] = None
    experience: Optional[str] = None
    skills: Optional[list[str]] = None
    links: Optional[dict] = None
