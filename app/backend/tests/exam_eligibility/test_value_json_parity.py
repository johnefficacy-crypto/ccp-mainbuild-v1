"""The admin writer's value_json models agree with migration 315's SQL
validators on every pinned case (tests/fixtures/value_json_cases.json)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.exam_eligibility.value_json import MODELS, value_json_errors

_CASES = json.loads(
    (Path(__file__).resolve().parents[1] / "fixtures" / "value_json_cases.json").read_text()
)["cases"]


def test_every_cycle_only_rule_type_is_covered():
    assert {c["rule_type"] for c in _CASES} == set(MODELS)


@pytest.mark.parametrize("case", _CASES, ids=lambda c: f"{c['rule_type']}-{json.dumps(c['value_json'])[:60]}")
def test_python_validator_matches_sql(case):
    errors = value_json_errors(case["rule_type"], case["value_json"])
    assert (not errors) is case["valid"], errors
    for e in errors:
        assert e["path"].startswith("value_json") and e["message"]
