"""COV-RESECT-1 operator script — W1/R1 planning and apply against an in-memory admin API.

The fake serves only the endpoints the script uses, with the semantics that
matter: the placement-structure read, the CMS create (lands at pending_review,
validates the section's phase, unique on (exam, cycle, phase, topic)), the
review endpoint (any status) and the edit endpoint (placement + review_notes).
"""
from __future__ import annotations

import importlib.util
import json
import sys
import uuid
from pathlib import Path

import pytest

_SCRIPT = Path(__file__).resolve().parents[4] / "scripts" / "cov_resect_1.py"
_spec = importlib.util.spec_from_file_location("cov_resect_1", _SCRIPT)
cr = importlib.util.module_from_spec(_spec)
sys.modules["cov_resect_1"] = cr
_spec.loader.exec_module(cr)

ESSAY = "792cfe50-ef16-d458-5bfc-0e9cbd9e341f"
ENG, GA, COMM, ACTS, ECON = "subj-eng", "subj-ga", "subj-comm", "subj-acts", "subj-econ"
CYCLE, OLD_CYCLE = "cyc-2025", "cyc-2024"


def _sec(sid, label, subjects, *, descriptive=False, sort=1):
    return {"section_id": sid, "section_label": label, "sort_order": sort,
            "answer_mode": "descriptive" if descriptive else "objective",
            "is_descriptive": descriptive, "primary_subject_id": subjects[0], "subject_ids": list(subjects)}


def _structure():
    """SEBI-shaped: Phase I (GA, English, Paper 2), Phase II (English descriptive, Paper 2),
    plus an old cycle's phase that must never be used."""
    return {
        "current_cycle": {"id": CYCLE, "status": "active", "year": 2025},
        "phases": [
            {"id": "ph-old", "exam_cycle_id": OLD_CYCLE, "phase_name": "Old", "phase_order": 0,
             "sections": [_sec("s-old", "Old GA", [GA, ACTS, COMM, ENG])]},
            {"id": "ph-2", "exam_cycle_id": CYCLE, "phase_name": "Phase II", "phase_order": 2,
             "sections": [_sec("s2-eng", "Paper 1: English (Descriptive)", [ENG], descriptive=True, sort=1),
                          _sec("s2-p2", "Paper 2", [COMM, ECON], sort=2)]},
            {"id": "ph-1", "exam_cycle_id": CYCLE, "phase_name": "Phase I", "phase_order": 1,
             "sections": [_sec("s1-ga", "Paper 1: GA", [GA, ACTS], sort=1),
                          _sec("s1-eng", "Paper 1: English", [ENG], sort=2),
                          _sec("s1-p2", "Paper 2", [COMM, ECON], sort=3),
                          # ECON is secondary here and primary in s1-econ: primary wins.
                          _sec("s1-econ", "Paper 2: Economics", [ECON], sort=9)]},
        ],
    }


def _topics():
    return [
        {"id": ESSAY, "subject_id": ENG, "parent_topic_id": None, "name": "Essay Writing"},
        {"id": "t-essay-child", "subject_id": ENG, "parent_topic_id": ESSAY, "name": "Argumentative essay"},
        {"id": "t-essay-grandchild", "subject_id": ENG, "parent_topic_id": "t-essay-child", "name": "Thesis"},
        {"id": "t-grammar", "subject_id": ENG, "parent_topic_id": None, "name": "Error Spotting"},
        {"id": "t-ga", "subject_id": GA, "parent_topic_id": None, "name": "Current Affairs"},
        {"id": "t-act", "subject_id": ACTS, "parent_topic_id": None, "name": "SEBI Act"},
        {"id": "t-comm", "subject_id": COMM, "parent_topic_id": None, "name": "Accounting"},
        {"id": "t-econ", "subject_id": ECON, "parent_topic_id": None, "name": "Inflation"},
        {"id": "t-orphan", "subject_id": "subj-none", "parent_topic_id": None, "name": "Unmapped"},
    ]


def _cov(rid, topic, *, status="locked", phase=None, section=None, cycle=None, **extra):
    return {"id": rid, "exam_id": "exam-sebi", "exam_cycle_id": cycle, "exam_phase_id": phase,
            "section_id": section, "topic_id": topic, "reviewer_status": status,
            "source_basis": "admin_review", "coverage_depth": "core", "expected_difficulty": "medium",
            "exam_priority_score": 80.0, "is_high_yield": True, "confidence_score": 0.9,
            "review_notes": None, "metadata": {}, **extra}


