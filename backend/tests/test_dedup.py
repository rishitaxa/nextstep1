"""Deduplication tests."""
from __future__ = annotations

import pytest

from app.services.dedup.service import DedupService
from app.services.normalize import normalize_job


class TestCanonicalHash:
    def test_exact_match(self):
        service = DedupService(None)
        hash1 = service.compute_canonical_hash("Company A", "Software Engineer", "San Francisco", "full_time")
        hash2 = service.compute_canonical_hash("Company A", "Software Engineer", "San Francisco", "full_time")
        assert hash1 == hash2

    def test_different_company(self):
        service = DedupService(None)
        hash1 = service.compute_canonical_hash("Company A", "Software Engineer", "SF", "full_time")
        hash2 = service.compute_canonical_hash("Company B", "Software Engineer", "SF", "full_time")
        assert hash1 != hash2

    def test_different_title(self):
        service = DedupService(None)
        hash1 = service.compute_canonical_hash("Company A", "Software Engineer", "SF", "full_time")
        hash2 = service.compute_canonical_hash("Company A", "Senior Software Engineer", "SF", "full_time")
        assert hash1 != hash2

    def test_case_insensitive(self):
        service = DedupService(None)
        hash1 = service.compute_canonical_hash("COMPANY A", "SOFTWARE ENGINEER", "SF", "FULL_TIME")
        hash2 = service.compute_canonical_hash("company a", "software engineer", "sf", "full_time")
        assert hash1 == hash2


class TestNormalizeJob:
    def test_title_normalization(self):
        job = {"title": "  Senior  Software  Engineer  ", "company": "Test", "description": "Desc"}
        normalized = normalize_job(job)
        assert normalized["title_normalized"] == "senior software engineer"

    def test_skill_normalization(self):
        job = {
            "title": "Test",
            "company": "Test",
            "description": "Desc",
            "required_skills": ["PYTHON", "javaScript", "React.js", "k8s"],
            "preferred_skills": ["aws", "GCP"],
        }
        normalized = normalize_job(job)
        assert "Python" in normalized["required_skills"]
        assert "JavaScript" in normalized["required_skills"]
        assert "React" in normalized["required_skills"]
        assert "Kubernetes" in normalized["required_skills"]
        assert "AWS" in normalized["preferred_skills"]
        assert "Google Cloud Platform" in normalized["preferred_skills"]

    def test_salary_parsing(self):
        job = {
            "title": "Test",
            "company": "Test",
            "description": "Desc",
            "salary_min": "$120,000",
            "salary_max": "150000",
        }
        normalized = normalize_job(job)
        assert normalized["salary_min"] == 120000
        assert normalized["salary_max"] == 150000

    def test_date_parsing(self):
        job = {
            "title": "Test",
            "company": "Test",
            "description": "Desc",
            "posted_at": "2024-01-15T10:00:00Z",
        }
        normalized = normalize_job(job)
        assert normalized["posted_at"] is not None
        assert normalized["posted_at"].year == 2024


class TestCosineSimilarity:
    def test_identical_vectors(self):
        service = DedupService(None)
        vec = [0.1, 0.2, 0.3, 0.4, 0.5]
        sim = service._cosine_similarity(vec, vec)
        assert abs(sim - 1.0) < 0.001

    def test_orthogonal_vectors(self):
        service = DedupService(None)
        vec1 = [1.0, 0.0, 0.0]
        vec2 = [0.0, 1.0, 0.0]
        sim = service._cosine_similarity(vec1, vec2)
        assert abs(sim - 0.0) < 0.001

    def test_opposite_vectors(self):
        service = DedupService(None)
        vec1 = [1.0, 0.0]
        vec2 = [-1.0, 0.0]
        sim = service._cosine_similarity(vec1, vec2)
        assert abs(sim - (-1.0)) < 0.001