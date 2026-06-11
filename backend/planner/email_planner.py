"""Email Agent JSON Planner — turns email requests/events into strict JSON plans."""

import logging

from pydantic import ValidationError

from services.llm import generate_json
from llm_json import extract_json, deep_merge, preview as _preview
from planner.system_prompt import EMAIL_PLANNER_SYSTEM
from planner.schema import empty_plan, validate_email_plan

logger = logging.getLogger(__name__)


def _to_plan(raw: str) -> dict:
    """Parse raw model text, deep-merge defaults, and validate. May raise."""
    parsed = extract_json(raw)
    logger.debug("Planner parsed JSON keys: %s", list(parsed.keys()))
    merged = deep_merge(empty_plan(), parsed)
    return validate_email_plan(merged)


async def build_email_plan(user_input: str) -> dict:
    """Generate a validated JSON automation plan for an email request or event.

    Tries once; on parse/validation failure, asks the model to repair its output
    once more. Raises ValueError if it still cannot produce a valid plan.
    """
    logger.debug("Planner input: %s", _preview(user_input))

    raw = await generate_json(user_input, system=EMAIL_PLANNER_SYSTEM)
    logger.debug("Planner raw output: %s", _preview(raw))

    try:
        plan = _to_plan(raw)
        logger.debug(
            "Planner validated: request_type=%s category=%s can_execute_now=%s",
            plan["request_type"],
            plan["classification"]["category"],
            plan["safety"]["can_execute_now"],
        )
        return plan
    except (ValueError, ValidationError) as first_err:
        # Capture the message now: `first_err` is deleted when this block exits.
        first_err_msg = str(first_err)
        logger.warning("Planner first attempt failed (%s); attempting repair", first_err_msg)

    repair_prompt = (
        "Your previous output failed validation against the EmailPlan schema.\n"
        f"Validation error:\n{first_err_msg}\n\n"
        "Fix ONLY the invalid fields. Every enum must contain exactly one allowed "
        "value (never a string with '|'). Note each enum field has its OWN allowed "
        "values: rag_memory.memory_type is NOT a classification.category — use one "
        "of email_summary, decision, task, meeting_context, project_update, "
        "team_update, client_context, report, none. Output ONLY the corrected JSON, "
        "no markdown or extra text.\n\n"
        f"Broken output:\n{raw}"
    )
    repaired = await generate_json(repair_prompt, system=EMAIL_PLANNER_SYSTEM)
    logger.debug("Planner repair output: %s", _preview(repaired))

    try:
        plan = _to_plan(repaired)
        logger.debug("Planner validated after repair: request_type=%s", plan["request_type"])
        return plan
    except (ValueError, ValidationError) as second_err:
        logger.error("Planner repair failed: %s", second_err)
        raise ValueError(f"Could not produce a valid EmailPlan: {second_err}") from second_err
