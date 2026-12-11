"""Connector parser tests using sample JSON."""
from __future__ = annotations

import json
import pytest

from app.connectors.greenhouse import GreenhouseConnector
from app.connectors.lever import LeverConnector
from app.connectors.ashby import AshbyConnector
from app.connectors.smartrecruiters import SmartRecruitersConnector
from app.connectors.workday import WorkdayConnector
from app.connectors.feed import FeedConnector


# Sample data for testing
GREENHOUSE_SAMPLE = {
    "jobs": [
        {
            "id": 12345,
            "title": "Software Engineer",
            "content": "<p>We're hiring...</p>",
            "location": {"name": "San Francisco, CA"},
            "absolute_url": "https://boards.greenhouse.io/test/jobs/12345",
            "updated_at": "2024-01-15T10:00:00Z",
            "metadata": [{"name": "commitment", "value": "full-time"}],
        }
    ]
}

LEVER_SAMPLE = [
    {
        "id": "lev-123",
        "text": "Frontend Engineer",
        "descriptionPlain": "Build UIs with React...",
        "categories": {
            "location": "New York, NY",
            "commitment": "full-time",
            "team": "Engineering"
        },
        "applyUrl": "https://jobs.lever.co/test/lev-123",
        "createdAt": 1705312800000,
    }
]

ASHBY_SAMPLE = {
    "data": {
        "jobBoard": {
            "jobPostings": [
                {
                    "id": "ash-123",
                    "title": "Backend Engineer",
                    "department": "Engineering",
                    "location": "Austin, TX",
                    "locationType": "hybrid",
                    "employmentType": "full-time",
                    "description": "Build APIs...",
                    "applyUrl": "https://test.ashbyhq.com/apply/ash-123",
                    "postedAt": "2024-01-15T10:00:00Z",
                    "isListed": True,
                }
            ]
        }
    }
}

SMARTRECRUITERS_SAMPLE = {
    "content": [
        {
            "id": "sr-123",
            "name": "DevOps Engineer",
            "company": {"name": "TestCorp"},
            "location": {"city": "Seattle", "country": "US"},
            "typeOfEmployment": {"label": "Full-time"},
            "remote": True,
            "experienceLevel": {"label": "Senior"},
            "jobAd": {
                "sections": {"jobDescription": {"text": "Manage infrastructure..."}},
                "url": "https://careers.smartrecruiters.com/TestCorp/sr-123"
            },
            "releasedDate": "2024-01-15T10:00:00Z",
        }
    ],
    "totalElements": 1,
}

FEED_SAMPLE_RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
<channel>
    <title>Test Jobs</title>
    <item>
        <title>Data Scientist</title>
        <description>Analyze data...</description>
        <link>https://example.com/jobs/ds-123</link>
        <pubDate>Mon, 15 Jan 2024 10:00:00 GMT</pubDate>
        <author>TestCorp</author>
        <category>Remote</category>
    </item>
