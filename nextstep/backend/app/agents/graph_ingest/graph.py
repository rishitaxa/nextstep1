"""Job Ingestion LangGraph."""
from __future__ import annotations

import json
import logging
from typing import Dict, Any, Optional

from langchain_anthropic import ChatAnthropic
from langgraph.graph import StateGraph, END
from pydantic import ValidationError

from app.agents.nodes.schemas import JobSchema
from app.agents.prompts.ingest import JOB_UNDERSTANDING_PROMPT
from app.core.config import get_settings
from app.core.logging import get_logger


settings = get_settings()
logger = get_logger(__name__)


class IngestState(dict):
    """State for ingestion graph."""
    raw_text: str
    description_hash: str
    parsed_job: Optional[JobSchema]
    error: Optional[str]
    retry_count: int


async def understand_job(state: IngestState) -> IngestState:
    """Extract structured job data using LLM."""
    if not settings.anthropic_api_key:
        state["error"] = "No Anthropic API key configured"
        return state

    llm = ChatAnthropic(
        model=settings.anthropic_model,
        api_key=settings.anthropic_api_key,
        max_tokens=settings.anthropic_max_tokens,
        temperature=0,
    )

    prompt = f"{JOB_UNDERSTANDING_PROMPT}\n\nJob Posting:\n{state['raw_text']}"

    try:
        response = await llm.ainvoke(prompt)
        content = response.content

        # Parse JSON
        if isinstance(content, str):
            # Extract JSON from potential markdown code blocks
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]

            parsed = json.loads(content.strip())
            state["parsed_job"] = JobSchema(**parsed)
        else:
            state["error"] = "Invalid LLM response format"

    except ValidationError as e:
        state["error"] = f"Validation error: {e}"
    except json.JSONDecodeError as e:
        state["error"] = f"JSON decode error: {e}"
    except Exception as e:
        state["error"] = f"LLM error: {e}"

    return state


async def validate_and_normalize(state: IngestState) -> IngestState:
    """Validate and normalize parsed job data."""
    if state.get("error"):
        return state

    job = state["parsed_job"]

    # Normalize skills (lowercase, strip)
    job.required_skills = [s.lower().strip() for s in job.required_skills if s.strip()]
    job.preferred_skills = [s.lower().strip() for s in job.preferred_skills if s.strip()]

    # Ensure apply_url is string
    job.apply_url = str(job.apply_url)

    # Validate seniority
    valid_seniorities = {"intern", "junior", "mid", "senior", "lead", "principal", "staff"}
    if job.seniority and job.seniority not in valid_seniorities:
        job.seniority = None

    return state


def build_ingest_graph():
    """Build the job ingestion graph."""
    graph = StateGraph(IngestState)

    graph.add_node("understand_job", understand_job)
    graph.add_node("validate_and_normalize", validate_and_normalize)

    graph.set_entry_point("understand_job")
    graph.add_edge("understand_job", "validate_and_normalize")
    graph.add_edge("validate_and_normalize", END)

    return graph.compile()


# Compiled graph instance
ingest_graph = build_ingest_graph()


async def run_job_understanding(raw_text: str, description_hash: str) -> Dict[str, Any]:
    """Run job understanding on raw text."""
    initial_state = IngestState(
        raw_text=raw_text,
        description_hash=description_hash,
        parsed_job=None,
        error=None,
        retry_count=0,
    )

    result = await ingest_graph.ainvoke(initial_state)

    if result.get("error"):
        logger.warning("Job understanding failed", hash=description_hash, error=result["error"])
        return {"success": False, "error": result["error"], "job": None}

    return {"success": True, "job": result["parsed_job"].model_dump() if result["parsed_job"] else None}