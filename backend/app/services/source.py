"""Source service."""
from __future__ import annotations

from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.source import Source
from app.schemas.source import SourceCreate, SourceUpdate


class SourceService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def list_sources(self, enabled_only: bool = False) -> List[Source]:
        """List all sources."""
        query = select(Source).order_by(Source.created_at.desc())
        if enabled_only:
            query = query.where(Source.enabled == True)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def create_source(self, data: SourceCreate) -> Source:
        """Create a new source."""
        source = Source(**data.model_dump())
        self.db.add(source)
        await self.db.flush()
        return source

    async def get_source(self, source_id: str) -> Optional[Source]:
        """Get a source by ID."""
        result = await self.db.execute(select(Source).where(Source.id == source_id))
        return result.scalar_one_or_none()

    async def update_source(self, source_id: str, data: SourceUpdate) -> Optional[Source]:
        """Update a source."""
        source = await self.get_source(source_id)
        if not source:
            return None

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(source, field, value)

        await self.db.flush()
        return source

    async def delete_source(self, source_id: str) -> None:
        """Delete a source."""
        source = await self.get_source(source_id)
        if source:
            await self.db.delete(source)
            await self.db.flush()