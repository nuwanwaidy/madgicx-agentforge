"""The adoption proof, as a test.

A backend service with no frontend must be able to produce a renderable payload
using only the published `agentforge_runtime` package. If this breaks, the
"get AgentForge, get widgets" story is broken -- which is the whole reason the
emitter lives in the runtime rather than in the chat service.

Nothing in the bidmultiplier repo is touched by any of this.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator

sys.path.insert(0, str(Path(__file__).parents[1] / "examples"))

SCHEMA = Path(__file__).parents[1] / "schemas" / "data_viz" / "v1.schema.json"
CHECKED_IN = Path(__file__).parent / "fixtures" / "backend_bid_multiplier.json"


def test_example_output_validates() -> None:
    from backend_emitter import build_segment_widget

    payload = build_segment_widget().model_dump(mode="json")
    errors = list(Draft202012Validator(json.loads(SCHEMA.read_text())).iter_errors(payload))
    assert not errors, "\n".join(str(e.message) for e in errors)


def test_checked_in_fixture_matches_the_example() -> None:
    """The gallery renders this fixture, so a stale copy would show stale output.

    Regenerate with:
        python widget-schemas/examples/backend_emitter.py \\
            > widget-schemas/tests/fixtures/backend_bid_multiplier.json
    """
    from backend_emitter import build_segment_widget

    assert json.loads(CHECKED_IN.read_text()) == build_segment_widget().model_dump(mode="json")


def test_a_backend_gets_a_chart_without_knowing_the_rules() -> None:
    """The emitter's whole job: the caller supplied rows, not judgements.

    Five segments with a category and two metrics earns a bar chart, with axes
    named -- and the caller never mentioned charts, axes, or view rules.
    """
    from backend_emitter import build_segment_widget

    widget = build_segment_widget()
    assert "bar" in widget.applicable_views
    assert widget.mapping.category_key == "segment"
    assert widget.mapping.series_keys == ["multiplier", "posterior_roas"]
    # No time axis in this data, so no Line is offered.
    assert "line" not in widget.applicable_views
