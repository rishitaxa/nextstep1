"""Job ingestion Celery tasks."""
from __future__ = annotations

import hashlib
import json
import logging
from datetime import datetime, timezone
from typing import List, Optional
from uuid import UUID

from celery import shared_task
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.db import async_session_maker
from app.core.logging import get_logger
from app.connectors.registry import create_connector, AVAILABLE_CONNECTORS
from app.models.source import Source
from app.models.job import Job
from app.models.ingestion_run import IngestionRun
from app.services.dedup.service import DedupService
from app.services.embedding.service import EmbeddingService
from app.agents.graph_ingest.graph import run_job_understanding
from app.workers.celery_app import celery_app


settings = get_settings()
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
def ingest_all_sources(self):
    """Ingest jobs from all enabled sources."""
    _run_async(_ingest_all_sources())


async def _ingest_all_sources():
    async with async_session_maker() as db:
        # Get all enabled sources
        result = await db.execute(select(Source).where(Source.enabled == True))
        sources = result.scalars().all()

        for source in sources:
            # Enqueue per-source ingestion
            ingest_source.delay(str(source.id))


@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=600,
    retry_kwargs={"max_retries": 3},
    acks_late=True,
)
def ingest_source(self, source_id: str):
    """Ingest jobs from a single source."""
    _run_async(_ingest_source(source_id))


async def _ingest_source(source_id: str):
    async with async_session_maker() as db:
        # Get source
        result = await db.execute(select(Source).where(Source.id == UUID(source_id)))
        source = result.scalar_one_or_none()
        if not source:
            logger.error("Source not found", source_id=source_id)
            return

        # Create ingestion run record
        run = IngestionRun(source_id=source.id, status="running")
        db.add(run)
        await db.flush()

        start_time = datetime.now(timezone.utc)
        found = 0
        new_count = 0
        updated_count = 0
        errors = []
        llm_cost = 0.0

        try:
            # Create connector
            connector = create_connector(source.connector_class, source.config, source.company_name)
            connector_result = await connector.fetch()

            found = len(connector_result.jobs)
            errors.extend(connector_result.errors)

            # Process each job
            dedup_service = DedupService(db)
            embedding_service = EmbeddingService()

            for job_data in connector_result.jobs:
                try:
                    # Check if we need LLM understanding
                    description = job_data.get("description", "")
                    description_hash = hashlib.sha256(description.encode()).hexdigest()[:32]

                    # Check cache for parsed job
                    from app.core.redis import cache_get, cache_set
                    cached = await cache_get(f"parsed_job:{description_hash}")
                    if cached:
                        parsed_job = cached
                    else:
                        # Run LLM understanding
                        understanding_result = await run_job_understanding(description, description_hash)
                        if understanding_result["success"] and understanding_result["job"]:
                            parsed_job = understanding_result["job"]
                            # Cache for 7 days
                            await cache_set(f"parsed_job:{description_hash}", parsed_job, 60 * 60 * 24 * 7)
                        else:
                            # Use raw data with minimal parsing
                            parsed_job = job_data
                            parsed_job["_understanding_failed"] = True

                    # Merge with connector data
                    job_data.update(parsed_job)

                    # Normalize
                    normalized = await _normalize_job(job_data)

                    # Compute canonical hash
                    canonical_hash = dedup_service.compute_canonical_hash(
                        normalized["company"],
                        normalized["title_normalized"],
                        normalized.get("city"),
                        normalized["employment_type"],
                    )

                    # Generate embedding
                    embedding_text = f"{normalized['title']} {normalized['company']} {normalized['description'][:1000]}"
                    embedding = await embedding_service.embed_text(embedding_text)

                    # Check for duplicates
                    duplicate = await dedup_service.find_duplicate(
                        canonical_hash,
                        normalized["company"],
                        normalized["title_normalized"],
                        normalized.get("city"),
                        normalized["employment_type"],
                        embedding,
                    )

                    if duplicate:
                        # Update existing job
                        await _update_job(db, duplicate, normalized, embedding, canonical_hash)
                        updated_count += 1
                    else:
                        # Create new job
                        await _create_job(db, source.id, normalized, embedding, canonical_hash)
                        new_count += 1

                except Exception as e:
                    errors.append(f"Job processing error: {e}")
                    logger.warning("Job processing failed", source_id=source_id, error=str(e))

            # Update source last run
            source.last_run_at = datetime.now(timezone.utc)
            source.last_status = "success" if not errors else "partial"

            # Complete run record
            run.finished_at = datetime.now(timezone.utc)
            run.found = found
            run.new = new_count
            run.updated = updated_count
            run.errors = len(errors)
            run.llm_cost = llm_cost
            run.status = "completed"

            await db.commit()

            logger.info("Ingestion completed", source_id=source_id, found=found, new=new_count, updated=updated_count, errors=len(errors))

        except Exception as e:
            run.finished_at = datetime.now(timezone.utc)
            run.status = "failed"
            run.error_message = str(e)
            await db.commit()
            logger.error("Ingestion failed", source_id=source_id, error=str(e))
            raise


