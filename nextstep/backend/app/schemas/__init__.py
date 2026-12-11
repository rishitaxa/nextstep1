"""Pydantic schemas for API."""
from app.schemas.auth import *
from app.schemas.user import *
from app.schemas.profile import *
from app.schemas.job import *
from app.schemas.match import *
from app.schemas.feedback import *
from app.schemas.notification import *
from app.schemas.skill import *
from app.schemas.source import *
from app.schemas.common import *

__all__ = [
    # Auth
    "Token",
    "TokenPayload",
    "RegisterRequest",
    "LoginRequest",
    "RefreshRequest",
    "ForgotPasswordRequest",
    "ResetPasswordRequest",
    "VerifyEmailRequest",
    # User
    "UserResponse",
    # Profile
    "ProfileResponse",
    "ProfileUpdate",
    "ProfileCreate",
    # Job
    "JobResponse",
    "JobDetailResponse",
    "JobSearchParams",
    # Match
    "MatchResponse",
    "MatchDetailResponse",
    # Feedback
    "FeedbackRequest",
    "FeedbackResponse",
    # Notification
    "NotificationResponse",
    # Skill
    "SkillResponse",
    "SkillSearchResponse",
    # Source
    "SourceResponse",
    "SourceCreate",
    "SourceUpdate",
    # Common
    "MessageResponse",
    "ErrorResponse",
    "PaginationParams",
    "CursorPage",
]