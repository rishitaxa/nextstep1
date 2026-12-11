"""Profile service."""
from __future__ import annotations

import uuid
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.profile import Profile
from app.schemas.profile import ProfileUpdate


class ProfileService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_profile(self, user_id: str) -> Optional[Profile]:
        """Get user profile."""
        result = await self.db.execute(select(Profile).where(Profile.user_id == uuid.UUID(user_id)))
        return result.scalar_one_or_none()

    async def update_profile(self, user_id: str, data: ProfileUpdate) -> Optional[Profile]:
        """Update user profile."""
        profile = await self.get_profile(user_id)
        if not profile:
            return None

        update_data = data.model_dump(exclude_unset=True, exclude={"resume_text"})

        for field, value in update_data.items():
            setattr(profile, field, value)

        await self.db.flush()
        return profile

    async def update_resume_text(self, user_id: str, text: str, skills: List[str]) -> Optional[Profile]:
        """Update resume text and extracted skills."""
        profile = await self.get_profile(user_id)
        if not profile:
            return None

        profile.resume_text = text
        # Merge skills with existing
        existing_skills = set(profile.skills)
        new_skills = set(skills)
        profile.skills = list(existing_skills | new_skills)

        await self.db.flush()
        return profile