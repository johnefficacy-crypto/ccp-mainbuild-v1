"""INV-MOCK-READY-01 census script — scripts/mock_ready_census.py with a stubbed API."""
from __future__ import annotations

import csv
import importlib.util
import re
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(_ROOT / "scripts"))
_spec = importlib.util.spec_from_file_location("mock_ready_census", _ROOT / "scripts" / "mock_ready_census.py")
mrc = importlib.util.module_from_spec(_spec)
sys.modules["mock_ready_census"] = mrc
_spec.loader.exec_module(mrc)

FALLBACK = mrc.FALLBACK_WORDS


def _mode(ready, reasons=(), sections=(), qc=200, mins=120, message=""):
    return {"ready": ready, "reasons": list(reasons), "question_count": qc,
            "time_limit_mins": mins, "sections": list(sections), "message": message}


def _sec(sid, label, target, usable, reasons=()):
    return {"section_id": sid, "section_label": label, "target": target, "usable": usable,
            "reasons": list(reasons)}


NABARD_OPTIONS = {
    "exam_id": "e-nab", "cycle_id": "c-2025",
    "phases": [{
        "phase_id": "p1", "phase_name": "Phase I",
        "modes": {
            "full": _mode(False, ["no_locked_coverage", "pool_below_target"], [
                _sec("s-gir", "Test of Reasoning", 20, 40),
                _sec("s-ga", "General Awareness", 20, 0, ["no_locked_coverage", "pool_below_target"]),
            ]),
            "short": _mode(False, ["no_locked_coverage"], [_sec("s-ga", "General Awareness", 5, 0,
                                                                ["no_locked_coverage"])], qc=50, mins=30),
            "adaptive": _mode(False, ["no_locked_coverage"], qc=50, mins=30),
        },
        "topic_sections": [
            {"section_id": "s-gir", "label": "Test of Reasoning", "ready": True, "reasons": [],
             "usable": 40, "question_counts": [10, 20, 30]},
            {"section_id": "s-ga", "label": "General Awareness", "ready": False,
             "reasons": ["no_locked_coverage", "pool_below_target"], "usable": 0, "question_counts": []},
        ],
    }],
}
NABARD_READINESS = {"phases": [{
    "exam_phase_id": "p1",
    "section_structure": {"sections": [
        {"section_id": "s-gir", "section_label": "Test of Reasoning", "question_count": 20,
         "negative_marking": "1/4", "duration_source": "phase", "missing": []},
        {"section_id": "s-ga", "section_label": "General Awareness", "question_count": 20,
         "negative_marking": None, "phase_negative_marking": "1/4", "duration_source": "phase", "missing": []},
    ]},
    "readiness_verdict": {"sections": [
        {"section_id": "s-gir", "verdict": "ready", "locked_coverage": 22, "marks_per_wrong": 0.25},
        {"section_id": "s-ga", "verdict": "blocked", "locked_coverage": 0, "marks_per_wrong": 0.25},
    ]},
}]}

RBI_OPTIONS = {"exam_id": "e-rbi", "phases": [{
    "phase_id": "q1", "phase_name": "Phase I",
    "modes": {
        "full": _mode(False, ["missing_structure", "negative_marking_missing", "no_locked_coverage",
                              "duration_missing"], qc=0, mins=None),
        "short": _mode(False, ["missing_structure", "duration_missing"], qc=0, mins=None),
        "adaptive": _mode(False, ["missing_structure"], qc=0, mins=None),
    },
    "topic_sections": [],
}]}


class FakeApi:
    def __init__(self):
        self.calls = []
        self.exams = [{"id": "e-nab", "slug": "national-nabard-grade-a"},
                      {"id": "e-rbi", "slug": "rbi-grade-b"},
                      {"id": "e-none", "slug": "no-coverage"}]
        self.locked = {"e-nab": 322, "e-rbi": 4, "e-none": 0}

    def wake(self, *a, **k):
        pass

    def offset_pages(self, path, params=None, limit=200):
        self.calls.append(("GET*", path, params))
        assert path.endswith("/exams")
        return list(self.exams)

    def get(self, path, params=None):
        self.calls.append(("GET", path, dict(params or {})))
        if path.endswith("/exam-topic-coverage"):
            assert params["reviewer_status"] == "locked"
            return {"items": [], "total": self.locked[params["exam_id"]]}
        if path == mrc.OPTIONS:
            return {"e-nab": NABARD_OPTIONS, "e-rbi": RBI_OPTIONS}[params["exam_id"]]
        if path.endswith("/mock-readiness"):
            assert params["selectable_status"] == "published"
            return NABARD_READINESS if "e-nab" in path else {"phases": []}
        raise AssertionError(path)

    def post(self, *a, **k):  # pragma: no cover
        raise AssertionError("census must never POST")

    def patch(self, *a, **k):  # pragma: no cover
        raise AssertionError("census must never PATCH")


def test_reason_words_mirror_the_launcher():
    jsx = (_ROOT / "app/frontend/src/pages/study/mocks/GeneratedMockLauncher.jsx").read_text()
    block = jsx.split("const REASON_WORDS = {", 1)[1].split("};", 1)[0]
    fe = dict(re.findall(r'(\w+):\s*"([^"]*)"', block))
    assert fe == mrc.REASON_WORDS
    assert f'const FALLBACK_WORDS = "{FALLBACK}";' in jsx


