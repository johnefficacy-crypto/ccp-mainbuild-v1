"""TOPIC-ROUTE-1 — topic page ``practice`` is interactive practice or nothing.

Pins: a practicable leaf launches ``topic`` mode, a practicable macro
``topic_rollup`` (the PYQ Explorer's rule); an authored-only topic counts; a
topic with nothing practicable, or a failed readiness read, is ``none``; the
payload never carries a count; one readiness call per page, cached across
pages; and the page never returns ``topic_mock``, even when the coverage row
names a section and phase.
"""
from __future__ import annotations

import pytest

from app.study_os import pyq_practice, topic_page
from app.study_os import subject_runtime_policy as srp
from app.study_os import subjects as subjects_service
from tests.persona_questions._stub import SBStub
from tests.study_os.test_authored_pool_scope import _authored, _opts
from tests.study_os.test_ipl_1_interactive_practice import _capture
from tests.study_os.test_subject_practice_endpoint import (
    _S_ENGLISH,
    _S_QUANT,
    _S_REASONING,
    _T_ENGLISH,
    _T_QUANT,
    _T_REASONING,
    _client,
)
from tests.study_os.test_subject_practice_endpoint import _seed as _practice_seed
from tests.study_os.test_notes_3_topic_page import _page, _sb
from tests.study_os.test_syl1_roadmap import C, EXAM, M, M2, MI, _seed

LAUNCH = {"exam_id": EXAM, "limit": 200}


def _ready(monkeypatch, ready: set[str]) -> dict[str, list]:
    """Stub both readiness helpers; record each call's ids."""
    calls: dict[str, list] = {"topic": [], "rollup": []}

    def plain(_sb, *, exam_id, topic_ids, limit):
        assert (exam_id, limit) == (EXAM, 200)
        calls["topic"].append(list(topic_ids))
        return {t for t in topic_ids if t in ready}

    def rollup(_sb, *, exam_id, parent_ids, limit):
        assert (exam_id, limit) == (EXAM, 200)
        calls["rollup"].append(list(parent_ids))
        return {t for t in parent_ids if t in ready}

    monkeypatch.setattr(topic_page, "practiceable_topic_ids", plain)
    monkeypatch.setattr(topic_page, "practiceable_rollup_topic_ids", rollup)
    return calls


@pytest.mark.parametrize("tid", [MI, C, M2])
def test_practicable_leaf_launches_topic_mode(monkeypatch, tid):
    # MI (microtopic with a child) and C (concept) practise their own id only;
    # M2 is a childless level='topic' row, so it is a leaf too.
    calls = _ready(monkeypatch, {tid})
    assert _page(_sb(), tid)["practice"] == {
        "kind": "pyq_topic", "launch": {"mode": "topic", "target_id": tid, **LAUNCH},
    }
    assert calls == {"topic": [[tid]], "rollup": []}


def test_practicable_macro_launches_topic_rollup(monkeypatch):
    calls = _ready(monkeypatch, {M})
    assert _page(_sb(), M)["practice"] == {
        "kind": "pyq_topic", "launch": {"mode": "topic_rollup", "target_id": M, **LAUNCH},
    }
    assert calls == {"topic": [], "rollup": [[M]]}


@pytest.mark.parametrize("tid", [M, MI, M2])
def test_not_practicable_is_none(monkeypatch, tid):
    _ready(monkeypatch, set())
    assert _page(_sb(), tid)["practice"] == {"kind": "none", "reason": "not_practicable"}


@pytest.mark.parametrize("tid", [M, MI])
def test_readiness_failure_fails_closed_to_none(monkeypatch, tid):
    def boom(*_a, **_k):
        raise RuntimeError("readiness read failed")

    monkeypatch.setattr(topic_page, "practiceable_topic_ids", boom)
    monkeypatch.setattr(topic_page, "practiceable_rollup_topic_ids", boom)
    body = _page(_sb(), tid)
    assert body["practice"] == {"kind": "none", "reason": "not_practicable"}
    assert body["topic"]["id"] == tid  # the page still renders


