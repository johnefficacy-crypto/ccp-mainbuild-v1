"""TRAP-1 — the trap drill on the practice runtime, server-graded via check.

Covers:
  * start: the attempt's questions are the drill's picks in order, all
    projected (an unprojected PYQ is never picked), frozen as
    ``interactive_practice`` / ``practise`` with ``trap_drill: true``; the
    per-option insights are frozen re-keyed to bank option ids;
  * ``get_attempt`` carries no key and no insights;
  * check: the verdict is the server's, the reveal carries ``trap_insights``
    (never inside ``question_snapshot``), exactly one
    ``user_trap_drill_attempts`` row is written with the server's
    ``is_correct`` (``drill_seed`` = attempt id), and a repeat check writes
    nothing; the shadow runs only with its flag on;
  * a non-trap check carries no ``trap_insights`` and writes no drill row;
  * routes: ``GET /trap-drill`` JSON has no ``correct_option_id`` /
    ``is_correct`` anywhere; ``POST /trap-drill/start`` launches; 409 empty;
  * ``drill_streak`` counts the server-written rows.
"""
from __future__ import annotations

import json
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import exam_intelligence as ei_api
from app.core.auth import get_current_user
from app.exam_intelligence import trap_drill
from app.study_os import mock_engine as svc
from app.study_os import trap_drill_shadow
from tests.persona_questions._stub import SBStub

EXAM = "e1a00000-0000-0000-0000-000000000001"
PAPER = "e1a00000-0000-0000-0000-0000000000a1"
TOPIC = "e1a00000-0000-0000-0000-0000000000f1"
USER = "a0000000-0000-0000-0000-000000000001"
Q1, Q2, Q3 = (f"9a000000-0000-0000-0000-00000000000{i}" for i in (1, 2, 3))
B1, B2 = "b0000000-0000-0000-0000-000000000001", "b0000000-0000-0000-0000-000000000002"
BANK_FOR = {Q1: B1, Q2: B2}  # Q3 has no projected row


def _pyq_opts(qid: str, correct: str) -> list[dict]:
    return [
        {"id": f"{qid}-{lbl}", "question_id": qid, "option_label": lbl,
         "option_text": f"{lbl} text", "is_correct": lbl == correct,
         "reviewer_status": "verified"}
        for lbl in "ABCD"
    ]


def _bank(bid: str, pyq: str) -> dict:
    return {
        "id": bid, "question_text": f"Bank {bid}", "question_type": "mcq",
        "reviewer_status": "verified", "correct_option_id": f"{bid}-A",
        "exam_id": EXAM, "subject_id": None, "topic_id": TOPIC, "microtopic_id": None,
        "pyq_question_id": pyq, "pyq_paper_id": PAPER, "pyq_year": 2024,
        "section_id": None, "source_kind": "pyq", "source_type": "pyq", "difficulty": "medium",
        "is_current": False, "is_current_based": False, "valid_until": None,
    }


def _bank_opts(bid: str, pyq: str) -> list[dict]:
    return [
        {"id": f"{bid}-{lbl}", "question_id": bid, "option_text": f"{lbl} text",
         "option_index": i, "is_correct": lbl == "A", "display_order": i,
         "pyq_option_id": f"{pyq}-{lbl}"}
        for i, lbl in enumerate("ABCD")
    ]


