"""Generic RSS/Atom/JSON feed connector."""
from __future__ = annotations

from typing import Dict, Any, List, Optional
import httpx
import feedparser
import json
import logging

from app.connectors.base.connector import BaseConnector, ConnectorResult
from app.core.logging import get_logger


logger = get_logger(__name__)


class FeedConnector(BaseConnector):
    """Generic feed connector for RSS, Atom, or JSON feeds."""
    connector_class = "FeedConnector"

    def __init__(self, config: Dict[str, Any], company_name: Optional[str] = None):
        super().__init__(config, company_name)
        self.feed_url = config.get("feed_url")
        if not self.feed_url:
            raise ValueError("FeedConnector requires 'feed_url' in config")

        self.format = config.get("format", "auto")  # auto, rss, atom, json
        self.json_path = config.get("json_path", "$.items[*]")  # JSONPath for JSON feeds
        self.field_map = config.get("field_map", {})  # Custom field mapping

        self.headers = {"User-Agent": "NextStep/1.0 (Job Discovery Platform)"}

    async def validate_config(self) -> List[str]:
        errors = []
        if not self.feed_url:
            errors.append("Missing feed_url")
        return errors

    async def fetch(self) -> ConnectorResult:
        jobs = []
        errors = []
        raw_responses = []

        try:
            async with httpx.AsyncClient(timeout=30.0, headers=self.headers) as client:
                response = await client.get(self.feed_url)
                response.raise_for_status()
                content_type = response.headers.get("content-type", "")
                raw_responses.append({"content_type": content_type, "body": response.text[:5000]})

                # Determine format
                fmt = self._detect_format(content_type, response.text)

                if fmt == "json":
                    jobs_data = self._parse_json(response.text)
                else:
                    jobs_data = self._parse_rss_atom(response.text)

                for job_data in jobs_data:
                    try:
                        job = self._parse_job(job_data)
                        if job:
                            jobs.append(job)
                    except Exception as e:
                        errors.append(f"Failed to parse job: {e}")
                        logger.warning("Feed parse error", error=str(e))

        except httpx.HTTPStatusError as e:
            errors.append(f"HTTP {e.response.status_code}: {e.response.text}")
        except Exception as e:
            errors.append(f"Fetch failed: {e}")

        return ConnectorResult(jobs=jobs, errors=errors, raw_responses=raw_responses)

    def _detect_format(self, content_type: str, text: str) -> str:
        if self.format != "auto":
            return self.format

        ct = content_type.lower()
        if "json" in ct:
            return "json"
        if "xml" in ct or "rss" in ct or "atom" in ct:
            return "xml"

        # Fallback: try to detect from content
        text_start = text.strip()[:100]
        if text_start.startswith("{") or text_start.startswith("["):
            return "json"
        return "xml"

    def _parse_json(self, text: str) -> List[Dict[str, Any]]:
        """Parse JSON feed using JSONPath."""
        try:
            import jsonpath_ng
            data = json.loads(text)
            expr = jsonpath_ng.parse(self.json_path)
            matches = [match.value for match in expr.find(data)]
            return matches if matches else []
        except Exception:
            # Fallback: try common paths
            data = json.loads(text)
            for path in ["$.items", "$.jobs", "$.postings", "$.data", "$"]:
                try:
                    expr = jsonpath_ng.parse(path)
                    matches = [match.value for match in expr.find(data)]
                    if matches:
                        return matches[0] if isinstance(matches[0], list) else matches
                except Exception:
                    continue
            return []

    def _parse_rss_atom(self, text: str) -> List[Dict[str, Any]]:
        """Parse RSS/Atom feed."""
        feed = feedparser.parse(text)
        entries = []

        for entry in feed.entries:
            entry_dict = dict(entry)
            # Normalize common fields
            entry_dict.setdefault("id", entry.get("guid", entry.get("link", "")))
            entry_dict.setdefault("title", entry.get("title", ""))
            entry_dict.setdefault("description", entry.get("summary", entry.get("description", "")))
            entry_dict.setdefault("link", entry.get("link", ""))
            entry_dict.setdefault("published", entry.get("published", entry.get("updated", "")))
            entries.append(entry_dict)

        return entries

    def _parse_job(self, job_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Parse feed entry into job dict."""
        # Apply field mapping
        mapped = {}
        for target_field, source_field in self.field_map.items():
            if source_field in job_data:
                mapped[target_field] = job_data[source_field]

        # Default mappings
        external_id = mapped.get("external_id") or job_data.get("id") or job_data.get("guid") or job_data.get("link", "")
        title = mapped.get("title") or job_data.get("title", "")
        description = mapped.get("description") or job_data.get("description") or job_data.get("summary", "")
        apply_url = mapped.get("apply_url") or job_data.get("link") or job_data.get("applyUrl", "")
        company = mapped.get("company") or self.company_name or job_data.get("author", "")
        city = mapped.get("city") or job_data.get("location", "").split(",")[0] if job_data.get("location") else None
        country = mapped.get("country") or "US"
        remote_type = mapped.get("remote_type") or self._infer_remote_type(title, description)
        employment_type = mapped.get("employment_type") or self._infer_employment_type(title, description)
        seniority = mapped.get("seniority") or self._infer_seniority(title)
        posted_at = mapped.get("posted_at") or job_data.get("published") or job_data.get("updated")

        if not apply_url:
            return None

        return self._build_job_dict({
            "id": external_id,
            "title": title,
            "company": company,
            "description": description,
            "city": city,
            "country": country,
            "remote_type": remote_type,
            "employment_type": employment_type,
            "seniority": seniority,
            "apply_url": apply_url,
            "posted_at": posted_at,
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

    def _infer_employment_type(self, title: str, description: str) -> str:
        text = f"{title} {description}".lower()
        if "intern" in text:
            return "internship"
        if "contract" in text:
            return "contract"
        if "part.time" in text or "part-time" in text:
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