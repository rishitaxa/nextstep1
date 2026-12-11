"""End-to-end integration tests."""
from __future__ = annotations

import pytest
from httpx import AsyncClient


class TestE2EFlow:
    @pytest.mark.asyncio
    async def test_full_user_flow(self, client: AsyncClient):
        """Test: Register -> Verify -> Onboard -> Get Feed -> Match -> Feedback"""
        
        # 1. Register
        register_resp = await client.post(
            "/api/v1/auth/register",
            json={"email": "e2e@example.com", "password": "TestPass123!"},
        )
        assert register_resp.status_code == 201
        
        # 2. Simulate email verification (in real app, would click link)
        # For testing, we'll directly verify via API
        from app.core.security import create_verification_token
        from app.services.auth import AuthService
        from app.core.db import async_session_maker
        
        async with async_session_maker() as db:
            auth_service = AuthService(db)
            user = await auth_service.get_user_by_email("e2e@example.com")
            token = create_verification_token("e2e@example.com")
            verify_resp = await client.post(
                "/api/v1/auth/verify-email",
                json={"token": token},
            )
            assert verify_resp.status_code == 200
        
        # 3. Login
        login_resp = await client.post(
            "/api/v1/auth/login",
            json={"email": "e2e@example.com", "password": "TestPass123!"},
        )
        assert login_resp.status_code == 200
        
        # 4. Complete onboarding (update profile)
        profile_data = {
            "desired_roles": ["Software Engineer"],
            "skills": ["Python", "React", "PostgreSQL"],
            "graduation_year": 2024,
            "years_experience": 1,
            "employment_types": ["full_time", "internship"],
            "preferred_locations": ["San Francisco", "Remote"],
            "remote_ok": True,
            "notify_email": True,
            "notify_frequency": "daily",
            "timezone": "America/Los_Angeles",
            "min_match_score": 60,
        }
        profile_resp = await client.put("/api/v1/profile", json=profile_data)
        assert profile_resp.status_code == 200
        
        # 5. Get feed (should have sample jobs)
        feed_resp = await client.get("/api/v1/jobs")
        assert feed_resp.status_code == 200
        feed_data = feed_resp.json()
        assert "items" in feed_data
        assert len(feed_data["items"]) > 0
        
        # 6. Verify match scores exist
        job = feed_data["items"][0]
        assert "match_score" in job
        assert job["match_score"] is not None
        
        # 7. Get job detail
        job_id = job["id"]
        detail_resp = await client.get(f"/api/v1/jobs/{job_id}")
        assert detail_resp.status_code == 200
        detail = detail_resp.json()
        assert detail["match_score"] is not None
        assert "breakdown" in detail
        
        # 8. Submit feedback (save)
        feedback_resp = await client.post(
            f"/api/v1/jobs/{job_id}/feedback",
            json={"action": "saved"},
        )
        assert feedback_resp.status_code == 200
        
        # 9. Get saved jobs
        saved_resp = await client.get("/api/v1/jobs/saved")
        assert saved_resp.status_code == 200
        saved = saved_resp.json()
        assert len(saved) == 1
        
        # 10. Hide job
        feedback_resp = await client.post(
            f"/api/v1/jobs/{job_id}/feedback",
            json={"action": "hidden"},
        )
        assert feedback_resp.status_code == 200
        
        # 11. Verify hidden job not in feed
        feed_resp2 = await client.get("/api/v1/jobs")
        feed_data2 = feed_resp2.json()
        job_ids = [j["id"] for j in feed_data2["items"]]
        assert job_id not in job_ids
        
        # 12. Test skill search
        skills_resp = await client.get("/api/v1/skills?q=python")
        assert skills_resp.status_code == 200
        skills = skills_resp.json()["skills"]
        assert len(skills) > 0
        
        # 13. Test health endpoints
        health_resp = await client.get("/api/v1/health")
        assert health_resp.status_code == 200
        assert health_resp.json()["status"] == "healthy"
        
        ready_resp = await client.get("/api/v1/ready")
        assert ready_resp.status_code == 200
        assert ready_resp.json()["status"] == "ready"