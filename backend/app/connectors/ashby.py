"""Ashby job board connector."""
from __future__ = annotations

from typing import Dict, Any, List, Optional
import httpx
import json

from app.connectors.base.connector import BaseConnector, ConnectorResult
from app.core.logging import get_logger


logger = get_logger(__name__)


class AshbyConnector(BaseConnector):
    """Ashby job board connector."""
    connector_class = "AshbyConnector"

    def __init__(self, config: Dict[str, Any], company_name: Optional[str] = None):
        super().__init__(config, company_name)
        self.board_name = config.get("board_name")
        if not self.board_name:
            raise ValueError("AshbyConnector requires 'board_name' in config")

        self.base_url = f"https://{self.board_name}.ashbyhq.com/api/non-user-graphql"
        self.headers = {
            "User-Agent": "NextStep/1.0 (Job Discovery Platform)",
            "Content-Type": "application/json",
        }

    async def validate_config(self) -> List[str]:
        errors = []
        if not self.board_name:
            errors.append("Missing board_name")
        return errors

    async def fetch(self) -> ConnectorResult:
        jobs = []
        errors = []
        raw_responses = []

        query = """
        query JobBoard($boardName: String!) {
            jobBoard(boardName: $boardName) {
                jobPostings {
                    id
                    title
                    department
                    team
                    location
                    locationType
                    employmentType
                    description
                    applyUrl
                    postedAt
                    isListed
                }
            }
        }
        """

        try:
            async with httpx.AsyncClient(timeout=30.0, headers=self.headers) as client:
                response = await client.post(
                    self.base_url,
                    json={"query": query, "variables": {"boardName": self.board_name}}
                )
                response.raise_for_status()
                data = response.json()
                raw_responses.append(data)

                job_postings = data.get("data", {}).get("jobBoard", {}).get("jobPostings", [])

                for job_data in job_postings:
                    if not job_data.get("isListed"):
                        continue

                    try:
                        job = self._parse_job(job_data)
                        if job:
                            jobs.append(job)
                    except Exception as e:
                        errors.append(f"Failed to parse job {job_data.get('id')}: {e}")
                        logger.warning("Ashby parse error", job_id=job_data.get("id"), error=str(e))

        except httpx.HTTPStatusError as e:
            errors.append(f"HTTP {e.response.status_code}: {e.response.text}")
        except Exception as e:
            errors.append(f"Fetch failed: {e}")

        return ConnectorResult(jobs=jobs, errors=errors, raw_responses=raw_responses)

    def _parse_job(self, job_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Parse Ashby job data."""
        apply_url = job_data.get("applyUrl")
        if not apply_url:
            return None

        # Location parsing
        location = job_data.get("location", "")
        city = location.split(",")[0].strip() if location else None

        # Location type -> remote_type
        location_type = job_data.get("locationType", "").lower()
        if location_type == "remote":
            remote_type = "remote"
        elif location_type == "hybrid":
            remote_type = "hybrid"
        else:
            remote_type = "onsite"

        # Employment type
        emp_type = job_data.get("employmentType", "").lower()
        if "intern" in emp_type:
            employment_type = "internship"
        elif "contract" in emp_type:
            employment_type = "contract"
        elif "part" in emp_type:
            employment_type = "part_time"
        else:
            employment_type = "full_time"

        return self._build_job_dict({
            "id": job_data.get("id", ""),
            "title": job_data.get("title", ""),
            "company": self.company_name or self.board_name,
            "description": job_data.get("description", ""),
            "city": city,
            "country": "US",
            "remote_type": remote_type,
            "employment_type": employment_type,
            "seniority": self._infer_seniority(job_data.get("title", "")),
            "apply_url": apply_url,
            "posted_at": job_data.get("postedAt"),
            "required_skills": [],
            "preferred_skills": [],
        })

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