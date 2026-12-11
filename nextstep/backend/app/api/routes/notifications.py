"""Notification routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.notification import NotificationResponse
from app.schemas.common import CursorPage, ErrorResponse
from app.api.deps import get_db, get_current_user_id
from app.services.notification import NotificationService

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get(
    "",
    response_model=CursorPage[NotificationResponse],
    responses={401: {"model": ErrorResponse}},
)
async def get_notifications(
    unread_only: bool = False,
    limit: int = 20,
    cursor: str | None = None,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> CursorPage[NotificationResponse]:
    """Get user's notifications."""
    notification_service = NotificationService(db)
    notifications, next_cursor = await notification_service.get_user_notifications(user_id, unread_only, limit, cursor)
    return CursorPage(items=notifications, next_cursor=next_cursor, has_more=next_cursor is not None)


@router.post(
    "/{notification_id}/read",
    response_model=NotificationResponse,
    responses={401: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def mark_notification_read(
    notification_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> NotificationResponse:
    """Mark notification as read."""
    notification_service = NotificationService(db)
    notification = await notification_service.mark_read(user_id, notification_id)
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")
    return NotificationResponse.model_validate(notification)


@router.post(
    "/read-all",
    response_model=dict,
    responses={401: {"model": ErrorResponse}},
)
async def mark_all_notifications_read(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Mark all notifications as read."""
    notification_service = NotificationService(db)
    count = await notification_service.mark_all_read(user_id)
    return {"marked_read": count}