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
             "subject_test": {"kind": "subject_25", "question_count": 25, "available": 40,
                              "ready": True, "reasons": []}},
            {"section_id": "s-ga", "label": "General Awareness", "ready": False,
             "reasons": ["no_locked_coverage", "needs_25"],
             "subject_test": {"kind": "subject_25", "question_count": 25, "available": 0,
                              "ready": False, "reasons": ["no_locked_coverage", "needs_25"]}},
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
    # MOCK-READY-FIX-1 (D1): no_locked_coverage now has learner wording.
    assert mrc.learner_messages(["pool_below_target", "no_locked_coverage", "missing_structure"]) == [
        "Not enough practice questions for this mock yet.", FALLBACK]
    assert mrc.learner_messages(["adaptive_cold_start"], "Answer 30 more") == ["Answer 30 more"]
    assert mrc.unmapped(["duration_missing", "no_sections"]) == ["no_sections"]


def test_run_scopes_to_locked_coverage_and_reads_only():
    api = FakeApi()
    rows = mrc.run(api, slugs=[], every=False, log=lambda *_: None)
    assert {r["exam_slug"] for r in rows} == {"national-nabard-grade-a", "rbi-grade-b"}
    assert all(c[0] in ("GET", "GET*") for c in api.calls)


def test_nabard_rows_show_coverage_wording_and_topic_ready():
    rows = mrc.census_rows({"id": "e-nab", "slug": "national-nabard-grade-a"}, NABARD_OPTIONS, NABARD_READINESS)
    modes = {r["mode"]: r for r in rows if r["row"] == "mode"}
    assert set(modes) == {"full", "short", "adaptive"}
    # After D1 a section with no locked coverage reads as "not enough questions",
    # not the pattern fallback.
    assert all(not m["offered"] and not m["fallback"] for m in modes.values())
    assert modes["full"]["learner_message"] == "Not enough practice questions for this mock yet."
    topic = {r["section_label"]: r for r in rows if r["mode"] == "topic"}
    assert topic["Test of Reasoning"]["offered"] is True
    assert topic["General Awareness"]["offered"] is False
    assert topic["General Awareness"]["fallback"] is False
    ga = next(r for r in rows if r["row"] == "section" and r["mode"] == "full" and r["section_id"] == "s-ga")
    assert ga["locked_coverage"] == 0 and ga["negative_marking"] == "1/4" and ga["duration_source"] == "phase"


def test_rbi_rows_carry_marking_timing_and_fallback():
    rows = mrc.census_rows({"id": "e-rbi", "slug": "rbi-grade-b"}, RBI_OPTIONS, {})
    full = next(r for r in rows if r["mode"] == "full")
    msgs = full["learner_message"].split(" | ")
    assert msgs == [FALLBACK, "The marking scheme for this paper isn't available yet.",
                    "Not enough practice questions for this mock yet.", "The exam's timing for this paper isn't available yet."]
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
    assert "missing_structure" in txt and "<- no learner wording" in txt
    assert "rbi-grade-b · Phase I · full: missing_structure" in txt
    assert "national-nabard-grade-a · Phase I · full:" not in txt.split("fallback", 1)[-1]


def test_read_only_client_refuses_writes():
    api = mrc.ReadOnlyApi("http://127.0.0.1:9", "t")
    for method in ("POST", "PATCH", "PUT", "DELETE"):
        with pytest.raises(mrc.cr.Stop):
            api._call(method, "/api/x", body={})


# ── MOCK-SIZE-1-FIX1 (X3): --fixed-tests shortfall census ─────────────────

