"""NOTES-3 — GET /api/study/topics/{topic_id}/note (N4-i, N4-g, D7).

Pins: the coverage gate (404 unknown / out of coverage), D7 card gate, the DTO
allowlist, server-side figure staleness, N4-g section and card order, macro
aggregation of microtopic notes, single-topic state == full-roadmap entry,
views_available, the ?view= guard and that a read performs no write.
"""
from __future__ import annotations

import copy
import datetime as dt
import json
from pathlib import Path
from typing import Any

import pytest

from app.study_os import topic_notes, topic_page
from tests.persona_questions import _stub
from tests.persona_questions._stub import SBStub
from tests.study_os.test_syl1_roadmap import (
    C,
    EXAM,
    M,
    M2,
    MI,
    OTHER,
    OUT,
    PHASE,
    _client,
    _cov,
    _nodes,
    _roadmap,
    _seed,
)

FIXTURE = (
    Path(__file__).resolve().parents[1] / "content" / "fixtures" / "topic_note" / "fin-tvm-annuities.json"
)
UNKNOWN = "aaaaaaaa-0000-0000-0000-0000000000ff"
HEAT = {C: 5, MI: 2, M: 1}


def _body(**sections_refs: dict) -> dict:
    body = json.loads(FIXTURE.read_text(encoding="utf-8"))
    for s in body["sections"]:
        if s["key"] in sections_refs:
            s["topic_ref"] = sections_refs[s["key"]]
        for b in s["blocks"]:
            if b["type"] == "figures":
                b["items"][0]["stale_by"] = "2000-01-01"
                fresh = copy.deepcopy(b["items"][0])
                fresh.update(key="fresh-figure", stale_by="2999-01-01")
                b["items"].append(fresh)
    return body


def _card(cid: str, code: str, *, topic: str | None, micro: str | None = None,
          status: str = "verified", active: bool = True, ctype: str = "topic_note",
          body: dict | None = None) -> dict:
    return {
        "id": cid, "card_code": code, "content_type": ctype, "name": f"name {code}",
        "topic_id": topic, "microtopic_id": micro, "reviewer_status": status,
        "is_active": active, "body": body if body is not None else _body(),
        "reviewed_by": "admin-1", "reviewer_notes": "internal",
    }


def _cards() -> list[dict]:
    tagged = _body(perpetuity={"microtopic_id": C}, rates={"topic_id": MI})
    return [
        _card("card-a", "fin-tvm-annuities", topic=M, micro=MI, body=tagged),
        _card("card-b", "aaa-macro-note", topic=M),
        _card("card-pending", "p", topic=M, status="pending"),
        _card("card-rejected", "r", topic=M, status="rejected"),
        _card("card-inactive", "i", topic=M, active=False),
        _card("card-other-type", "o", topic=M, ctype="concept"),
        _card("card-m2", "m2-note", topic=M2),
    ]


@pytest.fixture(autouse=True)
def _heat(monkeypatch):
    calls: list[str] = []

    def fake(_sb, exam_id):
        calls.append(exam_id)
        return dict(HEAT)

    monkeypatch.setattr(topic_page, "verified_pyq_topic_counts_agg", fake)
    return calls


def _sb(**extra: Any) -> SBStub:
    seed = _seed(**{"content_cards": _cards(), **extra})
    return SBStub(seed)


def _get(sb: SBStub, tid: str, query: str = ""):
    return _client(sb).get(f"/api/study/topics/{tid}/note{query}")


def _page(sb: SBStub, tid: str) -> dict:
    res = _get(sb, tid)
    assert res.status_code == 200, res.text
    return res.json()


# ─── gate ───────────────────────────────────────────────────────────────────


def test_unknown_topic_is_404():
    res = _get(_sb(), UNKNOWN)
    assert res.status_code == 404
    assert res.json()["detail"]["reason"] == "topic_not_in_plan_coverage"


@pytest.mark.parametrize("tid", [OUT, OTHER])
def test_topic_outside_the_users_coverage_is_404(tid):
    assert _get(_sb(), tid).status_code == 404


def test_descendant_of_a_covered_topic_is_in_scope():
    body = _page(_sb(), C)
    assert body["topic"]["id"] == C and body["state"]["kind"] == "micro"


def test_no_target_exam_is_404():
    assert _get(_sb(profiles=[{"id": "u-1", "target_exam": None}]), M).status_code == 404


def test_not_planner_ready_is_409():
    res = _get(_sb(exam_topic_coverage=[]), M)
    assert res.status_code == 409


def test_view_other_than_learn_is_422():
    assert _get(_sb(), M, "?view=fix").status_code == 422
    assert _get(_sb(), M, "?view=learn").status_code == 200


# ─── D7 + allowlist ─────────────────────────────────────────────────────────


def test_pending_rejected_inactive_and_other_types_never_returned():
    body = _page(_sb(), M)
    ids = {n["card_id"] for n in body["notes"]}
    assert ids == {"card-a", "card-b"}


