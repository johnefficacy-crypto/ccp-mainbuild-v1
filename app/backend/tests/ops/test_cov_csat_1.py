"""COV-CSAT-1 operator script — planning and apply against an in-memory admin API.

The fake serves only the endpoints the script uses, with the same semantics
that matter here: the CMS create lands rows at ``pending_review`` and validates
the section's phase; the review endpoint sets any status and ignores notes; the
edit endpoint sets ``review_notes``.
"""
from __future__ import annotations

import importlib.util
import itertools
import sys
import uuid
from pathlib import Path

import pytest

_SCRIPT = Path(__file__).resolve().parents[4] / "scripts" / "cov_csat_1.py"
_spec = importlib.util.spec_from_file_location("cov_csat_1", _SCRIPT)
cs = importlib.util.module_from_spec(_spec)
sys.modules["cov_csat_1"] = cs
_spec.loader.exec_module(cs)

EXAM = "5466e62f-0000-0000-0000-000000000001"
CYCLE = "cycle-2026"
PRELIMS = "phase-prelims-2026"
PRELIMS_TEMPLATE = "phase-prelims-template"
GS1, CSAT, GS1_T = "sec-gs1", "sec-csat", "sec-gs1-template"
SUBJ_GS, SUBJ_CSAT = "subj-gs", "subj-csat"
SUBJ_QRE = {"Quantitative Aptitude": "subj-qa", "English Language": "subj-en",
            "General Intelligence & Reasoning": "subj-gir"}


def _world(*, n_qre_topics=22, q_per_topic=None, flat_topics=6, gs1_locked=True):
    """A UPSC CSE world: GS-I locked coverage on both Prelims phases, 6 flat CSAT
    topics locked, n shared QRE topics with bank questions and no coverage."""
    ids = (f"id-{i}" for i in itertools.count())
    db = {
        "exams": [{"id": EXAM, "slug": "upsc-cse", "name": "UPSC Civil Services"}],
        "phases": [
            {"id": PRELIMS, "exam_id": EXAM, "slug": "prelims", "name": "Prelims", "exam_cycle_id": CYCLE},
            {"id": PRELIMS_TEMPLATE, "exam_id": EXAM, "slug": "prelims", "name": "Prelims", "exam_cycle_id": None},
        ],
        "sections": [
            {"id": GS1, "exam_phase_id": PRELIMS, "subject_id": SUBJ_GS, "section_label": "General Studies Paper I"},
            {"id": CSAT, "exam_phase_id": PRELIMS, "subject_id": SUBJ_CSAT,
             "section_label": "General Studies Paper II / CSAT"},
            {"id": GS1_T, "exam_phase_id": PRELIMS_TEMPLATE, "subject_id": SUBJ_GS,
             "section_label": "General Studies Paper I"},
        ],
        "subjects": [{"id": SUBJ_GS, "name": "UPSC General Studies"}, {"id": SUBJ_CSAT, "name": "UPSC CSAT"}]
        + [{"id": v, "name": k} for k, v in SUBJ_QRE.items()],
        "topics": [], "coverage": [], "bank": [],
    }
    gs_topic = {"id": "t-polity", "subject_id": SUBJ_GS, "parent_topic_id": None, "name": "Polity"}
    gs_micro = {"id": "m-polity", "subject_id": SUBJ_GS, "parent_topic_id": "t-polity", "name": "Constitution"}
    db["topics"] += [gs_topic, gs_micro]
    if gs1_locked:
        for ph, sec in ((PRELIMS, GS1), (PRELIMS_TEMPLATE, GS1_T)):
            db["coverage"].append(_cov(next(ids), ph, CYCLE if ph == PRELIMS else None, sec, "t-polity", "locked"))
    db["bank"] += [{"id": f"q-gs-{i}", "microtopic_id": "m-polity", "reviewer_status": "published"} for i in range(3)]
    for i in range(flat_topics):
        tid = f"t-flat-{i}"
        db["topics"].append({"id": tid, "subject_id": SUBJ_CSAT, "parent_topic_id": None, "name": f"CSAT flat {i}"})
        db["coverage"].append(_cov(next(ids), PRELIMS, CYCLE, CSAT, tid, "locked"))
    subj_cycle = itertools.cycle(SUBJ_QRE.values())
    q_per_topic = q_per_topic or ([15] * 7 + [14] * 15)[:n_qre_topics]
    for i in range(n_qre_topics):
        tid, mid = f"t-qre-{i}", f"m-qre-{i}"
        sid = next(subj_cycle)
        db["topics"] += [{"id": tid, "subject_id": sid, "parent_topic_id": None, "name": f"QRE topic {i}"},
                         {"id": mid, "subject_id": sid, "parent_topic_id": tid, "name": f"QRE micro {i}"}]
        db["bank"] += [{"id": f"q-{i}-{j}", "microtopic_id": mid, "reviewer_status": "published"}
                       for j in range(q_per_topic[i])]
    db["bank"].append({"id": "q-orphan", "microtopic_id": None, "reviewer_status": "published"})
    return db