FIXED_OPTIONS = {"phases": [{
    "phase_id": "p1", "phase_name": "Phase I", "modes": {},
    "topic_sections": [{
        "section_id": "s-q", "label": "Quantitative Aptitude",
        "subject_test": {"available": 22},
        "topics": [{"id": "t-pct", "name": "Percentages"}, {"id": "t-ratio", "name": "Ratio"}],
    }, {
        "section_id": "s-e", "label": "English", "subject_test": {"available": 40}, "topics": [],
    }],
}]}
FIXED_READINESS = {"phases": [{"exam_phase_id": "p1", "fixed_tests": [
    {"section_id": "s-q",
     "subject_25": {"available": 22, "by_band": {"easy": 9, "medium": 6, "hard": 7}},
     "topic_10": [
         {"topic_id": "t-pct", "available": 12, "by_band": {"easy": 5, "medium": 5, "hard": 2}},
         {"topic_id": "t-ratio", "available": 7, "by_band": {"easy": 1, "medium": 4, "hard": 2}},
     ]},
    {"section_id": "s-e", "subject_25": {"available": 40, "by_band": {"easy": 14, "medium": 14, "hard": 12}},
     "topic_10": []},
]}]}
FIXED_COVERAGE = [
    {"id": "c1", "exam_phase_id": "p1", "section_id": "s-q", "topic_id": "t-pct"},
    {"id": "c2", "exam_phase_id": "p1", "section_id": "s-q", "topic_id": "t-time"},  # no questions yet
    {"id": "c3", "exam_phase_id": "p1", "section_id": None, "topic_id": "t-phase"},  # phase-level: no section
]


class FixedApi(FakeApi):
    def offset_pages(self, path, params=None, limit=200):
        self.calls.append(("GET*", path, dict(params or {})))
        if path.endswith("/exam-topic-coverage"):
            assert params == {"exam_id": "e-nab", "reviewer_status": "locked"}
            return list(FIXED_COVERAGE)
        return [self.exams[0]]

    def get(self, path, params=None):
        self.calls.append(("GET", path, dict(params or {})))
        if path == mrc.OPTIONS:
            return FIXED_OPTIONS
        if path.endswith("/mock-readiness"):
            assert params["selectable_status"] == "published"
            return FIXED_READINESS
        return super().get(path, params)


def test_fixed_tests_rows_measure_each_topic_and_section_against_the_fixed_sizes():
    rows = mrc.run_fixed_tests(FixedApi(), slugs=["national-nabard-grade-a"], every=False, log=lambda *_: None)
    by_topic = {(r["section_id"], r["topic_id"]): r for r in rows}
    pct = by_topic[("s-q", "t-pct")]
    assert (pct["usable_total"], pct["usable_easy"], pct["usable_medium"], pct["usable_hard"]) == (12, 5, 5, 2)
    assert (pct["topic_short_by"], pct["mix_short"], pct["in_picker"]) == (0, "hard:1", "yes")
    ratio = by_topic[("s-q", "t-ratio")]
    assert (ratio["topic_short_by"], ratio["mix_short"]) == (3, "easy:2;hard:1")
    # A covered topic with no questions is listed too, as not in the picker.
    time = by_topic[("s-q", "t-time")]
    assert (time["in_picker"], time["usable_total"], time["topic_short_by"]) == ("no", 0, 10)
    assert time["mix_short"] == "easy:3;medium:4;hard:3"
    assert ("s-q", "t-phase") not in by_topic  # phase-level coverage names no section
    # Section columns: 22 of 25, and the band gaps against 8 / 10 / 7.
    assert (pct["section_short_by"], pct["section_mix_short"]) == (3, "medium:4")
    eng = by_topic[("s-e", "")]
    assert (eng["section_short_by"], eng["section_mix_short"], eng["topic"]) == (0, "", "")


def test_fixed_tests_summary_counts_short_listed_topics_and_the_questions_to_fill_them():
    rows = mrc.run_fixed_tests(FixedApi(), slugs=["national-nabard-grade-a"], every=False, log=lambda *_: None)
    txt = "\n".join(mrc.fixed_summary_lines(rows))
    # Short and listed: Ratio (3 to reach 10; easy 2 + hard 1 = 3). Time is covered
    # but not listed, so it is only counted as such (MOCK-SIZE-2, T4). Percentages
    # has 12, so it is offered; it only misses the mix, by 1 hard.
    assert "listed topics short: 1 / 2 (not listed on their own: 1)" in txt
    assert "questions needed to fill every short listed topic to 10 at 3/4/3: 3" in txt
    assert "topics with 10+ that miss the 3/4/3 mix: 1 (questions needed: 1)" in txt
    assert "section Phase I · Quantitative Aptitude: 22 usable, short by 3 · mix medium:4" in txt
    assert "English" not in txt