def _db(coverage=None):
    return {
        "exams": [{"id": "exam-sebi", "slug": "sebi-grade-a", "name": "SEBI Grade A"}],
        "structure": {"exam-sebi": _structure()},
        "coverage": coverage if coverage is not None else [
            _cov("c-ga", "t-ga"), _cov("c-act", "t-act"), _cov("c-comm", "t-comm"),
            _cov("c-econ", "t-econ"), _cov("c-grammar", "t-grammar"), _cov("c-essay", ESSAY),
            _cov("c-essay-gc", "t-essay-grandchild"), _cov("c-orphan", "t-orphan"),
            _cov("c-placed", "t-ga", phase="ph-1", section="s1-ga", status="locked", cycle=None,
                 exam_id="exam-sebi") | {"topic_id": "t-other"},
            _cov("c-draft", "t-econ", status="draft") | {"topic_id": "t-draft"},
        ],
        "topics": _topics() + [{"id": "t-other", "subject_id": GA, "parent_topic_id": None, "name": "x"},
                               {"id": "t-draft", "subject_id": GA, "parent_topic_id": None, "name": "y"}],
        "subjects": [{"id": s, "name": s} for s in (ENG, GA, COMM, ACTS, ECON, "subj-none")],
        "sections": {s["section_id"]: p["id"] for p in _structure()["phases"] for s in p["sections"]},
    }


class FakeApi(cr.Api):
    def __init__(self, db):
        super().__init__("https://fake", "token")
        self.db = db
        self.writes: list[tuple[str, str, object]] = []
        self.fail_on: str | None = None

    def wake(self, *a, **k):
        return None

    @staticmethod
    def _page(rows, params):
        limit, offset = int(params.get("limit", 50)), int(params.get("offset", 0))
        return {"items": rows[offset:offset + limit], "total": len(rows)}

    def _call(self, method, path, params=None, body=None):
        p, db = dict(params or {}), self.db
        if method != "GET":
            self.writes.append((method, path, body))
            if self.fail_on and self.fail_on(method, path, body):
                raise RuntimeError(f"{method} {path} -> HTTP 500")
        if method == "GET" and path == f"{cr.CMS}/exams":
            return self._page(db["exams"], p)
        if method == "GET" and path.endswith("/placement-structure"):
            return json.loads(json.dumps(db["structure"][path.split("/")[-2]]))
        if method == "GET" and path == f"{cr.CMS}/exam-topic-coverage":
            rows = [dict(r) for r in db["coverage"] if r["exam_id"] == p["exam_id"]
                    and r["reviewer_status"] == p.get("reviewer_status", r["reviewer_status"])]
            return self._page(rows, p)
        if method == "GET" and path == f"{cr.CMS}/topics":
            return self._page([r for r in db["topics"] if r["subject_id"] == p.get("subject_id", r["subject_id"])], p)
        if method == "GET" and path == f"{cr.CMS}/subjects":
            return self._page(db["subjects"], p)
        if method == "POST" and path == f"{cr.CMS}/exam-topic-coverage":
            row = dict(body["payload"])
            assert "exam_cycle_id" not in row, "exam_cycle_id must not be written"
            assert db["sections"][row["section_id"]] == row["exam_phase_id"], "section of another phase"
            row.setdefault("exam_cycle_id", None)
            assert not any((c["exam_id"], c["exam_cycle_id"], c["exam_phase_id"], c["topic_id"]) ==
                           (row["exam_id"], None, row["exam_phase_id"], row["topic_id"])
                           for c in db["coverage"]), "unique index"
            row.update(id=str(uuid.uuid4()), reviewer_status="pending_review", review_notes=None)
            db["coverage"].append(row)
            return {"ok": True, "row": dict(row)}
        if method == "PATCH" and path.endswith("/review"):
            row = next(c for c in db["coverage"] if c["id"] == path.split("/")[-2])
            row["reviewer_status"] = body["reviewer_status"]
            return dict(row)
        if method == "PATCH" and path.startswith(f"{cr.EI}/topic-coverage/"):
            row = next(c for c in db["coverage"] if c["id"] == path.rsplit("/", 1)[1])
            if "phase_id" in body:
                assert db["sections"][body["section_id"]] == body["phase_id"]
                row["exam_phase_id"], row["section_id"] = body["phase_id"], body["section_id"]
            if "review_notes" in body:
                row["review_notes"] = body["review_notes"]
            return dict(row)
        raise AssertionError(f"unexpected {method} {path}")


