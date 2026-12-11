"""Source routes (admin)."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.source import SourceCreate, SourceListResponse, SourceResponse, SourceUpdate
from app.schemas.common import ErrorResponse
from app.api.deps import get_db, get_current_user_id
from app.services.source import SourceService

router = APIRouter(prefix="/sources", tags=["sources"])


async def verify_admin(user_id: str, db: AsyncSession) -> None:
    """Verify user is admin (for now, just check if user exists)."""
    # In production, add proper admin role check
    from app.services.auth import AuthService
    auth_service = AuthService(db)
    user = await auth_service.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=403, detail="Admin access required")


@router.get(
    "",
    response_model=SourceListResponse,
    responses={403: {"model": ErrorResponse}},
)
async def list_sources(
    enabled_only: bool = False,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> SourceListResponse:
    """List all job sources."""
    await verify_admin(user_id, db)
    source_service = SourceService(db)
    sources = await source_service.list_sources(enabled_only)
    return SourceListResponse(sources=[SourceResponse.model_validate(s) for s in sources])


@router.post(
    "",
    response_model=SourceResponse,
    status_code=status.HTTP_201_CREATED,
    responses={400: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
)
async def create_source(
    data: SourceCreate,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> SourceResponse:
    """Create a new job source."""
    await verify_admin(user_id, db)
    source_service = SourceService(db)
    source = await source_service.create_source(data)
    return SourceResponse.model_validate(source)


@router.get(
    "/{source_id}",
    response_model=SourceResponse,
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_source(
    source_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> SourceResponse:
    """Get a job source."""
    await verify_admin(user_id, db)
    source_service = SourceService(db)
    source = await source_service.get_source(source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    return SourceResponse.model_validate(source)


@router.patch(
    "/{source_id}",
    response_model=SourceResponse,
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def update_source(
    source_id: str,
    data: SourceUpdate,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> SourceResponse:
    """Update a job source."""
    await verify_admin(user_id, db)
    source_service = SourceService(db)
    source = await source_service.update_source(source_id, data)
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    return SourceResponse.model_validate(source)


@router.delete(
    "/{source_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def delete_source(
    source_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Delete a job source."""
    await verify_admin(user_id, db)
    source_service = SourceService(db)
    await source_service.delete_source(source_id)


@router.post(
    "/{source_id}/trigger",
    response_model=dict,
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def trigger_source_ingestion(
    source_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Manually trigger ingestion for a source."""
    await verify_admin(user_id, db)
    source_service = SourceService(db)
    source = await source_service.get_source(source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")

    from app.workers.tasks_ingest import ingest_source
    task = ingest_source.delay(str(source.id))
    return {"task_id": task.id, "message": "Ingestion triggered"}