def test_fixed_tests_rows_follow_the_picker_grain():
    # MOCK-SIZE-2 (T4): Arithmetic is the parent aggregate, Percentages is listed
    # on its own, Ratio (7) is not; an id outside the active tree is no row.
    options = {"phases": [{"phase_id": "p1", "phase_name": "Phase I", "topic_sections": [{
        "section_id": "s-q", "label": "Quant", "subject_test": {"available": 19},
        "topics": [{"id": "t-arith", "name": "Arithmetic"}, {"id": "t-pct", "name": "Percentages"}],
    }]}]}
    bands = {"easy": 3, "medium": 4, "hard": 3}
    readiness = {
        "fixed_test_topics": {
            "t-arith": {"name": "Arithmetic", "level": "topic"},
            "t-pct": {"name": "Percentages", "level": "microtopic"},
            "t-ratio": {"name": "Ratio", "level": "microtopic"},
        },
        "phases": [{"exam_phase_id": "p1", "fixed_tests": [{
            "section_id": "s-q", "subject_25": {"available": 19, "by_band": {}},
            "topic_10": [
                {"topic_id": "t-arith", "available": 19, "by_band": bands},
                {"topic_id": "t-pct", "available": 12, "by_band": bands},
                {"topic_id": "t-ratio", "available": 7, "by_band": {"easy": 1, "medium": 4, "hard": 2}},
                {"topic_id": "t-retired", "available": 2, "by_band": {}},
            ],
        }]}],
    }
    rows = mrc.fixed_test_rows({"slug": "x"}, options, readiness, [])
    assert [(r["topic"], r["level"], r["in_picker"], r["usable_total"], r["topic_short_by"]) for r in rows] == [
        ("Arithmetic", "topic", "yes", 19, 0),
        ("Percentages", "microtopic", "yes", 12, 0),
        ("Ratio", "microtopic", "no", 7, 3),
    ]
    txt = "\n".join(mrc.fixed_summary_lines(rows))
    assert "listed topics short: 0 / 2 (not listed on their own: 1)" in txt


def test_fill_needed_takes_the_larger_of_the_size_and_mix_gaps():
    assert mrc.fill_needed(10, {"easy": 0, "medium": 10, "hard": 0}, 10, mrc.TOPIC_MIX) == 6
    assert mrc.fill_needed(4, {"easy": 3, "medium": 1, "hard": 0}, 10, mrc.TOPIC_MIX) == 6
    assert mrc.fill_needed(30, {"easy": 10, "medium": 10, "hard": 10}, 10, mrc.TOPIC_MIX) == 0


def test_fixed_tests_writes_its_own_files_and_reads_only(tmp_path):
    api = FixedApi()
    rows = mrc.run_fixed_tests(api, slugs=["national-nabard-grade-a"], every=False, log=lambda *_: None)
    csv_path, txt_path = mrc.write_fixed_outputs(rows, tmp_path)
    assert (csv_path.name, txt_path.name) == ("fixed_tests.csv", "fixed_tests.txt")
    with csv_path.open() as f:
        got = list(csv.DictReader(f))
    assert list(got[0]) == mrc.FIXED_FIELDS and "_fill" not in got[0]
    assert all(c[0] in ("GET", "GET*") for c in api.calls)


def test_main_fixed_tests_flag_picks_the_fixed_census(tmp_path, monkeypatch):
    monkeypatch.setenv("CCP_ADMIN_JWT", "t")
    monkeypatch.setattr(mrc, "ReadOnlyApi", lambda base, token: FixedApi())
    assert mrc.main(["--fixed-tests", "--exam", "national-nabard-grade-a", "--out-dir", str(tmp_path)]) == 0
    assert (tmp_path / "fixed_tests.csv").exists() and not (tmp_path / "census.csv").exists()


