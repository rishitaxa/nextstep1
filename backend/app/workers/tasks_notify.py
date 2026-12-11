"""Notification Celery tasks."""
from __future__ = annotations

import logging
from celery import shared_task

from app.core.db import async_session_maker
from app.core.logging import get_logger
from app.services.notify.service import NotifyService
from app.workers.celery_app import celery_app


logger = get_logger(__name__)


def _run_async(coro):
    """Run async function in Celery task."""
    import asyncio
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)


@shared_task(bind=True, acks_late=True)
def send_instant_alerts(self):
    """Send instant email alerts (batched, max 1 per hour per user)."""
    _run_async(_send_instant_alerts())


async def _send_instant_alerts():
    async with async_session_maker() as db:
        notify_service = NotifyService(db)
        count = await notify_service.send_instant_alerts()
        logger.info("Instant alerts sent", count=count)


@shared_task(bind=True, acks_late=True)
def send_daily_digest(self):
    """Send daily digest emails."""
    _run_async(_send_daily_digest())


async def _send_daily_digest():
    async with async_session_maker() as db:
        notify_service = NotifyService(db)
        count = await notify_service.send_daily_digest()
        logger.info("Daily digests sent", count=count)


@shared_task(bind=True, acks_late=True)
def send_weekly_digest(self):
    """Send weekly digest emails."""
    _run_async(_send_weekly_digest())


async def _send_weekly_digest():
    async with async_session_maker() as db:
        notify_service = NotifyService(db)
        count = await notify_service.send_weekly_digest()
        logger.info("Weekly digests sent", count=count)


@shared_task(bind=True, acks_late=True)
def cleanup_old_notifications(self):
    """Clean up old notifications."""
    _run_async(_cleanup_old_notifications())


async def _cleanup_old_notifications():
    async with async_session_maker() as db:
        notify_service = NotifyService(db)
        count = await notify_service.cleanup_old_notifications(30)
        logger.info("Old notifications cleaned up", count=count)