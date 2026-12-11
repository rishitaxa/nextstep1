"""Security utilities: password hashing, JWT tokens, token verification."""
from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple

from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import EmailStr

from app.core.config import get_settings


settings = get_settings()

# Password hashing
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

# Token constants
ALGORITHM = "HS256"
ACCESS_TOKEN_TYPE = "access"
REFRESH_TOKEN_TYPE = "refresh"
VERIFICATION_TOKEN_TYPE = "verification"
RESET_TOKEN_TYPE = "reset"


def hash_password(password: str) -> str:
    """Hash a password using Argon2."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(subject: str, expires_delta: Optional[timedelta] = None) -> str:
    """Create a JWT access token."""
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)

    to_encode = {
        "sub": subject,
        "type": ACCESS_TOKEN_TYPE,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "jti": secrets.token_urlsafe(16),
    }
    return jwt.encode(to_encode, settings.jwt_secret, algorithm=ALGORITHM)


def create_refresh_token(subject: str, expires_delta: Optional[timedelta] = None) -> str:
    """Create a JWT refresh token."""
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days)

    to_encode = {
        "sub": subject,
        "type": REFRESH_TOKEN_TYPE,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "jti": secrets.token_urlsafe(16),
    }
    return jwt.encode(to_encode, settings.jwt_refresh_secret, algorithm=ALGORITHM)


def create_verification_token(email: EmailStr) -> str:
    """Create an email verification token (expires in 24 hours)."""
    expire = datetime.now(timezone.utc) + timedelta(hours=24)
    to_encode = {
        "sub": email,
        "type": VERIFICATION_TOKEN_TYPE,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "jti": secrets.token_urlsafe(16),
    }
    return jwt.encode(to_encode, settings.jwt_secret, algorithm=ALGORITHM)


def create_reset_token(email: EmailStr) -> str:
    """Create a password reset token (expires in 1 hour)."""
    expire = datetime.now(timezone.utc) + timedelta(hours=1)
    to_encode = {
        "sub": email,
        "type": RESET_TOKEN_TYPE,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "jti": secrets.token_urlsafe(16),
    }
    return jwt.encode(to_encode, settings.jwt_secret, algorithm=ALGORITHM)


def decode_token(token: str, token_type: str, secret: Optional[str] = None) -> Optional[dict]:
    """Decode and validate a JWT token."""
    try:
        if secret is None:
            secret = settings.jwt_secret if token_type == ACCESS_TOKEN_TYPE else settings.jwt_refresh_secret

        payload = jwt.decode(token, secret, algorithms=[ALGORITHM])

        if payload.get("type") != token_type:
            return None

        return payload
    except JWTError:
        return None


def verify_access_token(token: str) -> Optional[str]:
    """Verify access token and return subject (user ID)."""
    payload = decode_token(token, ACCESS_TOKEN_TYPE)
    if payload:
        return payload.get("sub")
    return None


def verify_refresh_token(token: str) -> Optional[str]:
    """Verify refresh token and return subject (user ID)."""
    payload = decode_token(token, REFRESH_TOKEN_TYPE, settings.jwt_refresh_secret)
    if payload:
        return payload.get("sub")
    return None


def verify_verification_token(token: str) -> Optional[str]:
    """Verify email verification token and return email."""
    payload = decode_token(token, VERIFICATION_TOKEN_TYPE)
    if payload:
        return payload.get("sub")
    return None


def verify_reset_token(token: str) -> Optional[str]:
    """Verify password reset token and return email."""
    payload = decode_token(token, RESET_TOKEN_TYPE)
    if payload:
        return payload.get("sub")
    return None


def generate_secure_token(length: int = 32) -> str:
    """Generate a cryptographically secure random token."""
    return secrets.token_urlsafe(length)


def get_token_expiry(token_type: str) -> datetime:
    """Get the expiry datetime for a token type."""
    if token_type == ACCESS_TOKEN_TYPE:
        return datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    elif token_type == REFRESH_TOKEN_TYPE:
        return datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days)
    elif token_type == VERIFICATION_TOKEN_TYPE:
        return datetime.now(timezone.utc) + timedelta(hours=24)
    elif token_type == RESET_TOKEN_TYPE:
        return datetime.now(timezone.utc) + timedelta(hours=1)
    raise ValueError(f"Unknown token type: {token_type}")