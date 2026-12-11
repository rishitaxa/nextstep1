"""Notification schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    job_id: str
    channel: str
    status: str
    sent_at: Optional[datetime] = None
    created_at: datetime
    job: Optional["JobResponse"] = None


# Forward reference
from app.schemas.job import JobResponse

NotificationResponse.model_rebuild()