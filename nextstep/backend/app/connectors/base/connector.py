"""Base connector interface."""
from __future__ = annotations

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import logging

from app.core.logging import get_logger


logger = get_logger(__name__)


@dataclass
class ConnectorResult:
    """Result of a connector fetch operation."""
    jobs: List[Dict[str, Any]]
    errors: List[str]
    raw_responses: List[Dict[str, Any]]


class BaseConnector(ABC):
    """Base class for all job source connectors."""

    # Class attributes to be overridden
    connector_class: str = "BaseConnector"
    requires_tos_review: bool = False
    requires_partner_agreement: bool = False

    def __init__(self, config: Dict[str, Any], company_name: Optional[str] = None):
        self.config = config
        self.company_name = company_name
        self.session = None

    @abstractmethod
    async def fetch(self) -> ConnectorResult:
        """Fetch jobs from the source. Must be implemented by subclasses."""
        pass

    async def validate_config(self) -> List[str]:
        """Validate connector configuration. Return list of errors."""
        return []

    def _build_job_dict(self, raw_job: Dict[str, Any]) -> Dict[str, Any]:
        """Build standardized job dict from raw connector data. Override in subclass."""
        return {
            "external_id": raw_job.get("id", ""),
            "title": raw_job.get("title", ""),
            "company": self.company_name or raw_job.get("company", ""),
            "description": raw_job.get("description", ""),
            "city": raw_job.get("city"),
            "country": raw_job.get("country", "US"),
            "remote_type": raw_job.get("remote_type", "onsite"),
            "employment_type": raw_job.get("employment_type", "full_time"),
            "seniority": raw_job.get("seniority"),
            "min_years": raw_job.get("min_years"),
            "max_years": raw_job.get("max_years"),
            "grad_year_min": raw_job.get("grad_year_min"),
            "grad_year_max": raw_job.get("grad_year_max"),
            "required_skills": raw_job.get("required_skills", []),
            "preferred_skills": raw_job.get("preferred_skills", []),
            "salary_min": raw_job.get("salary_min"),
            "salary_max": raw_job.get("salary_max"),
            "currency": raw_job.get("currency", "USD"),
            "apply_url": raw_job.get("apply_url", ""),
            "posted_at": raw_job.get("posted_at"),
            "raw": raw_job,
        }

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()