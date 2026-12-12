"""CYC-SEL-1 — year-less registry placeholder cycles rank below real cycles.

New order in ``select_current_cycle``: a cycle with a year before any without
one, then status (active > open > expected > others), then highest year, then
lowest id. When every cycle has a year the order is exactly the old one.
"""
from __future__ import annotations

import itertools
import random

import pytest

from app.exam_intelligence import work_queue as _wq


def _placeholder(cid="ph", status="expected", name="Annual / periodic"):
    return {"id": cid, "status": status, "year": None, "cycle_name": name,
            "metadata": {"import_source": "exam_registry_workbook"}}


def _old_rule(cycles):
    """The pre-CYC-SEL-1 key, kept here to prove the all-with-year order is unchanged."""
    if not cycles:
        return None
    return min(cycles, key=lambda c: (
        _wq._CYCLE_STATUS_PRIORITY.get(c.get("status") or "", 3),
        -(c.get("year") or 0),
        c.get("id") or "",
    ))


def test_placeholder_expected_loses_to_real_completed_cycle():
    """NABARD Grade A, live 2026-12-12: the 2025 cycle is completed, the
    placeholder is 'expected' with no year — the real cycle must win."""
    real = {"id": "d87b89dd", "status": "completed", "year": 2025, "cycle_name": "NABARD Grade A 2025"}
    assert _wq.select_current_cycle([_placeholder("8c5fbce4"), real])["id"] == "d87b89dd"
    assert _wq.select_current_cycle([real, _placeholder("8c5fbce4")])["id"] == "d87b89dd"


def test_placeholder_only_still_wins():
    ph = _placeholder()
    assert _wq.select_current_cycle([ph]) is ph


@pytest.mark.parametrize("status", ["active", "open", "expected", "completed", None])
def test_real_cycle_beats_placeholder_of_any_status(status):
    real = {"id": "real", "status": "closed", "year": 2019}
    assert _wq.select_current_cycle([_placeholder(status=status), real])["id"] == "real"


def test_active_real_cycle_beats_everything():
    cycles = [
        _placeholder("a-ph", status="active"),
        {"id": "b", "status": "open", "year": 2027},
        {"id": "c", "status": "expected", "year": 2028},
        {"id": "d", "status": "active", "year": 2024},
        {"id": "e", "status": "completed", "year": 2029},
    ]
    assert _wq.select_current_cycle(cycles)["id"] == "d"


def test_two_year_less_cycles_fall_back_to_the_old_rule():
    cycles = [_placeholder("b", status="expected"), _placeholder("a", status="open")]
    assert _wq.select_current_cycle(cycles)["id"] == "a"   # open > expected
    cycles = [_placeholder("b"), _placeholder("a")]
    assert _wq.select_current_cycle(cycles)["id"] == "a"   # lowest id


# The existing priority cases (test_management_read_model.py), all with years: unchanged.
_ALL_WITH_YEAR = [
    ([{"id": "b", "status": "open", "year": 2026}, {"id": "a", "status": "active", "year": 2025}], "a"),
    ([{"id": "b", "status": "expected", "year": 2027}, {"id": "a", "status": "open", "year": 2026}], "a"),
    ([{"id": "a", "status": "closed", "year": 2024}, {"id": "b", "status": "closed", "year": 2026}], "b"),
    ([{"id": "z-uuid", "status": "closed", "year": 2026}, {"id": "a-uuid", "status": "closed", "year": 2026}], "a-uuid"),
    ([{"id": "b", "status": None, "year": 2027}, {"id": "a", "status": "expected", "year": 2026}], "a"),
    ([{"id": "a", "status": "completed", "year": 2025}, {"id": "b", "status": "cancelled", "year": 2026}], "b"),
]


@pytest.mark.parametrize("cycles,expected", _ALL_WITH_YEAR)
def test_all_with_year_cases_unchanged(cycles, expected):
    assert _wq.select_current_cycle(cycles)["id"] == expected
    assert _old_rule(cycles)["id"] == expected


def test_all_with_year_matches_old_rule_exhaustively():
    """Every status in the priority table plus others, several years: whenever
    every cycle has a year, the new rule picks what the old rule picked."""
    statuses = ["active", "open", "expected", "completed", "closed", "cancelled", None]
    rng = random.Random(1212)
    pool = [{"id": f"c{i:02d}", "status": s, "year": y}
            for i, (s, y) in enumerate(itertools.product(statuses, (2023, 2025, 2026)))]
    for _ in range(2000):
        sample = rng.sample(pool, rng.randint(1, 6))
        assert _wq.select_current_cycle(sample) is _old_rule(sample)


def test_empty_returns_none():
    assert _wq.select_current_cycle([]) is None