def _plan(api):
    world = cr.load_world(api, slugs=("sebi-grade-a",), log=lambda *_: None)
    return cr.build_plan(world), world


def _by(plan, topic):
    return [(a.kind, (a.phase or {}).get("id"), (a.section or {}).get("section_id")) for a in plan.actions
            if a.topic_id == topic]


# ── W1 / R1 planning ───────────────────────────────────────────────────────


def test_earliest_phase_wins_and_later_phases_get_new_rows():
    plan, _ = _plan(FakeApi(_db()))
    # Paper 2 subject sits in both phases: placed on Phase I, created on Phase II.
    assert _by(plan, "t-comm") == [("place", "ph-1", "s1-p2"), ("create", "ph-2", "s2-p2")]


def test_primary_subject_section_wins_over_sort_order():
    plan, _ = _plan(FakeApi(_db()))
    assert _by(plan, "t-econ")[0] == ("place", "ph-1", "s1-econ")


def test_old_cycle_phase_is_never_used():
    plan, _ = _plan(FakeApi(_db()))
    assert all((a.phase or {}).get("id") != "ph-old" for a in plan.actions)


def test_secondary_subject_maps_the_topic():
    plan, _ = _plan(FakeApi(_db()))
    assert _by(plan, "t-act") == [("place", "ph-1", "s1-ga")]
    assert _by(plan, "t-ga") == [("place", "ph-1", "s1-ga")]


def test_objective_topic_never_goes_to_a_descriptive_section():
    plan, _ = _plan(FakeApi(_db()))
    # Phase II English is descriptive only: an objective English topic gets Phase I only.
    assert _by(plan, "t-grammar") == [("place", "ph-1", "s1-eng")]


def test_descriptive_topic_goes_only_to_a_descriptive_section():
    plan, _ = _plan(FakeApi(_db()))
    assert _by(plan, ESSAY) == [("place", "ph-2", "s2-eng")]


def test_descendant_of_essay_writing_is_descriptive():
    plan, _ = _plan(FakeApi(_db()))
    assert _by(plan, "t-essay-grandchild") == [("place", "ph-2", "s2-eng")]
    assert "t-essay-child" in cr.descriptive_topic_ids({t["id"]: t for t in _topics()})


def test_mixed_answer_mode_counts_as_non_descriptive():
    sec = _sec("s", "Mixed", [ENG])
    sec.update(answer_mode="mixed", is_descriptive=False)
    assert cr.choose_section([sec], ENG, descriptive=False) is sec
    assert cr.choose_section([sec], ENG, descriptive=True) is None


def test_no_candidate_is_unplaced_with_subject_and_reason():
    plan, world = _plan(FakeApi(_db()))
    (a,) = [a for a in plan.actions if a.topic_id == "t-orphan"]
    assert a.kind == "unplaced" and "mapped to no section" in a.reason
    assert any("subj-none — subject is mapped to no section" in line for line in cr.plan_lines(plan, world))


def test_placed_and_unlocked_rows_are_out_of_scope():
    plan, _ = _plan(FakeApi(_db()))
    assert not [a for a in plan.actions if a.source["id"] in ("c-placed", "c-draft")]


def test_existing_row_on_a_further_phase_is_skipped():
    db = _db()
    db["coverage"].append(_cov("c-comm-p2", "t-comm", phase="ph-2", section="s2-p2", status="reviewed"))
    plan, _ = _plan(FakeApi(db))
    assert _by(plan, "t-comm") == [("place", "ph-1", "s1-p2"), ("skip_exists", "ph-2", "s2-p2")]


def test_no_current_cycle_leaves_every_row_unplaced():
    db = _db()
    db["structure"]["exam-sebi"]["current_cycle"] = None
    plan, _ = _plan(FakeApi(db))
    assert {a.kind for a in plan.actions} == {"unplaced"}


def test_plan_sha_is_stable_and_changes_with_data():
    a, _ = _plan(FakeApi(_db()))
    b, _ = _plan(FakeApi(_db()))
    assert a.sha256() == b.sha256()
    db = _db()
    db["coverage"].append(_cov("c-new", "t-other2"))
    db["topics"].append({"id": "t-other2", "subject_id": GA, "parent_topic_id": None, "name": "z"})
    c, _ = _plan(FakeApi(db))
    assert c.sha256() != a.sha256()


# ── apply ──────────────────────────────────────────────────────────────────


