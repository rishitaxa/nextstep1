"""NextStep FastAPI application."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import auth, users, profiles, jobs, matches, feedback, notifications, skills, sources, health
from app.core.config import get_settings
from app.core.db import close_db, init_db
from app.core.logging import get_logger
from app.core.redis import close_redis


settings = get_settings()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    logger.info("Starting NextStep API", env=settings.app_env)
    await init_db()
    yield
    # Shutdown
    logger.info("Shutting down NextStep API")
    await close_db()
    await close_redis()


app = FastAPI(
    title="NextStep API",
    description="Job discovery, matching, and alert platform for students",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if not settings.is_production else None,
    redoc_url="/redoc" if not settings.is_production else None,
    openapi_url="/openapi.json" if not settings.is_production else None,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["Content-Range", "X-Total-Count"],
)


# Exception handlers
@app.exception_handler(404)
async def not_found_handler(request, exc):
    return JSONResponse(status_code=404, content={"detail": "Not found"})


@app.exception_handler(500)
async def internal_error_handler(request, exc):
    logger.error("Internal server error", exc_info=exc)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


# Include routers
app.include_router(health.router, prefix="/api/v1")
app.include_router(auth.router, prefix="/api/v1")
app.include_router(users.router, prefix="/api/v1")
app.include_router(profiles.router, prefix="/api/v1")
app.include_router(jobs.router, prefix="/api/v1")
app.include_router(matches.router, prefix="/api/v1")
app.include_router(feedback.router, prefix="/api/v1")
app.include_router(notifications.router, prefix="/api/v1")
app.include_router(skills.router, prefix="/api/v1")
app.include_router(sources.router, prefix="/api/v1")


# Root endpoint
@app.get("/")
async def root():
    return {
        "name": "NextStep API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/v1/health",
    }