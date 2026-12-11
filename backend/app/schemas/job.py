"""Job schemas."""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class JobBase(BaseModel):
    title: str
    title_normalized: str
    company: str
    description: str
    city: Optional[str] = None
    country: Optional[str] = None
    remote_type: str = Field(pattern="^(remote|hybrid|onsite)$")
    employment_type: str = Field(pattern="^(internship|full_time|contract|part_time)$")
    seniority: Optional[str] = None
    min_years: Optional[int] = Field(default=None, ge=0)
    max_years: Optional[int] = Field(default=None, ge=0)
    grad_year_min: Optional[int] = None
    grad_year_max: Optional[int] = None
    required_skills: List[str] = Field(default_factory=list)
    preferred_skills: List[str] = Field(default_factory=list)
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    currency: str = "USD"
    apply_url: str
    posted_at: Optional[datetime] = None


class JobResponse(JobBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    source_id: str
    external_id: str
    canonical_hash: str
    first_seen_at: datetime
    last_seen_at: datetime
    is_active: bool


class JobDetailResponse(JobResponse):
    breakdown: Optional[dict] = None
    reason: Optional[str] = None
    missing_skills: List[str] = Field(default_factory=list)
    match_score: Optional[int] = None


class JobSearchParams(BaseModel):
    q: Optional[str] = None
    location: Optional[str] = None
    remote_type: Optional[str] = None
    employment_type: Optional[str] = None
    seniority: Optional[str] = None
    min_salary: Optional[int] = None
    max_salary: Optional[int] = None
    skills: Optional[List[str]] = None
    company: Optional[str] = None
    min_match_score: Optional[int] = Field(default=None, ge=0, le=100)
    limit: int = Field(default=20, ge=1, le=100)
    cursor: Optional[str] = None