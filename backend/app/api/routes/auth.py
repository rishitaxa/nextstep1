"""Authentication routes."""
from __future__ import annotations

from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.redis import rate_limit_check
from app.core.security import (
    ACCESS_TOKEN_TYPE,
    REFRESH_TOKEN_TYPE,
    create_access_token,
    create_refresh_token,
    create_reset_token,
    create_verification_token,
    verify_refresh_token,
    verify_reset_token,
    verify_verification_token,
)
from app.schemas.auth import (
    AuthResponse,
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    RegisterRequest,
    ResetPasswordRequest,
    Token,
    VerifyEmailRequest,
)
from app.schemas.common import ErrorResponse
from app.api.deps import get_db, get_current_user_id
from app.services.auth import AuthService
from app.services.email import EmailService

router = APIRouter(prefix="/auth", tags=["auth"])
settings = get_settings()


def set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    """Set authentication cookies."""
    cookie_kwargs = {
        "httponly": True,
        "secure": settings.is_production,
        "samesite": "lax",
        "domain": settings.cookie_domain if settings.is_production else None,
    }

    response.set_cookie(
        "access_token",
        access_token,
        max_age=settings.access_token_expire_minutes * 60,
        **cookie_kwargs,
    )
    response.set_cookie(
        "refresh_token",
        refresh_token,
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
        **cookie_kwargs,
    )


def clear_auth_cookies(response: Response) -> None:
    """Clear authentication cookies."""
    cookie_kwargs = {
        "httponly": True,
        "secure": settings.is_production,
        "samesite": "lax",
        "domain": settings.cookie_domain if settings.is_production else None,
    }
    response.delete_cookie("access_token", **cookie_kwargs)
    response.delete_cookie("refresh_token", **cookie_kwargs)


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    responses={400: {"model": ErrorResponse}, 429: {"model": ErrorResponse}},
)
async def register(
    request: Request,
    response: Response,
    data: RegisterRequest,
    db: AsyncSession = Depends(get_db),
) -> AuthResponse:
    """Register a new user."""
    # Rate limiting
    client_ip = request.client.host if request.client else "unknown"
    allowed, _ = await rate_limit_check(f"ratelimit:auth:register:{client_ip}", 5, 3600)
    if not allowed:
        raise HTTPException(status_code=429, detail="Too many registration attempts. Try again later.")

    auth_service = AuthService(db)

    # Check if user exists
    existing = await auth_service.get_user_by_email(data.email)
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    # Create user
    user = await auth_service.create_user(data.email, data.password)

    # Create empty profile
    await auth_service.create_profile(user.id)

    # Send verification email
    email_service = EmailService()
    verification_token = create_verification_token(data.email)
    await email_service.send_verification_email(data.email, verification_token)

    # Generate tokens
    access_token = create_access_token(str(user.id))
    refresh_token = create_refresh_token(str(user.id))

    # Store refresh token
    await auth_service.store_refresh_token(user.id, refresh_token)

    set_auth_cookies(response, access_token, refresh_token)

    return AuthResponse(
        id=str(user.id),
        email=user.email,
        email_verified=user.email_verified,
        created_at=user.created_at,
    )


@router.post(
    "/login",
    response_model=AuthResponse,
    responses={401: {"model": ErrorResponse}, 429: {"model": ErrorResponse}},
)
async def login(
    request: Request,
    response: Response,
    data: LoginRequest,
    db: AsyncSession = Depends(get_db),
) -> AuthResponse:
    """Log in a user."""
    # Rate limiting
    client_ip = request.client.host if request.client else "unknown"
    allowed, _ = await rate_limit_check(f"ratelimit:auth:login:{client_ip}", 10, 300)
    if not allowed:
        raise HTTPException(status_code=429, detail="Too many login attempts. Try again later.")

    auth_service = AuthService(db)
    user = await auth_service.authenticate(data.email, data.password)

    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    if not user.email_verified:
        raise HTTPException(status_code=401, detail="Email not verified. Check your inbox for verification link.")

    # Generate tokens
    access_token = create_access_token(str(user.id))
    refresh_token = create_refresh_token(str(user.id))

    # Store refresh token
    await auth_service.store_refresh_token(user.id, refresh_token)

    set_auth_cookies(response, access_token, refresh_token)

    return AuthResponse(
        id=str(user.id),
        email=user.email,
        email_verified=user.email_verified,
        created_at=user.created_at,
    )


