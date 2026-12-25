from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class ResumeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    original_filename: str
    file_type: str
    extracted_text: Optional[str] = None
    created_at: datetime
