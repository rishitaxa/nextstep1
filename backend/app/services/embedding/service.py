"""Embedding service supporting multiple providers."""
from __future__ import annotations

import hashlib
import os
from typing import List, Optional

from app.core.config import get_settings
from app.core.logging import get_logger
from app.core.redis import cache_get, cache_set


settings = get_settings()
logger = get_logger(__name__)


class EmbeddingService:
    def __init__(self):
        self.provider = settings.embedding_provider
        self.dimensions = settings.embedding_dimensions
        self._client = None
        self._init_client()

    def _init_client(self):
        """Initialize embedding client based on provider."""
        if self.provider == "anthropic":
            try:
                import voyageai
                self._client = voyageai.Client(api_key=settings.embedding_api_key)
            except ImportError:
                logger.warning("voyageai not installed, falling back to local")
                self.provider = "local"
        elif self.provider == "openai":
            try:
                from openai import AsyncOpenAI
                self._client = AsyncOpenAI(api_key=settings.embedding_api_key)
            except ImportError:
                logger.warning("openai not installed, falling back to local")
                self.provider = "local"

    async def embed_text(self, text: str) -> List[float]:
        """Generate embedding for text with caching."""
        # Cache by content hash
        content_hash = hashlib.sha256(text.encode()).hexdigest()[:32]
        cache_key = f"embedding:{self.provider}:{content_hash}"

        cached = await cache_get(cache_key)
        if cached:
            return cached

        # Generate embedding
        if self.provider == "local":
            embedding = self._local_embedding(text)
        elif self.provider == "anthropic":
            embedding = await self._anthropic_embedding(text)
        elif self.provider == "openai":
            embedding = await self._openai_embedding(text)
        else:
            embedding = self._local_embedding(text)

        # Cache for 7 days
        await cache_set(cache_key, embedding, 60 * 60 * 24 * 7)
        return embedding

    async def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts."""
        # Process in batches
        results = []
        for text in texts:
            results.append(await self.embed_text(text))
        return results

    def _local_embedding(self, text: str) -> List[float]:
        """Deterministic fake embedding for development."""
        # Use hash-based pseudo-random vector
        import random
        seed = int(hashlib.sha256(text.encode()).hexdigest()[:16], 16)
        rng = random.Random(seed)
        vec = [rng.uniform(-1, 1) for _ in range(self.dimensions)]

        # Normalize
        import math
        norm = math.sqrt(sum(x * x for x in vec))
        if norm > 0:
            vec = [x / norm for x in vec]
        return vec

    async def _anthropic_embedding(self, text: str) -> List[float]:
        """Generate embedding using Voyage AI (via Anthropic partnership)."""
        try:
            result = self._client.embed([text], model=settings.embedding_model, input_type="document")
            return result.embeddings[0]
        except Exception as e:
            logger.error("Voyage AI embedding error", error=str(e))
            return self._local_embedding(text)

    async def _openai_embedding(self, text: str) -> List[float]:
        """Generate embedding using OpenAI."""
        try:
            response = await self._client.embeddings.create(
                model=settings.embedding_model,
                input=text,
                dimensions=self.dimensions,
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error("OpenAI embedding error", error=str(e))
            return self._local_embedding(text)