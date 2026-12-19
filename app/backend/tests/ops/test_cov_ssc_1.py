"""COV-SSC-1 operator script — planning and apply against an in-memory admin API.

The fake serves only what the script uses: the CMS exam / subject / topic /
coverage lists, the placement-structure read, the CMS create (lands at
pending_review, validates the section's phase, unique on (exam, phase, topic)),
the review endpoint (any status) and the edit endpoint (review_notes).

The fixture mirrors the five SSC pattern packs (sections and subjects as in
``workbench/pattern/packs/*ssc*``) and the real data file, so the full-plan test
checks the runbook's expected shape: 276 rows.
"""
from __future__ import annotations

import importlib.util
import json
import sys
import uuid
from collections import Counter
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[4]
_SCRIPT = _ROOT / "scripts" / "cov_ssc_1.py"
_spec = importlib.util.spec_from_file_location("cov_ssc_1", _SCRIPT)
cs = importlib.util.module_from_spec(_spec)
sys.modules["cov_ssc_1"] = cs
_spec.loader.exec_module(cs)
cr = cs.cr

CAT = cs.load_catalogue()
RAW = json.loads(cs.DEFAULT_TOPICS.read_text(encoding="utf-8"))

QA, ENG, GIR, GK, CK = (RAW["subjects"][s] for s in (
    "quantitative-aptitude", "english-language", "general-intelligence-reasoning",
    "general-knowledge", "computer-knowledge"))
FIN = "subj-finance"
SUBJ_SLUG = {QA: "quantitative-aptitude", ENG: "english-language", GIR: "general-intelligence-reasoning",
             GK: "general-knowledge", CK: "computer-knowledge", FIN: "finance"}

CGL, CHSL, CPO, MTS, GD = (e.slug for e in CAT.exams)

# Live-universe parents (INV-COV-WAVE1-01 Q2) plus the topics the lists leave out.
EXTRA = {GIR: ["Puzzles", "Seating Arrangement", "Inequalities", "Clerical Aptitude"],
         ENG: ["Workplace and Interpersonal Communication", "Essay Writing"],
         FIN: ["Banking Awareness"]}


def _tid(subject, name):
    return f"t-{SUBJ_SLUG[subject]}-{name}".replace(" ", "_")


def _topics():
    names: dict[str, set[str]] = {s: set() for s in SUBJ_SLUG}
    sets = RAW["topic_sets"]
    for e in RAW["exams"]:
        for slug, value in e["topics"].items():
            sid = RAW["subjects"][slug]
            names[sid] |= set(sets[value] if isinstance(value, str) else value)
    for sid, extra in EXTRA.items():
        names[sid] |= set(extra)
    rows = [{"id": _tid(s, n), "subject_id": s, "parent_topic_id": None, "name": n, "is_active": True}
            for s, ns in names.items() for n in sorted(ns)]
    # one microtopic under each parent
    rows += [{"id": r["id"] + "/m1", "subject_id": r["subject_id"], "parent_topic_id": r["id"],
              "name": r["name"] + " — leaf", "is_active": True} for r in list(rows)]
    return rows


def _sec(sid, label, subject, sort):
    return {"section_id": sid, "section_label": label, "sort_order": sort, "answer_mode": "objective",
            "is_descriptive": False, "primary_subject_id": subject, "subject_ids": [subject]}


FOUR = [("GIR", GIR), ("GA", GK), ("QA", QA), ("ENG", ENG)]
FIVE = [("QA", QA), ("GIR", GIR), ("ENG", ENG), ("GA", GK), ("CK", CK)]


def _phase(exam, slug, order, cycle, layout):
    pid = f"ph-{exam}-{slug}"
    return {"id": pid, "exam_cycle_id": cycle, "phase_name": slug, "phase_slug": slug, "phase_order": order,
            "sections": [_sec(f"{pid}-{lab}", lab, sub, i) for i, (lab, sub) in enumerate(layout, 1)]}