async def _normalize_job(job_data: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize job data."""
    from app.services.normalize import normalize_job
    return normalize_job(job_data)


async def _create_job(db: AsyncSession, source_id: UUID, job_data: Dict[str, Any], embedding: List[float], canonical_hash: str):
    """Create new job."""
    from app.models.job import Job
    import uuid

    job = Job(
        id=uuid.uuid4(),
        source_id=source_id,
        external_id=job_data.get("external_id", str(uuid.uuid4())),
        canonical_hash=canonical_hash,
        title=job_data.get("title", ""),
        title_normalized=job_data.get("title_normalized", job_data.get("title", "")),
        company=job_data.get("company", ""),
        description=job_data.get("description", ""),
        city=job_data.get("city"),
        country=job_data.get("country", "US"),
        remote_type=job_data.get("remote_type", "onsite"),
        employment_type=job_data.get("employment_type", "full_time"),
        seniority=job_data.get("seniority"),
        min_years=job_data.get("min_years"),
        max_years=job_data.get("max_years"),
        grad_year_min=job_data.get("grad_year_min"),
        grad_year_max=job_data.get("grad_year_max"),
        required_skills=job_data.get("required_skills", []),
        preferred_skills=job_data.get("preferred_skills", []),
        salary_min=job_data.get("salary_min"),
        salary_max=job_data.get("salary_max"),
        currency=job_data.get("currency", "USD"),
        apply_url=job_data.get("apply_url", ""),
        posted_at=job_data.get("posted_at"),
        raw=job_data,
        embedding=embedding,
    )
    db.add(job)


async def _update_job(db: AsyncSession, job: Job, job_data: Dict[str, Any], embedding: List[float], canonical_hash: str):
    """Update existing job."""
    job.title = job_data.get("title", job.title)
    job.title_normalized = job_data.get("title_normalized", job.title_normalized)
    job.description = job_data.get("description", job.description)
    job.city = job_data.get("city", job.city)
    job.country = job_data.get("country", job.country)
    job.remote_type = job_data.get("remote_type", job.remote_type)
    job.employment_type = job_data.get("employment_type", job.employment_type)
    job.seniority = job_data.get("seniority", job.seniority)
    job.min_years = job_data.get("min_years", job.min_years)
    job.max_years = job_data.get("max_years", job.max_years)
    job.grad_year_min = job_data.get("grad_year_min", job.grad_year_min)
    job.grad_year_max = job_data.get("grad_year_max", job.grad_year_max)
    job.required_skills = job_data.get("required_skills", job.required_skills)
    job.preferred_skills = job_data.get("preferred_skills", job.preferred_skills)
    job.salary_min = job_data.get("salary_min", job.salary_min)
    job.salary_max = job_data.get("salary_max", job.salary_max)
    job.currency = job_data.get("currency", job.currency)
    job.apply_url = job_data.get("apply_url", job.apply_url)
    job.posted_at = job_data.get("posted_at", job.posted_at)
    job.last_seen_at = datetime.now(timezone.utc)
    job.is_active = True
    job.raw = job_data
    job.embedding = embedding


@shared_task(bind=True, acks_late=True)
def mark_stale_jobs_inactive(self):
    """Mark jobs inactive after 3 runs unseen."""
    import asyncio
    asyncio.run(_mark_stale_jobs_inactive())


async def _mark_stale_jobs_inactive():
    async with async_session_maker() as db:
        # Find jobs not seen in last 3 ingestion runs (roughly 90 minutes)
        # This is simplified - in production, track per-source run counts
        from datetime import timedelta
        cutoff = datetime.now(timezone.utc) - timedelta(hours=2)

        result = await db.execute(
            select(Job).where(Job.is_active == True, Job.last_seen_at < cutoff)
        )
        stale_jobs = result.scalars().all()

        count = 0
        for job in stale_jobs:
            job.is_active = False
            count += 1

        await db.commit()
        logger.info("Marked stale jobs inactive", count=count)