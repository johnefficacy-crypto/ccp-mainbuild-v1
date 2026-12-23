"""PATTERN-DATA-3 PAPER-TIME-1 — a paper's stated time shared by its sections.

Pure rules (``mock_modes``) for the three Phase I packs that group Paper 1, the
fallbacks, then the real pipeline: a section's ``metadata.paper_label`` /
``paper_duration_mins`` (written by commit_pattern_pack, migration 333) reach
the options and the start, and neither ever returns pack evidence or a source
URL to an aspirant.
"""
from __future__ import annotations

import json

import pytest

from app.study_os import mock_modes as mm
from tests.study_os import test_mock_fix_2_modes as base

FULL, SHORT, TOPIC = mm.MODE_FULL, mm.MODE_SHORT, mm.MODE_TOPIC


def _paper_1(counts, minutes, paper_2_count, paper_2_minutes):
    secs = [{"section_id": f"p1-{i}", "question_count": c, "duration_mins": None,
             "paper_label": "Paper 1", "paper_duration_mins": minutes} for i, c in enumerate(counts)]
    secs.append({"section_id": "p2", "question_count": paper_2_count, "duration_mins": paper_2_minutes,
                 "paper_label": None, "paper_duration_mins": None})
    return secs


SEBI = _paper_1([20, 20, 20, 20], 60, 50, 40)
PFRDA = _paper_1([20, 20, 30, 20], 60, 50, 40)
IFSCA = _paper_1([25, 25, 25, 25], 60, 50, 60)


def _time(mode, secs, targets, phase=None, excluded=False):
    return mm.time_limit(mode, secs, targets, phase_duration_mins=phase, has_excluded_sections=excluded)


def test_sebi_phase_i_full_is_100_minutes_paper_1_counted_once():
    out = _time(FULL, SEBI, mm.section_targets(FULL, SEBI))
    assert out["time_limit_mins"] == 100 and out["reasons"] == []
    assert out["section_time_mins"] == {"p1-0": 15, "p1-1": 15, "p1-2": 15, "p1-3": 15, "p2": 40}


def test_sebi_phase_i_short_splits_paper_1_by_the_short_counts_rounded_up():
    targets = mm.short_targets(SEBI)
    assert targets == {"p1-0": 5, "p1-1": 5, "p1-2": 5, "p1-3": 5, "p2": 13}
    out = _time(SHORT, SEBI, targets)
    # 60 × 5/80 = 3.75 → 4 per Paper 1 section; 40 × 13/50 = 10.4 → 11.
    assert out["section_time_mins"] == {"p1-0": 4, "p1-1": 4, "p1-2": 4, "p1-3": 4, "p2": 11}
    assert out["time_limit_mins"] == 27


def test_sebi_phase_i_topic_uses_the_papers_rate():
    assert _time(TOPIC, SEBI, {"p1-0": 10})["time_limit_mins"] == 8   # 0.75 min × 10 = 7.5 → 8
    assert _time(TOPIC, SEBI, {"p1-0": 20})["time_limit_mins"] == 15
    assert _time(TOPIC, SEBI, {"p2": 10})["time_limit_mins"] == 8     # its own 40/50
    tpq = mm.time_per_question(SEBI[0], SEBI, phase_duration_mins=None, has_excluded_sections=False)
    assert mm.time_per_question_secs(tpq) == 45.0


def test_pfrda_phase_i_full_and_short():
    assert _time(FULL, PFRDA, mm.section_targets(FULL, PFRDA))["time_limit_mins"] == 100
    targets = mm.short_targets(PFRDA)
    assert targets == {"p1-0": 5, "p1-1": 5, "p1-2": 7, "p1-3": 5, "p2": 13}
    out = _time(SHORT, PFRDA, targets)
    # 60 × 5/90 → 4, 60 × 7/90 = 4.67 → 5, 40 × 13/50 → 11.
    assert out["section_time_mins"] == {"p1-0": 4, "p1-1": 4, "p1-2": 5, "p1-3": 4, "p2": 11}
    assert out["time_limit_mins"] == 28


def test_ifsca_phase_i_full_and_short():
    assert _time(FULL, IFSCA, mm.section_targets(FULL, IFSCA))["time_limit_mins"] == 120
    targets = mm.short_targets(IFSCA)
    assert targets == {"p1-0": 7, "p1-1": 6, "p1-2": 6, "p1-3": 6, "p2": 13}
    out = _time(SHORT, IFSCA, targets)
    # 60 × 7/100 = 4.2 → 5, 60 × 6/100 = 3.6 → 4, 60 × 13/50 = 15.6 → 16.
    assert out["section_time_mins"] == {"p1-0": 5, "p1-1": 4, "p1-2": 4, "p1-3": 4, "p2": 16}
    assert out["time_limit_mins"] == 33