@pytest.mark.parametrize("tid", [M, MI, C, M2])
def test_never_topic_mock_even_with_a_section_mapping(monkeypatch, tid):
    # The default seed's locked coverage rows name section 'sec-gs' and a phase:
    # exactly the case that used to return topic_mock.
    sb = _sb()
    assert any(r.get("section_id") and r.get("exam_phase_id") for r in sb.db["exam_topic_coverage"])
    for ready in ({tid}, set()):
        _ready(monkeypatch, ready)
        practice = _page(sb, tid)["practice"]
        assert practice["kind"] in ("pyq_topic", "none")
        assert "start" not in practice
    assert not hasattr(topic_page, "topic_mock_start")


@pytest.mark.parametrize("tid", [M, MI, C])
def test_practice_never_carries_a_count(monkeypatch, tid):
    for ready in ({tid}, set()):
        _ready(monkeypatch, ready)
        practice = _page(_sb(), tid)["practice"]
        keys = set(practice) | set(practice.get("launch") or {})
        assert keys <= {"kind", "launch", "reason", "mode", "target_id", "exam_id", "limit"}


# ── real readiness: authored-only, one call per page, cache ──────────────────

SEBI_SLUG = "sebi-grade-a"  # topic-exam key "sebi"


def _authored_only_sb() -> SBStub:
    """The roadmap seed re-keyed to SEBI, with one published authored question on
    MI (and none on M2) and no PYQ anywhere."""
    seed = _seed(content_cards=[])
    seed["exams"] = [{**e, "slug": SEBI_SLUG} for e in seed["exams"]]
    seed["profiles"] = [{**p, "target_exam": SEBI_SLUG} for p in seed["profiles"]]
    for t in seed["topics"]:
        t["metadata"] = {"exams": ["sebi"]}
        t.setdefault("is_active", True)
    row = _authored("auth-mi", MI, "sub-gs")
    seed["mock_question_bank"] = [row]
    seed["mock_question_options"] = _opts("auth-mi")
    seed["pyq_mock_question_projections"] = []
    return SBStub(seed)


def test_authored_only_topic_is_practicable():
    sb = _authored_only_sb()
    assert _page(sb, MI)["practice"] == {
        "kind": "pyq_topic", "launch": {"mode": "topic", "target_id": MI, **LAUNCH},
    }
    # The macro above it rolls the authored row up from its microtopic.
    assert _page(sb, M)["practice"] == {
        "kind": "pyq_topic", "launch": {"mode": "topic_rollup", "target_id": M, **LAUNCH},
    }
    # A sibling with no rows at all offers nothing.
    assert _page(sb, M2)["practice"]["kind"] == "none"


@pytest.mark.parametrize("tid", [MI, M])
def test_one_readiness_call_per_page_and_cached_across_pages(monkeypatch, tid):
    sb = _authored_only_sb()
    calls: list[list[str]] = []
    uncached: list[list[str]] = []
    real_plain = pyq_practice.practiceable_topic_ids
    real_uncached = pyq_practice._practiceable_uncached

    def counting(sb_, **kw):
        calls.append(list(kw["topic_ids"]))
        return real_plain(sb_, **kw)

    def counting_uncached(sb_, **kw):
        uncached.append(list(kw["ids"]))
        return real_uncached(sb_, **kw)

    # practiceable_rollup_topic_ids resolves practiceable_topic_ids in pyq_practice.
    monkeypatch.setattr(pyq_practice, "practiceable_topic_ids", counting)
    monkeypatch.setattr(topic_page, "practiceable_topic_ids", counting)
    monkeypatch.setattr(pyq_practice, "_practiceable_uncached", counting_uncached)

    first = _page(sb, tid)["practice"]
    assert len(calls) == 1 and len(uncached) == 1
    second = _page(sb, tid)["practice"]
    assert second == first and first["kind"] == "pyq_topic"
    assert len(calls) == 2  # one readiness call per page ...
    assert len(uncached) == 1  # ... and the second page is served from the cache


# ── TR-f (GAP-14): one "Practice" hub entry for English, Quant, Reasoning ────

_FAMILY_META = {
    srp.FAMILY_ENGLISH: ("english-language", "verbal"),
    srp.FAMILY_QUANT: ("quantitative-aptitude", "numerical"),
    srp.FAMILY_REASONING: ("general-intelligence-reasoning", "reasoning"),
}
_CTX = srp.InventoryContext(
    eng_available=True, available_topic_ids=("t-b", "t-a"), mastery={"t-a": 10.0, "t-b": 90.0},
)