def test_note_dto_is_allowlisted():
    body = _page(_sb(), M)
    raw = json.dumps(body)
    for leaked in ("provenance", "source_refs", "question_refs", "revised_at",
                   "reviewer_status", "reviewed_by", "reviewer_notes", "is_active",
                   "PFRDA Finance Guide", "pfrda-fin-tvm-001", "topic_ref"):
        assert leaked not in raw, leaked
    note = body["notes"][0]
    assert tuple(note) == topic_notes.NOTE_FIELDS
    assert all(tuple(s) == topic_notes.SECTION_FIELDS for s in note["sections"])
    assert set(body) == {"exam_id", "topic", "state", "view", "views_available", "notes", "practice"}


def test_figures_carry_server_side_stale_flag():
    note = topic_notes.notes_for_topic(_sb(), [M], {}, dt.date(2026, 12, 12))[0]
    figs = [b for s in note["sections"] for b in s["blocks"] if b["type"] == "figures"][0]
    stale = {i["key"]: i["stale"] for i in figs["items"]}
    assert stale == {"repo-rate": True, "fresh-figure": False}


# ─── N4-g order ─────────────────────────────────────────────────────────────


def test_sections_ordered_by_heat_then_untagged_in_authored_order(_heat):
    body = _page(_sb(), MI)
    note = body["notes"][0]
    assert [s["key"] for s in note["sections"]] == [
        "perpetuity", "rates", "ordinary-annuity", "annuity-due",
    ]
    assert [s["heat"] for s in note["sections"]] == [5, 2, None, None]
    assert _heat == [EXAM]


def test_order_sections_is_stable_for_equal_heat():
    secs = [{"key": "a", "topic_ref": {"topic_id": "x"}}, {"key": "b"},
            {"key": "c", "topic_ref": {"topic_id": "y"}}]
    ordered = topic_notes.order_sections(secs, {"x": 3, "y": 3})
    assert [s["key"] for s, _ in ordered] == ["a", "c", "b"]


def test_tagged_zero_heat_section_sorts_before_untagged():
    secs = [{"key": "u"}, {"key": "z", "topic_ref": {"microtopic_id": "none"}}]
    assert [s["key"] for s, _ in topic_notes.order_sections(secs, {})] == ["z", "u"]


def test_cards_ordered_by_microtopic_heat_then_card_code():
    body = _page(_sb(), M)
    assert [n["card_code"] for n in body["notes"]] == ["fin-tvm-annuities", "aaa-macro-note"]


def test_counts_unavailable_degrades_to_authored_order(monkeypatch):
    monkeypatch.setattr(topic_page, "verified_pyq_topic_counts_agg", lambda *_: None)
    note = _page(_sb(), MI)["notes"][0]
    assert [s["key"] for s in note["sections"]] == [
        "perpetuity", "rates", "ordinary-annuity", "annuity-due",
    ]  # tagged (heat 0) first, authored order within each bucket
    assert [s["heat"] for s in note["sections"]] == [0, 0, None, None]


# ─── macro aggregation ──────────────────────────────────────────────────────


def test_macro_page_aggregates_microtopic_notes():
    body = _page(_sb(), M)
    assert {n["card_id"] for n in body["notes"]} == {"card-a", "card-b"}
    assert [c["id"] for c in body["topic"]["children"]] == [MI]


def test_micro_page_reads_its_own_notes_only():
    body = _page(_sb(), MI)
    assert [n["card_id"] for n in body["notes"]] == ["card-a"]


# ─── state == full roadmap entry ────────────────────────────────────────────


def _evidence() -> dict:
    now = dt.datetime.now(dt.timezone.utc)
    return {
        "user_topic_mastery": [
            {"id": "um-1", "user_id": "u-1", "topic_id": M, "exam_id": EXAM,
             "mastery_score": 81, "updated_at": now.isoformat()},
        ],
        "user_topic_mastery_audit": [
            {"id": f"au-{i}", "user_id": "u-1", "topic_id": M, "attempt_id": f"att-{i}",
             "after_mastery_db": 80, "at": (now - dt.timedelta(days=30 + i)).isoformat()}
            for i in range(3)
        ],
        "study_tasks": [
            {"id": "t-1", "user_id": "u-1", "topic_id": MI, "subject_id": "sub-gs",
             "status": "completed"},
        ],
    }


@pytest.mark.parametrize("tid", [M, MI, C, M2])
def test_single_topic_state_equals_full_roadmap_entry(tid):
    sb = _sb(**_evidence())
    full = _nodes(_roadmap(sb))[tid]
    state = _page(sb, tid)["state"]
    fields = topic_page.MACRO_STATE_FIELDS if state["kind"] == "macro" else topic_page.MICRO_STATE_FIELDS
    assert {k: state[k] for k in fields} == {k: full[k] for k in fields}
    assert state["kind"] == ("macro" if tid in (M, M2) else "micro")


