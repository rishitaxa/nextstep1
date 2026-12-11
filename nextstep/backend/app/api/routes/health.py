"""Health check routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.db import get_db
from app.core.redis import get_redis_client
from app.schemas.common import HealthResponse, ReadyResponse

router = APIRouter(tags=["health"])
settings = get_settings()


@router.get(
    "/health",
    response_model=HealthResponse,
)
async def health_check() -> HealthResponse:
    """Liveness probe - always returns healthy if service is running."""
    return HealthResponse(status="healthy")


@router.get(
    "/ready",
    response_model=ReadyResponse,
)
async def readiness_check(db: AsyncSession = Depends(get_db)) -> ReadyResponse:
    """Readiness probe - checks database and Redis connectivity."""
    db_status = "healthy"
    redis_status = "healthy"

    # Check database
    try:
        await db.execute(text("SELECT 1"))
    except Exception:
        db_status = "unhealthy"

    # Check Redis
    try:
        redis = get_redis_client()
        await redis.ping()
    except Exception:
        redis_status = "unhealthy"

    overall_status = "ready" if db_status == "healthy" and redis_status == "healthy" else "not_ready"

    return ReadyResponse(
        status=overall_status,
        database=db_status,
        redis=redis_status,
    )