def _structures():
    s = {}
    for key, phases in ((CGL, [("tier-i", FOUR), ("tier-ii", FIVE)]),
                        (CHSL, [("tier-i", FOUR), ("tier-ii", FIVE)]),
                        (CPO, [("paper-i", FOUR), ("paper-ii", FOUR)]),
                        (MTS, [("cbt", FOUR)]), (GD, [("cbt", FOUR)])):
        cyc = f"cyc-{key}"
        s[key] = {
            "cycles": [{"id": cyc, "status": "active", "year": 2026},
                       {"id": f"placeholder-{key}", "status": "expected", "year": None}],
            "current_cycle": {"id": cyc, "status": "active", "year": 2026},
            "phases": [_phase(key, slug, i, cyc, lay) for i, (slug, lay) in enumerate(phases, 1)]
            # an older cycle's phase that must never be used
            + [_phase(key, "old", 0, f"old-{key}", FOUR)],
        }
    return s


def _cov(rid, exam, topic, *, status="locked", phase=None, section=None, **extra):
    return {"id": rid, "exam_id": f"exam-{exam}", "exam_cycle_id": None, "exam_phase_id": phase,
            "section_id": section, "topic_id": topic, "reviewer_status": status, "review_notes": None,
            "metadata": {}, **extra}


def _cgl_micro():
    """CGL microtopic rows placed on Tier I by COV-RESECT-1: one under a covered parent
    on each Tier I subject, and one under each excluded parent."""
    t1 = f"ph-{CGL}-tier-i"
    rows = [
        _cov("m-qa", CGL, _tid(QA, "Percentage") + "/m1", phase=t1, section=f"{t1}-QA"),
        _cov("m-gir", CGL, _tid(GIR, "Series") + "/m1", phase=t1, section=f"{t1}-GIR"),
        _cov("m-eng", CGL, _tid(ENG, "Vocabulary") + "/m1", phase=t1, section=f"{t1}-ENG"),
        _cov("m-gk", CGL, _tid(GK, "History") + "/m1", phase=t1, section=f"{t1}-GA"),
        _cov("m-spell", CGL, _tid(ENG, "Grammar") + "/m1", phase=t1, section=f"{t1}-ENG"),
        _cov("m-puz", CGL, _tid(GIR, "Puzzles") + "/m1", phase=t1, section=f"{t1}-GIR"),
        _cov("m-seat", CGL, _tid(GIR, "Seating Arrangement") + "/m1", phase=t1, section=f"{t1}-GIR"),
        _cov("m-ineq", CGL, _tid(GIR, "Inequalities") + "/m1", phase=t1, section=f"{t1}-GIR"),
        _cov("m-work", CGL, _tid(ENG, "Workplace and Interpersonal Communication") + "/m1",
             phase=t1, section=f"{t1}-ENG"),
        # not locked: out of scope for the reject rule
        _cov("m-pending", CGL, _tid(QA, "Algebra") + "/m1", status="pending_review", phase=t1, section=f"{t1}-QA"),
    ]
    return rows


def _db(coverage=None, structures=None, topics=None):
    structures = structures or _structures()
    return {
        "exams": [{"id": f"exam-{e.slug}", "slug": e.slug, "name": e.label} for e in CAT.exams]
        + [{"id": "exam-other", "slug": "sebi-grade-a", "name": "SEBI"}],
        "structure": {f"exam-{k}": v for k, v in structures.items()},
        "coverage": _cgl_micro() if coverage is None else coverage,
        "topics": topics if topics is not None else _topics(),
        "subjects": [{"id": sid, "slug": slug, "name": slug} for sid, slug in SUBJ_SLUG.items()],
        "sections": {s["section_id"]: p["id"] for st in structures.values() for p in st["phases"]
                     for s in p["sections"]},
    }


class FakeApi(cr.Api):
    def __init__(self, db):
        super().__init__("https://fake", "token")
        self.db = db
        self.writes: list[tuple[str, str, object]] = []
        self.fail_on = None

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
            assert not any((c["exam_id"], c["exam_phase_id"], c["topic_id"]) ==
                           (row["exam_id"], row["exam_phase_id"], row["topic_id"]) for c in db["coverage"]), \
                "unique index"
            row.update(id=str(uuid.uuid4()), exam_cycle_id=None, reviewer_status="pending_review", review_notes=None)
            db["coverage"].append(row)
            return {"ok": True, "row": dict(row)}
        if method == "PATCH" and path.endswith("/review"):
            row = next(c for c in db["coverage"] if c["id"] == path.split("/")[-2])
            row["reviewer_status"] = body["reviewer_status"]
            return dict(row)
        if method == "PATCH" and path.startswith(f"{cr.EI}/topic-coverage/"):
            row = next(c for c in db["coverage"] if c["id"] == path.rsplit("/", 1)[1])
            assert set(body) == {"review_notes"}
            row["review_notes"] = body["review_notes"]
            return dict(row)
        raise AssertionError(f"unexpected {method} {path}")