def test_learner_messages_fallback_and_explicit_message():
    assert mrc.learner_messages(["missing_structure", "no_sections"]) == [FALLBACK]
    assert mrc.learner_messages(["pool_below_target", "thin_mcq_pool", "no_locked_coverage"]) == [
        "Not enough practice questions for this mock yet."]
    assert mrc.learner_messages(["no_locked_coverage", "missing_structure"]) == [
        "Not enough practice questions for this mock yet.", FALLBACK]
    assert mrc.learner_messages(["no_objective_sections"]) == [
        "This paper has only written answers, so it can't be mocked here."]
    assert mrc.learner_messages(["adaptive_cold_start"], "Answer 30 more") == ["Answer 30 more"]
    assert mrc.unmapped(["duration_missing", "no_sections"]) == ["no_sections"]


def test_run_scopes_to_locked_coverage_and_reads_only():
    api = FakeApi()
    rows = mrc.run(api, slugs=[], every=False, log=lambda *_: None)
    assert {r["exam_slug"] for r in rows} == {"national-nabard-grade-a", "rbi-grade-b"}
    assert all(c[0] in ("GET", "GET*") for c in api.calls)


def test_nabard_rows_show_coverage_wording_not_fallback_and_topic_ready():
    rows = mrc.census_rows({"id": "e-nab", "slug": "national-nabard-grade-a"}, NABARD_OPTIONS, NABARD_READINESS)
    modes = {r["mode"]: r for r in rows if r["row"] == "mode"}
    assert set(modes) == {"full", "short", "adaptive"}
    # INV-MOCK-READY-01 D1: no_locked_coverage has its own wording, so these
    # rows no longer show the fallback.
    assert all(not m["offered"] and not m["fallback"] for m in modes.values())
    assert all(m["learner_message"] == "Not enough practice questions for this mock yet."
               for m in modes.values())
    topic = {r["section_label"]: r for r in rows if r["mode"] == "topic"}
    assert topic["Test of Reasoning"]["offered"] is True
    assert topic["General Awareness"]["fallback"] is False
    ga = next(r for r in rows if r["row"] == "section" and r["mode"] == "full" and r["section_id"] == "s-ga")
    assert ga["locked_coverage"] == 0 and ga["negative_marking"] == "1/4" and ga["duration_source"] == "phase"


def test_rbi_rows_carry_marking_timing_and_fallback():
    rows = mrc.census_rows({"id": "e-rbi", "slug": "rbi-grade-b"}, RBI_OPTIONS, {})
    full = next(r for r in rows if r["mode"] == "full")
    msgs = full["learner_message"].split(" | ")
    assert msgs == [FALLBACK, "The marking scheme for this paper isn't available yet.",
                    "Not enough practice questions for this mock yet.",
                    "The exam's timing for this paper isn't available yet."]
    assert full["fallback"] is True
    assert full["question_count"] == 0


def test_adaptive_cold_start_is_labelled_as_admin_history():
    opts = {"phases": [{"phase_id": "p", "phase_name": "Tier I", "topic_sections": [], "modes": {
        "short": _mode(True, qc=25, mins=15),
        "adaptive": _mode(False, ["adaptive_cold_start"], qc=25, mins=15, message="Answer 30 more questions"),
    }}]}
    rows = mrc.census_rows({"id": "x", "slug": "ssc-cgl"}, opts, {})
    ad = next(r for r in rows if r["mode"] == "adaptive")
    assert ad["fallback"] is False
    assert ad["learner_message"] == "Answer 30 more questions [admin user's own history]"


def test_retired_and_phaseless_exams():
    assert mrc.census_rows({"id": "r", "slug": "r"}, {"retired": True}, {})[0]["reasons"] == "exam_retired"
    assert mrc.census_rows({"id": "n", "slug": "n"}, {"phases": []}, {})[0]["reasons"] == "no_phases_in_current_cycle"


def test_select_by_slug_and_unknown_slug_stops():
    api = FakeApi()
    assert [e["slug"] for e in mrc.select_exams(api, slugs=["rbi-grade-b"], every=False)] == ["rbi-grade-b"]
    with pytest.raises(mrc.cr.Stop):
        mrc.select_exams(api, slugs=["nope"], every=False)


def test_write_outputs(tmp_path):
    rows = mrc.run(FakeApi(), slugs=[], every=False, log=lambda *_: None)
    csv_path, txt_path = mrc.write_outputs(rows, tmp_path)
    with csv_path.open() as f:
        got = list(csv.DictReader(f))
    assert got and set(got[0]) == set(mrc.CSV_FIELDS)
    txt = txt_path.read_text()
    assert "no_locked_coverage" in txt and "<- no learner wording" in txt
    flagged = [ln for ln in txt.splitlines() if "<- no learner wording" in ln]
    assert flagged and all("no_locked_coverage" not in ln for ln in flagged)
    assert any("missing_structure" in ln for ln in flagged)
    assert "rbi-grade-b · Phase I · full: missing_structure" in txt
    assert "national-nabard-grade-a · Phase I · full:" not in txt


def test_read_only_client_refuses_writes():
    api = mrc.ReadOnlyApi("http://127.0.0.1:9", "t")
    for method in ("POST", "PATCH", "PUT", "DELETE"):
        with pytest.raises(mrc.cr.Stop):
            api._call(method, "/api/x", body={})