def _db() -> SBStub:
    bank = [_bank(B1, Q1), _bank(B2, Q2)]
    return SBStub({
        "exams": [{"id": EXAM, "slug": "trap-exam"}],
        "pyq_papers": [{"id": PAPER, "exam_id": EXAM, "year": 2024}],
        "pyq_questions": [
            {"id": q, "pyq_paper_id": PAPER, "question_text": f"PYQ {q}", "reviewer_status": "verified"}
            for q in (Q1, Q2, Q3)
        ],
        "pyq_options": _pyq_opts(Q1, "A") + _pyq_opts(Q2, "A") + _pyq_opts(Q3, "A"),
        # Q3 is the richest-annotated PYQ but has no projected twin: it must
        # never be picked. Q1 is annotated; Q2 is the fallback.
        "pyq_option_patterns": [
            {"option_id": f"{Q1}-B", "pattern_type": "common_trap", "metadata": {"occurrence_count": 4}},
            {"option_id": f"{Q3}-B", "pattern_type": "common_trap", "metadata": {}},
            {"option_id": f"{Q3}-C", "pattern_type": "elimination_pattern", "metadata": {}},
        ],
        "pyq_question_topic_tags": [],
        "mock_question_bank": bank,
        "mock_question_options": [o for b in bank for o in _bank_opts(b["id"], b["pyq_question_id"])],
        "mock_question_stimuli": [],
        "pyq_mock_question_projections": [
            {"mock_question_id": b["id"], "sync_status": "active"} for b in bank
        ],
        "exam_phase_sections": [],
        "topics": [],
        "mock_generated_blueprints": [],
        "mock_attempts": [],
        "mock_attempt_responses": [],
        "user_trap_drill_attempts": [],
        "trap_drill_mastery_shadow": [],
    })


def _start(sb, **kw) -> dict:
    return trap_drill.start_trap_drill_practice(
        sb, user_id=USER, exam_id=EXAM, size=kw.pop("size", 5), seed=kw.pop("seed", 11), **kw
    )


def _attempt(sb, aid):
    return next(a for a in sb.db["mock_attempts"] if a["id"] == aid)


def _save(sb, aid, qid, option):
    return svc.save_answer(sb, USER, aid, qid, option, False, 1, 5)


# ── start ────────────────────────────────────────────────────────────────────

def test_start_freezes_the_drills_projected_picks_in_order():
    sb = _db()
    drill = trap_drill.build_trap_drill(
        sb, EXAM, size=5, seed=11, user_id=USER, projected_only=True
    )
    out = _start(sb)
    assert out["outcome"] == "ready" and out["question_count"] == 2
    tpl = _attempt(sb, out["attempt_id"])["template_snapshot"]
    # The drill's own order (annotated Q1 first, fallback Q2), mapped to bank ids.
    assert [q["id"] for q in drill["questions"]] == [Q1, Q2]
    assert tpl["question_ids"] == [B1, B2]
    assert Q3 not in json.dumps(tpl)
    assert tpl["runtime_mode"] == "interactive_practice"
    assert tpl["presentation_mode"] == "practise"
    assert tpl["trap_drill"] is True
    assert tpl["exam_id"] == EXAM
    assert tpl["practice_mode"] == "trap_drill"
    assert tpl["source"] == "pyq_practice_topic"


def test_start_freezes_insights_rekeyed_to_bank_options():
    sb = _db()
    aid = _start(sb)["attempt_id"]
    snaps = {
        r["question_id"]: r["question_snapshot"]
        for r in sb.db["mock_attempt_responses"] if r["attempt_id"] == aid
    }
    assert snaps[B1]["trap_insights"] == [{
        "option_id": f"{B1}-B", "pattern_type": "common_trap",
        "note": "Commonly-chosen wrong answer. Reused ×4 across PYQs.",
    }]
    assert snaps[B2]["trap_insights"] == []


def test_start_is_idempotent_for_the_same_seed():
    sb = _db()
    a = _start(sb, seed=5)["attempt_id"]
    b = _start(sb, seed=5)["attempt_id"]
    assert a == b
    assert len(sb.db["mock_attempts"]) == 1


def test_start_empty_when_nothing_is_projected():
    sb = _db()
    sb.db["pyq_mock_question_projections"] = []
    assert _start(sb)["outcome"] == "empty_pool"
    assert sb.db["mock_attempts"] == []


def test_get_attempt_carries_no_key_and_no_insights():
    sb = _db()
    aid = _start(sb)["attempt_id"]
    body = json.dumps(svc.get_attempt(sb, USER, aid))
    for leaked in ("correct_option_id", "is_correct", "trap_insights", "Commonly-chosen"):
        assert leaked not in body


