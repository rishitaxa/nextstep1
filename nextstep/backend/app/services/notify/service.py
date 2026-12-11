"""Notification delivery service."""
from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.logging import get_logger
from app.core.redis import get_redis_client, rate_limit_check
from app.models.job import Job
from app.models.match import Match
from app.models.notification import Notification
from app.models.profile import Profile
from app.models.user import User
from app.services.email import EmailService


settings = get_settings()
logger = get_logger(__name__)


class NotifyService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.email_service = EmailService()
        self.redis = get_redis_client()

    async def send_instant_alerts(self) -> int:
        """Send instant email alerts (batched, max 1 per hour per user)."""
        # Find users with instant frequency and unsent notifications
        result = await self.db.execute(
            select(User, Profile)
            .join(Profile, User.id == Profile.user_id)
            .where(
                User.email_verified == True,
                Profile.notify_email == True,
                Profile.notify_frequency == "instant",
            )
        )
        users = result.all()

        sent_count = 0
        for user, profile in users:
            # Check rate limit (max 1 per hour)
            allowed, _ = await rate_limit_check(f"ratelimit:email:instant:{user.id}", 1, 3600)
            if not allowed:
                continue

            # Get unsent instant notifications
            notif_result = await self.db.execute(
                select(Notification, Job, Match)
                .join(Job, Notification.job_id == Job.id)
                .join(Match, (Match.user_id == Notification.user_id) & (Match.job_id == Notification.job_id))
                .where(
                    Notification.user_id == user.id,
                    Notification.channel == "email",
                    Notification.status == "pending",
                    Match.score >= profile.min_match_score,
                )
                .order_by(Match.score.desc())
                .limit(5)
            )
            notifications = notif_result.all()

            if not notifications:
                continue

            # Prepare job data
            jobs_data = []
            for notif, job, match in notifications:
                jobs_data.append({
                    "title": job.title,
                    "company": job.company,
                    "city": job.city,
                    "country": job.country,
                    "employment_type": job.employment_type,
                    "apply_url": job.apply_url,
                    "match_score": match.score,
                    "reason": match.reason,
                    "missing_skills": match.missing_skills,
                })

                # Mark as sent
                notif.status = "sent"
                notif.sent_at = datetime.now(timezone.utc)

            # Generate unsubscribe token
            unsubscribe_token = await self._get_unsubscribe_token(user.id)

            # Send email
            await self.email_service.send_job_alert_email(
                user.email,
                jobs_data,
                "instant",
                unsubscribe_token,
            )

            sent_count += 1

        await self.db.flush()
        return sent_count

    async def send_daily_digest(self) -> int:
        """Send daily digest emails at 8 AM user timezone."""
        # This is called by Celery beat at 8 AM UTC
        # In production, we'd query users by timezone
        result = await self.db.execute(
            select(User, Profile)
            .join(Profile, User.id == Profile.user_id)
            .where(
                User.email_verified == True,
                Profile.notify_email == True,
                Profile.notify_frequency == "daily",
            )
        )
        users = result.all()

        sent_count = 0
        for user, profile in users:
            # Get unsent daily notifications from last 24 hours
            since = datetime.now(timezone.utc) - timedelta(hours=24)
            notif_result = await self.db.execute(
                select(Notification, Job, Match)
                .join(Job, Notification.job_id == Job.id)
                .join(Match, (Match.user_id == Notification.user_id) & (Match.job_id == Notification.job_id))
                .where(
                    Notification.user_id == user.id,
                    Notification.channel == "email",
                    Notification.status == "pending",
                    Notification.created_at >= since,
                    Match.score >= profile.min_match_score,
                )
                .order_by(Match.score.desc())
                .limit(10)
            )
            notifications = notif_result.all()

            if not notifications:
                continue

            jobs_data = []
            for notif, job, match in notifications:
                jobs_data.append({
                    "title": job.title,
                    "company": job.company,
                    "city": job.city,
                    "country": job.country,
                    "employment_type": job.employment_type,
                    "apply_url": job.apply_url,
                    "match_score": match.score,
                    "reason": match.reason,
                    "missing_skills": match.missing_skills,
                })
                notif.status = "sent"
                notif.sent_at = datetime.now(timezone.utc)

            unsubscribe_token = await self._get_unsubscribe_token(user.id)
            await self.email_service.send_job_alert_email(user.email, jobs_data, "daily", unsubscribe_token)
            sent_count += 1

        await self.db.flush()
        return sent_count

    async def send_weekly_digest(self) -> int:
        """Send weekly digest emails on Monday 8 AM."""
        result = await self.db.execute(
            select(User, Profile)
            .join(Profile, User.id == Profile.user_id)
            .where(
                User.email_verified == True,
                Profile.notify_email == True,
                Profile.notify_frequency == "weekly",
            )
        )
        users = result.all()

        sent_count = 0
        for user, profile in users:
            # Get unsent weekly notifications from last 7 days
            since = datetime.now(timezone.utc) - timedelta(days=7)
            notif_result = await self.db.execute(
                select(Notification, Job, Match)
                .join(Job, Notification.job_id == Job.id)
                .join(Match, (Match.user_id == Notification.user_id) & (Match.job_id == Notification.job_id))
                .where(
                    Notification.user_id == user.id,
                    Notification.channel == "email",
                    Notification.status == "pending",
                    Notification.created_at >= since,
                    Match.score >= profile.min_match_score,
                )
                .order_by(Match.score.desc())
                .limit(15)
            )
            notifications = notif_result.all()

            if not notifications:
                continue

            jobs_data = []
            for notif, job, match in notifications:
                jobs_data.append({
                    "title": job.title,
                    "company": job.company,
                    "city": job.city,
                    "country": job.country,
                    "employment_type": job.employment_type,
                    "apply_url": job.apply_url,
                    "match_score": match.score,
                    "reason": match.reason,
                    "missing_skills": match.missing_skills,
                })
                notif.status = "sent"
                notif.sent_at = datetime.now(timezone.utc)

            unsubscribe_token = await self._get_unsubscribe_token(user.id)
            await self.email_service.send_job_alert_email(user.email, jobs_data, "weekly", unsubscribe_token)
            sent_count += 1

        await self.db.flush()
        return sent_count

    async def create_notifications_for_match(self, user_id: str, job_id: str, match_score: int) -> None:
        """Create pending notifications for a new match."""
        # Check if notification already exists
        existing = await self.db.execute(
            select(Notification).where(
                Notification.user_id == user_id,
                Notification.job_id == job_id,
            )
        )
        if existing.scalar_one_or_none():
            return

        # Create in-app notification
        in_app = Notification(
            user_id=user_id,
            job_id=job_id,
            channel="in_app",
            status="unread",
        )
        self.db.add(in_app)

        # Create email notification (pending)
        email_notif = Notification(
            user_id=user_id,
            job_id=job_id,
            channel="email",
            status="pending",
        )
        self.db.add(email_notif)

        await self.db.flush()

    async def _get_unsubscribe_token(self, user_id: str) -> str:
        """Get or create unsubscribe token for user."""
        key = f"unsubscribe:{user_id}"
        token = await self.redis.get(key)
        if not token:
            token = secrets.token_urlsafe(32)
            await self.redis.setex(key, 60 * 60 * 24 * 365, token)  # 1 year
        return token

    async def verify_unsubscribe_token(self, token: str) -> Optional[str]:
        """Verify unsubscribe token and return user_id."""
        # Scan for token (in production, use a proper index)
        # This is simplified - in production, store token -> user_id mapping
        return None  # Placeholder

    async def cleanup_old_notifications(self, days: int = 30) -> int:
        """Delete old notifications."""
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        result = await self.db.execute(
            select(Notification).where(Notification.created_at < cutoff)
        )
        notifications = result.scalars().all()
        count = len(notifications)
        for n in notifications:
            await self.db.delete(n)
        await self.db.flush()
        return count