def test_macro_state_reflects_evidence():
    state = _page(_sb(**_evidence()), M)["state"]
    assert state["state"] == "mastered" and state["revise"] is True and state["attempts"] == 3


# ─── views + practice ───────────────────────────────────────────────────────


def test_views_available_empty_without_notes():
    body = _page(_sb(content_cards=[]), M)
    assert body["views_available"] == [] and body["notes"] == []


def test_views_available_learn_with_notes():
    assert _page(_sb(), M)["views_available"] == ["learn"]


def test_practice_is_the_topic_mock_launch_body():
    assert _page(_sb(), C)["practice"] == {
        "kind": "topic_mock",
        "start": {
            "exam_id": EXAM, "exam_phase_id": PHASE, "mode": "topic",
            "section_id": "sec-gs", "topic_ids": [C], "question_count": 10,
        },
    }


def _no_sections() -> dict:
    """Locked coverage whose rows name no section (the live PFRDA state)."""
    rows = []
    for cid, tid in (("c-m", M), ("c-mi", MI), ("c-m2", M2)):
        row = _cov(cid, tid)
        row["section_id"] = None
        rows.append(row)
    return {"exam_topic_coverage": rows}


def _with_heat(monkeypatch, heat: dict) -> None:
    monkeypatch.setattr(topic_page, "verified_pyq_topic_counts_agg", lambda *_: dict(heat))


def test_practice_falls_back_to_pyq_topic_for_a_microtopic(monkeypatch):
    _with_heat(monkeypatch, {MI: 2})
    assert _page(_sb(**_no_sections()), MI)["practice"] == {
        "kind": "pyq_topic",
        "launch": {"mode": "topic", "target_id": MI, "exam_id": EXAM, "limit": 200},
    }


def test_macro_pyq_fallback_aggregates_descendants_as_a_rollup(monkeypatch):
    _with_heat(monkeypatch, {C: 1})  # only a depth-3 concept has a PYQ
    assert _page(_sb(**_no_sections()), M)["practice"] == {
        "kind": "pyq_topic",
        "launch": {"mode": "topic_rollup", "target_id": M, "exam_id": EXAM, "limit": 200},
    }


def test_microtopic_does_not_borrow_descendant_pyqs(monkeypatch):
    # Topic mode practises the target id only, so a microtopic whose PYQs sit on
    # a child concept has nothing to draw from.
    _with_heat(monkeypatch, {C: 1})
    assert _page(_sb(**_no_sections()), MI)["practice"]["kind"] == "none"


def test_practice_none_without_section_or_pyqs(monkeypatch):
    _with_heat(monkeypatch, {})
    for tid in (M, M2, MI):
        assert _page(_sb(**_no_sections()), tid)["practice"] == {
            "kind": "none", "reason": "no_section_mapping",
        }


def test_counts_unavailable_without_section_is_none(monkeypatch):
    monkeypatch.setattr(topic_page, "verified_pyq_topic_counts_agg", lambda *_: None)
    assert _page(_sb(**_no_sections()), M)["practice"]["kind"] == "none"


def test_section_present_wins_over_pyq_fallback(monkeypatch):
    _with_heat(monkeypatch, {M: 9})
    assert _page(_sb(), M)["practice"]["kind"] == "topic_mock"


@pytest.mark.parametrize("tid", [M, MI, C])
def test_practice_never_carries_a_count(monkeypatch, tid):
    _with_heat(monkeypatch, {M: 7, MI: 7, C: 7})
    for seed in ({}, _no_sections()):
        practice = _page(_sb(**seed), tid)["practice"]
        keys = set(practice) | set(practice.get("start") or {}) | set(practice.get("launch") or {})
        assert not keys & {"count", "counts", "questions", "pyq_count", "heat", "available"}
        assert 7 not in [v for v in (practice.get("launch") or {}).values()]


def test_topic_payload_shape():
    topic = _page(_sb(), MI)["topic"]
    assert topic["parent"] == {"id": M, "name": "Puzzles"}
    assert topic["subject"] == {"id": "sub-gs", "name": "Reasoning"}
    assert topic["level"] == "microtopic"


# ─── read-only ──────────────────────────────────────────────────────────────


def test_reading_performs_no_write(monkeypatch):
    def boom(*_a, **_k):
        raise AssertionError("topic page must not write")

    for name in ("insert", "update", "upsert", "delete"):
        monkeypatch.setattr(_stub._Query, name, boom)
    sb = _sb(**_evidence())
    assert _get(sb, M).status_code == 200
    assert _get(sb, MI).status_code == 200


def test_unknown_block_type_passes_through_type_only():
    out = topic_notes._block({"type": "hologram", "secret": "x"}, dt.date(2026, 1, 1))
    assert out == {"type": "hologram"}
