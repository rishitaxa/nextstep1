"""Match Explanation LangGraph."""
from __future__ import annotations

import json
import logging
from typing import Dict, Any, Optional

from langchain_anthropic import ChatAnthropic
from langgraph.graph import StateGraph, END
from pydantic import ValidationError

from app.agents.nodes.schemas import MatchExplanationSchema
from app.agents.prompts.match import MATCH_EXPLANATION_PROMPT
from app.core.config import get_settings
from app.core.logging import get_logger


settings = get_settings()
logger = get_logger(__name__)


class MatchExplanationState(dict):
    """State for match explanation graph."""
    candidate_summary: str
    job_title: str
    company: str
    score: int
    skill_overlap: float
    missing_skills: list[str]
    role_similarity: float
    location_match: bool
    explanation: Optional[str]
    error: Optional[str]


async def generate_explanation(state: MatchExplanationState) -> MatchExplanationState:
    """Generate match explanation using LLM."""
    if not settings.anthropic_api_key:
        state["error"] = "No Anthropic API key configured"
        return state

    llm = ChatAnthropic(
        model=settings.anthropic_model,
        api_key=settings.anthropic_api_key,
        max_tokens=500,
        temperature=0.3,
    )

    prompt = MATCH_EXPLANATION_PROMPT.format(
        candidate_summary=state["candidate_summary"],
        job_title=state["job_title"],
        company=state["company"],
        score=state["score"],
        skill_overlap=round(state["skill_overlap"] * 100),
        missing_skills=", ".join(state["missing_skills"][:5]) if state["missing_skills"] else "None",
        role_similarity=round(state["role_similarity"] * 100),
        location_match="Yes" if state["location_match"] else "No",
    )

    try:
        response = await llm.ainvoke(prompt)
        content = response.content

        if isinstance(content, str):
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]

            parsed = json.loads(content.strip())
            explanation = MatchExplanationSchema(**parsed)
            state["explanation"] = explanation.reason
        else:
            state["error"] = "Invalid LLM response format"

    except ValidationError as e:
        state["error"] = f"Validation error: {e}"
    except json.JSONDecodeError as e:
        state["error"] = f"JSON decode error: {e}"
    except Exception as e:
        state["error"] = f"LLM error: {e}"

    return state


def build_match_explanation_graph():
    """Build the match explanation graph."""
    graph = StateGraph(MatchExplanationState)

    graph.add_node("generate_explanation", generate_explanation)
    graph.set_entry_point("generate_explanation")
    graph.add_edge("generate_explanation", END)

    return graph.compile()


match_explanation_graph = build_match_explanation_graph()


async def run_match_explanation(
    candidate_summary: str,
    job_title: str,
    company: str,
    score: int,
    skill_overlap: float,
    missing_skills: list[str],
    role_similarity: float,
    location_match: bool,
) -> Dict[str, Any]:
    """Run match explanation generation."""
    initial_state = MatchExplanationState(
        candidate_summary=candidate_summary,
        job_title=job_title,
        company=company,
        score=score,
        skill_overlap=skill_overlap,
        missing_skills=missing_skills,
        role_similarity=role_similarity,
        location_match=location_match,
        explanation=None,
        error=None,
    )

    result = await match_explanation_graph.ainvoke(initial_state)

    if result.get("error"):
        logger.warning("Match explanation failed", error=result["error"])
        return {"success": False, "error": result["error"], "reason": None}

    return {"success": True, "reason": result["explanation"]}