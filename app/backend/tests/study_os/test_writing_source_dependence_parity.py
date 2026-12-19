"""Parity: Python `_is_source_dependent` vs migration 226's SQL source-dependent set.

`cms_writing_source_dependent_types()` (migration 226) is the activation gate's
truth; the language evaluator's `_is_source_dependent` decides source-comparison
and whether the advisory style pass runs. They must agree for every exercise
type in the writing_prompts CHECK enum (migration 205).
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

pytest.importorskip("pydantic")

from app.study_os.writing_practice.language_evaluator import _is_source_dependent  # noqa: E402

_MIG = Path(__file__).parents[3] / "supabase/migrations"


def _sql_source_dependent_types() -> set[str]:
    sql = next(_MIG.glob("226_*.sql")).read_text()
    body = re.search(
        r"FUNCTION cms_writing_source_dependent_types\(\).*?ARRAY\[(.*?)\]", sql, re.S)
    assert body, "cms_writing_source_dependent_types() not found in migration 226"
    return set(re.findall(r"'([a-z_]+)'", body.group(1)))


def _enum_exercise_types() -> set[str]:
    sql = next(_MIG.glob("205_*.sql")).read_text()
    body = re.search(r"exercise_type\s+text NOT NULL CHECK \(exercise_type IN \((.*?)\)\)", sql, re.S)
    assert body, "writing_prompts.exercise_type CHECK not found in migration 205"
    return set(re.findall(r"'([a-z_]+)'", body.group(1)))


def test_source_dependent_set_matches_migration_226_for_every_enum_type():
    sql_set = _sql_source_dependent_types()
    enum = _enum_exercise_types()
    assert sql_set <= enum
    assert len(enum) == 10
    mismatches = {t for t in enum if _is_source_dependent(t) != (t in sql_set)}
    assert mismatches == set()


def test_rewrite_and_reconstruction_are_source_dependent():
    assert _is_source_dependent("sentence_rewrite")
    assert _is_source_dependent("sentence_reconstruction")
