"""Skill service."""
from __future__ import annotations

from typing import List

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.skill import Skill


class SkillService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def search_skills(self, query: str, limit: int = 10) -> List[Skill]:
        """Search skills by name or alias."""
        q = f"%{query.lower()}%"
        result = await self.db.execute(
            select(Skill).where(
                (Skill.name.ilike(q)) |
                (Skill.aliases.any(q))
            ).limit(limit)
        )
        return list(result.scalars().all())

    async def get_popular_skills(self, limit: int = 50) -> List[Skill]:
        """Get most popular skills (by usage in jobs/profiles)."""
        # For now, just return first N skills alphabetically
        result = await self.db.execute(select(Skill).order_by(Skill.name).limit(limit))
        return list(result.scalars().all())

    async def get_or_create_skills(self, skill_names: List[str]) -> List[Skill]:
        """Get or create skills by name."""
        skills = []
        for name in skill_names:
            result = await self.db.execute(select(Skill).where(Skill.name == name))
            skill = result.scalar_one_or_none()
            if not skill:
                skill = Skill(name=name, aliases=[])
                self.db.add(skill)
                await self.db.flush()
            skills.append(skill)
        return skills