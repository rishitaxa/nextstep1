"""Skills routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.skill import SkillResponse, SkillSearchResponse
from app.api.deps import get_db
from app.services.skill import SkillService

router = APIRouter(prefix="/skills", tags=["skills"])


@router.get(
    "",
    response_model=SkillSearchResponse,
)
async def search_skills(
    q: str = Query(..., min_length=1, description="Search query"),
    limit: int = Query(10, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
) -> SkillSearchResponse:
    """Search skills by name or alias."""
    skill_service = SkillService(db)
    skills = await skill_service.search_skills(q, limit)
    return SkillSearchResponse(skills=[SkillResponse.model_validate(s) for s in skills])


@router.get(
    "/popular",
    response_model=SkillSearchResponse,
)
async def get_popular_skills(
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
) -> SkillSearchResponse:
    """Get most popular skills."""
    skill_service = SkillService(db)
    skills = await skill_service.get_popular_skills(limit)
    return SkillSearchResponse(skills=[SkillResponse.model_validate(s) for s in skills])