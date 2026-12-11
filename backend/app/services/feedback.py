"""Feedback service."""
from __future__ import annotations

from typing import List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.feedback import Feedback


class FeedbackService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_feedback(self, user_id: str, job_id: str, action: str) -> Feedback | None:
        """Create or update feedback."""
        # Check if job exists
        from app.models.job import Job
        job_result = await self.db.execute(select(Job).where(Job.id == job_id))
        job = job_result.scalar_one_or_none()
        if not job:
            return None

        # Check for existing feedback
        existing_result = await self.db.execute(
            select(Feedback).where(Feedback.user_id == user_id, Feedback.job_id == job_id)
        )
        existing = existing_result.scalar_one_or_none()

        if existing:
            existing.action = action
            await self.db.flush()
            return existing

        feedback = Feedback(
            user_id=user_id,
            job_id=job_id,
            action=action,
        )
        self.db.add(feedback)
        await self.db.flush()
        return feedback

    async def get_user_feedback(self, user_id: str, action: str) -> List[Feedback]:
        """Get user's feedback for a specific action."""
        result = await self.db.execute(
            select(Feedback).where(Feedback.user_id == user_id, Feedback.action == action)
        )
        return list(result.scalars().all())