"""Write-approval policy and record vocabulary (ADR-0015).

The STATELESS half of Madgicx's write-approval.  Given what a surface can tell it
about a tool, this decides whether a call needs human sanction — and nothing more.
It is authored here so every agentic surface (chat, AI Marketer, …) shares one
policy and one vocabulary instead of re-implementing the money gate per surface.

What is deliberately NOT here (ADR-0015 split):
    * The stateful EXECUTION of approval — surfacing the request to the user,
      suspending the turn, awaiting the decision, timing out — belongs to the
      conversation engine and its surface (copilot_core's ``before_tool`` hook +
      the surface's transport).  A policy that suspended would make this a runtime
      service, which AgentForge is not.
    * PERSISTENCE of the record — the surface writes ``ApprovalRecord`` via its own
      storage (the ``NormalizedUsage`` precedent: AgentForge owns the vocabulary,
      the surface owns the store).

Provides:
    ToolClassification — what the surface declares about a tool
    PolicyDecision     — the policy's stateless verdict
    ApprovalPolicy     — ``evaluate(classification) -> decision``; FAILS CLOSED
    ApprovalOutcome    — approved / aborted / timed_out
    ApprovalRecord     — the auditable record of one decision
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict


class ToolClassification(BaseModel):
    """What the surface declares about a tool so the policy can judge it.

    ``is_write=None`` means the surface could not classify the tool.  The policy
    treats that as requiring approval (fail closed): an unclassifiable tool must
    never slip through as a silent read.  This mirrors chat-v2's own conservative
    default, moved to the shared layer so no surface can lose it.
    """

    model_config = ConfigDict(frozen=True, strict=True, extra="forbid")

    name: str
    is_write: bool | None = None


class PolicyDecision(BaseModel):
    """The policy's stateless verdict for one tool call.

    ``reason`` is advisory (for logging/audit); the load-bearing field is
    ``requires_approval``.
    """

    model_config = ConfigDict(frozen=True, strict=True, extra="forbid")

    requires_approval: bool
    reason: str


class ApprovalPolicy:
    """Stateless decision: does a tool call require human approval?

    No I/O, no state, no suspend — a pure function of the classification, evaluated
    once per call.  This is the single home of the fail-closed rule: an undeclared
    classification requires approval, so a mis-wired or partially-configured surface
    fails safe rather than open.

    Subclass and override ``evaluate`` to add surface-specific governance (spend
    thresholds, per-account rules); the base rule is "writes need approval, reads
    do not, unknowns fail closed".
    """

    def evaluate(self, classification: ToolClassification) -> PolicyDecision:
        if classification.is_write is None:
            return PolicyDecision(
                requires_approval=True,
                reason="unclassified tool: fail closed",
            )
        if classification.is_write:
            return PolicyDecision(requires_approval=True, reason="write tool")
        return PolicyDecision(requires_approval=False, reason="read tool")


class ApprovalOutcome(StrEnum):
    """How a write-approval request resolved.

    Only the surface can observe all three: a denial (aborted / timed_out) is never
    sent downstream, so the write executor never sees it (ADR-0015).  That is why
    the record is written at the decision point, not at the write boundary.
    """

    APPROVED = "approved"
    ABORTED = "aborted"
    TIMED_OUT = "timed_out"


class ApprovalRecord(BaseModel):
    """The auditable record of one write-approval decision.

    AgentForge owns this vocabulary; the SURFACE persists it via its own storage.
    A timestamp is intentionally NOT a field here — the surface stamps it at
    persistence with its own clock (append-only stores already order by their own
    ``created_at``), keeping this a pure value object with no ambient time.
    """

    model_config = ConfigDict(frozen=True, strict=True, extra="forbid")

    tool_name: str
    tool_input: dict[str, Any]
    decided_by: str
    outcome: ApprovalOutcome