def _plan(api):
    world = cs.load_world(api, CAT, log=lambda *_: None)
    return cs.build_plan(world, CAT), world


def _rows_per_phase(plan, kinds=("create",)):
    return Counter((a.exam_slug, a.phase["phase_slug"]) for a in plan.actions if a.kind in kinds)


# ── Shape ──────────────────────────────────────────────────────────────────


def test_expected_shape_276_rows():
    plan, _ = _plan(FakeApi(_db()))
    assert _rows_per_phase(plan) == {
        (CGL, "tier-i"): 36, (CGL, "tier-ii"): 42,
        (CHSL, "tier-i"): 36, (CHSL, "tier-ii"): 42,
        (CPO, "paper-i"): 36, (CPO, "paper-ii"): 36,
        (MTS, "cbt"): 24, (GD, "cbt"): 24,
    }
    assert sum(_rows_per_phase(plan).values()) == 276


def test_one_row_per_phase_with_a_matching_section_on_the_primary_section():
    plan, _ = _plan(FakeApi(_db()))
    pct = [(a.phase["phase_slug"], a.section["section_label"]) for a in plan.actions
           if a.exam_slug == CHSL and a.topic_id == _tid(QA, "Percentage")]
    assert pct == [("tier-i", "QA"), ("tier-ii", "QA")]
    assert all(a.phase["exam_cycle_id"] == f"cyc-{a.exam_slug}" for a in plan.actions if a.kind == "create")


def test_computer_knowledge_only_where_a_ck_section_exists():
    plan, _ = _plan(FakeApi(_db()))
    ck = [a for a in plan.actions if a.subject == "computer-knowledge"]
    created = Counter((a.exam_slug, a.phase["phase_slug"]) for a in ck if a.kind == "create")
    assert created == {(CGL, "tier-ii"): 6, (CHSL, "tier-ii"): 6}
    unplaced = [a for a in ck if a.kind == "unplaced"]
    assert {a.exam_slug for a in unplaced} == {CPO} and len(unplaced) == 6
    assert unplaced[0].reason == "subject is mapped to no objective section of the current cycle"


def test_mts_and_gd_lists():
    plan, world = _plan(FakeApi(_db()))
    mts = {world.topics[a.topic_id]["name"] for a in plan.actions if a.exam_slug == MTS and a.kind == "create"}
    assert "Algebra" not in mts and "Trigonometry" not in mts and "Non-verbal Reasoning" in mts
    gd_qa = {world.topics[a.topic_id]["name"] for a in plan.actions
             if a.exam_slug == GD and a.subject == "quantitative-aptitude"}
    assert "Data Interpretation" not in gd_qa and len(gd_qa) == 8


def test_no_descriptive_or_excluded_topic_is_ever_created():
    plan, world = _plan(FakeApi(_db()))
    names = {world.topics[a.topic_id]["name"] for a in plan.actions if a.kind == "create"}
    assert not names & {"Essay Writing", "Puzzles", "Seating Arrangement", "Inequalities", "Clerical Aptitude",
                        "Workplace and Interpersonal Communication"}


# ── Topic resolution ───────────────────────────────────────────────────────


def test_topic_miss_stops():
    topics = [t for t in _topics() if t["id"] != _tid(GIR, "Non-verbal Reasoning")]
    with pytest.raises(cs.Stop, match="Non-verbal Reasoning.*no live top-level topic"):
        _plan(FakeApi(_db(topics=topics)))


def test_topic_duplicate_stops():
    topics = _topics() + [{"id": "dup", "subject_id": QA, "parent_topic_id": None, "name": "Percentage",
                           "is_active": True}]
    with pytest.raises(cs.Stop, match="Percentage.*2 live top-level topics"):
        _plan(FakeApi(_db(topics=topics)))


def test_microtopic_with_a_listed_name_is_not_a_match():
    # a same-named microtopic (parent set) does not count as a top-level duplicate
    topics = _topics() + [{"id": "leaf-pct", "subject_id": QA, "parent_topic_id": _tid(QA, "Algebra"),
                           "name": "Percentage", "is_active": True}]
    plan, _ = _plan(FakeApi(_db(topics=topics)))
    assert sum(_rows_per_phase(plan).values()) == 276


