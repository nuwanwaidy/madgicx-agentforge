"""Agent workflow state TypedDict — re-used across AgentForge scaffolds."""
from typing import Any, Dict, Optional, TypedDict


class AgentState(TypedDict, total=False):
    """State passed between nodes in the agent workflow graph."""

    # Core fields
    query: str
    intent: str
    agent_response: Optional[str]

    # Validation fields
    validated: bool
    validation_result: Optional[Dict[str, Any]]

    # Feedback loop fields
    feedback: Optional[str]
    improved_response: Optional[str]
    attempt_count: int

    # Context and metadata
    context: Dict[str, Any]
    request_id: str
    session_id: Optional[str]
    user_id: Optional[str]

    # Error handling
    error: Optional[Dict[str, Any]]
