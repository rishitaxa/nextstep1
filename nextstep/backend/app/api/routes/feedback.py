"""Feedback routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.feedback import FeedbackRequest, FeedbackResponse
from app.schemas.common import ErrorResponse
from app.api.deps import get_db, get_current_user_id
from app.services.feedback import FeedbackService

router = APIRouter(prefix="/jobs", tags=["feedback"])


@router.post(
    "/{job_id}/feedback",
    response_model=FeedbackResponse,
    responses={401: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def create_feedback(
    job_id: str,
    data: FeedbackRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> FeedbackResponse:
    """Submit feedback on a job (save, hide, apply, click)."""
    feedback_service = FeedbackService(db)
    feedback = await feedback_service.create_feedback(user_id, job_id, data.action)
    if not feedback:
        raise HTTPException(status_code=404, detail="Job not found")

    # Trigger re-matching for implicit feedback
    if data.action in ("saved", "hidden", "applied"):
        from app.workers.tasks_match import rematch_user
        rematch_user.delay(user_id)

    return FeedbackResponse.model_validate(feedback)


@router.get(
    "/saved",
    response_model=list[FeedbackResponse],
    responses={401: {"model": ErrorResponse}},
)
async def get_saved_jobs(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> list[FeedbackResponse]:
    """Get user's saved jobs."""
    feedback_service = FeedbackService(db)
    feedback = await feedback_service.get_user_feedback(user_id, "saved")
    return [FeedbackResponse.model_validate(f) for f in feedback]