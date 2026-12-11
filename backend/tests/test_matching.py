"""Matching and scoring tests."""
from __future__ = annotations

import pytest

from app.agents.graph_recommend.graph import (
    compute_skill_overlap,
    compute_role_similarity,
    compute_location_match,
    compute_freshness_score,
    score_match,
)


class TestSkillOverlap:
    def test_exact_match(self):
        candidate = ["Python", "React", "PostgreSQL"]
        required = ["Python", "React"]
        preferred = ["PostgreSQL"]
        score = compute_skill_overlap(candidate, required, preferred)
        assert score == 1.0

    def test_partial_match(self):
        candidate = ["Python", "React"]
        required = ["Python", "React", "Go"]
        preferred = ["PostgreSQL"]
        score = compute_skill_overlap(candidate, required, preferred)
        # 2 required matched out of 3 (weight 1.0) = 2/3 = 0.666...
        assert 0.6 < score < 0.7

    def test_no_skills(self):
        candidate = []
        required = []
        preferred = []
        score = compute_skill_overlap(candidate, required, preferred)
        assert score == 0.5

    def test_case_insensitive(self):
        candidate = ["python", "REACT", "Postgresql"]
        required = ["Python", "React"]
        preferred = []
        score = compute_skill_overlap(candidate, required, preferred)
        assert score == 1.0


class TestRoleSimilarity:
    def test_exact_match(self):
        candidate = ["Software Engineer"]
        job_title = "Software Engineer"
        score = compute_role_similarity(candidate, job_title)
        assert score == 1.0

    def test_partial_match(self):
        candidate = ["Backend Engineer"]
        job_title = "Senior Backend Engineer"
        score = compute_role_similarity(candidate, job_title)
        assert 0.3 < score < 0.7

    def test_no_match(self):
        candidate = ["Data Scientist"]
        job_title = "Frontend Engineer"
        score = compute_role_similarity(candidate, job_title)
        assert score < 0.3

    def test_empty_candidate(self):
        candidate = []
        job_title = "Software Engineer"
        score = compute_role_similarity(candidate, job_title)
        assert score == 0.5


class TestLocationMatch:
    def test_remote_job_remote_ok(self):
        score = compute_location_match([], True, "Anywhere", "US", "remote")
        assert score == 1.0

    def test_hybrid_job_remote_ok(self):
        score = compute_location_match([], True, "SF", "US", "hybrid")
        assert score == 1.0

    def test_onsite_job_remote_ok(self):
        score = compute_location_match([], True, "SF", "US", "onsite")
        assert score == 1.0

    def test_exact_location_match(self):
        score = compute_location_match(["San Francisco"], False, "San Francisco", "US", "onsite")
        assert score == 1.0

    def test_no_location_match(self):
        score = compute_location_match(["New York"], False, "San Francisco", "US", "onsite")
        assert score == 0.0

    def test_no_preferences(self):
        score = compute_location_match([], False, "San Francisco", "US", "onsite")
        assert score == 0.5


class TestFreshnessScore:
    def test_recent_job(self):
        from datetime import datetime, timezone, timedelta
        posted = datetime.now(timezone.utc) - timedelta(days=1)
        score = compute_freshness_score(posted)
        assert score > 0.9

    def test_week_old_job(self):
        from datetime import datetime, timezone, timedelta
        posted = datetime.now(timezone.utc) - timedelta(days=7)
        score = compute_freshness_score(posted)
        assert 0.4 < score < 0.6

    def test_old_job(self):
        from datetime import datetime, timezone, timedelta
        posted = datetime.now(timezone.utc) - timedelta(days=30)
        score = compute_freshness_score(posted)
        assert score < 0.1

    def test_no_date(self):
        score = compute_freshness_score(None)
        assert score == 0.5


class TestScoreMatch:
    @pytest.mark.asyncio
    async def test_high_match(self):
        candidate = {
            "desired_roles": ["Software Engineer"],
            "skills": ["Python", "React", "PostgreSQL", "Docker"],
            "graduation_year": 2022,
            "years_experience": 3,
            "employment_types": ["full_time"],
            "preferred_locations": ["San Francisco"],
            "remote_ok": True,
        }
        job = {
            "title": "Software Engineer",
            "required_skills": ["Python", "React"],
            "preferred_skills": ["PostgreSQL", "Docker"],
            "employment_type": "full_time",
            "city": "San Francisco",
            "country": "US",
            "remote_type": "hybrid",
            "posted_at": "2024-01-15T10:00:00Z",
        }
        result = await score_match(candidate, job, 0.9)
        assert result["score"] >= 70
        assert "skill_overlap" in result["breakdown"]

    @pytest.mark.asyncio
    async def test_low_match(self):
        candidate = {
            "desired_roles": ["Data Scientist"],
            "skills": ["Python", "R", "Statistics"],
            "graduation_year": 2024,
            "years_experience": 0,
            "employment_types": ["internship"],
            "preferred_locations": ["New York"],
            "remote_ok": False,
        }
        job = {
            "title": "Senior Frontend Engineer",
            "required_skills": ["React", "TypeScript", "GraphQL"],
            "preferred_skills": ["Next.js", "Tailwind"],
            "employment_type": "full_time",
            "city": "San Francisco",
            "country": "US",
            "remote_type": "onsite",
            "posted_at": "2024-01-15T10:00:00Z",
        }
        result = await score_match(candidate, job, 0.3)
        assert result["score"] < 50