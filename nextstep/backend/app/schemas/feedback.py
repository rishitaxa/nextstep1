"""Feedback schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class FeedbackRequest(BaseModel):
    action: str = Field(pattern="^(saved|hidden|applied|clicked)$")


class FeedbackResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    job_id: str
    action: str
    created_at: datetime