"""Feed service for job search and personalized feed."""
from __future__ import annotations

import hashlib
import json
from typing import List, Optional, Tuple

from sqlalchemy import select, func, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.redis import cache_get, cache_set
from app.models.job import Job
from app.models.match import Match
from app.models.feedback import Feedback
from app.schemas.job import JobResponse, JobDetailResponse, JobSearchParams


class FeedService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def search_jobs(self, params: JobSearchParams) -> Tuple[List[JobResponse], Optional[str]]:
        """Search jobs without personalization (public)."""
        query = select(Job).where(Job.is_active == True)

        # Apply filters
        if params.q:
            query = query.where(Job.search_tsv.op("@@")(func.plainto_tsquery("english", params.q)))
        if params.location:
            query = query.where(
                (Job.city.ilike(f"%{params.location}%")) |
                (Job.country.ilike(f"%{params.location}%"))
            )
        if params.remote_type:
            query = query.where(Job.remote_type == params.remote_type)
        if params.employment_type:
            query = query.where(Job.employment_type == params.employment_type)
        if params.seniority:
            query = query.where(Job.seniority == params.seniority)
        if params.company:
            query = query.where(Job.company.ilike(f"%{params.company}%"))
        if params.skills:
            for skill in params.skills:
                query = query.where(Job.required_skills.contains([skill]))

        # Order by posted date desc
        query = query.order_by(Job.posted_at.desc().nullslast(), Job.first_seen_at.desc())

        # Cursor pagination
        if params.cursor:
            try:
                cursor_data = json.loads(params.cursor)
                cursor_posted_at = cursor_data.get("posted_at")
                cursor_id = cursor_data.get("id")
                if cursor_posted_at and cursor_id:
                    query = query.where(
                        (Job.posted_at < cursor_posted_at) |
                        ((Job.posted_at == cursor_posted_at) & (Job.id < cursor_id))
                    )
            except Exception:
                pass

        query = query.limit(params.limit + 1)
        result = await self.db.execute(query)
        jobs = result.scalars().all()

        has_more = len(jobs) > params.limit
        if has_more:
            jobs = jobs[:params.limit]

        # Build next cursor
        next_cursor = None
        if has_more and jobs:
            last_job = jobs[-1]
            next_cursor = json.dumps({
                "posted_at": last_job.posted_at.isoformat() if last_job.posted_at else "",
                "id": str(last_job.id),
            })

        return [JobResponse.model_validate(job) for job in jobs], next_cursor

    async def get_feed(self, user_id: str, params: JobSearchParams) -> Tuple[List[JobResponse], Optional[str]]:
        """Get personalized job feed for user."""
        # Check cache
        cache_key = f"feed:{user_id}:{hashlib.md5(params.model_dump_json().encode()).hexdigest()}"
        cached = await cache_get(cache_key)
        if cached:
            return cached["items"], cached.get("next_cursor")

        # Get matches for user
        match_query = select(Match).where(Match.user_id == user_id)
        if params.min_match_score:
            match_query = match_query.where(Match.score >= params.min_match_score)
        match_query = match_query.order_by(Match.score.desc())

        # Get hidden/applied job IDs
        hidden_query = select(Feedback.job_id).where(
            Feedback.user_id == user_id,
            Feedback.action.in_(["hidden", "applied"])
        )
        hidden_result = await self.db.execute(hidden_query)
        hidden_job_ids = {row[0] for row in hidden_result}

        # Apply same filters as search_jobs but on matched jobs
        match_query = match_query.join(Job, Match.job_id == Job.id).where(Job.is_active == True)

        if params.q:
            match_query = match_query.where(Job.search_tsv.op("@@")(func.plainto_tsquery("english", params.q)))
        if params.location:
            match_query = match_query.where(
                (Job.city.ilike(f"%{params.location}%")) |
                (Job.country.ilike(f"%{params.location}%"))
            )
        if params.remote_type:
            match_query = match_query.where(Job.remote_type == params.remote_type)
        if params.employment_type:
            match_query = match_query.where(Job.employment_type == params.employment_type)
        if params.seniority:
            match_query = match_query.where(Job.seniority == params.seniority)
        if params.company:
            match_query = match_query.where(Job.company.ilike(f"%{params.company}%"))
        if params.skills:
            for skill in params.skills:
                match_query = match_query.where(Job.required_skills.contains([skill]))

        # Exclude hidden/applied
        if hidden_job_ids:
            match_query = match_query.where(Job.id.not_in(hidden_job_ids))

        # Cursor pagination
        if params.cursor:
            try:
                cursor_data = json.loads(params.cursor)
                cursor_score = cursor_data.get("score")
                cursor_id = cursor_data.get("id")
                if cursor_score is not None and cursor_id:
                    match_query = match_query.where(
                        (Match.score < cursor_score) |
                        ((Match.score == cursor_score) & (Match.job_id < cursor_id))
                    )
            except Exception:
                pass

        match_query = match_query.limit(params.limit + 1)
        result = await self.db.execute(match_query)
        matches = result.all()

        has_more = len(matches) > params.limit
        if has_more:
            matches = matches[:params.limit]

        # Build response with match data
        jobs = []
        for match, job in matches:
            job_resp = JobDetailResponse.model_validate(job)
            job_resp.match_score = match.score
            job_resp.breakdown = match.breakdown
            job_resp.reason = match.reason
            job_resp.missing_skills = match.missing_skills
            jobs.append(job_resp)

        # Build next cursor
        next_cursor = None
        if has_more and matches:
            last_match, last_job = matches[-1]
            next_cursor = json.dumps({
                "score": last_match.score,
                "id": str(last_match.job_id),
            })

        # Cache for 10 minutes
        await cache_set(cache_key, {"items": [j.model_dump() for j in jobs], "next_cursor": next_cursor}, 600)

        return jobs, next_cursor

    async def get_job_detail(self, job_id: str, user_id: Optional[str] = None) -> Optional[JobDetailResponse]:
        """Get job detail with match info if user provided."""
        result = await self.db.execute(select(Job).where(Job.id == job_id, Job.is_active == True))
        job = result.scalar_one_or_none()

        if not job:
            return None

        job_resp = JobDetailResponse.model_validate(job)

        if user_id:
            match_result = await self.db.execute(
                select(Match).where(Match.user_id == user_id, Match.job_id == job_id)
            )
            match = match_result.scalar_one_or_none()
            if match:
                job_resp.match_score = match.score
                job_resp.breakdown = match.breakdown
                job_resp.reason = match.reason
                job_resp.missing_skills = match.missing_skills

        return job_resp