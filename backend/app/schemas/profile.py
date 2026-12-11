"""Profile schemas."""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ProfileBase(BaseModel):
    desired_roles: List[str] = Field(default_factory=list)
    skills: List[str] = Field(default_factory=list)
    graduation_year: Optional[int] = Field(default=None, ge=1990, le=2030)
    years_experience: Optional[float] = Field(default=None, ge=0, le=50)
    employment_types: List[str] = Field(default_factory=list)
    preferred_locations: List[str] = Field(default_factory=list)
    remote_ok: bool = True
    notify_email: bool = True
    notify_frequency: str = Field(default="daily", pattern="^(instant|daily|weekly)$")
    timezone: str = Field(default="UTC")
    min_match_score: int = Field(default=60, ge=0, le=100)


class ProfileCreate(ProfileBase):
    pass


class ProfileUpdate(ProfileBase):
    desired_roles: Optional[List[str]] = None
    skills: Optional[List[str]] = None
    employment_types: Optional[List[str]] = None
    preferred_locations: Optional[List[str]] = None
    resume_text: Optional[str] = None


class ProfileResponse(ProfileBase):
    model_config = ConfigDict(from_attributes=True)

    user_id: str
    resume_text: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class ResumeUploadResponse(BaseModel):
    extracted_text: str
    extracted_skills: List[str]
    message: str = "Resume processed successfully. Please review extracted skills."