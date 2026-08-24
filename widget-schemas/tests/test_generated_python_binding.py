"""The generated Pydantic binding must accept the same payloads the schema does.

This is the check that makes "JSON Schema is canon" mean something. If the
generator ever drops a constraint, widens a field, or renames a model, the
Python emitters would happily produce payloads a TypeScript renderer rejects --
and the shapes would agree right up until the moment they didn't.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

FIXTURE_DIR = Path(__file__).parent / "fixtures"
GENERATED = (
    Path(__file__).parents[2]
    / "agentforge-runtime"
    / "agentforge_runtime"
    / "widgets"
    / "generated"
    / "data_viz_v1.py"
)

FIXTURES = sorted(FIXTURE_DIR.glob("*.json"))


def _load_generated():
    """Imported by path: generated/ is build output, not an installed package."""
    spec = importlib.util.spec_from_file_location("data_viz_v1", GENERATED)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["data_viz_v1"] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def model():
    if not GENERATED.exists():
        pytest.fail(f"{GENERATED} missing -- run `npm run codegen` in widget-schemas/")
    return _load_generated().DataVizV1


@pytest.mark.parametrize("path", FIXTURES, ids=lambda p: p.stem)
def test_fixture_round_trips_through_generated_model(path: Path, model) -> None:
    """Parse then dump must return the original payload byte-for-byte in content.

    A round trip catches silent coercion -- a dropped field or a default filled
    in on the way through -- which plain validation would not.
    """
    original = json.loads(path.read_text())
    assert model(**original).model_dump(mode="json") == original


def test_generated_model_forbids_unknown_fields(model) -> None:
    """`additionalProperties: false` must survive codegen as `extra='forbid'`."""
    payload = json.loads((FIXTURE_DIR / "timeseries.json").read_text()) | {"unexpected": 1}
    # ValidationError specifically, not a blind Exception: a bare `Exception`
    # would also pass if the model blew up for an unrelated reason, which is the
    # opposite of what this asserts.
    with pytest.raises(ValidationError, match="unexpected"):
        model(**payload)


def test_generated_model_rejects_unknown_view(model) -> None:
    """The closed ViewType vocabulary must survive codegen as a Literal."""
    payload = json.loads((FIXTURE_DIR / "timeseries.json").read_text()) | {
        "recommended_view": "scatter"
    }
    with pytest.raises(ValidationError, match="recommended_view"):
        model(**payload)