def _cov(rid, phase, cycle, section, topic, status):
    return {"id": rid, "exam_id": EXAM, "exam_cycle_id": cycle, "exam_phase_id": phase, "section_id": section,
            "topic_id": topic, "reviewer_status": status, "review_notes": None, "metadata": {}}


class FakeApi(cs.Api):
    def __init__(self, db):
        super().__init__("https://fake", "token")
        self.db = db
        self.calls: list[tuple[str, str, object]] = []
        self.fail_on: str | None = None
        # COV-CSAT-1-FIX2: paths whose reads drift. "unsplit" drifts only reads without a split filter;
        # "all" drifts every read, so a split re-read cannot reconcile either.
        self.drift: dict[str, str] = {}
        self.reads: list[tuple[str, dict]] = []

    def _page(self, rows, params, path=None, split_keys=()):
        limit, offset = int(params.get("limit", 50)), int(params.get("offset", 0))
        mode = self.drift.get(path)
        split = any(k in params for k in split_keys)
        if offset and (mode == "all" or (mode == "unsplit" and not split)):
            offset += 1     # tied rows reshuffled between requests: a row slips past the page boundary
        return {"items": rows[offset:offset + limit], "total": len(rows)}

    def _call(self, method, path, params=None, body=None):
        self.calls.append((method, path, body))
        if method == "GET":
            self.reads.append((path, dict(params or {})))
        if self.fail_on and self.fail_on in path and method != "GET":
            raise RuntimeError(f"{method} {path} -> HTTP 500")
        p = dict(params or {})
        db = self.db
        if method == "GET" and path == f"{cs.CMS}/exams":
            return self._page(db["exams"], p)
        if method == "GET" and path == f"{cs.CMS}/exam-phases":
            return self._page([r for r in db["phases"] if r["exam_id"] == p["exam_id"]], p)
        if method == "GET" and path == f"{cs.CMS}/exam-phase-sections":
            return self._page([r for r in db["sections"] if r["exam_phase_id"] == p["exam_phase_id"]], p)
        if method == "GET" and path == f"{cs.CMS}/exam-topic-coverage":
            rows = [dict(r) for r in db["coverage"] if r["exam_id"] == p["exam_id"]
                    and r["reviewer_status"] == p.get("reviewer_status", r["reviewer_status"])]
            return self._page(rows, p, path, ("reviewer_status",))
        if method == "GET" and path == f"{cs.CMS}/topics":
            rows = [r for r in db["topics"] if r["subject_id"] == p.get("subject_id", r["subject_id"])]
            return self._page(rows, p, path, ("subject_id",))
        if method == "GET" and path == f"{cs.CMS}/subjects":
            return self._page(db["subjects"], p, path)
        if method == "GET" and path == f"{cs.MOCKS}/questions":
            size, page = int(p["page_size"]), int(p["page"])
            return {"items": [{"id": q["id"]} for q in db["bank"]][(page - 1) * size: page * size]}
        if method == "GET" and path.startswith(f"{cs.MOCKS}/questions/"):
            qid = path.rsplit("/", 1)[1]
            return next(dict(q) for q in db["bank"] if q["id"] == qid)
        if method == "POST" and path == f"{cs.CMS}/exam-topic-coverage":
            row = dict(body["payload"])
            sec = next(s for s in db["sections"] if s["id"] == row["section_id"])
            assert sec["exam_phase_id"] == row["exam_phase_id"], "section_id belongs to a different exam_phase"
            assert not any(c for c in db["coverage"] if (c["exam_id"], c["exam_cycle_id"], c["exam_phase_id"],
                           c["topic_id"]) == (row["exam_id"], row["exam_cycle_id"], row["exam_phase_id"],
                                              row["topic_id"])), "unique index"
            row.update(id=str(uuid.uuid4()), reviewer_status="pending_review", review_notes=None)
            db["coverage"].append(row)
            return {"ok": True, "row": dict(row)}
        if method == "PATCH" and path.endswith("/review"):
            rid = path.split("/")[-2]
            row = next(c for c in db["coverage"] if c["id"] == rid)
            row["reviewer_status"] = body["reviewer_status"]
            return dict(row)
        if method == "PATCH" and path.startswith(f"{cs.EI}/topic-coverage/"):
            rid = path.rsplit("/", 1)[1]
            row = next(c for c in db["coverage"] if c["id"] == rid)
            row["review_notes"] = body["review_notes"]
            return dict(row)
        raise AssertionError(f"unexpected call {method} {path} {params}")

    def writes(self):
        return [(m, p) for m, p, _ in self.calls if m != "GET"]


