"""Orchestration Layer — turns a user request into a strict JSON execution plan."""

import logging

from pydantic import ValidationError

from services.llm import generate_json
from llm_json import extract_json, deep_merge, preview as _preview
from orchestrator.system_prompt import ORCHESTRATOR_SYSTEM
from orchestrator.schema import empty_plan, validate_orchestration_plan

logger = logging.getLogger(__name__)


def _to_plan(raw: str, user_request: str) -> dict:
    """Parse raw model text, deep-merge defaults, validate. May raise."""
    parsed = extract_json(raw)
    merged = deep_merge(empty_plan(), parsed)
    # Always anchor user_request to the real input rather than trusting the model.
    if not merged.get("user_request"):
        merged["user_request"] = user_request
    return validate_orchestration_plan(merged)


async def build_orchestration_plan(user_request: str) -> dict:
    """Generate a validated JSON orchestration plan for a user request.

    Tries once; on parse/validation failure, asks the model to repair its output
    once more. Raises ValueError if it still cannot produce a valid plan.
    """
    logger.debug("Orchestrator input: %s", _preview(user_request))

    raw = await generate_json(user_request, system=ORCHESTRATOR_SYSTEM)
    logger.debug("Orchestrator raw output: %s", _preview(raw))

    try:
        plan = _to_plan(raw, user_request)
        logger.debug(
            "Orchestrator validated: request_type=%s agents=%s mode=%s approval=%s",
            plan["request_type"], plan["selected_agents"],
            plan["execution_mode"], plan["approval_gate"]["required"],
        )
        return plan
    except (ValueError, ValidationError) as first_err:
        first_err_msg = str(first_err)
        logger.warning("Orchestrator first attempt failed (%s); attempting repair", first_err_msg)

    repair_prompt = (
        "Your previous output failed validation against the OrchestrationPlan schema.\n"
        f"Validation error:\n{first_err_msg}\n\n"
        "Fix ONLY the invalid fields. Every enum must contain exactly one allowed "
        "value (never a string with '|'). Allowed agents: email, calendar, team, "
        "briefing, confidential, rag, queue, admin, none. Output ONLY the corrected "
        "JSON, no markdown or extra text.\n\n"
        f"Broken output:\n{raw}"
    )
    repaired = await generate_json(repair_prompt, system=ORCHESTRATOR_SYSTEM)
    logger.debug("Orchestrator repair output: %s", _preview(repaired))

    try:
        plan = _to_plan(repaired, user_request)
        logger.debug("Orchestrator validated after repair: request_type=%s", plan["request_type"])
        return plan
    except (ValueError, ValidationError) as second_err:
        logger.error("Orchestrator repair failed: %s", second_err)
        raise ValueError(f"Could not produce a valid OrchestrationPlan: {second_err}") from second_err
