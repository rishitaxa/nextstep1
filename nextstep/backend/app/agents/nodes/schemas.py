"""Pydantic schemas for agent structured outputs."""
from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field, HttpUrl


class JobSchema(BaseModel):
    """Schema for job understanding agent output."""
    title: str
    company: str
    description: str
    city: Optional[str] = None
    country: str = "US"
    remote_type: str = Field(pattern="^(remote|hybrid|onsite)$")
    employment_type: str = Field(pattern="^(internship|full_time|contract|part_time)$")
    seniority: Optional[str] = Field(default=None, pattern="^(intern|junior|mid|senior|lead|principal|staff)$")
    min_years: Optional[int] = Field(default=None, ge=0)
    max_years: Optional[int] = Field(default=None, ge=0)
    grad_year_min: Optional[int] = Field(default=None, ge=1990)
    grad_year_max: Optional[int] = Field(default=None, le=2030)
    required_skills: List[str] = Field(default_factory=list)
    preferred_skills: List[str] = Field(default_factory=list)
    salary_min: Optional[int] = Field(default=None, ge=0)
    salary_max: Optional[int] = Field(default=None, ge=0)
    currency: str = "USD"
    apply_url: HttpUrl
    posted_at: Optional[str] = None  # ISO 8601


class CandidateProfileSchema(BaseModel):
    """Schema for candidate understanding agent output."""
    desired_roles: List[str] = Field(default_factory=list)
    skills: List[str] = Field(default_factory=list)
    graduation_year: Optional[int] = Field(default=None, ge=1990, le=2030)
    years_experience: Optional[float] = Field(default=None, ge=0, le=50)
    employment_types: List[str] = Field(default_factory=list)
    preferred_locations: List[str] = Field(default_factory=list)
    remote_ok: bool = True
    min_match_score: int = Field(default=60, ge=0, le=100)


class MatchExplanationSchema(BaseModel):
    """Schema for match explanation agent output."""
    reason: str = Field(..., min_length=10, max_length=500)