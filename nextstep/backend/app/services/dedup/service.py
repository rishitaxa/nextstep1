"""Deduplication service using exact hash, fuzzy matching, and embeddings."""
from __future__ import annotations

import hashlib
from typing import Optional, Tuple

from pgvector.sqlalchemy import Vector
from rapidfuzz import fuzz
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.job import Job
from app.services.embedding.service import EmbeddingService


class DedupService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.embedding_service = EmbeddingService()

    def compute_canonical_hash(
        self,
        company: str,
        title_normalized: str,
        city: Optional[str],
        employment_type: str,
    ) -> str:
        """Compute exact canonical hash for deduplication."""
        key = f"{company.lower().strip()}|{title_normalized.lower().strip()}|{city.lower().strip() if city else ''}|{employment_type.lower().strip()}"
        return hashlib.sha256(key.encode()).hexdigest()

    async def find_duplicate(
        self,
        canonical_hash: str,
        company: str,
        title_normalized: str,
        city: Optional[str],
        employment_type: str,
        embedding: list[float],
    ) -> Optional[Job]:
        """Find duplicate job using multi-stage dedup."""
        # Stage 1: Exact canonical hash match (only active jobs)
        result = await self.db.execute(
            select(Job).where(Job.canonical_hash == canonical_hash, Job.is_active == True)
        )
        exact_match = result.scalar_one_or_none()
        if exact_match:
            return exact_match

        # Stage 2: Fuzzy match on title for same company and city
        result = await self.db.execute(
            select(Job).where(
                Job.company.ilike(company),
                Job.city.ilike(city) if city else Job.city.is_(None),
                Job.employment_type == employment_type,
                Job.is_active == True,
            )
        )
        candidates = result.scalars().all()

        for candidate in candidates:
            # Use token_set_ratio for fuzzy title matching
            score = fuzz.token_set_ratio(title_normalized.lower(), candidate.title_normalized.lower())
            if score >= 92:
                return candidate

        # Stage 3: Embedding cosine similarity for same company
        if embedding:
            result = await self.db.execute(
                select(Job).where(
                    Job.company.ilike(company),
                    Job.is_active == True,
                    Job.embedding.is_not(None),
                )
            )
            embedding_candidates = result.scalars().all()

            for candidate in embedding_candidates:
                if candidate.embedding:
                    similarity = self._cosine_similarity(embedding, candidate.embedding)
                    if similarity >= 0.95:
                        return candidate

        return None

    def _cosine_similarity(self, a: list[float], b: list[float]) -> float:
        """Compute cosine similarity between two vectors."""
        import math
        dot = sum(x * y for x, y in zip(a, b))
        norm_a = math.sqrt(sum(x * x for x in a))
        norm_b = math.sqrt(sum(y * y for y in b))
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)