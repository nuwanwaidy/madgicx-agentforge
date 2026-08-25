"""The emitter's judgement calls, pinned.

These tests are about the rules, not the plumbing: which views a shape earns,
and which columns the charts plot. Every one of them corresponds to a way an
earlier revision of these rules produced a chart that misled the reader.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from agentforge_runtime.widgets import Column, build_data_viz

SCHEMA = (
    Path(__file__).parents[2] / "widget-schemas" / "schemas" / "data_viz" / "v1.schema.json"
)

TIME_SERIES_COLUMNS = [
    Column(key="date", label="Date", type="date"),
    Column(key="clicks", label="Clicks", type="number"),
]
TIME_SERIES_ROWS = [
    {"date": "2026-06-22", "clicks": 340},
    {"date": "2026-06-23", "clicks": 410},
]


def test_output_validates_against_the_canonical_schema() -> None:
    """The point of generating the model: conformance by construction.

    jsonschema is imported HERE, not at module scope. It is not a dependency of
    agentforge-runtime, so an environment that does not install it -- the
    langchain canary, for one -- would otherwise fail collection and take all
    the other tests in this file down with it, silently disabling the very
    safety net that run exists to provide.
    """
    jsonschema = pytest.importorskip("jsonschema")
    payload = build_data_viz(title="Clicks", rows=TIME_SERIES_ROWS, columns=TIME_SERIES_COLUMNS)
    validator = jsonschema.Draft202012Validator(json.loads(SCHEMA.read_text()))
    assert not list(validator.iter_errors(payload.model_dump(mode="json")))


class TestApplicableViews:
    def test_single_row_offers_no_chart(self) -> None:
        """The regression that made these rules stricter.

        One row of spend / roas / ctr used to earn a Bar chart: one bar per
        metric, putting dollars, a ratio and a count on one axis. That is a stat
        line, not a comparison.
        """
        payload = build_data_viz(
            title="Totals",
            rows=[{"spend": 10141.5, "roas": 3.4, "ctr": 0.018}],
        )
        assert payload.applicable_views == ["table"]
        assert payload.mapping.category_key is None
        assert payload.mapping.series_keys == []

    def test_empty_dataset_offers_no_chart(self) -> None:
        payload = build_data_viz(title="Nothing", rows=[], columns=TIME_SERIES_COLUMNS)
        assert payload.applicable_views == ["table"]

    def test_line_needs_a_real_date_axis(self) -> None:
        """A line implies continuity between points.

        Plotted across campaign NAMES it implies a trend between unrelated
        entities, so a string category is not enough.
        """
        payload = build_data_viz(
            title="Spend by campaign",
            rows=[{"campaign": "A", "spend": 1.0}, {"campaign": "B", "spend": 2.0}],
            columns=[
                Column(key="campaign", label="Campaign", type="string"),
                Column(key="spend", label="Spend", type="number"),
            ],
        )
        assert "line" not in payload.applicable_views
        assert "bar" in payload.applicable_views

    def test_time_series_earns_a_line(self) -> None:
        payload = build_data_viz(title="Clicks", rows=TIME_SERIES_ROWS, columns=TIME_SERIES_COLUMNS)
        assert "line" in payload.applicable_views

    def test_pie_needs_exactly_one_metric(self) -> None:
        """A pie shows parts of ONE whole; two metrics are two wholes."""
        one_metric = build_data_viz(
            title="Share",
            rows=[{"placement": "Feed", "spend": 5.0}, {"placement": "Reels", "spend": 3.0}],
            columns=[
                Column(key="placement", label="Placement", type="string"),
                Column(key="spend", label="Spend", type="number"),
            ],
        )
        assert "pie" in one_metric.applicable_views

        two_metrics = build_data_viz(
            title="Share",
            rows=[
                {"placement": "Feed", "spend": 5.0, "roas": 2.0},
                {"placement": "Reels", "spend": 3.0, "roas": 4.0},
            ],
            columns=[
                Column(key="placement", label="Placement", type="string"),
                Column(key="spend", label="Spend", type="number"),
                Column(key="roas", label="ROAS", type="number"),
            ],
        )
        assert "pie" not in two_metrics.applicable_views

    def test_table_is_always_applicable_and_recommended(self) -> None:
        """A chart is an interpretation; the reader opts into it."""
        payload = build_data_viz(title="Clicks", rows=TIME_SERIES_ROWS, columns=TIME_SERIES_COLUMNS)
        assert payload.applicable_views[0] == "table"
        assert payload.recommended_view == "table"


class TestAxisMapping:
    def test_names_the_date_column_as_the_category_axis(self) -> None:
        payload = build_data_viz(title="Clicks", rows=TIME_SERIES_ROWS, columns=TIME_SERIES_COLUMNS)
        assert payload.mapping.category_key == "date"
        assert payload.mapping.series_keys == ["clicks"]

    def test_prefers_the_date_over_a_string_when_both_exist(self) -> None:
        """A reader expects the time axis, not whichever column came first."""
        payload = build_data_viz(
            title="Mixed",
            rows=[
                {"campaign": "A", "date": "2026-06-22", "spend": 1.0},
                {"campaign": "B", "date": "2026-06-23", "spend": 2.0},
            ],
            columns=[
                Column(key="campaign", label="Campaign", type="string"),
                Column(key="date", label="Date", type="date"),
                Column(key="spend", label="Spend", type="number"),
            ],
        )
        assert payload.mapping.category_key == "date"

    def test_every_offered_chart_has_axes_to_draw(self) -> None:
        """Offering a chart with no mapping would render an empty plot."""
        payload = build_data_viz(title="Clicks", rows=TIME_SERIES_ROWS, columns=TIME_SERIES_COLUMNS)
        if set(payload.applicable_views) - {"table"}:
            assert payload.mapping.category_key is not None
            assert payload.mapping.series_keys


class TestColumnInference:
    def test_derives_columns_and_labels_from_the_first_row(self) -> None:
        payload = build_data_viz(title="Auto", rows=[{"ad_set": "A", "spend": 1.0}])
        assert [c.key for c in payload.columns] == ["ad_set", "spend"]
        assert [c.label for c in payload.columns] == ["Ad Set", "Spend"]
        assert [c.type for c in payload.columns] == ["string", "number"]

    def test_never_guesses_a_date_from_a_string(self) -> None:
        """A date-looking string is not necessarily a time axis.

        Guessing wrong is what makes a Line chart imply a trend, so inference
        stays conservative and a genuine time series declares its date column.
        """
        payload = build_data_viz(
            title="Auto", rows=[{"when": "2026-06-22", "n": 1}, {"when": "2026-06-23", "n": 2}]
        )
        assert [c.type for c in payload.columns] == ["string", "number"]
        assert "line" not in payload.applicable_views

    def test_a_column_of_nulls_is_not_numeric(self) -> None:
        payload = build_data_viz(title="Auto", rows=[{"x": None}, {"x": None}])
        assert payload.columns[0].type == "string"

    def test_booleans_are_not_numbers(self) -> None:
        """bool is an int in Python; charting it as a metric would be nonsense."""
        payload = build_data_viz(title="Auto", rows=[{"flag": True}, {"flag": False}])
        assert payload.columns[0].type == "string"

    def test_rejects_a_payload_with_no_columns_at_all(self) -> None:
        with pytest.raises(ValueError, match="at least one column"):
            build_data_viz(title="Empty", rows=[])


def test_closed_vocabularies_match_the_schema() -> None:
    """The aliases in data_viz.py must not drift from the canonical enums.

    Codegen inlines these literals into model fields instead of emitting
    importable aliases, so the module spells them out. That is only safe while
    something compares the two -- this is that something.
    """
    from typing import get_args

    from agentforge_runtime.widgets.data_viz import ColumnType, ViewType

    schema = json.loads(SCHEMA.read_text())
    assert list(get_args(ViewType)) == schema["$defs"]["ViewType"]["enum"]
    assert list(get_args(ColumnType)) == schema["$defs"]["ColumnType"]["enum"]
