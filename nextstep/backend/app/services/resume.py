"""Resume parsing service."""
from __future__ import annotations

import io
from typing import List

from pdfminer.high_level import extract_text as pdf_extract_text
from docx import Document


class ResumeService:
    async def extract_text(self, content: bytes, content_type: str) -> str:
        """Extract text from resume file."""
        if content_type == "application/pdf":
            return self._extract_pdf(content)
        elif content_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
            return self._extract_docx(content)
        elif content_type == "text/plain":
            return content.decode("utf-8", errors="ignore")
        return ""

    def _extract_pdf(self, content: bytes) -> str:
        """Extract text from PDF."""
        try:
            return pdf_extract_text(io.BytesIO(content))
        except Exception:
            return ""

    def _extract_docx(self, content: bytes) -> str:
        """Extract text from DOCX."""
        try:
            doc = Document(io.BytesIO(content))
            return "\n".join([para.text for para in doc.paragraphs])
        except Exception:
            return ""

    async def extract_skills(self, text: str) -> List[str]:
        """Extract skills from resume text using keyword matching."""
        # This is a simple keyword-based extraction
        # In production, this would use an LLM
        skill_keywords = {
            # Programming languages
            "python", "javascript", "typescript", "java", "c++", "c#", "go", "rust", "ruby", "php",
            "swift", "kotlin", "scala", "r", "matlab", "sql", "html", "css", "bash", "powershell",
            # Frameworks
            "react", "vue", "angular", "next.js", "nuxt", "svelte", "django", "flask", "fastapi",
            "spring", "express", "nestjs", "rails", "laravel", ".net", "node.js", "deno", "bun",
            # Databases
            "postgresql", "mysql", "mongodb", "redis", "elasticsearch", "sqlite", "dynamodb",
            "cassandra", "neo4j", "snowflake", "bigquery", "redshift",
            # Cloud & DevOps
            "aws", "gcp", "azure", "docker", "kubernetes", "terraform", "ansible", "ci/cd",
            "github actions", "gitlab ci", "jenkins", "circleci", "argo", "helm", "prometheus",
            "grafana", "datadog", "nginx", "linux", "ubuntu", "debian",
            # Data & ML
            "pandas", "numpy", "scikit-learn", "tensorflow", "pytorch", "keras", "hugging face",
            "langchain", "llm", "rag", "vector database", "embeddings", "fine-tuning",
            "data analysis", "data visualization", "tableau", "power bi", "looker", "spark",
            "hadoop", "kafka", "airflow", "dbt",
            # Tools & Practices
            "git", "github", "gitlab", "jira", "confluence", "agile", "scrum", "kanban",
            "tdd", "testing", "pytest", "jest", "cypress", "playwright", "postman",
            "rest api", "graphql", "grpc", "microservices", "serverless", "event-driven",
            # Soft skills
            "communication", "teamwork", "problem solving", "leadership", "project management",
            "time management", "adaptability", "critical thinking", "creativity",
        }

        text_lower = text.lower()
        found_skills = []

        for skill in skill_keywords:
            if skill in text_lower:
                found_skills.append(skill)

        return list(set(found_skills))[:30]  # Limit to 30 skills