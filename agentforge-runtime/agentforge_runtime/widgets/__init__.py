"""Widget payloads an agent can emit for a frontend to render.

A **WidgetSpec** is a schema-conformant payload describing something to show.
It stands alone: it does not belong to a conversation and needs no chat surface.
Contrast a **WidgetRecord**, which is a WidgetSpec that a chat service has
persisted and attached to a message -- a narrower, product-specific thing.

The shapes are generated from the canonical JSON Schemas in ``widget-schemas/``
and rendered by ``@madgicx/widget-renderer``. Emit with :func:`build_data_viz`;
a renderer draws what it produces and computes nothing.
"""

from agentforge_runtime.widgets.data_viz import (
    AxisMapping,
    Column,
    ColumnType,
    DataVizV1,
    Row,
    ViewType,
    build_data_viz,
    infer_column_type,
)

__all__ = [
    "AxisMapping",
    "Column",
    "ColumnType",
    "DataVizV1",
    "Row",
    "ViewType",
    "build_data_viz",
    "infer_column_type",
]
