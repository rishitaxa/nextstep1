"""Notification service."""
from __future__ import annotations

import json
from typing import List, Optional, Tuple

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.notification import Notification
from app.models.job import Job
from app.schemas.notification import NotificationResponse
from app.schemas.job import JobResponse


class NotificationService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user_notifications(
        self,
        user_id: str,
        unread_only: bool = False,
        limit: int = 20,
        cursor: Optional[str] = None,
    ) -> Tuple[List[NotificationResponse], Optional[str]]:
        """Get user's notifications."""
        query = select(Notification, Job).join(Job, Notification.job_id == Job.id).where(
            Notification.user_id == user_id,
        )

        if unread_only:
            query = query.where(Notification.status == "unread")

        query = query.order_by(Notification.created_at.desc())

        if cursor:
            try:
                cursor_data = json.loads(cursor)
                cursor_created = cursor_data.get("created_at")
                cursor_id = cursor_data.get("id")
                if cursor_created and cursor_id:
                    query = query.where(
                        (Notification.created_at < cursor_created) |
                        ((Notification.created_at == cursor_created) & (Notification.id < cursor_id))
                    )
            except Exception:
                pass

        query = query.limit(limit + 1)
        result = await self.db.execute(query)
        rows = result.all()

        has_more = len(rows) > limit
        if has_more:
            rows = rows[:limit]

        notifications = []
        for notif, job in rows:
            resp = NotificationResponse.model_validate(notif)
            resp.job = JobResponse.model_validate(job)
            notifications.append(resp)

        next_cursor = None
        if has_more and rows:
            last_notif, _ = rows[-1]
            next_cursor = json.dumps({
                "created_at": last_notif.created_at.isoformat(),
                "id": str(last_notif.id),
            })

        return notifications, next_cursor

    async def mark_read(self, user_id: str, notification_id: str) -> Optional[Notification]:
        """Mark notification as read."""
        result = await self.db.execute(
            select(Notification).where(
                Notification.user_id == user_id,
                Notification.id == notification_id,
            )
        )
        notification = result.scalar_one_or_none()
        if notification:
            notification.status = "read"
            await self.db.flush()
        return notification

    async def mark_all_read(self, user_id: str) -> int:
        """Mark all user notifications as read."""
        result = await self.db.execute(
            update(Notification)
            .where(Notification.user_id == user_id, Notification.status == "unread")
            .values(status="read")
        )
        return result.rowcount