"""Workday job board connector (requires ToS review)."""
from __future__ = annotations

from typing import Dict, Any, List, Optional
import httpx
import json

from app.connectors.base.connector import BaseConnector, ConnectorResult
from app.core.logging import get_logger


logger = get_logger(__name__)


class WorkdayConnector(BaseConnector):
    """Workday job board connector. Requires explicit ToS review and permission."""
    connector_class = "WorkdayConnector"
    requires_tos_review = True

    def __init__(self, config: Dict[str, Any], company_name: Optional[str] = None):
        super().__init__(config, company_name)

        # Validate ToS compliance
        tos_verdict = config.get("tos_verdict")
        tos_reviewed_on = config.get("tos_reviewed_on")

        if tos_verdict != "permitted":
            raise ValueError(
                "WorkdayConnector requires config.tos_verdict='permitted'. "
                "You must review Workday's Terms of Service and confirm scraping is permitted."
            )
        if not tos_reviewed_on:
            raise ValueError("WorkdayConnector requires config.tos_reviewed_on (ISO date of review)")

        self.tenant = config.get("tenant")
        if not self.tenant:
            raise ValueError("WorkdayConnector requires 'tenant' in config")

        self.search_text = config.get("search_text", "")
        self.applied_facets = config.get("applied_facets", {})

        self.base_url = f"https://{self.tenant}.wd5.myworkdayjobs.com/wday/cxs/{self.tenant}/External/jobs"
        self.headers = {
            "User-Agent": "NextStep/1.0 (Job Discovery Platform)",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    async def validate_config(self) -> List[str]:
        errors = []
        if not self.tenant:
            errors.append("Missing tenant")
        if self.config.get("tos_verdict") != "permitted":
            errors.append("tos_verdict must be 'permitted'")
        if not self.config.get("tos_reviewed_on"):
            errors.append("Missing tos_reviewed_on")
        return errors

    async def fetch(self) -> ConnectorResult:
        jobs = []
        errors = []
        raw_responses = []

        payload = {
            "appliedFacets": self.applied_facets,
            "limit": 20,
            "offset": 0,
            "searchText": self.search_text,
        }

        try:
            async with httpx.AsyncClient(timeout=30.0, headers=self.headers) as client:
                while True:
                    response = await client.post(self.base_url, json=payload)
                    response.raise_for_status()
                    data = response.json()
                    raw_responses.append(data)

                    job_postings = data.get("jobPostings", [])
                    if not job_postings:
                        break

                    for job_data in job_postings:
                        try:
                            job = self._parse_job(job_data)
                            if job:
                                jobs.append(job)
                        except Exception as e:
                            errors.append(f"Failed to parse job {job_data.get('jobId')}: {e}")
                            logger.warning("Workday parse error", job_id=job_data.get("jobId"), error=str(e))

                    # Pagination
                    total = data.get("total", 0)
                    payload["offset"] += payload["limit"]
                    if payload["offset"] >= total:
                        break

        except httpx.HTTPStatusError as e:
            errors.append(f"HTTP {e.response.status_code}: {e.response.text}")
        except Exception as e:
            errors.append(f"Fetch failed: {e}")

        return ConnectorResult(jobs=jobs, errors=errors, raw_responses=raw_responses)

    def _parse_job(self, job_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Parse Workday job data."""
        job_id = job_data.get("jobId")
        if not job_id:
            return None

        # Build apply URL
        apply_url = f"https://{self.tenant}.wd5.myworkdayjobs.com/en-US/External{job_data.get('externalPath', '')}"

        # Location
        locations = job_data.get("locationsText", "")
        city = locations.split(",")[0].strip() if locations else None

        # Remote type - Workday doesn't always provide this clearly
        remote_type = "onsite"
        if "remote" in locations.lower():
            remote_type = "remote"
        elif "hybrid" in locations.lower():
            remote_type = "hybrid"

        return self._build_job_dict({
            "id": job_id,
            "title": job_data.get("title", ""),
            "company": self.company_name or self.tenant,
            "description": job_data.get("jobDescription", ""),
            "city": city,
            "country": "US",
            "remote_type": remote_type,
            "employment_type": "full_time",  # Workday typically full-time
            "seniority": None,
            "apply_url": apply_url,
            "posted_at": job_data.get("postedOn"),
            "required_skills": [],
            "preferred_skills": [],
        })