"""A backend service emitting a widget, with no chat and no frontend.

This is the adoption proof for a project like `bidmultiplier`: a FastAPI +
AgentForge service that computes something and wants it looked at. It imports
only `agentforge_runtime` -- nothing from chat, nothing from this repo's tests --
and prints a payload that `@madgicx/widget-renderer` renders as-is.

Run it:
    uv run --with 'pydantic>=2' python widget-schemas/examples/backend_emitter.py

The output can be pasted straight into the Storybook gallery, or served from an
endpoint for a page that mounts the renderer.
"""

from __future__ import annotations

import json

from agentforge_runtime.widgets import Column, build_data_viz

# Stand-in for whatever the service actually computes -- here, a bid multiplier
# per audience segment with the posterior mean it was derived from.
SEGMENTS = [
    {"segment": "Unaware / Broad", "multiplier": 1.00, "posterior_roas": 1.82},
    {"segment": "Problem Aware", "multiplier": 1.15, "posterior_roas": 2.41},
    {"segment": "Solution Aware", "multiplier": 1.32, "posterior_roas": 3.04},
    {"segment": "Product Aware", "multiplier": 1.48, "posterior_roas": 3.77},
    {"segment": "Most Aware / Retargeting", "multiplier": 1.71, "posterior_roas": 5.12},
]


def build_segment_widget():
    """Columns are declared rather than inferred.

    Inference can only produce `string` and `number`, which is fine here. It
    matters for a genuine time series: a date column has to be declared as one
    or no Line view is offered, because a string that happens to look like a
    date is not necessarily a time axis.
    """
    return build_data_viz(
        title="Bid multiplier by awareness stage",
        rows=SEGMENTS,
        columns=[
            Column(key="segment", label="Segment", type="string"),
            Column(key="multiplier", label="Multiplier", type="number"),
            Column(key="posterior_roas", label="Posterior ROAS", type="number"),
        ],
    )


def main() -> None:
    widget = build_segment_widget()
    print(json.dumps(widget.model_dump(mode="json"), indent=2))


if __name__ == "__main__":
    main()
