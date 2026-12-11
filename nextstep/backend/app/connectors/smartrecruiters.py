"""SmartRecruiters job board connector."""
from __future__ = annotations

from typing import Dict, Any, List, Optional
import httpx

from app.connectors.base.connector import BaseConnector, ConnectorResult
from app.core.logging import get_logger


logger = get_logger(__name__)


class SmartRecruitersConnector(BaseConnector):
    """SmartRecruiters job board connector."""
    connector_class = "SmartRecruitersConnector"

    def __init__(self, config: Dict[str, Any], company_name: Optional[str] = None):
        super().__init__(config, company_name)
        self.company_id = config.get("company_id")
        if not self.company_id:
            raise ValueError("SmartRecruitersConnector requires 'company_id' in config")

        self.base_url = f"https://api.smartrecruiters.com/postings?companyId={self.company_id}"
        self.headers = {"User-Agent": "NextStep/1.0 (Job Discovery Platform)"}

    async def validate_config(self) -> List[str]:
        errors = []
        if not self.company_id:
            errors.append("Missing company_id")
        return errors

    async def fetch(self) -> ConnectorResult:
        jobs = []
        errors = []
        raw_responses = []

        try:
            async with httpx.AsyncClient(timeout=30.0, headers=self.headers) as client:
                params = {"limit": 100, "offset": 0}
                while True:
                    response = await client.get(self.base_url, params=params)
                    response.raise_for_status()
                    data = response.json()
                    raw_responses.append(data)

                    content = data.get("content", [])
                    if not content:
                        break

                    for job_data in content:
                        try:
                            job = self._parse_job(job_data)
                            if job:
                                jobs.append(job)
                        except Exception as e:
                            errors.append(f"Failed to parse job {job_data.get('id')}: {e}")
                            logger.warning("SmartRecruiters parse error", job_id=job_data.get("id"), error=str(e))

                    # Pagination
                    total = data.get("totalElements", 0)
                    params["offset"] += params["limit"]
                    if params["offset"] >= total:
                        break

        except httpx.HTTPStatusError as e:
            errors.append(f"HTTP {e.response.status_code}: {e.response.text}")
        except Exception as e:
            errors.append(f"Fetch failed: {e}")

        return ConnectorResult(jobs=jobs, errors=errors, raw_responses=raw_responses)

    def _parse_job(self, job_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Parse SmartRecruiters job data."""
        apply_url = job_data.get("applyUrl") or job_data.get("jobAd", {}).get("url")
        if not apply_url:
            return None

        # Location
        location = job_data.get("location", {})
        city = location.get("city") if location else None
        country = location.get("country") if location else "US"

        # Employment type
        emp_type = job_data.get("typeOfEmployment", {}).get("label", "").lower()
        if "intern" in emp_type:
            employment_type = "internship"
        elif "contract" in emp_type:
            employment_type = "contract"
        elif "part" in emp_type:
            employment_type = "part_time"
        else:
            employment_type = "full_time"

        # Remote type
        remote_type = "onsite"
        if job_data.get("remote", False):
            remote_type = "remote"
        elif location and location.get("remoteType") == "hybrid":
            remote_type = "hybrid"

        # Experience level
        exp_level = job_data.get("experienceLevel", {}).get("label", "").lower()

        return self._build_job_dict({
            "id": job_data.get("id", ""),
            "title": job_data.get("name", ""),
            "company": self.company_name or job_data.get("company", {}).get("name", ""),
            "description": job_data.get("jobAd", {}).get("sections", {}).get("jobDescription", {}).get("text", ""),
            "city": city,
            "country": country,
            "remote_type": remote_type,
            "employment_type": employment_type,
            "seniority": self._map_experience_level(exp_level),
            "apply_url": apply_url,
            "posted_at": job_data.get("releasedDate"),
            "required_skills": [],
            "preferred_skills": [],
        })

    def _map_experience_level(self, level: str) -> Optional[str]:
        if "intern" in level or "entry" in level:
            return "junior"
        if "senior" in level or "expert" in level:
            return "senior"
        if "lead" in level or "principal" in level:
            return "lead"
        if "director" in level or "vp" in level or "head" in level:
            return "principal"
        return None