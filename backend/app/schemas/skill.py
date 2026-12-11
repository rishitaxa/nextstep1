"""Skill schemas."""
from __future__ import annotations

from typing import List

from pydantic import BaseModel, ConfigDict


class SkillResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    aliases: List[str]


class SkillSearchResponse(BaseModel):
    skills: List[SkillResponse]