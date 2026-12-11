"""Job normalization utilities."""
from __future__ = annotations

import re
from datetime import datetime
from typing import Dict, Any, List, Optional

from app.core.logging import get_logger


logger = get_logger(__name__)

# Skill alias mapping (subset - full list in seed.py)
SKILL_ALIASES = {
    "js": "javascript",
    "ts": "typescript",
    "py": "python",
    "node": "node.js",
    "nodejs": "node.js",
    "reactjs": "react",
    "vuejs": "vue",
    "nextjs": "next.js",
    "k8s": "kubernetes",
    "kubernetes": "kubernetes",
    "tf": "terraform",
    "ml": "machine learning",
    "ai": "artificial intelligence",
    "dl": "deep learning",
    "nlp": "natural language processing",
    "cv": "computer vision",
    "db": "database",
    "sql": "sql",
    "nosql": "nosql",
    "ci/cd": "ci/cd",
    "cicd": "ci/cd",
    "aws": "aws",
    "gcp": "google cloud platform",
    "azure": "microsoft azure",
    "gh": "github",
    "gitlab": "gitlab",
    "bb": "bitbucket",
    "jira": "jira",
    "rest": "rest api",
    "graphql": "graphql",
    "grpc": "grpc",
    "oauth": "oauth",
    "jwt": "jwt",
    "tdd": "test driven development",
    "bdd": "behavior driven development",
}


def normalize_job(job_data: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize job data."""
    normalized = {}

    # Title normalization
    title = job_data.get("title", "").strip()
    normalized["title"] = title
    normalized["title_normalized"] = _normalize_title(title)

    # Company
    normalized["company"] = job_data.get("company", "").strip()

    # Description
    normalized["description"] = job_data.get("description", "").strip()

    # Location
    normalized["city"] = job_data.get("city")
    normalized["country"] = job_data.get("country", "US")

    # Remote type
    normalized["remote_type"] = job_data.get("remote_type", "onsite")

    # Employment type
    normalized["employment_type"] = job_data.get("employment_type", "full_time")

    # Seniority
    normalized["seniority"] = job_data.get("seniority")

    # Experience years
    normalized["min_years"] = _parse_years(job_data.get("min_years"))
    normalized["max_years"] = _parse_years(job_data.get("max_years"))

    # Graduation year
    normalized["grad_year_min"] = _parse_grad_year(job_data.get("grad_year_min"))
    normalized["grad_year_max"] = _parse_grad_year(job_data.get("grad_year_max"))

    # Skills
    normalized["required_skills"] = _normalize_skills(job_data.get("required_skills", []))
    normalized["preferred_skills"] = _normalize_skills(job_data.get("preferred_skills", []))

    # Salary
    normalized["salary_min"] = _parse_salary(job_data.get("salary_min"))
    normalized["salary_max"] = _parse_salary(job_data.get("salary_max"))
    normalized["currency"] = job_data.get("currency", "USD")

    # Apply URL
    normalized["apply_url"] = job_data.get("apply_url", "")

    # Posted date
    normalized["posted_at"] = _parse_datetime(job_data.get("posted_at"))

    return normalized


def _normalize_title(title: str) -> str:
    """Normalize job title for deduplication."""
    # Lowercase, remove special chars, collapse whitespace
    normalized = title.lower()
    normalized = re.sub(r"[^\w\s-]", "", normalized)
    normalized = re.sub(r"\s+", " ", normalized).strip()
    return normalized


def _parse_years(value: Any) -> Optional[int]:
    """Parse years of experience."""
    if value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        # Extract first number
        match = re.search(r"\d+", value)
        if match:
            return int(match.group())
    return None


def _parse_grad_year(value: Any) -> Optional[int]:
    """Parse graduation year."""
    if value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        match = re.search(r"20\d{2}", value)
        if match:
            return int(match.group())
    return None


def _parse_salary(value: Any) -> Optional[int]:
    """Parse salary to integer."""
    if value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        # Remove currency symbols, commas
        cleaned = re.sub(r"[^\d.]", "", value)
        try:
            return int(float(cleaned))
        except ValueError:
            return None
    return None


def _parse_datetime(value: Any) -> Optional[datetime]:
    """Parse datetime from various formats."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        formats = [
            "%Y-%m-%dT%H:%M:%S.%fZ",
            "%Y-%m-%dT%H:%M:%SZ",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%d",
            "%a, %d %b %Y %H:%M:%S %Z",
            "%a, %d %b %Y %H:%M:%S %z",
        ]
        for fmt in formats:
            try:
                return datetime.strptime(value, fmt)
            except ValueError:
                continue
    return None


def _normalize_skills(skills: List[str]) -> List[str]:
    """Normalize skill names using alias mapping."""
    normalized = []
    for skill in skills:
        if not skill:
            continue
        skill_lower = skill.lower().strip()
        # Apply alias mapping
        skill_normalized = SKILL_ALIASES.get(skill_lower, skill_lower)
        # Capitalize properly for known acronyms
        if skill_normalized in {"aws", "gcp", "sql", "nosql", "ci/cd", "rest", "graphql", "grpc", "oauth", "jwt", "tdd", "bdd", "ml", "ai", "dl", "nlp", "cv"}:
            skill_normalized = skill_normalized.upper()
        elif skill_normalized in {"javascript", "typescript", "python", "react", "vue", "angular", "node.js", "django", "flask", "fastapi", "postgresql", "mongodb", "redis", "elasticsearch", "kubernetes", "terraform", "ansible", "docker"}:
            skill_normalized = skill_normalized.title()
        normalized.append(skill_normalized)
    return list(dict.fromkeys(normalized))  # Deduplicate preserving order