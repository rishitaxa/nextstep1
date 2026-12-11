"""Candidate Understanding LangGraph."""
from __future__ import annotations

import json
import logging
from typing import Dict, Any, Optional

from langchain_anthropic import ChatAnthropic
from langgraph.graph import StateGraph, END
from pydantic import ValidationError

from app.agents.nodes.schemas import CandidateProfileSchema
from app.agents.prompts.candidate import CANDIDATE_UNDERSTANDING_PROMPT
from app.core.config import get_settings
from app.core.logging import get_logger


settings = get_settings()
logger = get_logger(__name__)


class CandidateState(dict):
    """State for candidate understanding graph."""
    resume_text: str
    parsed_profile: Optional[CandidateProfileSchema]
    error: Optional[str]


async def understand_candidate(state: CandidateState) -> CandidateState:
    """Extract structured candidate profile using LLM."""
    if not settings.anthropic_api_key:
        state["error"] = "No Anthropic API key configured"
        return state

    llm = ChatAnthropic(
        model=settings.anthropic_model,
        api_key=settings.anthropic_api_key,
        max_tokens=settings.anthropic_max_tokens,
        temperature=0,
    )

    prompt = f"{CANDIDATE_UNDERSTANDING_PROMPT}\n\nResume:\n{state['resume_text']}"

    try:
        response = await llm.ainvoke(prompt)
        content = response.content

        if isinstance(content, str):
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]

            parsed = json.loads(content.strip())
            state["parsed_profile"] = CandidateProfileSchema(**parsed)
        else:
            state["error"] = "Invalid LLM response format"

    except ValidationError as e:
        state["error"] = f"Validation error: {e}"
    except json.JSONDecodeError as e:
        state["error"] = f"JSON decode error: {e}"
    except Exception as e:
        state["error"] = f"LLM error: {e}"

    return state


async def validate_profile(state: CandidateState) -> CandidateState:
    """Validate and normalize parsed profile."""
    if state.get("error"):
        return state

    profile = state["parsed_profile"]

    # Normalize skills
    profile.skills = [s.lower().strip() for s in profile.skills if s.strip()]
    profile.desired_roles = [r.strip() for r in profile.desired_roles if r.strip()]
    profile.employment_types = [e.strip() for e in profile.employment_types if e.strip()]
    profile.preferred_locations = [l.strip() for l in profile.preferred_locations if l.strip()]

    # Validate employment types
    valid_types = {"internship", "full_time", "contract", "part_time"}
    profile.employment_types = [e for e in profile.employment_types if e in valid_types]

    return state


def build_candidate_graph():
    """Build the candidate understanding graph."""
    graph = StateGraph(CandidateState)

    graph.add_node("understand_candidate", understand_candidate)
    graph.add_node("validate_profile", validate_profile)

    graph.set_entry_point("understand_candidate")
    graph.add_edge("understand_candidate", "validate_profile")
    graph.add_edge("validate_profile", END)

    return graph.compile()


candidate_graph = build_candidate_graph()


async def run_candidate_understanding(resume_text: str) -> Dict[str, Any]:
    """Run candidate understanding on resume text."""
    initial_state = CandidateState(
        resume_text=resume_text,
        parsed_profile=None,
        error=None,
    )

    result = await candidate_graph.ainvoke(initial_state)

    if result.get("error"):
        logger.warning("Candidate understanding failed", error=result["error"])
        return {"success": False, "error": result["error"], "profile": None}

    return {
        "success": True,
        "profile": result["parsed_profile"].model_dump() if result["parsed_profile"] else None
    }