"""Match routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.match import MatchDetailResponse, MatchResponse
from app.schemas.common import CursorPage, ErrorResponse
from app.api.deps import get_db, get_current_user_id
from app.services.match import MatchService

router = APIRouter(prefix="/matches", tags=["matches"])


@router.get(
    "",
    response_model=CursorPage[MatchResponse],
    responses={401: {"model": ErrorResponse}},
)
async def get_matches(
    min_score: int = Query(0, ge=0, le=100),
    limit: int = Query(20, ge=1, le=100),
    cursor: Optional[str] = Query(None),
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> CursorPage[MatchResponse]:
    """Get user's matches."""
    match_service = MatchService(db)
    matches, next_cursor = await match_service.get_user_matches(user_id, min_score, limit, cursor)
    return CursorPage(items=matches, next_cursor=next_cursor, has_more=next_cursor is not None)


@router.get(
    "/{job_id}",
    response_model=MatchDetailResponse,
    responses={401: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_match(
    job_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> MatchDetailResponse:
    """Get match details for a specific job."""
    match_service = MatchService(db)
    match = await match_service.get_match(user_id, job_id)
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    return match