def _plan(api, **kw):
    exam = cs.resolve_exam(api, None, "upsc-cse", "5466e62f")
    snap = cs.load_snapshot(api, exam, workers=2, log=lambda *_: None)
    return cs.build_plan(snap, **kw)


def _run(api, monkeypatch, *argv):
    monkeypatch.setenv("CCP_ADMIN_JWT", "token")
    monkeypatch.setattr(cs, "Api", lambda base, token: api)
    return cs.main(list(argv))


def test_plan_derives_phase_section_topics_and_flat_rows():
    plan = _plan(FakeApi(_world()))
    assert plan.phase["id"] == PRELIMS            # cycle-attached wins over the template
    assert plan.section["id"] == CSAT
    assert plan.flat_subject["name"] == "UPSC CSAT"
    assert len(plan.targets) == 22
    assert sum(t.question_count for t in plan.targets) == 315
    assert {t.subject for t in plan.targets} == set(SUBJ_QRE)
    assert all(t.steps == ["create", "reviewed", "notes", "locked"] for t in plan.targets)
    assert len(plan.flat) == 6 and all(f.steps == ["reviewed", "notes", "rejected"] for f in plan.flat)
    assert plan.unresolved_questions == 1
    assert plan.census_before == (3, 319)
    assert plan.notes == []


def test_dry_run_writes_nothing(monkeypatch, capsys):
    api = FakeApi(_world())
    assert _run(api, monkeypatch) == 0
    out = capsys.readouterr().out
    assert api.writes() == []
    assert "Dry run — nothing written" in out
    assert "micro_under_covered_topic" in out and "/topic-coverage/{id}/review" in out


def test_apply_creates_locks_and_rejects_then_rerun_is_a_no_op(monkeypatch, capsys):
    api = FakeApi(_world())
    assert _run(api, monkeypatch, "--apply") == 0
    ours = [c for c in api.db["coverage"] if c.get("metadata", {}).get("ticket") == "COV-CSAT-1"]
    assert len(ours) == 22
    assert all(c["section_id"] == CSAT and c["exam_phase_id"] == PRELIMS and c["exam_cycle_id"] == CYCLE
               and c["reviewer_status"] == "locked" and c["review_notes"] == cs.REVIEW_NOTES for c in ours)
    flat = [c for c in api.db["coverage"] if c["topic_id"].startswith("t-flat-")]
    assert all(c["reviewer_status"] == "rejected" and c["review_notes"] == cs.REVIEW_NOTES for c in flat)
    out = capsys.readouterr().out
    assert "created 22, locked 22, rejected 6" in out
    assert "micro_under_covered_topic = 318 / 319" in out

    # The order of review calls per new row: reviewed → notes → locked.
    first = ours[0]["id"]
    seq = [(m, p.rsplit("/", 1)[-1], b) for m, p, b in api.calls if first in p]
    assert [s[2] for s in seq] == [{"reviewer_status": "reviewed"}, {"review_notes": cs.REVIEW_NOTES},
                                   {"reviewer_status": "locked"}]

    api.calls.clear()
    assert _run(api, monkeypatch, "--apply") == 0
    assert api.writes() == []
    assert "created 0, locked 0, rejected 0, skipped (already in target state) 28" in capsys.readouterr().out


