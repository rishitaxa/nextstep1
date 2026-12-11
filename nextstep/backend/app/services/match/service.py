"""Match service for retrieving matches."""
from __future__ import annotations

import json
from typing import List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.match import Match
from app.models.job import Job
from app.schemas.match import MatchDetailResponse, MatchResponse


class MatchService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user_matches(
        self,
        user_id: str,
        min_score: int = 0,
        limit: int = 20,
        cursor: Optional[str] = None,
    ) -> Tuple[List[MatchResponse], Optional[str]]:
        """Get user's matches with pagination."""
        query = select(Match, Job).join(Job, Match.job_id == Job.id).where(
            Match.user_id == user_id,
            Match.score >= min_score,
            Job.is_active == True,
        ).order_by(Match.score.desc())

        if cursor:
            try:
                cursor_data = json.loads(cursor)
                cursor_score = cursor_data.get("score")
                cursor_job_id = cursor_data.get("job_id")
                if cursor_score is not None and cursor_job_id:
                    query = query.where(
                        (Match.score < cursor_score) |
                        ((Match.score == cursor_score) & (Match.job_id < cursor_job_id))
                    )
            except Exception:
                pass

        query = query.limit(limit + 1)
        result = await self.db.execute(query)
        matches = result.all()

        has_more = len(matches) > limit
        if has_more:
            matches = matches[:limit]

        match_responses = []
        for match, job in matches:
            resp = MatchResponse.model_validate(match)
            resp.job = JobResponse.model_validate(job)
            match_responses.append(resp)

        next_cursor = None
        if has_more and matches:
            last_match, last_job = matches[-1]
            next_cursor = json.dumps({
                "score": last_match.score,
                "job_id": str(last_match.job_id),
            })

        return match_responses, next_cursor

    async def get_match(self, user_id: str, job_id: str) -> Optional[MatchDetailResponse]:
        """Get specific match with job details."""
        result = await self.db.execute(
            select(Match, Job).join(Job, Match.job_id == Job.id).where(
                Match.user_id == user_id,
                Match.job_id == job_id,
            )
        )
        row = result.first()
        if not row:
            return None

        match, job = row
        resp = MatchDetailResponse.model_validate(match)
        resp.job = JobDetailResponse.model_validate(job)
        return resp