# ── check hook ───────────────────────────────────────────────────────────────

def test_check_reveals_insights_and_writes_one_server_graded_row(monkeypatch):
    monkeypatch.delenv("FF_TRAP_DRILL_MASTERY_SHADOW", raising=False)
    sb = _db()
    aid = _start(sb)["attempt_id"]
    _save(sb, aid, B1, f"{B1}-B")  # the trap option: wrong
    out = svc.check_answer(sb, USER, aid, B1)
    assert out["is_correct"] is False
    assert out["correct_option_id"] == f"{B1}-A"
    assert out["trap_insights"][0]["option_id"] == f"{B1}-B"
    assert "trap_insights" not in out["question_snapshot"]

    rows = sb.db["user_trap_drill_attempts"]
    assert len(rows) == 1
    row = rows[0]
    assert row["user_id"] == USER and row["exam_id"] == EXAM
    assert row["question_id"] == Q1  # the PYQ id, not the bank id
    assert row["option_id"] == f"{Q1}-B"
    assert row["is_correct"] is False  # the server's verdict
    assert row["drill_seed"] == aid
    assert row["topic_id"] is None  # whole-exam drill, as the old launcher sent

    again = svc.check_answer(sb, USER, aid, B1)
    assert again["is_correct"] is False
    assert len(sb.db["user_trap_drill_attempts"]) == 1


def test_correct_answer_is_recorded_correct():
    sb = _db()
    aid = _start(sb)["attempt_id"]
    _save(sb, aid, B2, f"{B2}-A")
    assert svc.check_answer(sb, USER, aid, B2)["is_correct"] is True
    assert [r["is_correct"] for r in sb.db["user_trap_drill_attempts"]] == [True]


def test_assisted_answer_writes_no_drill_row_and_no_shadow(monkeypatch):
    """IPL-6 overlap: a hint before the check marks the row ``assisted``
    (IPL-g); IPL-f leaves it out of mastery, so the drill row that feeds the
    trap shadow is not written either. The verdict is still returned."""
    calls: list[dict] = []
    monkeypatch.setattr(
        trap_drill_shadow, "record_trap_drill_shadow",
        lambda sb, **kw: calls.append(kw) or {"outcome": "written", "rows": 0},
    )
    monkeypatch.setenv("FF_TRAP_DRILL_MASTERY_SHADOW", "shadow")
    sb = _db()
    aid = _start(sb)["attempt_id"]
    _save(sb, aid, B1, f"{B1}-A")
    for r in sb.db["mock_attempt_responses"]:
        if r["attempt_id"] == aid and r["question_id"] == B1:
            r["assisted"] = True
    out = svc.check_answer(sb, USER, aid, B1)
    assert out["is_correct"] is True
    assert out["trap_insights"] == [{
        "option_id": f"{B1}-B", "pattern_type": "common_trap",
        "note": "Commonly-chosen wrong answer. Reused ×4 across PYQs.",
    }]
    assert sb.db["user_trap_drill_attempts"] == []
    assert calls == []

    # The unassisted question in the same drill still writes its row.
    _save(sb, aid, B2, f"{B2}-A")
    svc.check_answer(sb, USER, aid, B2)
    assert [r["question_id"] for r in sb.db["user_trap_drill_attempts"]] == [Q2]


def test_shadow_runs_only_with_its_flag(monkeypatch):
    calls: list[dict] = []
    monkeypatch.setattr(
        trap_drill_shadow, "record_trap_drill_shadow",
        lambda sb, **kw: calls.append(kw) or {"outcome": "written", "rows": 0},
    )
    sb = _db()
    aid = _start(sb)["attempt_id"]

    monkeypatch.delenv("FF_TRAP_DRILL_MASTERY_SHADOW", raising=False)
    _save(sb, aid, B1, f"{B1}-A")
    svc.check_answer(sb, USER, aid, B1)
    assert calls == []

    monkeypatch.setenv("FF_TRAP_DRILL_MASTERY_SHADOW", "shadow")
    _save(sb, aid, B2, f"{B2}-A")
    svc.check_answer(sb, USER, aid, B2)
    assert calls == [{"user_id": USER, "exam_id": EXAM, "drill_seed": aid}]