@pytest.mark.parametrize("family", list(_FAMILY_META))
def test_family_hub_shows_practice_not_the_old_entries(family):
    slug, group = _FAMILY_META[family]
    modes = srp.resolve_subject_modes(slug=slug, subject_group=group, ctx=_CTX)
    labels = [m["label"] for m in modes]
    assert labels.count("Practice") == 1
    assert "Topic PYQ practice" not in labels and "Timed practice" not in labels
    practice = next(m for m in modes if m["label"] == "Practice")
    assert practice == {
        "type": "interactive_practice", "label": "Practice", "target_topic_id": "t-a",
        "route_type": "server_launch", "launch_mode": "interactive_practice",
    }
    # Kept entries. PRACTICE-1: "Mock section practice" is gone.
    assert "Mock section practice" not in labels
    if family == srp.FAMILY_QUANT:
        assert "Calculation Gym" in labels
    if family == srp.FAMILY_ENGLISH:
        assert {"Sentence practice", "Improvement Lab"} <= set(labels)
    # The replaced modes stay launchable for the family (planner, drills fallback).
    wired = srp.SUBJECT_RUNTIME_POLICIES[family].wired_runtime_modes
    assert srp.MODE_TOPIC_PYQ in wired and srp.MODE_INTERACTIVE_PRACTICE in wired


@pytest.mark.parametrize("family", list(_FAMILY_META))
def test_nothing_practicable_shows_no_practice(family):
    slug, group = _FAMILY_META[family]
    modes = srp.resolve_subject_modes(
        slug=slug, subject_group=group, ctx=srp.InventoryContext(eng_available=True),
    )
    assert all(m["type"] != "interactive_practice" for m in modes)
    assert all(m["label"] != "Practice" for m in modes)


def test_generic_policy_is_unchanged():
    modes = srp.resolve_subject_modes(slug="upsc-polity", subject_group="gs", ctx=_CTX)
    assert [(m["type"], m["label"]) for m in modes] == [
        ("english_writing", "Sentence practice"), ("error_lab", "Improvement Lab"),
        ("topic_pyq", "Topic PYQ practice"),
    ]
    ga = srp.resolve_subject_modes(slug="general-awareness", subject_group="general-awareness", ctx=_CTX)
    assert [m["type"] for m in ga] == ["weekly_current_affairs"]


@pytest.mark.parametrize("family,subject,topic", [
    (srp.FAMILY_ENGLISH, _S_ENGLISH, _T_ENGLISH),
    (srp.FAMILY_QUANT, _S_QUANT, _T_QUANT),
    (srp.FAMILY_REASONING, _S_REASONING, _T_REASONING),
])
def test_practice_entry_launches_interactive_practice(monkeypatch, family, subject, topic):
    slug, group = _FAMILY_META[family]
    entry = next(
        m for m in srp.resolve_subject_modes(
            slug=slug, subject_group=group,
            ctx=srp.InventoryContext(available_topic_ids=(topic,)),
        ) if m["label"] == "Practice"
    )
    seen = _capture(monkeypatch)
    # Exactly what Subjects.jsx posts for a server_launch entry: no presentation_mode.
    resp = _client(SBStub(_practice_seed())).post(
        f"/api/study/subjects/{subject}/practice/start",
        json={"mode": entry["launch_mode"], "topic_id": entry["target_topic_id"]},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["presentation_mode"] == "practise"
    assert seen["presentation_mode"] == "practise" and seen["target_id"] == topic


def test_authored_only_subject_still_shows_practice():
    # Subject inventory comes from practiceable_topic_ids, so a subject whose only
    # rows are published authored questions still gets the hub entry.
    sb = _authored_only_sb()
    for s in sb.db["subjects"]:
        s.update(slug="general-intelligence-reasoning", subject_group="reasoning")
    items = subjects_service.list_subjects(sb, "u-1")
    card = next(it for it in items if it["subject_id"] == "sub-gs")
    modes = card["practice"]["modes"]
    practice = [m for m in modes if m["label"] == "Practice"]
    assert len(practice) == 1 and practice[0]["launch_mode"] == "interactive_practice"
    assert practice[0]["target_topic_id"] == MI
    assert not {"topic_pyq", "timed_practice"} & {m["type"] for m in modes}
