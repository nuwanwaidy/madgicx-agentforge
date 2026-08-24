"""The canonical data_viz schema, its fixtures, and the invariants JSON Schema cannot express.

Three things are checked here, and they are not the same thing:

1. The schema file is itself valid JSON Schema.
2. Every fixture validates against it -- the fixtures double as the corpus for
   the TypeScript renderer tests and the Storybook gallery, so a fixture that
   drifts out of contract would silently take those with it.
3. The cross-field rules JSON Schema has no way to state: `recommended_view`
   must be a member of `applicable_views`, and `mapping` must name columns that
   actually exist. A payload can satisfy the schema and still be incoherent;
   these are the rules a renderer would otherwise have to defend against.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

SCHEMA_PATH = Path(__file__).parent.parent / "schemas" / "data_viz" / "v1.schema.json"
FIXTURE_DIR = Path(__file__).parent / "fixtures"

FIXTURES = sorted(FIXTURE_DIR.glob("*.json"))


@pytest.fixture(scope="module")
def schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text())


@pytest.fixture(scope="module")
def validator(schema: dict) -> Draft202012Validator:
    return Draft202012Validator(schema)


def test_fixture_corpus_is_not_empty() -> None:
    """Guards the parametrised tests below: an empty glob would pass vacuously."""
    assert FIXTURES, f"no fixtures found in {FIXTURE_DIR}"


def test_schema_is_valid_json_schema(schema: dict) -> None:
    Draft202012Validator.check_schema(schema)


@pytest.mark.parametrize("path", FIXTURES, ids=lambda p: p.stem)
def test_fixture_validates(path: Path, validator: Draft202012Validator) -> None:
    errors = sorted(validator.iter_errors(json.loads(path.read_text())), key=str)
    assert not errors, "\n".join(f"{list(e.path)}: {e.message}" for e in errors)


@pytest.mark.parametrize("path", FIXTURES, ids=lambda p: p.stem)
def test_recommended_view_is_applicable(path: Path) -> None:
    payload = json.loads(path.read_text())
    assert payload["recommended_view"] in payload["applicable_views"]


@pytest.mark.parametrize("path", FIXTURES, ids=lambda p: p.stem)
def test_mapping_names_real_columns(path: Path) -> None:
    """A renderer draws `mapping` verbatim, so a key that is not a column draws nothing."""
    payload = json.loads(path.read_text())
    keys = {col["key"] for col in payload["columns"]}
    mapping = payload["mapping"]

    if mapping["category_key"] is not None:
        assert mapping["category_key"] in keys, f"category_key not a column: {mapping['category_key']}"
    assert set(mapping["series_keys"]) <= keys, f"series_keys not columns: {set(mapping['series_keys']) - keys}"


@pytest.mark.parametrize("path", FIXTURES, ids=lambda p: p.stem)
def test_chart_views_have_axes(path: Path) -> None:
    """Offering a chart without naming its axes would render an empty plot."""
    payload = json.loads(path.read_text())
    charts = set(payload["applicable_views"]) - {"table"}
    if not charts:
        return
    mapping = payload["mapping"]
    assert mapping["category_key"] is not None, f"{charts} offered with no category_key"
    assert mapping["series_keys"], f"{charts} offered with no series_keys"


@pytest.mark.parametrize("path", FIXTURES, ids=lambda p: p.stem)
def test_dataset_rows_only_use_declared_columns(path: Path) -> None:
    payload = json.loads(path.read_text())
    keys = {col["key"] for col in payload["columns"]}
    for i, row in enumerate(payload["dataset"]):
        assert set(row) <= keys, f"row {i} has undeclared keys: {set(row) - keys}"


def test_single_row_offers_no_chart() -> None:
    """Regression case, not a hypothetical.

    An earlier revision of the applicable-views rules had no row-count check, so
    a one-row aggregate (spend / roas / ctr) offered a Bar chart -- one bar per
    metric, putting dollars, a ratio and a count on a single axis. That is a stat
    line, not a comparison. One row must yield table only.
    """
    payload = json.loads((FIXTURE_DIR / "single_row_aggregate.json").read_text())
    assert len(payload["dataset"]) == 1
    assert payload["applicable_views"] == ["table"]


@pytest.mark.parametrize(
    "mutation, keyword",
    [
        ({"applicable_views": []}, "minItems"),
        ({"columns": []}, "minItems"),
        ({"applicable_views": ["table", "table"]}, "uniqueItems"),
        ({"recommended_view": "scatter"}, "enum"),
        ({"unexpected": 1}, "additionalProperties"),
        ({"mapping": {"category_key": "date"}}, "required"),
        ({"columns": [{"key": "date", "label": "Date"}]}, "required"),
    ],
)
def test_schema_rejects_malformed_payloads(
    mutation: dict, keyword: str, validator: Draft202012Validator
) -> None:
    """Proves the constraints bite -- a schema that accepts everything tests nothing.

    Asserted on the failing JSON Schema keyword rather than the error prose,
    which is library wording and changes between releases.
    """
    payload = json.loads((FIXTURE_DIR / "timeseries.json").read_text()) | mutation
    errors = list(validator.iter_errors(payload))
    assert errors, f"expected rejection for {mutation}"
    assert any(e.validator == keyword for e in errors), (
        f"expected a {keyword} violation, got {[e.validator for e in errors]}"
    )