def test_inactive_topic_and_missing_subject_stop():
    topics = [dict(t, is_active=False) if t["id"] == _tid(GK, "History") else t for t in _topics()]
    with pytest.raises(cs.Stop, match="History.*inactive"):
        _plan(FakeApi(_db(topics=topics)))
    db = _db()
    db["subjects"] = [s for s in db["subjects"] if s["slug"] != "computer-knowledge"]
    with pytest.raises(cs.Stop, match="computer-knowledge.*0 live match"):
        _plan(FakeApi(db))


def test_subject_id_mismatch_stops():
    db = _db()
    for s in db["subjects"]:
        if s["slug"] == "general-knowledge":
            s["slug"] = "gk-old"
    db["subjects"].append({"id": "other-gk", "slug": "general-knowledge", "name": "GK"})
    with pytest.raises(cs.Stop, match="not the expected"):
        _plan(FakeApi(db))


# ── Current cycle ──────────────────────────────────────────────────────────


def test_current_cycle_without_sections_is_unplaced():
    st = _structures()
    # a later MTS cycle with a year is current; it has a phase but no sections
    st[MTS]["current_cycle"] = {"id": "cyc-mts-2026", "status": "expected", "year": 2026}
    st[MTS]["phases"].append({"id": "ph-mts-2026", "exam_cycle_id": "cyc-mts-2026", "phase_name": "cbt",
                              "phase_slug": "cbt", "phase_order": 1, "sections": []})
    plan, _ = _plan(FakeApi(_db(structures=st)))
    mts = [a for a in plan.actions if a.exam_slug == MTS]
    assert len(mts) == 24 and {a.kind for a in mts} == {"unplaced"}
    assert {a.reason for a in mts} == {"current cycle has no sections"}


def test_no_current_cycle_is_unplaced():
    st = _structures()
    st[GD]["current_cycle"] = None
    plan, _ = _plan(FakeApi(_db(structures=st)))
    assert {a.reason for a in plan.actions if a.exam_slug == GD} == {"exam has no current cycle"}


# ── Existing rows ──────────────────────────────────────────────────────────


def test_existing_row_on_phase_is_skipped_and_ours_is_resumed():
    t1 = f"ph-{CHSL}-tier-i"
    cov = _cgl_micro() + [
        _cov("x-locked", CHSL, _tid(QA, "Algebra"), phase=t1, section=f"{t1}-QA"),
        _cov("x-rejected", CHSL, _tid(QA, "Trigonometry"), status="rejected", phase=t1, section=f"{t1}-QA"),
        _cov("x-ours", CHSL, _tid(QA, "Percentage"), status="pending_review", phase=t1, section=f"{t1}-QA",
             metadata={"ticket": cs.TICKET}),
        _cov("x-ours-done", CHSL, _tid(QA, "Simplification"), phase=t1, section=f"{t1}-QA",
             metadata={"ticket": cs.TICKET}),
    ]
    plan, _ = _plan(FakeApi(_db(coverage=cov)))
    on_t1 = {a.topic_id: a for a in plan.actions if a.exam_slug == CHSL and (a.phase or {}).get("id") == t1}
    assert on_t1[_tid(QA, "Algebra")].kind == "skip_exists"
    assert on_t1[_tid(QA, "Trigonometry")].kind == "skip_exists"            # never resurrected
    assert on_t1[_tid(QA, "Percentage")].kind == "resume"
    assert on_t1[_tid(QA, "Percentage")].steps == ["reviewed", "notes", "locked"]
    assert on_t1[_tid(QA, "Simplification")].kind == "done"
    assert _rows_per_phase(plan)[(CHSL, "tier-i")] == 32


# ── CGL microtopic rejects ─────────────────────────────────────────────────


def test_cgl_microtopic_rejects():
    plan, world = _plan(FakeApi(_db()))
    rej = {a.target["id"]: a.reason for a in plan.actions if a.kind == "reject"}
    assert rej == {"m-qa": "superseded", "m-gir": "superseded", "m-eng": "superseded", "m-gk": "superseded",
                   "m-spell": "superseded",
                   "m-puz": "excluded", "m-seat": "excluded", "m-ineq": "excluded", "m-work": "excluded"}
    assert not any(a.kind == "reject" for a in plan.actions if a.exam_slug != CGL)


