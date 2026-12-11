"""Recommendation LangGraph for feed ranking."""
from __future__ = annotations

from typing import Dict, Any, List

from app.core.config import get_settings
from app.core.logging import get_logger


settings = get_settings()
logger = get_logger(__name__)


# Scoring weights (configurable)
WEIGHTS = {
    "skill_overlap": 0.40,
    "role_similarity": 0.25,
    "embedding_similarity": 0.20,
    "location_match": 0.10,
    "freshness": 0.05,
}


def compute_skill_overlap(candidate_skills: List[str], job_required: List[str], job_preferred: List[str]) -> float:
    """Compute skill overlap score (0-1)."""
    if not job_required and not job_preferred:
        return 0.5

    candidate_set = set(s.lower() for s in candidate_skills)
    required_set = set(s.lower() for s in job_required)
    preferred_set = set(s.lower() for s in job_preferred)

    # Required skills weight 1.0, preferred 0.5
    required_matches = len(candidate_set & required_set)
    preferred_matches = len(candidate_set & preferred_set)

    total_required_weight = len(required_set) * 1.0
    total_preferred_weight = len(preferred_set) * 0.5
    total_weight = total_required_weight + total_preferred_weight

    if total_weight == 0:
        return 0.5

    score = (required_matches * 1.0 + preferred_matches * 0.5) / total_weight
    return min(score, 1.0)


def compute_role_similarity(candidate_roles: List[str], job_title: str) -> float:
    """Compute role similarity (simplified keyword matching)."""
    if not candidate_roles:
        return 0.5

    job_title_lower = job_title.lower()
    max_sim = 0.0

    for role in candidate_roles:
        role_lower = role.lower()
        # Simple token overlap
        role_tokens = set(role_lower.split())
        job_tokens = set(job_title_lower.split())
        if role_tokens and job_tokens:
            overlap = len(role_tokens & job_tokens) / len(role_tokens | job_tokens)
            max_sim = max(max_sim, overlap)

    return max_sim


def compute_location_match(
    candidate_locations: List[str],
    candidate_remote_ok: bool,
    job_city: str,
    job_country: str,
    job_remote_type: str,
) -> float:
    """Compute location match (0-1)."""
    if job_remote_type == "remote" or candidate_remote_ok:
        return 1.0

    if not candidate_locations:
        return 0.5

    job_location = f"{job_city}, {job_country}".lower().strip(", ")
    for loc in candidate_locations:
        if loc.lower() in job_location or job_location in loc.lower():
            return 1.0

    return 0.0


def compute_freshness_score(posted_at) -> float:
    """Compute freshness score based on job age (0-1)."""
    from datetime import datetime, timezone

    if not posted_at:
        return 0.5

    if isinstance(posted_at, str):
        posted_at = datetime.fromisoformat(posted_at.replace("Z", "+00:00"))

    age_days = (datetime.now(timezone.utc) - posted_at).days

    # Exponential decay: 1.0 at 0 days, 0.5 at ~7 days, 0.1 at ~30 days
    import math
    return math.exp(-age_days / 10.0)


async def score_match(
    candidate_profile: Dict[str, Any],
    job: Dict[str, Any],
    embedding_similarity: float = 0.5,
) -> Dict[str, Any]:
    """Score a candidate-job match."""
    skill_overlap = compute_skill_overlap(
        candidate_profile.get("skills", []),
        job.get("required_skills", []),
        job.get("preferred_skills", []),
    )

    role_similarity = compute_role_similarity(
        candidate_profile.get("desired_roles", []),
        job.get("title", ""),
    )

    location_match = compute_location_match(
        candidate_profile.get("preferred_locations", []),
        candidate_profile.get("remote_ok", True),
        job.get("city") or "",
        job.get("country") or "",
        job.get("remote_type", "onsite"),
    )

    freshness = compute_freshness_score(job.get("posted_at"))

    # Weighted score
    score = (
        WEIGHTS["skill_overlap"] * skill_overlap +
        WEIGHTS["role_similarity"] * role_similarity +
        WEIGHTS["embedding_similarity"] * embedding_similarity +
        WEIGHTS["location_match"] * location_match +
        WEIGHTS["freshness"] * freshness
    )

    score_100 = int(round(score * 100))

    # Missing skills
    candidate_skills = set(s.lower() for s in candidate_profile.get("skills", []))
    required_skills = set(s.lower() for s in job.get("required_skills", []))
    missing = list(required_skills - candidate_skills)

    return {
        "score": score_100,
        "breakdown": {
            "skill_overlap": round(skill_overlap, 3),
            "role_similarity": round(role_similarity, 3),
            "embedding_similarity": round(embedding_similarity, 3),
            "location_match": round(location_match, 3),
            "freshness": round(freshness, 3),
        },
        "missing_skills": missing[:10],
        "skill_overlap_pct": skill_overlap,
        "role_similarity_pct": role_similarity,
        "location_match_bool": location_match >= 0.5,
    }


async def rank_candidates_for_job(
    job: Dict[str, Any],
    candidates: List[Dict[str, Any]],
    top_k: int = 20,
) -> List[Dict[str, Any]]:
    """Rank candidates for a job (used for reverse matching)."""
    # This would be used if we ever need to notify employers
    # For now, we only do candidate -> job matching
    return []