"""Tests for the write-approval policy + record vocabulary (ADR-0015)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from agentforge_runtime.security.approval import (
    ApprovalOutcome,
    ApprovalPolicy,
    ApprovalRecord,
    PolicyDecision,
    ToolClassification,
)


class TestApprovalPolicy:
    def test_write_requires_approval(self) -> None:
        decision = ApprovalPolicy().evaluate(ToolClassification(name="pause_campaign", is_write=True))
        assert decision.requires_approval is True

    def test_read_does_not_require_approval(self) -> None:
        decision = ApprovalPolicy().evaluate(ToolClassification(name="get_insights", is_write=False))
        assert decision.requires_approval is False

    def test_unclassified_fails_closed(self) -> None:
        """THE safety property: an undeclared tool requires approval, never slips through.

        A surface that forgets to classify a tool (is_write left None) must have that
        tool gated, not silently executed as a read.  If this ever flips to False, a
        mis-wired surface would execute writes unapproved — the exact failure this
        shared policy exists to prevent.
        """
        decision = ApprovalPolicy().evaluate(ToolClassification(name="mystery_tool"))
        assert decision.requires_approval is True
        assert "fail closed" in decision.reason

    def test_evaluate_is_pure_no_state(self) -> None:
        """Same input, same verdict — the policy holds no state between calls."""
        policy = ApprovalPolicy()
        a = policy.evaluate(ToolClassification(name="x", is_write=True))
        b = policy.evaluate(ToolClassification(name="x", is_write=True))
        assert a == b

    def test_subclass_can_override_for_governance(self) -> None:
        """A surface can tighten the rule; the base fail-closed default still holds
        for anything the subclass does not special-case."""

        class SpendCapPolicy(ApprovalPolicy):
            def evaluate(self, classification: ToolClassification) -> PolicyDecision:
                if classification.name == "always_ok_read":
                    return PolicyDecision(requires_approval=False, reason="allowlisted read")
                return super().evaluate(classification)

        policy = SpendCapPolicy()
        assert policy.evaluate(ToolClassification(name="always_ok_read")).requires_approval is False
        # Unknown still fails closed via super().
        assert policy.evaluate(ToolClassification(name="other")).requires_approval is True


class TestValueObjects:
    def test_classification_is_frozen(self) -> None:
        c = ToolClassification(name="t", is_write=True)
        with pytest.raises(ValidationError):
            c.is_write = False  # type: ignore[misc]

    def test_record_carries_outcome_and_no_timestamp_field(self) -> None:
        record = ApprovalRecord(
            tool_name="pause_campaign",
            tool_input={"campaign_id": "123"},
            decided_by="334354",
            outcome=ApprovalOutcome.APPROVED,
        )
        assert record.outcome is ApprovalOutcome.APPROVED
        # Time is the surface's concern — not a field here.
        assert "created_at" not in ApprovalRecord.model_fields
        assert "timestamp" not in ApprovalRecord.model_fields

    def test_record_rejects_unknown_outcome(self) -> None:
        with pytest.raises(ValidationError):
            ApprovalRecord(
                tool_name="t",
                tool_input={},
                decided_by="1",
                outcome="maybe",  # type: ignore[arg-type]
            )

    def test_outcome_values(self) -> None:
        assert {o.value for o in ApprovalOutcome} == {"approved", "aborted", "timed_out"}
