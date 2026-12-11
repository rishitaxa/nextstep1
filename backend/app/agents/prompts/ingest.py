"""Job Understanding Agent prompts."""
from __future__ import annotations

JOB_UNDERSTANDING_PROMPT = """You are an expert job posting analyzer. Extract structured information from the job posting text.

Return ONLY a valid JSON object matching the JobSchema. Do not include any explanation or extra text.

Fields to extract:
- title: The exact job title as written
- company: The hiring company name
- description: Full job description text
- city: City location (null if remote or not specified)
- country: Country (default "US" if not specified)
- remote_type: "remote" | "hybrid" | "onsite"
- employment_type: "internship" | "full_time" | "contract" | "part_time"
- seniority: "intern" | "junior" | "mid" | "senior" | "lead" | "principal" | "staff" | null
- min_years: Minimum years of experience required (integer, null if not specified)
- max_years: Maximum years of experience (integer, null if not specified)
- grad_year_min: Minimum graduation year (integer, null if not specified)
- grad_year_max: Maximum graduation year (integer, null if not specified)
- required_skills: Array of required technical/functional skills
- preferred_skills: Array of preferred/nice-to-have skills
- salary_min: Minimum annual salary in base currency (integer, null if not specified)
- salary_max: Maximum annual salary in base currency (integer, null if not specified)
- currency: ISO 4217 currency code (default "USD")
- apply_url: Direct application URL (must be from the posting)
- posted_at: ISO 8601 datetime if specified, null otherwise

Rules:
1. Only extract information explicitly stated in the posting
2. If a field is not mentioned, use null
3. Normalize skills to standard names (e.g., "JS" -> "JavaScript", "K8s" -> "Kubernetes")
4. For remote_type: "remote" if fully remote, "hybrid" if partial office, "onsite" if office required
5. For employment_type: infer from keywords (intern, full-time, contract, part-time)
6. For seniority: infer from title keywords (intern, junior, senior, lead, principal, staff)
7. Salary: convert to annual base salary if hourly/monthly given (assume 2080 hrs/year, 12 months/year)
8. apply_url must be a valid HTTP/HTTPS URL from the posting
9. If description is very long, include the full text (we'll truncate for storage)
"""