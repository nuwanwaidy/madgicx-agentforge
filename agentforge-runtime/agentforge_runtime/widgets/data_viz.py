"""Building a data_viz widget payload from a dataset.

An agent that computes something usually needs to show it. This turns rows into
a payload a renderer can draw, and it exists so that every consumer does not
have to learn the rules below -- rules that are not obvious and were not right
the first time.

WHAT THE CALLER SUPPLIES: rows, and what each column means.
WHAT THIS DECIDES: which views can honestly represent the data, which one to
show first, and which columns carry the axes.

WHY THE CALLER SHOULD NOT DECIDE THOSE. A renderer draws what the payload says
and computes nothing, so these judgements have to be made exactly once,
somewhere both a TypeScript and a future Python renderer can inherit. Made in
each renderer instead, they drift -- and the drift is invisible, because both
sides still agree on the shape.
"""

from __future__ import annotations

from collections.abc import Mapping as MappingABC
from collections.abc import Sequence
from typing import Any, Literal

from agentforge_runtime.widgets.generated.data_viz_v1 import (
    AxisMapping,
    Column,
    DataVizV1,
    Row,
)

# The closed vocabularies, spelled out because codegen inlines them into the
# fields rather than emitting importable aliases. They are NOT a second source
# of truth: `test_closed_vocabularies_match_the_schema` compares both against
# the canonical JSON Schema, so a value added there and not here fails the build.
ColumnType = Literal["string", "number", "date"]
ViewType = Literal["table", "line", "bar", "pie"]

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

# A chart needs at least two points to compare. One row is a stat line.
_MIN_ROWS_FOR_CHART = 2


def infer_column_type(values: Sequence[Any]) -> ColumnType:
    """Best-effort column type from sample values.

    A convenience for callers who have rows but no column metadata. Dates are
    NOT guessed from strings: a string that happens to parse as a date is not
    necessarily a time axis, and mislabelling one is what makes a Line chart
    imply a trend between unrelated things. Declare dates explicitly.
    """
    present = [v for v in values if v is not None]
    if present and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in present):
        return "number"
    return "string"


def _applicable_views(
    rows: Sequence[MappingABC[str, Any]], columns: Sequence[Column]
) -> list[ViewType]:
    """Which views can honestly represent this data.

    The rules, and the reason each one is stricter than it looks:

    - ``table`` -- always. It is the faithful rendering of what was returned;
      every chart rearranges or hides something.
    - ``line``  -- >=2 rows, a real **date** column, and a numeric column. A line
      implies continuity, so it needs a time axis. Treating any string column as
      sequential produced lines plotted across campaign *names*, implying a trend
      between unrelated entities.
    - ``bar``   -- >=2 rows, a numeric column, and a categorical column to serve
      as the category axis. A bar compares a metric *across categories*; without
      the category column it compares metrics to each other, which is how one row
      of spend / roas / ctr became a chart mixing dollars, a ratio and a count on
      one axis.
    - ``pie``   -- >=2 rows, exactly one numeric and exactly one string column.
      A pie shows parts of a single whole; two numeric columns are two wholes.
    """
    views: list[ViewType] = ["table"]

    if len(rows) < _MIN_ROWS_FOR_CHART:
        return views

    numeric = [c for c in columns if c.type == "number"]
    dates = [c for c in columns if c.type == "date"]
    strings = [c for c in columns if c.type == "string"]

    if dates and numeric:
        views.append("line")
    if numeric and (strings or dates):
        views.append("bar")
    if len(numeric) == 1 and len(strings) == 1:
        views.append("pie")

    return views


def _axis_mapping(columns: Sequence[Column], views: Sequence[ViewType]) -> AxisMapping:
    """Which columns the charts plot.

    Stated in the payload rather than inferred by each renderer. The category
    axis prefers a date column, because when both exist the date is the axis a
    reader expects; series are every numeric column, in declared order.
    """
    if set(views) <= {"table"}:
        return AxisMapping(category_key=None, series_keys=[])

    date_keys = [c.key for c in columns if c.type == "date"]
    string_keys = [c.key for c in columns if c.type == "string"]
    category = (date_keys or string_keys or [None])[0]

    return AxisMapping(
        category_key=category,
        series_keys=[c.key for c in columns if c.type == "number"],
    )


def build_data_viz(
    *,
    title: str,
    rows: Sequence[MappingABC[str, Any]],
    columns: Sequence[Column] | Sequence[MappingABC[str, Any]] | None = None,
) -> DataVizV1:
    """A renderable data_viz payload.

    Args:
        title: Heading shown above the table or chart.
        rows: The dataset. Keys must match the column keys.
        columns: Column metadata, in display order. When omitted, columns are
            derived from the first row's keys with types inferred from the
            values -- convenient for a quick call, but it can only ever produce
            ``string`` and ``number``, so a genuine time series must declare its
            date column explicitly to be offered a Line view.

    Returns:
        A validated ``DataVizV1``. Being the generated model, it is
        schema-conformant by construction rather than by inspection.
    """
    resolved = _resolve_columns(rows, columns)
    if not resolved:
        raise ValueError("data_viz needs at least one column; none supplied and no rows to infer from")

    views = _applicable_views(rows, resolved)

    return DataVizV1(
        title=title,
        # Row is extra='allow', so the arbitrary keys survive; constructing it
        # explicitly rather than passing bare dicts keeps the annotation honest.
        dataset=[Row(**dict(row)) for row in rows],
        columns=resolved,
        applicable_views=views,
        # The table is always the default: a chart is an interpretation, and the
        # reader opts into it. The switcher makes that one click.
        recommended_view="table",
        mapping=_axis_mapping(resolved, views),
    )


def _resolve_columns(
    rows: Sequence[MappingABC[str, Any]],
    columns: Sequence[Column] | Sequence[MappingABC[str, Any]] | None,
) -> list[Column]:
    if columns is not None:
        return [c if isinstance(c, Column) else Column(**dict(c)) for c in columns]
    if not rows:
        return []
    keys = list(rows[0].keys())
    return [
        Column(
            key=key,
            label=key.replace("_", " ").title(),
            type=infer_column_type([row.get(key) for row in rows]),
        )
        for key in keys
    ]
