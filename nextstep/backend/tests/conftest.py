"""Pytest configuration and fixtures."""
from __future__ = annotations

import asyncio
from typing import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import get_settings
from app.core.db import Base, get_db
from app.main import app
from app.models import *  # noqa


settings = get_settings()

# Test database URL
TEST_DATABASE_URL = "postgresql+asyncpg://nextstep:postgres@localhost:5432/nextstep_test"


@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session")
async def test_engine():
    """Create test database engine."""
    engine = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(test_engine) -> AsyncGenerator[AsyncSession, None]:
    """Create a test database session."""
    async_session = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with async_session() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Create a test client with overridden database."""
    
    async def override_get_db():
        yield db_session
    
    app.dependency_overrides[get_db] = override_get_db
    
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac
    
    app.dependency_overrides.clear()


@pytest.fixture
def mock_anthropic(monkeypatch):
    """Mock Anthropic API for testing."""
    class MockResponse:
        def __init__(self, content):
            self.content = content
    
    class MockClient:
        async def ainvoke(self, prompt):
            # Return deterministic responses based on prompt
            if "JobSchema" in prompt or "job posting" in prompt.lower():
                return MockResponse('{"title": "Test Job", "company": "Test Corp", "description": "Test description", "city": "San Francisco", "country": "US", "remote_type": "remote", "employment_type": "full_time", "seniority": "mid", "min_years": 2, "max_years": 5, "grad_year_min": 2020, "grad_year_max": 2023, "required_skills": ["Python", "React"], "preferred_skills": ["AWS"], "salary_min": 120000, "salary_max": 150000, "currency": "USD", "apply_url": "https://test.com/apply", "posted_at": "2024-01-15T10:00:00Z"}')
            elif "CandidateProfileSchema" in prompt or "resume" in prompt.lower():
                return MockResponse('{"desired_roles": ["Software Engineer"], "skills": ["Python", "React"], "graduation_year": 2024, "years_experience": 2, "employment_types": ["full_time"], "preferred_locations": ["Remote"], "remote_ok": true, "min_match_score": 60}')
            elif "MatchExplanationSchema" in prompt or "match explanation" in prompt.lower():
                return MockResponse('{"reason": "Strong match for your Python and React skills."}')
            return MockResponse("{}")
    
    monkeypatch.setattr("langchain_anthropic.ChatAnthropic", lambda **kwargs: MockClient())


# Test data factories
def create_test_user(email: str = "test@example.com") -> dict:
    return {
        "email": email,
        "password": "TestPass123!",
    }


def create_test_profile() -> dict:
    return {
        "desired_roles": ["Software Engineer", "Backend Engineer"],
        "skills": ["Python", "JavaScript", "PostgreSQL", "Docker"],
        "graduation_year": 2024,
        "years_experience": 2,
        "employment_types": ["full_time", "internship"],
        "preferred_locations": ["San Francisco", "Remote"],
        "remote_ok": True,
        "notify_email": True,
        "notify_frequency": "daily",
        "timezone": "America/Los_Angeles",
        "min_match_score": 60,
    }


def create_test_job() -> dict:
    return {
        "title": "Senior Software Engineer",
        "title_normalized": "senior software engineer",
        "company": "TechCorp",
        "description": "We are looking for a Senior Software Engineer...",
        "city": "San Francisco",
        "country": "US",
        "remote_type": "hybrid",
        "employment_type": "full_time",
        "seniority": "senior",
        "min_years": 5,
        "max_years": 10,
        "grad_year_min": 2015,
        "grad_year_max": 2020,
        "required_skills": ["Python", "Go", "PostgreSQL", "Kubernetes"],
        "preferred_skills": ["AWS", "GraphQL"],
        "salary_min": 150000,
        "salary_max": 220000,
        "currency": "USD",
        "apply_url": "https://techcorp.com/jobs/senior-se",
        "posted_at": "2024-01-15T10:00:00Z",
    }