"""PATTERN-DATA-4b: number words for absolute penalties, split decimals."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.exam_intelligence.pattern_packs.linter import claim_in_quote, join_split_decimals, quote_issues
from app.exam_intelligence.pattern_packs.models import PackEvidence

NEG = "phases.0.sections.0.negative_marking"


@pytest.mark.parametrize("value, quote, ok", [
    ("1", "there will be negative marking of one mark for each wrong answer", True),
    ("1.00", "negative marking of one mark for each wrong answer", True),
    ("2", "a penalty of two marks for each wrong answer", True),
    ("1", "there will be negative marking of 1 mark for each wrong answer", True),  # digits, as before
    # "one" not directly before mark(s) is not a penalty word.
    ("1", "no negative marking in Session-I, one session follows", False),
    ("1", "one wrong answer costs a mark", False),
    ("0.50", "negative marking of one mark for each wrong answer", False),
])
def test_absolute_penalty_number_words(value, quote, ok):
    assert claim_in_quote(NEG, value, quote) is ok


def test_number_words_still_not_used_for_marks():
    assert not claim_in_quote("phases.0.sections.0.marks", 1, "one mark for each question")


@pytest.mark.parametrize("value, quote, ok", [
    ("0.25", "There will be a negative marking of 0. 25 marks for each wrong answer.", True),
    ("0.25", "negative marking of 0.  25 marks", True),
    ("0.25", "negative marking of 0. x25 marks", False),   # non-digit after the space: unchanged
    ("0.25", "negative marking of 0 . 25 marks", False),   # space before the point: unchanged
])
def test_split_decimal_in_quote(value, quote, ok):
    assert claim_in_quote(NEG, value, quote) is ok


def test_join_split_decimals_only_joins_digit_point_space_digit():
    assert join_split_decimals("0. 25 and 12.1. 2") == "0.25 and 12.1.2"
    assert join_split_decimals("Paper-I. Section") == "Paper-I. Section"
    assert join_split_decimals("1. a") == "1. a"


def _ev(quote: str) -> PackEvidence:
    return PackEvidence(field_path=NEG, claim_value="0.25", page_start=1, page_end=1, quote=quote)


def test_split_decimal_quote_found_on_page_either_way():
    pages = ["There will be a negative marking of 0. 25 marks for each wrong answer."]
    for quote in ("negative marking of 0. 25 marks", "negative marking of 0.25 marks"):
        assert quote_issues(_ev(quote), pages, 1) == []
    joined_page = ["negative marking of 0.25 marks for each wrong answer."]
    assert quote_issues(_ev("negative marking of 0. 25 marks"), joined_page, 1) == []


def test_split_decimal_does_not_join_other_text():
    pages = ["negative marking of 0. x25 marks"]
    codes = [i["code"] for i in quote_issues(_ev("negative marking of 0.25 marks"), pages, 1)]
    assert codes == ["evidence_quote_not_found"]


# ── the authored packs ──────────────────────────────────────────────────────

_PACKS = Path(__file__).resolve().parents[4] / "workbench" / "pattern" / "packs"


def _authored(name: str) -> dict:
    return json.loads((_PACKS / name).read_text(encoding="utf-8"))


def _rows(pack: dict) -> list[tuple]:
    return [(s["section_label"], s.get("question_count"), s.get("marks"), s.get("duration_mins"),
             s["negative_marking"].get("value", "none"), s["subjects"][0]["subject_id"][:8], s.get("paper"))
            for s in pack["phases"][0]["sections"]]


def test_cgl_tier_ii_is_split_by_subject_without_post_specific_papers():
    pack = _authored("national-ssc-combined-graduate-level-cgl/2026-tier-ii.json")
    s = "Paper-I: Session-I"
    assert _rows(pack) == [
        ("Mathematical Abilities", 30, None, 30, "1", "55555555", s),
        ("Reasoning and General Intelligence", 30, None, 30, "1", "55555555", s),
        ("English Language and Comprehension", 45, None, 40, "1", "55555555", s),
        ("General Awareness", 25, None, 20, "1", "cf18392b", s),
        ("Computer Knowledge Test", 20, 60, 15, "1", "0f2ac69b", s),
    ]
    text = json.dumps(pack).lower()
    assert "statistics" not in text and "finance" not in text and "dest" not in text
    assert all(not e["quote"].startswith("B: General Awareness 45 25") for e in pack["evidence"])


def test_mts_sessions_and_penalties():
    pack = _authored("national-ssc-multi-tasking-staff-mts-havaldar/2025-cbt.json")
    assert pack["phases"][0]["papers"] == [{"label": "Session-I", "duration_mins": 45},
                                           {"label": "Session-II", "duration_mins": 45}]
    assert [(r[0], r[1], r[2], r[4], r[6]) for r in _rows(pack)] == [
        ("Numerical and Mathematical Ability", 20, 60, "none", "Session-I"),
        ("Reasoning Ability and Problem Solving", 20, 60, "none", "Session-I"),
        ("General Awareness", 25, 75, "1", "Session-II"),
        ("English Language and Comprehension", 25, 75, "1", "Session-II"),
    ]


def test_gd_part_d_is_english_only():
    pack = _authored("national-ssc-gd-constable/2026-cbt.json")
    part_d = pack["phases"][0]["sections"][3]
    assert part_d["section_label"] == "English/ Hindi"
    assert part_d["subjects"] == [{"subject_id": "55555555-5555-5555-5555-555555555552"}]
    assert pack["phases"][0]["total_questions"] == 80
