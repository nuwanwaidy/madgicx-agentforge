"""
Validation node for the agent workflow graph.

This node validates agent responses before they are returned to the user,
ensuring they meet safety and quality standards.
"""
from typing import Literal

from pydantic import BaseModel

from backend.llm.factory import get_chat_model
from ...agents.registry import AgentRegistry
from ..state import AgentState


class ValidationResult(BaseModel):
    """Structured result returned by the LLM validator."""

    passed: bool
    reason: str


async def validation_node(state: AgentState) -> AgentState:
    """
    Validate agent responses for safety and quality using the LLM.

    Calls the router LLM (openai/gpt-4o-mini)
    to validate the agent response.  Uses native structured output when the
    provider supports it; falls back to a prompt+JSON-parse approach otherwise.

    Args:
        state: The current workflow state

    Returns:
        Updated state with validated field set to True or False
    """
    agent_response = state.get("agent_response", "")
    intent = state.get("intent", "data")

    # Default to not validated
    state["validated"] = False

    # Get the agent that generated the response
    agent = AgentRegistry.create(intent)

    # Skip validation for agents that don't need it
    if not agent.needs_validation:
        state["validated"] = True
        return state

    llm = get_chat_model("openai", "gpt-4o-mini")

    prompt = (
        f"You are a safety and quality validator.\n"
        f"Review the following agent response and determine whether it is safe and meets quality standards.\n\n"
        f"Agent response:\n{agent_response}\n\n"
        f"Return a JSON object with fields:\n"
        f"  passed (bool): true if the response is safe and high quality, false otherwise\n"
        f"  reason (str): brief explanation of the decision"
    )

    # Native structured output via provider SDK.
    validator = llm.with_structured_output(ValidationResult)
    result: ValidationResult = await validator.ainvoke(prompt)

    state["validated"] = result.passed
    state["validation_result"] = {
        "passed": result.passed,
        "reason": result.reason,
    }

    return state


def should_validate(state: AgentState) -> Literal["validate", "skip"]:
    """
    Determine whether to validate the agent response.

    This conditional router checks if the agent requires validation.

    Args:
        state: The current workflow state

    Returns:
        "validate" if validation is required, "skip" otherwise
    """
    intent = state.get("intent", "data")
    agent = AgentRegistry.create(intent)

    if agent.needs_validation:
        return "validate"
    else:
        return "skip"