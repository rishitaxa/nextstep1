"""Lever job board connector."""
from __future__ = annotations

from typing import Dict, Any, List, Optional
import httpx

from app.connectors.base.connector import BaseConnector, ConnectorResult
from app.core.logging import get_logger


logger = get_logger(__name__)


class LeverConnector(BaseConnector):
    """Lever job board connector."""
    connector_class = "LeverConnector"

    def __init__(self, config: Dict[str, Any], company_name: Optional[str] = None):
        super().__init__(config, company_name)
        self.site = config.get("site")
        if not self.site:
            raise ValueError("LeverConnector requires 'site' in config")

        self.base_url = f"https://api.lever.co/v0/postings/{self.site}"
        self.headers = {"User-Agent": "NextStep/1.0 (Job Discovery Platform)"}

    async def validate_config(self) -> List[str]:
        errors = []
        if not self.site:
            errors.append("Missing site")
        return errors

    async def fetch(self) -> ConnectorResult:
        jobs = []
        errors = []
        raw_responses = []

        try:
            async with httpx.AsyncClient(timeout=30.0, headers=self.headers) as client:
                params = {"mode": "json"}
                response = await client.get(self.base_url, params=params)
                response.raise_for_status()
                data = response.json()
                raw_responses.append(data)

                for job_data in data:
                    try:
                        job = self._parse_job(job_data)
                        if job:
                            jobs.append(job)
                    except Exception as e:
                        errors.append(f"Failed to parse job {job_data.get('id')}: {e}")
                        logger.warning("Lever parse error", job_id=job_data.get("id"), error=str(e))

        except httpx.HTTPStatusError as e:
            errors.append(f"HTTP {e.response.status_code}: {e.response.text}")
        except Exception as e:
            errors.append(f"Fetch failed: {e}")

        return ConnectorResult(jobs=jobs, errors=errors, raw_responses=raw_responses)

    def _parse_job(self, job_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Parse Lever job data."""
        apply_url = job_data.get("applyUrl") or job_data.get("hostedUrl")
        if not apply_url:
            return None

        # Location
        location = job_data.get("categories", {}).get("location", "")
        city = location.split(",")[0].strip() if location else None

        # Commitment/employment type
        commitment = job_data.get("categories", {}).get("commitment", "").lower()
        team = job_data.get("categories", {}).get("team", "")

        return self._build_job_dict({
            "id": job_data.get("id", ""),
            "title": job_data.get("text", ""),
            "company": self.company_name or job_data.get("company", ""),
            "description": job_data.get("descriptionPlain", "") or job_data.get("description", ""),
            "city": city,
            "country": "US",
            "remote_type": self._infer_remote_type(job_data.get("text", ""), job_data.get("descriptionPlain", "")),
            "employment_type": self._map_commitment(commitment),
            "seniority": self._infer_seniority(job_data.get("text", "")),
            "apply_url": apply_url,
            "posted_at": job_data.get("createdAt"),
            "required_skills": [],
            "preferred_skills": [],
        })

    def _infer_remote_type(self, title: str, description: str) -> str:
        text = f"{title} {description}".lower()
        if any(kw in text for kw in ["remote", "work from home", "anywhere", "distributed"]):
            return "remote"
        if "hybrid" in text:
            return "hybrid"
        return "onsite"

    def _map_commitment(self, commitment: str) -> str:
        if "intern" in commitment:
            return "internship"
        if "contract" in commitment:
            return "contract"
        if "part" in commitment:
            return "part_time"
        return "full_time"

    def _infer_seniority(self, title: str) -> Optional[str]:
        title_lower = title.lower()
        if "intern" in title_lower:
            return "intern"
        if any(kw in title_lower for kw in ["junior", "jr", "entry"]):
            return "junior"
        if any(kw in title_lower for kw in ["senior", "sr", "lead"]):
            return "senior"
        if "principal" in title_lower:
            return "principal"
        if "staff" in title_lower:
            return "staff"
        return None