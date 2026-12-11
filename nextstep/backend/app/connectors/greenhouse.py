"""Greenhouse job board connector."""
from __future__ = annotations

from typing import Dict, Any, List, Optional
import httpx

from app.connectors.base.connector import BaseConnector, ConnectorResult
from app.core.logging import get_logger


logger = get_logger(__name__)


class GreenhouseConnector(BaseConnector):
    """Greenhouse job board connector."""
    connector_class = "GreenhouseConnector"

    def __init__(self, config: Dict[str, Any], company_name: Optional[str] = None):
        super().__init__(config, company_name)
        self.board_token = config.get("board_token")
        if not self.board_token:
            raise ValueError("GreenhouseConnector requires 'board_token' in config")

        self.base_url = f"https://boards-api.greenhouse.io/v1/boards/{self.board_token}/jobs"
        self.headers = {"User-Agent": "NextStep/1.0 (Job Discovery Platform)"}

    async def validate_config(self) -> List[str]:
        errors = []
        if not self.board_token:
            errors.append("Missing board_token")
        return errors

    async def fetch(self) -> ConnectorResult:
        jobs = []
        errors = []
        raw_responses = []

        try:
            async with httpx.AsyncClient(timeout=30.0, headers=self.headers) as client:
                # Fetch all jobs
                params = {"content": "true"}  # Include full description
                response = await client.get(self.base_url, params=params)
                response.raise_for_status()
                data = response.json()
                raw_responses.append(data)

                for job_data in data.get("jobs", []):
                    try:
                        job = self._parse_job(job_data)
                        if job:
                            jobs.append(job)
                    except Exception as e:
                        errors.append(f"Failed to parse job {job_data.get('id')}: {e}")
                        logger.warning("Greenhouse parse error", job_id=job_data.get("id"), error=str(e))

        except httpx.HTTPStatusError as e:
            errors.append(f"HTTP {e.response.status_code}: {e.response.text}")
        except Exception as e:
            errors.append(f"Fetch failed: {e}")

        return ConnectorResult(jobs=jobs, errors=errors, raw_responses=raw_responses)

    def _parse_job(self, job_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Parse Greenhouse job data."""
        # Skip if no apply URL
        apply_url = job_data.get("absolute_url")
        if not apply_url:
            return None

        # Location
        location = job_data.get("location", {})
        city = location.get("name") if location else None

        # Parse metadata
        metadata = job_data.get("metadata", [])
        meta_dict = {m.get("name"): m.get("value") for m in metadata if isinstance(m, dict)}

        return self._build_job_dict({
            "id": str(job_data.get("id", "")),
            "title": job_data.get("title", ""),
            "company": self.company_name or job_data.get("company_name", ""),
            "description": job_data.get("content", ""),
            "city": city,
            "country": "US",  # Greenhouse doesn't always provide country
            "remote_type": self._infer_remote_type(job_data.get("title", ""), job_data.get("content", "")),
            "employment_type": self._infer_employment_type(job_data.get("title", ""), meta_dict),
            "seniority": self._infer_seniority(job_data.get("title", "")),
            "apply_url": apply_url,
            "posted_at": job_data.get("updated_at") or job_data.get("created_at"),
            "required_skills": [],  # Will be filled by LLM
            "preferred_skills": [],
        })

    def _infer_remote_type(self, title: str, description: str) -> str:
        text = f"{title} {description}".lower()
        if any(kw in text for kw in ["remote", "work from home", "distributed", "anywhere"]):
            return "remote"
        if any(kw in text for kw in ["hybrid", "flexible"]):
            return "hybrid"
        return "onsite"

    def _infer_employment_type(self, title: str, metadata: Dict[str, Any]) -> str:
        text = title.lower()
        if "intern" in text:
            return "internship"
        if "contract" in text or "contractor" in text:
            return "contract"
        if "part.time" in text or "part-time" in text:
            return "part_time"
        return "full_time"

    def _infer_seniority(self, title: str) -> Optional[str]:
        title_lower = title.lower()
        if "intern" in title_lower:
            return "intern"
        if any(kw in title_lower for kw in ["junior", "jr.", "entry"]):
            return "junior"
        if any(kw in title_lower for kw in ["senior", "sr.", "lead"]):
            return "senior"
        if "principal" in title_lower:
            return "principal"
        if "staff" in title_lower:
            return "staff"
        return None