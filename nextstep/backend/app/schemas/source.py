"""Source schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Dict, List, Optional, Any

from pydantic import BaseModel, ConfigDict, Field


class SourceBase(BaseModel):
    connector_class: str
    company_name: Optional[str] = None
    config: Dict[str, Any] = Field(default_factory=dict)
    enabled: bool = True
    legal_basis: str = Field(pattern="^(public_api|tos_permitted|partner_agreement)$")


class SourceCreate(SourceBase):
    pass


class SourceUpdate(BaseModel):
    connector_class: Optional[str] = None
    company_name: Optional[str] = None
    config: Optional[Dict[str, Any]] = None
    enabled: Optional[bool] = None
    legal_basis: Optional[str] = Field(default=None, pattern="^(public_api|tos_permitted|partner_agreement)$")


class SourceResponse(SourceBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    last_run_at: Optional[datetime] = None
    last_status: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class SourceListResponse(BaseModel):
    sources: List[SourceResponse]