def test_partial_run_resumes(monkeypatch):
    api = FakeApi(_world())
    api.fail_on = "/review"
    monkeypatch.setenv("CCP_ADMIN_JWT", "token")
    monkeypatch.setattr(cs, "Api", lambda base, token: api)
    with pytest.raises(RuntimeError):
        cs.main(["--apply"])                      # first create succeeds, its review fails
    assert sum(1 for c in api.db["coverage"] if c["reviewer_status"] == "pending_review") == 1
    api.fail_on = None
    assert cs.main(["--apply"]) == 0
    ours = [c for c in api.db["coverage"] if c.get("metadata", {}).get("ticket") == "COV-CSAT-1"]
    assert len(ours) == 22 and all(c["reviewer_status"] == "locked" for c in ours)


@pytest.mark.parametrize("world,needle", [
    ({"n_qre_topics": 21, "q_per_topic": [15] * 21}, "21 topics (expected 22)"),
    ({"flat_topics": 5}, "5 flat CSAT topics"),
    ({"gs1_locked": False}, "no LOCKED UPSC coverage on a 'General Studies Paper I' section"),
])
def test_stops_before_writing(world, needle, monkeypatch, capsys):
    api = FakeApi(_world(**world))
    assert _run(api, monkeypatch, "--apply") == 3
    assert needle in capsys.readouterr().err
    assert api.writes() == []


def test_stops_on_a_topic_outside_the_qre_set(monkeypatch, capsys):
    db = _world()
    db["topics"][-2]["subject_id"] = SUBJ_GS     # last QRE parent now sits under GS
    db["topics"][-1]["subject_id"] = SUBJ_GS
    api = FakeApi(db)
    assert _run(api, monkeypatch, "--apply") == 3
    assert "outside the Quant / English / Reasoning set" in capsys.readouterr().err
    assert api.writes() == []


def test_stops_on_existing_row_with_wrong_section(monkeypatch, capsys):
    db = _world()
    db["coverage"].append(_cov("pre", PRELIMS, CYCLE, None, "t-qre-0", "pending_review"))
    api = FakeApi(db)
    assert _run(api, monkeypatch, "--apply") == 3
    assert "not the CSAT section" in capsys.readouterr().err
    assert api.writes() == []


def test_stops_on_ambiguous_csat_section(monkeypatch, capsys):
    db = _world()
    db["sections"].append({"id": "sec-csat-2", "exam_phase_id": PRELIMS, "subject_id": SUBJ_CSAT,
                           "section_label": "CSAT (duplicate)"})
    api = FakeApi(db)
    assert _run(api, monkeypatch) == 3
    assert "exactly one CSAT / GS Paper II section" in capsys.readouterr().err


GS1_LABELS = ["General Studies Paper I", "GS Paper 1"]
CSAT_LABELS = ["General Studies Paper II / CSAT", "CSAT", "GS Paper 2"]
NEITHER_LABELS = [
    "General Studies I", "General Studies II", "General Studies III", "General Studies IV (Ethics)",
    "Essay", "Paper-B: English", "Paper-A: Indian Language",
    *(f"Optional: {s} Paper-{n}" for s in ("Anthropology", "Geography", "History", "PSIR",
                                           "Public Administration", "Sociology") for n in (1, 2)),
]


@pytest.mark.parametrize("label", GS1_LABELS)
def test_gs1_labels(label):
    assert cs.is_gs1_label(label)
    assert not cs.is_csat_label(label)


@pytest.mark.parametrize("label", CSAT_LABELS)
def test_csat_labels(label):
    assert cs.is_csat_label(label)
    assert not cs.is_gs1_label(label)


@pytest.mark.parametrize("label", NEITHER_LABELS)
def test_labels_that_are_neither(label):
    assert not cs.is_gs1_label(label)
    assert not cs.is_csat_label(label)