# ── CENSUS-FIX-1: retries, per-exam failure, incremental CSV ──────────────

import io  # noqa: E402
import json  # noqa: E402
import socket  # noqa: E402
import urllib.error  # noqa: E402
import urllib.parse  # noqa: E402

WIRE_EXAMS = [{"id": "e-nab", "slug": "national-nabard-grade-a"},
              {"id": "e-rbi", "slug": "rbi-grade-b"}]


def _http_error(code: int, body: str = "upstream said no") -> urllib.error.HTTPError:
    return urllib.error.HTTPError("http://x", code, "err", {}, io.BytesIO(body.encode()))


class Wire(mrc.ReadOnlyApi):
    """The real client (retry included) over a stubbed transport. ``faults``
    maps (path, exam_id) to a list of outcomes served before the real answer:
    an int is that HTTP status, "timeout" a socket timeout, Exception raised."""

    def __init__(self, faults=None):
        self.slept, self.lines, self.sent = [], [], []
        super().__init__("http://x", "t", sleep=self.slept.append, log=self.lines.append)
        self.faults = {k: list(v) for k, v in (faults or {}).items()}

    def _send(self, req):
        url = urllib.parse.urlsplit(req.full_url)
        q = dict(urllib.parse.parse_qsl(url.query))
        path = url.path
        self.sent.append((req.get_method(), path, q))
        key = (path, q.get("exam_id") or ("e-nab" if "e-nab" in path else "e-rbi" if "e-rbi" in path else None))
        queue = self.faults.get(key) or []
        if queue:
            f = queue.pop(0)
            if f == "timeout":
                raise socket.timeout("timed out")
            if isinstance(f, BaseException):
                raise f
            raise _http_error(f)
        if path == "/api/health":
            body = {"ok": True}
        elif path.endswith("/exams"):
            body = {"items": WIRE_EXAMS, "total": len(WIRE_EXAMS)}
        elif path.endswith("/exam-topic-coverage"):
            # limit=1 is the locked-count probe; a paged read returns no rows.
            body = {"items": [], "total": 3 if q.get("limit") == "1" else 0}
        elif path == mrc.OPTIONS:
            body = {"e-nab": NABARD_OPTIONS, "e-rbi": RBI_OPTIONS}[q["exam_id"]]
        elif path.endswith("/mock-readiness"):
            body = NABARD_READINESS if "e-nab" in path else {"phases": []}
        else:
            raise AssertionError(path)
        return json.dumps(body).encode()


OPT_RBI = (mrc.OPTIONS, "e-rbi")
READY_NAB = (f"{mrc.EI}/exams/e-nab/mock-readiness", "e-nab")


def _main(monkeypatch, tmp_path, api, *extra):
    monkeypatch.setenv("CCP_ADMIN_JWT", "t")
    monkeypatch.setattr(mrc, "ReadOnlyApi", lambda base, token: api)
    return mrc.main(["--out-dir", str(tmp_path), *extra])


