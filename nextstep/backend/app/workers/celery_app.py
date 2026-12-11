"""Celery application configuration."""
from __future__ = annotations

from celery import Celery
from celery.schedules import crontab

from app.core.config import get_settings


settings = get_settings()

celery_app = Celery("nextstep")

celery_app.conf.update(
    broker_url=settings.redis_url,
    result_backend=settings.redis_url,
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,
    worker_prefetch_multiplier=4,
    worker_max_tasks_per_child=100,
    beat_schedule={
        "ingest-all-sources": {
            "task": "app.workers.tasks_ingest.ingest_all_sources",
            "schedule": 30 * 60,  # Every 30 minutes
        },
        "mark-stale-jobs-inactive": {
            "task": "app.workers.tasks_ingest.mark_stale_jobs_inactive",
            "schedule": crontab(hour=3, minute=0),  # Daily at 3 AM UTC
        },
        "match-new-jobs": {
            "task": "app.workers.tasks_match.match_all_users",
            "schedule": 35 * 60,  # Every 35 minutes (after ingest)
        },
        "send-instant-alerts": {
            "task": "app.workers.tasks_notify.send_instant_alerts",
            "schedule": 5 * 60,  # Every 5 minutes
        },
        "send-daily-digest": {
            "task": "app.workers.tasks_notify.send_daily_digest",
            "schedule": crontab(hour=8, minute=0),  # Daily at 8 AM UTC
        },
        "send-weekly-digest": {
            "task": "app.workers.tasks_notify.send_weekly_digest",
            "schedule": crontab(hour=8, minute=0, day_of_week=1),  # Monday 8 AM UTC
        },
        "cleanup-old-notifications": {
            "task": "app.workers.tasks_notify.cleanup_old_notifications",
            "schedule": crontab(hour=4, minute=0, day_of_week=0),  # Weekly Sunday 4 AM
        },
    },
)

# Auto-discover tasks
celery_app.autodiscover_tasks([
    "app.workers.tasks_ingest",
    "app.workers.tasks_match",
    "app.workers.tasks_notify",
])