def test_a_sections_own_time_wins_over_its_paper():
    secs = _paper_1([20, 20], 60, 50, 40)
    secs[0]["duration_mins"] = 10       # own time: the paper's 60 is shared by the other section only
    full = _time(FULL, secs, mm.section_targets(FULL, secs))
    assert full["section_time_mins"] == {"p1-0": 10, "p1-1": 60, "p2": 40}
    assert full["time_limit_mins"] == 110


def test_a_section_without_own_or_paper_time_falls_back_to_the_phase():
    secs = _paper_1([20, 20], 60, 50, None)            # Paper 2 has no time of its own
    full = _time(FULL, secs, mm.section_targets(FULL, secs), phase=120)
    assert full == {"time_limit_mins": 120, "section_time_mins": {}, "reasons": []}
    assert _time(FULL, secs, mm.section_targets(FULL, secs), phase=None)["reasons"] == ["duration_missing"]
    # The topic rate of a papered section is still its paper's.
    assert _time(TOPIC, secs, {"p1-0": 10}, phase=None)["time_limit_mins"] == 15   # 60/40 × 10


def test_without_paper_fields_the_rules_are_unchanged():
    assert _time(FULL, base.SSC_SECS, mm.section_targets(FULL, base.SSC_SECS), phase=60)["time_limit_mins"] == 60
    assert _time(SHORT, base.SSC_SECS, mm.short_targets(base.SSC_SECS), phase=60)["time_limit_mins"] == 17


# ── the real pipeline ──────────────────────────────────────────────────────

def _sebi_live():
    meta = {"paper_label": "Paper 1", "paper_duration_mins": 60,
            "pattern_pack_import_id": "imp-1", "negative_marking_source": {"form": "fraction", "value": "1/4"}}
    sections = [
        base._section(f"s-{k}", f"subj-{k}", f"Paper 1: {label}", i, qc=20, marks=25, neg="-0.3125", dur=None)
        for i, (k, label) in enumerate([("ga", "General Awareness"), ("eng", "English Language"),
                                         ("quant", "Quantitative Aptitude"), ("reason", "Test of Reasoning")])
    ]
    for s in sections:
        s["metadata"] = {**s["metadata"], **meta}
    sections.append(base._section("s-p2", "subj-gen", "Paper 2 (General Stream)", 4,
                                  qc=50, marks=100, neg="-0.5000", dur=40))
    return base._sb(sections, phases=[(base.PHASE, base.CYCLE, None)], per_subject=60)


_LEAKS = ("evidence", "quote", "publisher", "retrieved_on", "secondary", "http://", "https://",
          "vajiram", "source_url", "official_url")


def _assert_no_leak(payload) -> None:
    text = json.dumps(payload, default=str).lower()
    for needle in _LEAKS:
        assert needle not in text, needle


def test_options_time_a_papered_phase_and_leak_no_evidence():
    phase = base._options(_sebi_live())["phases"][0]
    full, short = phase["modes"]["full"], phase["modes"]["short"]
    assert (full["ready"], full["question_count"], full["time_limit_mins"]) == (True, 130, 100)
    assert (short["ready"], short["question_count"], short["time_limit_mins"]) == (True, 33, 27)
    ga = next(s for s in phase["topic_sections"] if s["section_id"] == "s-ga")
    assert ga["time_per_question_secs"] == 45.0
    assert ga["subject_test"]["time_limit_mins"] == 19  # 25 × 45 s, rounded up
    _assert_no_leak(phase)


@pytest.mark.parametrize("mode, minutes", [({}, 100), ({"mode": "short"}, 27)])
def test_start_times_a_papered_phase_and_leaks_no_evidence(mode, minutes):
    sb = _sebi_live()
    res = base._start(sb, **mode)
    assert res["outcome"] == "ready", res
    assert res["time_limit_mins"] == minutes
    assert minutes - 1 < base._minutes_until(res["expires_at"]) <= minutes
    _assert_no_leak(res)
    _assert_no_leak(sb.db["mock_attempts"][0]["template_snapshot"])


def test_the_aspirant_endpoints_return_no_evidence_or_source_url():
    sb = _sebi_live()
    client = base._client(sb)
    options = client.get("/api/study/mocks/generated/options", params={"exam_id": base.EXAM})
    assert options.status_code == 200
    _assert_no_leak(options.json())
    started = client.post("/api/study/mocks/generated/start",
                          json={"exam_id": base.EXAM, "exam_phase_id": base.PHASE})
    assert started.status_code == 200, started.text
    _assert_no_leak(started.json())
