"""User routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.user import UserResponse, UserDeleteResponse
from app.schemas.common import ErrorResponse
from app.api.deps import get_db, get_current_user, get_current_user_id
from app.services.auth import AuthService

router = APIRouter(prefix="/users", tags=["users"])


@router.get(
    "/me",
    response_model=UserResponse,
    responses={401: {"model": ErrorResponse}},
)
async def get_me(
    user = Depends(get_current_user),
) -> UserResponse:
    """Get current user."""
    return UserResponse(
        id=str(user.id),
        email=user.email,
        email_verified=user.email_verified,
        created_at=user.created_at,
    )


@router.delete(
    "/me",
    response_model=UserDeleteResponse,
    responses={401: {"model": ErrorResponse}},
)
async def delete_me(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> UserDeleteResponse:
    """Delete current user and all associated data."""
    auth_service = AuthService(db)
    await auth_service.delete_user(user_id)
    return UserDeleteResponse()