@router.post(
    "/refresh",
    response_model=Token,
    responses={401: {"model": ErrorResponse}},
)
async def refresh(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> Token:
    """Refresh access token using refresh token."""
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise HTTPException(status_code=401, detail="Refresh token not found")

    user_id = verify_refresh_token(refresh_token)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")

    auth_service = AuthService(db)
    stored_token = await auth_service.get_refresh_token(user_id)

    if not stored_token or stored_token != refresh_token:
        raise HTTPException(status_code=401, detail="Refresh token revoked")

    # Rotate refresh token
    new_access_token = create_access_token(user_id)
    new_refresh_token = create_refresh_token(user_id)

    await auth_service.store_refresh_token(user_id, new_refresh_token)

    set_auth_cookies(response, new_access_token, new_refresh_token)

    return Token(
        access_token=new_access_token,
        refresh_token=new_refresh_token,
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post(
    "/logout",
    response_model=MessageResponse,
)
async def logout(
    request: Request,
    response: Response,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Log out the current user."""
    auth_service = AuthService(db)
    await auth_service.revoke_refresh_token(user_id)
    clear_auth_cookies(response)
    return MessageResponse(message="Logged out successfully")


@router.post(
    "/forgot-password",
    response_model=MessageResponse,
    responses={429: {"model": ErrorResponse}},
)
async def forgot_password(
    request: Request,
    data: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Request a password reset."""
    # Rate limiting
    client_ip = request.client.host if request.client else "unknown"
    allowed, _ = await rate_limit_check(f"ratelimit:auth:forgot:{client_ip}", 3, 3600)
    if not allowed:
        raise HTTPException(status_code=429, detail="Too many requests. Try again later.")

    auth_service = AuthService(db)
    user = await auth_service.get_user_by_email(data.email)

    # Always return success to prevent email enumeration
    if user:
        reset_token = create_reset_token(data.email)
        email_service = EmailService()
        await email_service.send_password_reset_email(data.email, reset_token)

    return MessageResponse(message="If the email exists, a password reset link has been sent")


@router.post(
    "/reset-password",
    response_model=MessageResponse,
    responses={400: {"model": ErrorResponse}},
)
async def reset_password(
    data: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Reset password with token."""
    email = verify_reset_token(data.token)
    if not email:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")

    auth_service = AuthService(db)
    user = await auth_service.get_user_by_email(email)
    if not user:
        raise HTTPException(status_code=400, detail="Invalid reset token")

    await auth_service.update_password(user.id, data.password)
    await auth_service.revoke_refresh_token(user.id)

    return MessageResponse(message="Password reset successfully. Please log in with your new password.")


@router.post(
    "/verify-email",
    response_model=MessageResponse,
    responses={400: {"model": ErrorResponse}},
)
async def verify_email(
    data: VerifyEmailRequest,
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Verify email with token."""
    email = verify_verification_token(data.token)
    if not email:
        raise HTTPException(status_code=400, detail="Invalid or expired verification token")

    auth_service = AuthService(db)
    user = await auth_service.get_user_by_email(email)
    if not user:
        raise HTTPException(status_code=400, detail="Invalid verification token")

    if user.email_verified:
        return MessageResponse(message="Email already verified")

    await auth_service.verify_email(user.id)
    return MessageResponse(message="Email verified successfully. You can now log in.")


@router.post(
    "/resend-verification",
    response_model=MessageResponse,
    responses={429: {"model": ErrorResponse}},
)
async def resend_verification(
    request: Request,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> MessageResponse:
    """Resend verification email."""
    # Rate limiting
    allowed, _ = await rate_limit_check(f"ratelimit:auth:resend:{user_id}", 2, 3600)
    if not allowed:
        raise HTTPException(status_code=429, detail="Too many requests. Try again later.")

    auth_service = AuthService(db)
    user = await auth_service.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user.email_verified:
        return MessageResponse(message="Email already verified")

    verification_token = create_verification_token(user.email)
    email_service = EmailService()
    await email_service.send_verification_email(user.email, verification_token)

    return MessageResponse(message="Verification email sent")