</channel>
</rss>
"""


class TestGreenhouseConnector:
    @pytest.mark.asyncio
    async def test_parse_job(self):
        connector = GreenhouseConnector({"board_token": "test"}, "TestCorp")
        job_data = GREENHOUSE_SAMPLE["jobs"][0]
        parsed = connector._parse_job(job_data)
        
        assert parsed is not None
        assert parsed["external_id"] == "12345"
        assert parsed["title"] == "Software Engineer"
        assert parsed["company"] == "TestCorp"
        assert parsed["city"] == "San Francisco"
        assert parsed["apply_url"] == "https://boards.greenhouse.io/test/jobs/12345"
        assert parsed["employment_type"] == "full_time"


class TestLeverConnector:
    @pytest.mark.asyncio
    async def test_parse_job(self):
        connector = LeverConnector({"site": "test"}, "TestCorp")
        job_data = LEVER_SAMPLE[0]
        parsed = connector._parse_job(job_data)
        
        assert parsed is not None
        assert parsed["external_id"] == "lev-123"
        assert parsed["title"] == "Frontend Engineer"
        assert parsed["company"] == "TestCorp"
        assert parsed["city"] == "New York"
        assert parsed["apply_url"] == "https://jobs.lever.co/test/lev-123"


class TestAshbyConnector:
    @pytest.mark.asyncio
    async def test_parse_job(self):
        connector = AshbyConnector({"board_name": "test"}, "TestCorp")
        job_data = ASHBY_SAMPLE["data"]["jobBoard"]["jobPostings"][0]
        parsed = connector._parse_job(job_data)
        
        assert parsed is not None
        assert parsed["external_id"] == "ash-123"
        assert parsed["title"] == "Backend Engineer"
        assert parsed["company"] == "TestCorp"
        assert parsed["city"] == "Austin"
        assert parsed["remote_type"] == "hybrid"
        assert parsed["employment_type"] == "full_time"


class TestSmartRecruitersConnector:
    @pytest.mark.asyncio
    async def test_parse_job(self):
        connector = SmartRecruitersConnector({"company_id": "test"}, "TestCorp")
        job_data = SMARTRECRUITERS_SAMPLE["content"][0]
        parsed = connector._parse_job(job_data)
        
        assert parsed is not None
        assert parsed["external_id"] == "sr-123"
        assert parsed["title"] == "DevOps Engineer"
        assert parsed["company"] == "TestCorp"
        assert parsed["city"] == "Seattle"
        assert parsed["remote_type"] == "remote"
        assert parsed["seniority"] == "senior"


class TestFeedConnector:
    @pytest.mark.asyncio
    async def test_parse_rss(self):
        connector = FeedConnector({"feed_url": "https://example.com/feed.xml"}, "TestCorp")
        jobs = connector._parse_rss_atom(FEED_SAMPLE_RSS)
        
        assert len(jobs) == 1
        job = jobs[0]
        assert job["title"] == "Data Scientist"
        assert job["apply_url"] == "https://example.com/jobs/ds-123"


class TestWorkdayConnector:
    def test_requires_tos_verdict(self):
        with pytest.raises(ValueError, match="tos_verdict.*permitted"):
            WorkdayConnector({"tenant": "test", "tos_verdict": "denied"}, "TestCorp")
    
    def test_requires_tos_date(self):
        with pytest.raises(ValueError, match="tos_reviewed_on"):
            WorkdayConnector({"tenant": "test", "tos_verdict": "permitted"}, "TestCorp")
    
    def test_valid_config(self):
        connector = WorkdayConnector({
            "tenant": "test",
            "tos_verdict": "permitted",
            "tos_reviewed_on": "2024-01-15"
        }, "TestCorp")
        assert connector.tenant == "test"


class TestPartnerConnectors:
    def test_indeed_requires_agreement(self):
        from app.connectors.indeed_partner import IndeedPartnerConnector
        with pytest.raises(ValueError, match="agreement_ref"):
            IndeedPartnerConnector({"endpoint": "https://api.indeed.com", "secret_env": "KEY"}, "Test")
    
    def test_indeed_requires_secret_env(self):
        from app.connectors.indeed_partner import IndeedPartnerConnector
        import os
        os.environ["INDEED_KEY"] = "test"
        # This should not raise if agreement_ref provided
        try:
            connector = IndeedPartnerConnector({
                "endpoint": "https://api.indeed.com",
                "agreement_ref": "TEST-123",
                "secret_env": "INDEED_KEY"
            }, "Test")
            assert connector.secret == "test"
        finally:
            del os.environ["INDEED_KEY"]
    
    def test_unstop_requires_agreement(self):
        from app.connectors.unstop_partner import UnstopPartnerConnector
        with pytest.raises(ValueError, match="agreement_ref"):
            UnstopPartnerConnector({"endpoint": "https://api.unstop.com", "secret_env": "KEY"}, "Test")