def _run(api, monkeypatch, tmp_path, *argv):
    monkeypatch.setenv("CCP_ADMIN_JWT", "token")
    monkeypatch.setattr(cr, "Api", lambda *a, **k: api)
    monkeypatch.setattr(cr, "EXAM_SLUGS", ("sebi-grade-a",))
    monkeypatch.setattr(cr, "load_world",
                        lambda api, slugs=("sebi-grade-a",), log=print: _orig_load(api, ("sebi-grade-a",), log))
    return cr.main(["--out-dir", str(tmp_path), *argv])


_orig_load = cr.load_world


def test_dry_run_writes_nothing_and_writes_the_plan(monkeypatch, tmp_path, capsys):
    api = FakeApi(_db())
    assert _run(api, monkeypatch, tmp_path) == 0
    assert api.writes == []
    plan = json.loads((tmp_path / "plan.json").read_text())
    assert len(plan["sha256"]) == 64
    csv_text = (tmp_path / "plan.csv").read_text()
    assert "c-comm" in csv_text and "unplaced" in csv_text


def test_live_refuses_without_or_with_a_stale_dry_run(monkeypatch, tmp_path):
    api = FakeApi(_db())
    assert _run(api, monkeypatch, tmp_path, "--live") == 3
    assert _run(api, monkeypatch, tmp_path) == 0
    api.db["coverage"].append(_cov("c-late", "t-other"))
    assert _run(api, monkeypatch, tmp_path, "--live") == 3
    assert api.writes == []


def test_live_places_creates_locks_and_rerun_is_a_no_op(monkeypatch, tmp_path):
    api = FakeApi(_db())
    assert _run(api, monkeypatch, tmp_path) == 0
    assert _run(api, monkeypatch, tmp_path, "--live", "--workers", "3") == 0
    cov = {c["id"]: c for c in api.db["coverage"]}
    assert (cov["c-comm"]["exam_phase_id"], cov["c-comm"]["section_id"]) == ("ph-1", "s1-p2")
    assert cov["c-comm"]["reviewer_status"] == "locked"
    assert cov["c-orphan"]["section_id"] is None  # unplaced: unchanged
    created = [c for c in api.db["coverage"] if (c.get("metadata") or {}).get("ticket") == cr.TICKET]
    assert {(c["topic_id"], c["exam_phase_id"], c["section_id"]) for c in created} == {
        ("t-comm", "ph-2", "s2-p2"), ("t-econ", "ph-2", "s2-p2")}
    for c in created:
        assert c["reviewer_status"] == "locked" and c["review_notes"] == cr.REVIEW_NOTES
        assert c["exam_cycle_id"] is None and c["source_basis"] == "admin_review"
        assert c["exam_priority_score"] == 80.0 and c["coverage_depth"] == "core"
    # A fresh dry run plans nothing more to write.
    before = len(api.writes)
    assert _run(api, monkeypatch, tmp_path) == 0
    plan = json.loads((tmp_path / "plan.json").read_text())
    assert {a["kind"] for a in plan["actions"]} == {"unplaced"}
    assert len(api.writes) == before


def test_failed_create_leaves_the_row_unplaced_and_a_rerun_finishes(monkeypatch, tmp_path):
    api = FakeApi(_db())
    assert _run(api, monkeypatch, tmp_path) == 0
    api.fail_on = lambda m, p, b: m == "POST" and b["payload"]["topic_id"] == "t-comm"
    assert _run(api, monkeypatch, tmp_path, "--live") == 4
    cov = {c["id"]: c for c in api.db["coverage"]}
    assert cov["c-comm"]["section_id"] is None  # not placed: its create failed
    assert cov["c-econ"]["section_id"] == "s1-econ"
    api.fail_on = None
    assert _run(api, monkeypatch, tmp_path) == 0
    assert _run(api, monkeypatch, tmp_path, "--live") == 0
    assert {c["id"]: c for c in api.db["coverage"]}["c-comm"]["section_id"] == "s1-p2"


def test_partially_reviewed_created_row_is_resumed(monkeypatch, tmp_path):
    db = _db()
    db["coverage"].append(_cov("c-ours", "t-comm", phase="ph-2", section="s2-p2", status="pending_review",
                               metadata={"ticket": cr.TICKET}))
    plan, _ = _plan(FakeApi(db))
    (a,) = [a for a in plan.actions if a.topic_id == "t-comm" and a.kind == "resume"]
    assert a.steps == ["reviewed", "notes", "locked"]