def test_cgl_superseded_needs_the_same_phase():
    # a microtopic row of a covered parent with no phase cannot be superseded: STOP and list it
    cov = _cgl_micro() + [_cov("m-nophase", CGL, _tid(QA, "Number System") + "/m1")]
    with pytest.raises(cs.Stop, match="m-nophase.*no locked topic row on this phase"):
        _plan(FakeApi(_db(coverage=cov)))


def test_cgl_microtopic_outside_the_batch_subjects_stops():
    cov = _cgl_micro() + [_cov("m-fin", CGL, _tid(FIN, "Banking Awareness") + "/m1",
                               phase=f"ph-{CGL}-tier-i")]
    with pytest.raises(cs.Stop, match="m-fin.*not an SSC subject"):
        _plan(FakeApi(_db(coverage=cov)))


def test_cgl_parent_held_by_a_non_locked_foreign_row_stops():
    t1 = f"ph-{CGL}-tier-i"
    cov = _cgl_micro() + [_cov("x-pend", CGL, _tid(QA, "Percentage"), status="pending_review", phase=t1,
                               section=f"{t1}-QA")]
    with pytest.raises(cs.Stop, match="m-qa"):
        _plan(FakeApi(_db(coverage=cov)))


# ── Apply, sha, resume ─────────────────────────────────────────────────────


def _run(api, tmp_path, *extra):
    return cs.main(["--out-dir", str(tmp_path), *extra], api=api)


def test_live_applies_everything_then_nothing_is_left(tmp_path):
    api = FakeApi(_db())
    assert _run(api, tmp_path) == 0
    assert not api.writes
    assert _run(api, tmp_path, "--live", "--workers", "4") == 0
    ours = [c for c in api.db["coverage"] if c["metadata"].get("ticket") == cs.TICKET]
    assert len(ours) == 276
    assert {c["reviewer_status"] for c in ours} == {"locked"}
    assert {c["review_notes"] for c in ours} == {CAT.review_notes}
    assert {c["source_basis"] for c in ours} == {"official_syllabus"}
    assert all(api.db["sections"][c["section_id"]] == c["exam_phase_id"] for c in ours)
    status = {c["id"]: (c["reviewer_status"], c["review_notes"]) for c in api.db["coverage"]}
    assert status["m-qa"] == ("rejected", CAT.reject_notes["superseded"])
    assert status["m-puz"] == ("rejected", CAT.reject_notes["excluded"])
    assert status["m-pending"] == ("pending_review", None)
    # a fresh dry run plans nothing
    plan, _ = _plan(api)
    kinds = Counter(a.kind for a in plan.actions)
    assert kinds["create"] == kinds["resume"] == kinds["reject"] == 0
    assert kinds["done"] == 276 and kinds["rejected_done"] == 9


def test_live_refuses_on_plan_sha_drift(tmp_path):
    api = FakeApi(_db())
    assert _run(api, tmp_path) == 0
    api.db["coverage"].append(_cov("late", CGL, _tid(GIR, "Puzzles") + "/m2-late", phase=f"ph-{CGL}-tier-i"))
    api.db["topics"].append({"id": _tid(GIR, "Puzzles") + "/m2-late", "subject_id": GIR,
                             "parent_topic_id": _tid(GIR, "Puzzles"), "name": "late", "is_active": True})
    assert _run(api, tmp_path, "--live") == 3
    assert not api.writes


def test_live_refuses_without_a_dry_run(tmp_path):
    api = FakeApi(_db())
    assert _run(api, tmp_path, "--live") == 3
    assert not api.writes