def test_a_failed_row_write_still_returns_the_verdict(monkeypatch):
    sb = _db()
    aid = _start(sb)["attempt_id"]
    _save(sb, aid, B1, f"{B1}-A")

    def boom(*a, **k):
        raise RuntimeError("db down")

    monkeypatch.setattr(trap_drill, "record_checked_answer", boom)
    assert svc.check_answer(sb, USER, aid, B1)["is_correct"] is True


def test_non_trap_check_is_unchanged():
    from tests.study_os.test_ipl_2_check_route import MCQ, _save as ipl_save, _seed as ipl_seed

    sb, aid = ipl_seed()
    sb.db.setdefault("user_trap_drill_attempts", [])
    ipl_save(sb, aid, MCQ, f"{MCQ}-o2")
    out = svc.check_answer(sb, "user-1", aid, MCQ)
    assert "trap_insights" not in out
    assert sb.db["user_trap_drill_attempts"] == []


# ── routes ───────────────────────────────────────────────────────────────────

def _client(sb) -> TestClient:
    app = FastAPI()
    app.include_router(ei_api.router, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: {"id": USER, "role": "user"}
    return TestClient(app)


@pytest.fixture
def routed(monkeypatch):
    sb = _db()
    monkeypatch.setattr(ei_api, "get_supabase_admin", lambda: sb)
    return sb, _client(sb)


def _walk_keys(node: Any) -> set[str]:
    if isinstance(node, dict):
        return set(node) | {k for v in node.values() for k in _walk_keys(v)}
    if isinstance(node, list):
        return {k for v in node for k in _walk_keys(v)}
    return set()


def test_get_trap_drill_is_a_keyless_summary(routed):
    _sb, client = routed
    r = client.get("/api/exam-intelligence/exams/trap-exam/trap-drill?seed=11")
    assert r.status_code == 200
    body = r.json()
    keys = _walk_keys(body)
    assert "correct_option_id" not in keys and "is_correct" not in keys
    assert "questions" not in body and "trap_insights" not in keys
    assert body["question_count"] == 2
    assert body["trap_annotated_pool_size"] == 1
    assert body["drill_seed"] == 11


def test_post_start_launches_the_attempt(routed):
    sb, client = routed
    r = client.post("/api/exam-intelligence/exams/trap-exam/trap-drill/start", json={"seed": 11})
    assert r.status_code == 200
    body = r.json()
    assert body["question_count"] == 2 and body["drill_seed"] == 11
    assert _attempt(sb, body["attempt_id"])["template_snapshot"]["trap_drill"] is True
    assert "is_correct" not in _walk_keys(body)


def test_post_start_409_when_nothing_is_projected(routed):
    sb, client = routed
    sb.db["pyq_mock_question_projections"] = []
    r = client.post("/api/exam-intelligence/exams/trap-exam/trap-drill/start", json={})
    assert r.status_code == 409


def test_post_start_404_for_an_unknown_exam(routed):
    _sb, client = routed
    r = client.post("/api/exam-intelligence/exams/nope/trap-drill/start", json={})
    assert r.status_code == 404


def test_drill_streak_counts_server_written_rows():
    sb = _db()
    aid = _start(sb)["attempt_id"]
    _save(sb, aid, B1, f"{B1}-A")
    svc.check_answer(sb, USER, aid, B1)
    for r in sb.db["user_trap_drill_attempts"]:
        r.setdefault("attempted_at", "2026-12-17T08:00:00+00:00")
    streak = trap_drill.drill_streak(sb, user_id=USER, exam_id=EXAM)
    assert streak["total_attempts"] == 1