def test_mains_optional_paper_coverage_does_not_join_the_prelims_phase():
    """Live UPSC: Mains (cycle-attached) carries locked coverage on Optional Paper-1/2, GS I-IV and Essay
    sections. Only the Prelims GS Paper I coverage may pick the phase (COV-CSAT-1-FIX1)."""
    db = _world()
    mains = "phase-mains-2026"
    db["phases"].append({"id": mains, "exam_id": EXAM, "slug": "mains", "name": "Mains", "exam_cycle_id": CYCLE})
    mains_labels = [label for label in NEITHER_LABELS if not label.startswith("Paper-")]
    for n, label in enumerate(mains_labels):
        sid = f"sec-mains-{n}"
        db["sections"].append({"id": sid, "exam_phase_id": mains, "subject_id": SUBJ_GS, "section_label": label})
        db["coverage"].append(_cov(f"cov-mains-{n}", mains, CYCLE, sid, "t-polity", "locked"))
    plan = _plan(FakeApi(db))
    assert plan.phase["id"] == PRELIMS
    assert plan.section["id"] == CSAT
    assert {f.row["exam_phase_id"] for f in plan.flat} == {PRELIMS}
    assert len(plan.targets) == 22 and not plan.notes


def test_flat_row_outside_target_phase_is_flagged_in_the_plan(capsys):
    db = _world()
    db["coverage"].append(_cov("cov-flat-template", PRELIMS_TEMPLATE, None, None, "t-flat-0", "locked"))
    plan = _plan(FakeApi(db))
    cs.print_plan(plan)
    out = capsys.readouterr().out
    assert "cov-flat-template" in out and "(NOT the target phase)" in out


def _big_world():
    """Enough coverage and topics that a 200-row page boundary is crossed, in the
    unsplit read and in each split scope (about 300 rows per status / subject)."""
    db = _world()
    for i in range(900):
        tid = f"t-gs-extra-{i}"
        db["topics"].append({"id": tid, "subject_id": SUBJ_GS, "parent_topic_id": None, "name": f"GS extra {i}"})
        status = ("locked", "reviewed", "draft")[i % 3]
        db["coverage"].append(_cov(f"cov-extra-{i}", PRELIMS, CYCLE, GS1, tid, status))
    return db


@pytest.mark.parametrize("path", [f"{cs.CMS}/exam-topic-coverage", f"{cs.CMS}/topics"])
def test_drifting_read_recovers_through_split_reads(path):
    exam = {"id": EXAM, "slug": "upsc-cse", "name": "UPSC Civil Services"}
    clean = cs.load_snapshot(FakeApi(_big_world()), exam, workers=2, log=lambda *_: None)
    api = FakeApi(_big_world())
    api.drift = {path: "unsplit"}
    logs: list[str] = []
    drifted = cs.load_snapshot(api, exam, workers=2, log=logs.append)
    assert {c["id"] for c in drifted.coverage} == {c["id"] for c in clean.coverage}
    assert set(drifted.topics) == set(clean.topics)
    key = "reviewer_status" if "coverage" in path else "subject_id"
    assert any(p == path and key in params for p, params in api.reads), "expected split reads"
    assert any("retrying as" in line for line in logs)
    plan = cs.build_plan(drifted)
    assert plan.phase["id"] == PRELIMS and len(plan.targets) == 22 and not plan.notes


@pytest.mark.parametrize("path", [f"{cs.CMS}/exam-topic-coverage", f"{cs.CMS}/topics"])
def test_drift_that_split_reads_cannot_reconcile_still_stops(path, monkeypatch, capsys):
    api = FakeApi(_big_world())
    api.drift = {path: "all"}
    assert _run(api, monkeypatch) == 3
    err = capsys.readouterr().err
    assert "split re-read" in err and "paging drifted" in err
    assert not api.writes()


def test_drift_on_a_read_without_a_split_stops(monkeypatch, capsys):
    db = _world()
    db["subjects"] += [{"id": f"subj-x-{i}", "name": "Same"} for i in range(450)]
    api = FakeApi(db)
    api.drift = {f"{cs.CMS}/subjects": "unsplit"}
    assert _run(api, monkeypatch) == 3
    assert "paging drifted; re-run" in capsys.readouterr().err