def test_resume_after_a_partial_run(tmp_path):
    api = FakeApi(_db())
    assert _run(api, tmp_path) == 0
    pct_t1 = f"ph-{CGL}-tier-i"
    # every create of CGL Tier I Percentage fails, and every lock of CHSL Tier II rows fails
    api.fail_on = lambda m, path, body: (
        (m == "POST" and body["payload"]["topic_id"] == _tid(QA, "Percentage")
         and body["payload"]["exam_phase_id"] == pct_t1)
        or (m == "PATCH" and path.endswith("/review") and body["reviewer_status"] == "locked"
            and any(c["id"] == path.split("/")[-2] and c["exam_phase_id"] == f"ph-{CHSL}-tier-ii"
                    for c in api.db["coverage"]))
    )
    assert _run(api, tmp_path, "--live", "--workers", "3") == 4
    status = {c["id"]: c["reviewer_status"] for c in api.db["coverage"]}
    assert status["m-qa"] == "locked"          # its parent's topic row was not created: not rejected
    assert status["m-gir"] == "rejected"
    api.fail_on = None
    # the old plan no longer matches live
    assert _run(api, tmp_path, "--live") == 3
    assert _run(api, tmp_path) == 0
    plan = json.loads((tmp_path / "plan.json").read_text())
    kinds = Counter(a["kind"] for a in plan["actions"])
    assert kinds["create"] == 1 and kinds["resume"] == 42 and kinds["reject"] == 1
    assert _run(api, tmp_path, "--live") == 0
    ours = [c for c in api.db["coverage"] if c["metadata"].get("ticket") == cs.TICKET]
    assert len(ours) == 276 and {c["reviewer_status"] for c in ours} == {"locked"}
    assert {c["id"]: c["reviewer_status"] for c in api.db["coverage"]}["m-qa"] == "rejected"


def test_dry_run_outputs(tmp_path):
    api = FakeApi(_db())
    assert _run(api, tmp_path) == 0
    txt = (tmp_path / "plan.txt").read_text(encoding="utf-8")
    assert "TOTAL  to create 276" in txt and "to reject 9" in txt
    assert "current cycle  cyc-" in txt
    lines = (tmp_path / "plan.csv").read_text(encoding="utf-8").splitlines()
    assert lines[0].split(",")[:3] == ["exam_slug", "action", "coverage_id"]
    assert sum(1 for line in lines if ",create," in line) == 276


# ── COV-SSC-1-FIX1: Grammar on the CGL / CHSL / CPO English lists ──────────


def test_grammar_is_on_cgl_chsl_cpo_english_only():
    lists = {e.slug: e.topics.get("english-language", []) for e in CAT.exams}
    assert all("Grammar" in lists[s] for s in (CGL, CHSL, CPO))
    assert "Grammar" not in lists[MTS] and "Grammar" not in lists[GD]


def test_fix1_rerun_after_the_first_live_run_creates_only_grammar(tmp_path):
    """State after COV-SSC-1 ran with the pre-FIX1 lists (Grammar absent: CGL's Spelling
    row rejected as excluded); the FIX1 re-run creates one Grammar row per English
    section and touches nothing else."""
    old = json.loads(json.dumps(RAW))
    old["topic_sets"]["ENG_SSC"].remove("Grammar")
    old_path = tmp_path / "old_topics.json"
    old_path.write_text(json.dumps(old), encoding="utf-8")
    api = FakeApi(_db())
    first = tmp_path / "first"
    assert cs.main(["--out-dir", str(first), "--topics", str(old_path)], api=api) == 0
    assert cs.main(["--out-dir", str(first), "--topics", str(old_path), "--live"], api=api) == 0
    status = {c["id"]: (c["reviewer_status"], c["review_notes"]) for c in api.db["coverage"]}
    assert status["m-spell"] == ("rejected", CAT.reject_notes["excluded"])
    assert sum(1 for c in api.db["coverage"] if c["metadata"].get("ticket") == cs.TICKET) == 270

    api.writes.clear()
    rerun = tmp_path / "rerun"
    assert _run(api, rerun) == 0
    assert not api.writes
    plan = json.loads((rerun / "plan.json").read_text())
    kinds = Counter(a["kind"] for a in plan["actions"])
    creates = [a for a in plan["actions"] if a["kind"] == "create"]
    assert len(creates) == 6 and {a["topic_id"] for a in creates} == {_tid(ENG, "Grammar")}
    assert Counter(a["exam_id"] for a in creates) == {f"exam-{CGL}": 2, f"exam-{CHSL}": 2, f"exam-{CPO}": 2}
    assert {a["section_id"].rsplit("-", 1)[1] for a in creates} == {"ENG"}       # one per English section
    assert kinds["reject"] == kinds["resume"] == kinds["skip_exists"] == 0
    assert kinds["done"] == 270 and kinds["rejected_done"] == 9

    assert _run(api, rerun, "--live") == 0
    assert sum(1 for c in api.db["coverage"] if c["metadata"].get("ticket") == cs.TICKET) == 276
    assert {c["id"]: c["reviewer_status"] for c in api.db["coverage"]}["m-spell"] == "rejected"