def _csv(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def test_502_then_200_succeeds_after_one_5s_wait():
    api = Wire({OPT_RBI: [502]})
    assert api.get(mrc.OPTIONS, {"exam_id": "e-rbi"}) == RBI_OPTIONS
    assert api.slept == [5]
    assert api.lines == [f"  · GET {mrc.OPTIONS}: 502, retry 1/3 in 5s"]


def test_timeouts_and_503_504_are_retried_with_5_15_30():
    api = Wire({OPT_RBI: ["timeout", 503, 504]})
    assert api.get(mrc.OPTIONS, {"exam_id": "e-rbi"}) == RBI_OPTIONS
    assert api.slept == [5, 15, 30]


def test_other_statuses_are_not_retried():
    api = Wire({OPT_RBI: [500]})
    with pytest.raises(mrc.CallFailed) as exc:
        api.get(mrc.OPTIONS, {"exam_id": "e-rbi"})
    assert (exc.value.status, exc.value.body, api.slept) == (500, "upstream said no", [])


def test_502_on_every_try_is_an_error_row_the_run_continues_and_exits_3(tmp_path, monkeypatch, capsys):
    # The first call and its 3 retries all 502: the exam fails, the next one runs.
    api = Wire({READY_NAB: [502, 502, 502, 502]})
    assert _main(monkeypatch, tmp_path, api) == 3
    assert api.slept == [5, 15, 30]
    err = capsys.readouterr()
    assert "exam national-nabard-grade-a FAILED: 502" in err.out
    assert re.search(r"  national-nabard-grade-a: \d+\.\ds", err.out)   # R4 elapsed per exam
    assert re.search(r"  rbi-grade-b: \d+\.\ds", err.out)
    errors = _csv(tmp_path / "census_errors.csv")
    assert errors == [{"exam_slug": "national-nabard-grade-a", "exam_id": "e-nab", "phase_id": "p1",
                       "endpoint": f"GET {mrc.EI}/exams/e-nab/mock-readiness", "status": "502",
                       "body": "upstream said no"}]
    rows = _csv(tmp_path / "census.csv")
    assert rows and {r["exam_slug"] for r in rows} == {"rbi-grade-b"}
    txt = (tmp_path / "census.txt").read_text()
    assert "== rbi-grade-b" in txt and "== national-nabard-grade-a" not in txt
    assert "FAILED exams (1)" in txt and "national-nabard-grade-a: 502 on GET" in txt
    assert all(m == "GET" for m, _, _ in api.sent)


def test_error_body_is_cut_to_200_chars():
    assert len(mrc.CallFailed("GET /x", 502, "x" * 500).body) == 200


def test_a_failing_coverage_count_fails_only_that_exam(tmp_path, monkeypatch):
    api = Wire({(f"{mrc.CMS}/exam-topic-coverage", "e-rbi"): [500]})
    assert _main(monkeypatch, tmp_path, api) == 3
    errors = _csv(tmp_path / "census_errors.csv")
    assert [(e["exam_slug"], e["phase_id"], e["status"]) for e in errors] == [("rbi-grade-b", "", "500")]
    assert {r["exam_slug"] for r in _csv(tmp_path / "census.csv")} == {"national-nabard-grade-a"}


def test_401_is_not_retried_and_stops_the_run(tmp_path, monkeypatch, capsys):
    api = Wire({READY_NAB: [401]})
    assert _main(monkeypatch, tmp_path, api) == 1
    assert api.slept == []
    assert "token expired — rerun Set-CcpToken" in capsys.readouterr().err
    assert not any(q.get("exam_id") == "e-rbi" and p == mrc.OPTIONS for _, p, q in api.sent)
    assert _csv(tmp_path / "census.csv") == []          # header only: nothing finished


def test_401_while_waking_stops_without_polling():
    api = Wire({("/api/health", None): [401]})
    with pytest.raises(mrc.TokenExpired):
        api.wake(log=lambda *_: None)
    assert api.slept == [] and api.retry is True


def test_clean_run_exits_0_with_an_empty_error_file(tmp_path, monkeypatch):
    assert _main(monkeypatch, tmp_path, Wire(), "--fixed-tests") == 0
    assert (tmp_path / "fixed_tests.csv").exists() and (tmp_path / "fixed_tests.txt").exists()
    assert _csv(tmp_path / "census_errors.csv") == []
    assert "FAILED exams" not in (tmp_path / "fixed_tests.txt").read_text()


@pytest.mark.parametrize("fixed", [False, True])
def test_a_crash_mid_run_leaves_every_finished_exam_on_disk(tmp_path, monkeypatch, fixed):
    api = Wire({OPT_RBI: [RuntimeError("boom")]})
    with pytest.raises(RuntimeError, match="boom"):
        _main(monkeypatch, tmp_path, api, *(["--fixed-tests"] if fixed else []))
    name = "fixed_tests.csv" if fixed else "census.csv"
    rows = _csv(tmp_path / name)
    assert rows and {r["exam_slug"] for r in rows} == {"national-nabard-grade-a"}
    assert list(rows[0]) == (mrc.FIXED_FIELDS if fixed else mrc.CSV_FIELDS)
