"""Job routes."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.job import JobDetailResponse, JobResponse, JobSearchParams
from app.schemas.common import CursorPage, ErrorResponse
from app.api.deps import get_db, get_optional_user
from app.services.feed import FeedService
from app.models.user import User

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get(
    "",
    response_model=CursorPage[JobResponse],
    responses={400: {"model": ErrorResponse}},
)
async def search_jobs(
    q: Optional[str] = Query(None, description="Search query"),
    location: Optional[str] = Query(None, description="Location filter"),
    remote_type: Optional[str] = Query(None, pattern="^(remote|hybrid|onsite)$"),
    employment_type: Optional[str] = Query(None, pattern="^(internship|full_time|contract|part_time)$"),
    seniority: Optional[str] = Query(None),
    min_salary: Optional[int] = Query(None, ge=0),
    max_salary: Optional[int] = Query(None, ge=0),
    skills: Optional[str] = Query(None, description="Comma-separated skills"),
    company: Optional[str] = Query(None),
    min_match_score: Optional[int] = Query(None, ge=0, le=100),
    limit: int = Query(20, ge=1, le=100),
    cursor: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
) -> CursorPage[JobResponse]:
    """Search jobs with filters (public endpoint)."""
    feed_service = FeedService(db)

    # Parse skills
    skill_list = [s.strip() for s in skills.split(",")] if skills else None

    params = JobSearchParams(
        q=q,
        location=location,
        remote_type=remote_type,
        employment_type=employment_type,
        seniority=seniority,
        min_salary=min_salary,
        max_salary=max_salary,
        skills=skill_list,
        company=company,
        min_match_score=min_match_score,
        limit=limit,
        cursor=cursor,
    )

    # For anonymous users, just return jobs without match scores
    if not current_user:
        jobs, next_cursor = await feed_service.search_jobs(params)
        return CursorPage(items=jobs, next_cursor=next_cursor, has_more=next_cursor is not None)

    # For authenticated users, return matched feed
    jobs, next_cursor = await feed_service.get_feed(current_user.id, params)
    return CursorPage(items=jobs, next_cursor=next_cursor, has_more=next_cursor is not None)


@router.get(
    "/{job_id}",
    response_model=JobDetailResponse,
    responses={404: {"model": ErrorResponse}},
)
async def get_job(
    job_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
) -> JobDetailResponse:
    """Get job details with match info if authenticated."""
    feed_service = FeedService(db)
    job = await feed_service.get_job_detail(job_id, current_user.id if current_user else None)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job