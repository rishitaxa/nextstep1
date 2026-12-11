"""Authentication service."""
from __future__ import annotations

import uuid
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.redis import get_redis_client
from app.core.security import hash_password, verify_password
from app.models.user import User
from app.models.profile import Profile


class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.redis = get_redis_client()

    async def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        result = await self.db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def get_user_by_id(self, user_id: str) -> Optional[User]:
        """Get user by ID."""
        result = await self.db.execute(select(User).where(User.id == uuid.UUID(user_id)))
        return result.scalar_one_or_none()

    async def create_user(self, email: str, password: str) -> User:
        """Create a new user."""
        user = User(
            email=email,
            password_hash=hash_password(password),
        )
        self.db.add(user)
        await self.db.flush()
        return user

    async def create_profile(self, user_id: uuid.UUID) -> Profile:
        """Create an empty profile for user."""
        profile = Profile(user_id=user_id)
        self.db.add(profile)
        await self.db.flush()
        return profile

    async def authenticate(self, email: str, password: str) -> Optional[User]:
        """Authenticate user with email and password."""
        user = await self.get_user_by_email(email)
        if not user:
            return None
        if not verify_password(password, user.password_hash):
            return None
        return user

    async def update_password(self, user_id: uuid.UUID, new_password: str) -> None:
        """Update user password."""
        user = await self.get_user_by_id(str(user_id))
        if user:
            user.password_hash = hash_password(new_password)
            await self.db.flush()

    async def verify_email(self, user_id: uuid.UUID) -> None:
        """Mark user email as verified."""
        user = await self.get_user_by_id(str(user_id))
        if user:
            user.email_verified = True
            await self.db.flush()

    async def delete_user(self, user_id: uuid.UUID) -> None:
        """Delete user and all associated data (cascade)."""
        user = await self.get_user_by_id(str(user_id))
        if user:
            await self.db.delete(user)
            await self.db.flush()

    # Refresh token management
    async def store_refresh_token(self, user_id: uuid.UUID, token: str) -> None:
        """Store refresh token in Redis."""
        key = f"refresh_token:{user_id}"
        await self.redis.setex(key, 60 * 60 * 24 * 7, token)  # 7 days

    async def get_refresh_token(self, user_id: uuid.UUID) -> Optional[str]:
        """Get stored refresh token."""
        key = f"refresh_token:{user_id}"
        return await self.redis.get(key)

    async def revoke_refresh_token(self, user_id: uuid.UUID) -> None:
        """Revoke refresh token."""
        key = f"refresh_token:{user_id}"
        await self.redis.delete(key)