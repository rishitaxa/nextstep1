"""Match schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Dict, List, Optional, Any

from pydantic import BaseModel, ConfigDict


class MatchBase(BaseModel):
    score: int
    breakdown: Dict[str, Any] = {}
    reason: Optional[str] = None
    missing_skills: List[str] = []


class MatchResponse(MatchBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    job_id: str
    created_at: datetime
    job: Optional["JobResponse"] = None


class MatchDetailResponse(MatchResponse):
    job: "JobDetailResponse"


# Forward reference resolution
from app.schemas.job import JobResponse, JobDetailResponse

MatchResponse.model_rebuild()
MatchDetailResponse.model_rebuild()