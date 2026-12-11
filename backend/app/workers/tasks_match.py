"""Job matching Celery tasks."""
from __future__ = annotations

import logging
from datetime import datetime, timezone
from typing import List, Optional
from uuid import UUID

from celery import shared_task
from pgvector.sqlalchemy import Vector
from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import async_session_maker
from app.core.logging import get_logger
from app.models.user import User
from app.models.profile import Profile
from app.models.job import Job
from app.models.match import Match
from app.models.feedback import Feedback
from app.services.embedding.service import EmbeddingService
from app.agents.graph_recommend.graph import score_match
from app.agents.graph_match.graph import run_match_explanation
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


@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=600,
    retry_kwargs={"max_retries": 3},
    acks_late=True,
)
def match_all_users(self):
    """Match all users against new jobs."""
    _run_async(_match_all_users())


async def _match_all_users():
    async with async_session_maker() as db:
        # Get all users with profiles
        result = await db.execute(
            select(User, Profile)
            .join(Profile, User.id == Profile.user_id)
            .where(User.email_verified == True)
        )
        users = result.all()

        for user, profile in users:
            await _match_user(db, user.id, profile)


@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=600,
    retry_kwargs={"max_retries": 3},
    acks_late=True,
)
def rematch_user(self, user_id: str):
    """Re-match a specific user (triggered on profile change)."""
    _run_async(_rematch_user(user_id))


async def _rematch_user(user_id: str):
    async with async_session_maker() as db:
        result = await db.execute(
            select(User, Profile)
            .join(Profile, User.id == Profile.user_id)
            .where(User.id == UUID(user_id))
        )
        row = result.first()
        if row:
            user, profile = row
            await _match_user(db, user.id, profile)


async def _match_user(db: AsyncSession, user_id: UUID, profile: Profile):
    """Match a single user against all active jobs."""
    # Get hidden/applied job IDs
    hidden_result = await db.execute(
        select(Feedback.job_id).where(
            Feedback.user_id == user_id,
            Feedback.action.in_(["hidden", "applied"])
        )
    )
    hidden_job_ids = {row[0] for row in hidden_result}

    # Eligibility filters
    query = select(Job).where(Job.is_active == True)

    if hidden_job_ids:
        query = query.where(Job.id.not_in(hidden_job_ids))

    # Employment type filter
    if profile.employment_types:
        query = query.where(Job.employment_type.in_(profile.employment_types))

    # Graduation year filter
    if profile.graduation_year:
        query = query.where(
            (Job.grad_year_min.is_(None) | (Job.grad_year_min <= profile.graduation_year)) &
            (Job.grad_year_max.is_(None) | (Job.grad_year_max >= profile.graduation_year))
        )

    # Years experience filter (with tolerance)
    if profile.years_experience is not None:
        query = query.where(
            (Job.min_years.is_(None) | (Job.min_years <= profile.years_experience + 2)) &
            (Job.max_years.is_(None) | (Job.max_years >= profile.years_experience - 1))
        )

    # Location filter
    if profile.preferred_locations and not profile.remote_ok:
        from sqlalchemy import or_
        location_conditions = []
        for loc in profile.preferred_locations:
            location_conditions.append(Job.city.ilike(f"%{loc}%"))
            location_conditions.append(Job.country.ilike(f"%{loc}%"))
        if location_conditions:
            query = query.where(or_(*location_conditions))

    # Remote ok
    if profile.remote_ok:
        query = query.where((Job.remote_type == "remote") | (Job.remote_type == "hybrid"))

    # Order by embedding similarity if profile has embedding
    if profile.profile_embedding:
        query = query.order_by(
            Job.embedding.cosine_distance(profile.profile_embedding)
        ).limit(300)
    else:
        query = query.order_by(Job.posted_at.desc().nullslast()).limit(300)

    result = await db.execute(query)
    jobs = result.scalars().all()

    if not jobs:
        return

    # Prepare candidate profile dict
    candidate_profile = {
        "desired_roles": profile.desired_roles,
        "skills": profile.skills,
        "graduation_year": profile.graduation_year,
        "years_experience": profile.years_experience,
        "employment_types": profile.employment_types,
        "preferred_locations": profile.preferred_locations,
        "remote_ok": profile.remote_ok,
    }

    # Generate user embedding if needed
    embedding_service = EmbeddingService()
    if not profile.profile_embedding:
        profile_text = f"{' '.join(profile.desired_roles)} {' '.join(profile.skills)}"
        profile_embedding = await embedding_service.embed_text(profile_text)
        profile.profile_embedding = profile_embedding
        await db.flush()

    # Score each job
    matches_to_create = []
    for job in jobs:
        # Compute embedding similarity
        embedding_sim = 0.5
        if job.embedding and profile.profile_embedding:
            embedding_sim = _cosine_similarity(profile.profile_embedding, job.embedding)

        # Score match
        score_result = await score_match(candidate_profile, {
            "title": job.title,
            "required_skills": job.required_skills,
            "preferred_skills": job.preferred_skills,
            "employment_type": job.employment_type,
            "city": job.city,
            "country": job.country,
            "remote_type": job.remote_type,
            "posted_at": job.posted_at,
        }, embedding_sim)

        score = score_result["score"]

        # Only create match if above user's minimum threshold
        if score >= profile.min_match_score:
            # Generate explanation for top 20 matches
            reason = None
            if score >= 70:  # Only explain strong matches
                explanation_result = await run_match_explanation(
                    candidate_summary=f"Looking for {', '.join(profile.desired_roles[:3])} with skills in {', '.join(profile.skills[:10])}",
                    job_title=job.title,
                    company=job.company,
                    score=score,
                    skill_overlap=score_result["skill_overlap_pct"],
                    missing_skills=score_result["missing_skills"],
                    role_similarity=score_result["role_similarity_pct"],
                    location_match=score_result["location_match_bool"],
                )
                if explanation_result["success"]:
                    reason = explanation_result["reason"]

            match = Match(
                user_id=user_id,
                job_id=job.id,
                score=score,
                breakdown=score_result["breakdown"],
                reason=reason,
                missing_skills=score_result["missing_skills"],
            )
            matches_to_create.append(match)

    if matches_to_create:
        # Bulk insert
        db.add_all(matches_to_create)
        await db.flush()

        # Create notifications for new matches
        from app.services.notify.service import NotifyService
        notify_service = NotifyService(db)
        for match in matches_to_create:
            await notify_service.create_notifications_for_match(str(user_id), str(match.job_id), match.score)

        await db.commit()
        logger.info("Matching completed", user_id=str(user_id), matches=len(matches_to_create))


def _cosine_similarity(a: List[float], b: List[float]) -> float:
    """Compute cosine similarity."""
    import math
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)