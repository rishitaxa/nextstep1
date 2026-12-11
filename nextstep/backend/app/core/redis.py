"""Redis connection and utilities."""
from __future__ import annotations

import json
from contextlib import asynccontextmanager
from typing import Any, Optional, AsyncGenerator

import redis.asyncio as redis
from redis.asyncio import Redis

from app.core.config import get_settings


settings = get_settings()

# Global Redis client
_redis_client: Optional[Redis] = None


def get_redis_client() -> Redis:
    """Get or create Redis client."""
    global _redis_client
    if _redis_client is None:
        _redis_client = redis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
            max_connections=50,
        )
    return _redis_client


async def close_redis() -> None:
    """Close Redis connection."""
    global _redis_client
    if _redis_client:
        await _redis_client.close()
        _redis_client = None


@asynccontextmanager
async def get_redis() -> AsyncGenerator[Redis, None]:
    """Get a Redis connection from the pool."""
    client = get_redis_client()
    try:
        yield client
    except Exception:
        raise


# Cache utilities
async def cache_get(key: str) -> Optional[Any]:
    """Get value from cache."""
    client = get_redis_client()
    value = await client.get(key)
    if value:
        return json.loads(value)
    return None


async def cache_set(key: str, value: Any, ttl: int = 600) -> None:
    """Set value in cache with TTL."""
    client = get_redis_client()
    await client.setex(key, ttl, json.dumps(value))


async def cache_delete(key: str) -> None:
    """Delete key from cache."""
    client = get_redis_client()
    await client.delete(key)


async def cache_delete_pattern(pattern: str) -> None:
    """Delete all keys matching pattern."""
    client = get_redis_client()
    cursor = 0
    while True:
        cursor, keys = await client.scan(cursor, match=pattern, count=100)
        if keys:
            await client.delete(*keys)
        if cursor == 0:
            break


# Rate limiting
async def rate_limit_check(key: str, limit: int, window: int) -> Tuple[bool, int]:
    """
    Check rate limit using sliding window.
    Returns (allowed, remaining_requests).
    """
    client = get_redis_client()
    now = int(__import__("time").time())
    window_start = now - window

    # Remove old entries
    await client.zremrangebyscore(key, 0, window_start)

    # Count current requests
    current = await client.zcard(key)

    if current >= limit:
        return False, 0

    # Add current request
    await client.zadd(key, {str(now): now})
    await client.expire(key, window)

    return True, limit - current - 1


# Distributed lock
@asynccontextmanager
async def distributed_lock(key: str, timeout: int = 30, blocking_timeout: int = 10):
    """Acquire a distributed lock."""
    client = get_redis_client()
    lock = client.lock(key, timeout=timeout, blocking_timeout=blocking_timeout)
    acquired = await lock.acquire()
    try:
        yield acquired
    finally:
        if acquired:
            await lock.release()


# Pub/Sub for real-time updates
async def publish(channel: str, message: dict) -> None:
    """Publish message to channel."""
    client = get_redis_client()
    await client.publish(channel, json.dumps(message))


async def subscribe(channel: str):
    """Subscribe to channel."""
    client = get_redis_client()
    pubsub = client.pubsub()
    await pubsub.subscribe(channel)
    return pubsub