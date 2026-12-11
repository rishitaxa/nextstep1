"""Profile model."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import List, Optional

from pgvector.sqlalchemy import Vector
from sqlalchemy import ARRAY, Boolean, Date, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class Profile(Base):
    __tablename__ = "profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    desired_roles: Mapped[List[str]] = mapped_column(ARRAY(Text), default=list, nullable=False)
    skills: Mapped[List[str]] = mapped_column(ARRAY(Text), default=list, nullable=False)
    graduation_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    years_experience: Mapped[Optional[float]] = mapped_column(Integer, nullable=True)
    employment_types: Mapped[List[str]] = mapped_column(ARRAY(Text), default=list, nullable=False)
    preferred_locations: Mapped[List[str]] = mapped_column(ARRAY(Text), default=list, nullable=False)
    remote_ok: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notify_email: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notify_frequency: Mapped[str] = mapped_column(String(20), default="daily", nullable=False)
    timezone: Mapped[str] = mapped_column(String(50), default="UTC", nullable=False)
    min_match_score: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    resume_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    profile_embedding: Mapped[Optional[List[float]]] = mapped_column(Vector(1536), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="profile")

    __table_args__ = (
        Index("ix_profiles_graduation_year", "graduation_year"),
        Index("ix_profiles_notify_frequency", "notify_frequency"),
        # HNSW index for vector similarity (created via migration)
    )

    def __repr__(self) -> str:
        return f"<Profile(user_id={self.user_id}, roles={self.desired_roles[:3]})>"