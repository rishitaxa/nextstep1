"""Application configuration using Pydantic Settings."""
from __future__ import annotations

import os
from functools import lru_cache
from typing import List, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic_extra_types.color import Color


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_env: str = Field(default="development", alias="APP_ENV")
    frontend_url: str = Field(default="http://localhost:3000", alias="FRONTEND_URL")
    cookie_domain: str = Field(default="localhost", alias="COOKIE_DOMAIN")

    # Database
    database_url: str = Field(alias="DATABASE_URL")
    postgres_password: str = Field(alias="POSTGRES_PASSWORD")

    # Redis
    redis_url: str = Field(alias="REDIS_URL")

    # Authentication
    jwt_secret: str = Field(alias="JWT_SECRET")
    jwt_refresh_secret: str = Field(alias="JWT_REFRESH_SECRET")
    access_token_expire_minutes: int = Field(default=15, alias="ACCESS_TOKEN_EXPIRE_MINUTES")
    refresh_token_expire_days: int = Field(default=7, alias="REFRESH_TOKEN_EXPIRE_DAYS")

    # AI / LLM
    anthropic_api_key: Optional[str] = Field(default=None, alias="ANTHROPIC_API_KEY")
    anthropic_model: str = Field(default="claude-3-5-sonnet-20241022", alias="ANTHROPIC_MODEL")
    anthropic_max_tokens: int = Field(default=4096, alias="ANTHROPIC_MAX_TOKENS")

    # Embeddings
    embedding_provider: str = Field(default="local", alias="EMBEDDING_PROVIDER")
    embedding_api_key: Optional[str] = Field(default=None, alias="EMBEDDING_API_KEY")
    embedding_model: str = Field(default="voyage-3", alias="EMBEDDING_MODEL")
    embedding_dimensions: int = Field(default=1536, alias="EMBEDDING_DIMENSIONS")

    # Email
    sendgrid_api_key: Optional[str] = Field(default=None, alias="SENDGRID_API_KEY")
    sendgrid_from_email: str = Field(default="noreply@localhost", alias="SENDGRID_FROM_EMAIL")
    sendgrid_from_name: str = Field(default="NextStep", alias="SENDGRID_FROM_NAME")

    # Production domains
    frontend_domain: Optional[str] = Field(default=None, alias="FRONTEND_DOMAIN")
    api_domain: Optional[str] = Field(default=None, alias="API_DOMAIN")
    email: Optional[str] = Field(default=None, alias="EMAIL")

    # GitHub
    github_repository_owner: Optional[str] = Field(default=None, alias="GITHUB_REPOSITORY_OWNER")
    image_tag: str = Field(default="latest", alias="IMAGE_TAG")

    # Monitoring
    sentry_dsn: Optional[str] = Field(default=None, alias="SENTRY_DSN")

    # LLM Cost Control
    llm_daily_budget_usd: float = Field(default=50.0, alias="LLM_DAILY_BUDGET_USD")

    # Demo seeding
    seed_demo: bool = Field(default=True, alias="SEED_DEMO")

    @field_validator("app_env")
    @classmethod
    def validate_app_env(cls, v: str) -> str:
        if v not in ("development", "production"):
            raise ValueError("APP_ENV must be 'development' or 'production'")
        return v

    @field_validator("jwt_secret", "jwt_refresh_secret")
    @classmethod
    def validate_jwt_secrets(cls, v: str, info) -> str:
        field_name = info.field_name
        if cls._is_production() and (not v or v.startswith("dev-") or len(v) < 32):
            raise ValueError(f"{field_name} must be at least 32 characters and not a default value in production")
        return v

    @field_validator("embedding_provider")
    @classmethod
    def validate_embedding_provider(cls, v: str) -> str:
        if v not in ("local", "anthropic", "openai"):
            raise ValueError("EMBEDDING_PROVIDER must be 'local', 'anthropic', or 'openai'")
        return v

    @classmethod
    def _is_production(cls) -> bool:
        return os.getenv("APP_ENV", "development") == "production"

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def cors_origins(self) -> List[str]:
        if self.is_production and self.frontend_domain:
            return [f"https://{self.frontend_domain}"]
        return [self.frontend_url]

    @property
    def cookie_domain_effective(self) -> Optional[str]:
        """Get effective cookie domain (None for localhost to work with browsers)."""
        if self.is_production:
            return self.cookie_domain
        return None  # Browsers don't accept domain=localhost

    @property
    def database_url_sync(self) -> str:
        """Convert async URL to sync for Alembic."""
        return self.database_url.replace("postgresql+asyncpg://", "postgresql://")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()