"""Profile routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.profile import ProfileResponse, ProfileUpdate, ResumeUploadResponse
from app.schemas.common import ErrorResponse
from app.api.deps import get_db, get_current_user_id
from app.services.profile import ProfileService
from app.services.resume import ResumeService

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get(
    "",
    response_model=ProfileResponse,
    responses={401: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_profile(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> ProfileResponse:
    """Get current user's profile."""
    profile_service = ProfileService(db)
    profile = await profile_service.get_profile(user_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return ProfileResponse.model_validate(profile)


@router.put(
    "",
    response_model=ProfileResponse,
    responses={401: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def update_profile(
    data: ProfileUpdate,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> ProfileResponse:
    """Update current user's profile."""
    profile_service = ProfileService(db)
    profile = await profile_service.update_profile(user_id, data)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    # Trigger re-matching
    from app.workers.tasks_match import rematch_user
    rematch_user.delay(user_id)

    return ProfileResponse.model_validate(profile)


@router.post(
    "/resume",
    response_model=ResumeUploadResponse,
    responses={400: {"model": ErrorResponse}, 401: {"model": ErrorResponse}, 413: {"model": ErrorResponse}, 429: {"model": ErrorResponse}},
)
async def upload_resume(
    file: UploadFile = File(...),
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> ResumeUploadResponse:
    """Upload and parse resume."""
    # Validate file type
    allowed_types = {
        "application/pdf": ".pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
        "text/plain": ".txt",
    }
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Invalid file type. Only PDF, DOCX, and TXT files are allowed.",
        )

    # Validate file size (max 5MB)
    max_size = 5 * 1024 * 1024
    content = await file.read()
    if len(content) > max_size:
        raise HTTPException(status_code=413, detail="File too large. Maximum size is 5MB.")

    # Extract text
    resume_service = ResumeService()
    text = await resume_service.extract_text(content, file.content_type)

    if not text or len(text.strip()) < 50:
        raise HTTPException(status_code=400, detail="Could not extract sufficient text from resume.")

    # Extract skills using AI (or fallback)
    skills = await resume_service.extract_skills(text)

    # Save to profile
    profile_service = ProfileService(db)
    await profile_service.update_resume_text(user_id, text, skills)

    return ResumeUploadResponse(
        extracted_text=text[:5000],  # Limit response size
        extracted_skills=skills,
    )