"""Job model."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import ARRAY, Boolean, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sources.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    external_id: Mapped[str] = mapped_column(String(255), nullable=False)
    canonical_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    title_normalized: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    company: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    country: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    remote_type: Mapped[str] = mapped_column(String(20), default="onsite", nullable=False)
    employment_type: Mapped[str] = mapped_column(String(20), default="full_time", nullable=False)
    seniority: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    min_years: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    max_years: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    grad_year_min: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    grad_year_max: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    required_skills: Mapped[List[str]] = mapped_column(ARRAY(Text), default=list, nullable=False)
    preferred_skills: Mapped[List[str]] = mapped_column(ARRAY(Text), default=list, nullable=False)
    salary_min: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    salary_max: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    apply_url: Mapped[str] = mapped_column(Text, nullable=False)
    posted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    raw: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    embedding: Mapped[Optional[List[float]]] = mapped_column(Vector(1536), nullable=True)
    search_tsv: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    source: Mapped["Source"] = relationship("Source", back_populates="jobs")
    matches: Mapped[list["Match"]] = relationship("Match", back_populates="job", cascade="all, delete-orphan")
    feedback: Mapped[list["Feedback"]] = relationship("Feedback", back_populates="job", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint("source_id", "external_id", name="uq_jobs_source_external"),
        UniqueConstraint("canonical_hash", name="uq_jobs_canonical_hash", postgresql_where=is_active),
        Index("ix_jobs_posted_at", "posted_at"),
        Index("ix_jobs_remote_type", "remote_type"),
        Index("ix_jobs_employment_type", "employment_type"),
        Index("ix_jobs_seniority", "seniority"),
        Index("ix_jobs_first_seen_at", "first_seen_at"),
        Index("ix_jobs_required_skills", "required_skills", postgresql_using="gin"),
        Index("ix_jobs_preferred_skills", "preferred_skills", postgresql_using="gin"),
        # GIN index on search_tsv for full-text search (created via migration)
        # Trigram index on title_normalized (created via migration)
        # HNSW index on embedding (created via migration)
    )

    def __repr__(self) -> str:
        return f"<Job(id={self.id}, title={self.title[:50]}, company={self.company})>"