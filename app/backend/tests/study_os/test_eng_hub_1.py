"""ENG-HUB-1 — multi-topic sets (English group / alias rows) and the English
Daily mix on ``interactive_practice``.

Pins: scope "topics" narrows the PRACTICE-1 multi-topic selection to the
named topics (locked ones only, unpractised ones dropped, weakest first);
scope "daily_mix" is English-only, fixed-recipe, Practise, deterministic per
learner and day; the recipe takes one reading set, up to six weak-topic
questions, then fills the shortfall; units are never split; and the backend's
Reading ids equal the frontend mapping's "reading" group.
"""
from __future__ import annotations

import re
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

from app.api import subject_practice
from app.study_os import english_daily_mix as mix
from app.study_os import pyq_practice as svc
from tests.persona_questions._stub import SBStub
from tests.study_os.test_authored_pool_scope import SEBI, SUBJ_CA, SUBJ_COST, T_CA, T_COST, _authored, _db
from tests.study_os.test_subject_practice_endpoint import _S_ENGLISH, _S_QUANT, _client, _seed

R1, R2 = mix.READING_TOPIC_IDS[0], mix.READING_TOPIC_IDS[1]


@pytest.fixture(autouse=True)
def _fresh_cache():
    svc.clear_practiceable_cache()
    yield
    svc.clear_practiceable_cache()


# ── recipe (pure) ────────────────────────────────────────────────────────────

def _row(rid):
    return {"id": rid}


def _units(spec):
    """{topic: [n, n, ...]} → {topic: [[rows], ...]}, a unit of n rows each."""
    out = {}
    for tid, sizes in spec.items():
        out[tid] = [[_row(f"{tid}:{i}:{j}") for j in range(n)] for i, n in enumerate(sizes)]
    return out


def _loader(spec, calls=None):
    def load(ids):
        if calls is not None:
            calls.append(list(ids))
        return {t: [list(u) for u in us] for t, us in _units(spec).items() if t in ids}
    return load


ORDER = ["w1", "w2", "w3", "f1", "f2", R1]
FULL = {
    "w1": [1] * 5, "w2": [1] * 5, "w3": [1] * 5,
    "f1": [1] * 5, "f2": [1] * 5, R1: [4, 1, 1],
}


def _topic(rid):
    return rid["id"].split(":")[0]


def test_recipe_slices_and_size():
    calls = []
    out = mix.build_daily_mix(order=ORDER, load_units=_loader(FULL, calls), seed=7)
    rows = out["rows"]
    assert len(rows) == 10
    assert out["slices"] == {"rc": 4, "weak": 6, "retry": 0, "fill": 0}
    # The reading set arrives whole, first, from a Reading topic.
    assert {_topic(r) for r in rows[:4]} == {R1}
    assert len({r["id"].rsplit(":", 1)[0] for r in rows[:4]}) == 1
    # Weak slice: only the three weakest topics, two each (round robin).
    weak = [_topic(r) for r in rows[4:]]
    assert sorted(weak) == ["w1", "w1", "w2", "w2", "w3", "w3"]
    # One pool read for every topic.
    assert calls == [ORDER]


def test_recipe_is_deterministic_per_seed_and_varies_by_day():
    a = mix.build_daily_mix(order=ORDER, load_units=_loader(FULL), seed=11)
    b = mix.build_daily_mix(order=ORDER, load_units=_loader(FULL), seed=11)
    assert [r["id"] for r in a["rows"]] == [r["id"] for r in b["rows"]]
    seeds = {mix.daily_seed("u-1", date(2026, 12, d)) for d in range(1, 8)}
    picks = {
        tuple(r["id"] for r in mix.build_daily_mix(order=ORDER, load_units=_loader(FULL), seed=s)["rows"])
        for s in seeds
    }
    assert len(picks) > 1
    assert mix.daily_seed("u-1", date(2026, 12, 24)) == mix.daily_seed("u-1", date(2026, 12, 24))
    assert mix.daily_seed("u-1", date(2026, 12, 24)) != mix.daily_seed("u-2", date(2026, 12, 24))


def test_learner_day_is_ist():
    # 20:00 UTC on the 24th is already the 25th in India.
    assert mix.learner_day(datetime(2026, 12, 24, 20, 0, tzinfo=timezone.utc)) == date(2026, 12, 25)


def test_shortfall_fills_from_other_topics_then_weak():
    spec = {"w1": [1], "w2": [1], "w3": [], "f1": [1] * 3}
    out = mix.build_daily_mix(order=["w1", "w2", "w3", "f1"], load_units=_loader(spec), seed=3)
    assert len(out["rows"]) == 5
    assert out["slices"] == {"rc": 0, "weak": 2, "retry": 0, "fill": 3}
    # Weak topics past their budget refill a shortfall.
    spec = {"w1": [1] * 9, "w2": [], "w3": [], "f1": [1]}
    out = mix.build_daily_mix(order=["w1", "w2", "w3", "f1"], load_units=_loader(spec), seed=3)
    assert len(out["rows"]) == 10
    assert out["slices"]["weak"] == 6 and out["slices"]["fill"] == 4


def test_no_reading_set_without_a_multi_question_passage():
    spec = {R1: [1, 1], "w1": [1] * 9}
    out = mix.build_daily_mix(order=["w1", R1], load_units=_loader(spec), seed=5)
    assert out["slices"]["rc"] == 0 and len(out["rows"]) == 10


def test_a_large_reading_set_still_fits_and_weak_shrinks():
    spec = {R1: [7], "w1": [1] * 9}
    out = mix.build_daily_mix(order=["w1", R1], load_units=_loader(spec), seed=5)
    assert out["slices"] == {"rc": 7, "weak": 3, "retry": 0, "fill": 0}
    # A set bigger than the whole mix is never served.
    out = mix.build_daily_mix(order=["w1", R2], load_units=_loader({R2: [11], "w1": [1] * 3}), seed=5)
    assert out["slices"]["rc"] == 0


def test_units_are_never_split():
    spec = {"w1": [3, 3, 3], "f1": [2, 2]}
    out = mix.build_daily_mix(order=["w1", "f1"], load_units=_loader(spec), seed=1)
    by_unit = {}
    for r in out["rows"]:
        by_unit.setdefault(r["id"].rsplit(":", 1)[0], []).append(r)
    for unit, rows in by_unit.items():
        tid, i = unit.split(":")
        assert len(rows) == spec[tid][int(i)]
    assert len(out["rows"]) <= 10


def test_empty_order():
    assert mix.build_daily_mix(order=[], load_units=_loader({}), seed=1)["rows"] == []


def test_reading_ids_match_the_frontend_mapping():
    js = (
        Path(__file__).resolve().parents[3]
        / "frontend/src/features/study/practice-hub/englishTopicGroups.js"
    ).read_text(encoding="utf-8")
    block = re.search(r'id: "reading",.*?topicIds: \[(.*?)\]', js, re.S)
    assert block, "reading group not found in englishTopicGroups.js"
    ids = re.findall(r'"([0-9a-f-]{36})"', block.group(1))
    assert tuple(ids) == mix.READING_TOPIC_IDS


# ── unit queues (one pool read) ──────────────────────────────────────────────

def test_topic_unit_queues_match_the_section_selection():
    bank = [_authored(f"a-{i}", T_COST, SUBJ_COST) for i in range(3)] + [
        _authored(f"c-{i}", T_CA, SUBJ_CA) for i in range(2)
    ]
    sb = _db(bank)
    queues = svc.topic_unit_queues(sb, exam_id=SEBI, topic_ids=[T_CA, T_COST])
    assert list(queues) == [T_CA, T_COST]
    flat = [r["id"] for q in queues.values() for u in q for r in u]
    assert sorted(flat) == ["a-0", "a-1", "a-2", "c-0", "c-1"]
    rows = svc.select_subject_practice_rows(sb, exam_id=SEBI, topic_ids=[T_CA, T_COST], limit=100)
    assert sorted(r["id"] for r in rows) == sorted(flat)
    assert svc.topic_unit_queues(sb, exam_id=SEBI, topic_ids=[]) == {}


# ── launch endpoint ──────────────────────────────────────────────────────────

UA, UB, UC, UX = (
    "aaaaaaaa-0000-0000-0000-00000000000a",
    "aaaaaaaa-0000-0000-0000-00000000000b",
    "aaaaaaaa-0000-0000-0000-00000000000c",
    "aaaaaaaa-0000-0000-0000-0000000000ff",
)


def _stubs(monkeypatch, *, topics, order):
    calls: dict = {}
    monkeypatch.setattr(
        subject_practice, "subject_practice_availability",
        lambda *a: {"topics": topics, "section": {}, "suggested": order[:3], "order": order},
    )

    def _select(_sb, **kw):
        calls["select"] = kw
        return [{"id": "row-1", "exam_id": kw["exam_id"]}]

    def _units(_sb, **kw):
        calls["units"] = kw
        return {t: [[{"id": f"{t}-row", "exam_id": kw["exam_id"]}]] for t in kw["topic_ids"]}

    def _start(_sb, **kw):
        calls["start"] = kw
        return {"outcome": "ready", "attempt_id": "att-x"}

    monkeypatch.setattr(subject_practice, "select_subject_practice_rows", _select)
    monkeypatch.setattr(subject_practice, "topic_unit_queues", _units)
    monkeypatch.setattr(subject_practice, "start_practice_from_rows", _start)
    return calls


def _ids_topics():
    return [
        {"topic_id": UA, "practicable": True, "bands": ["officer"], "mastery": 10},
        {"topic_id": UB, "practicable": True, "bands": [], "mastery": 50},
        {"topic_id": UC, "practicable": False, "bands": [], "mastery": None},
    ]


def test_topics_scope_narrows_to_named_practicable_topics(monkeypatch):
    calls = _stubs(monkeypatch, topics=_ids_topics(), order=[UA, UB])
    resp = _client(SBStub(_seed())).post(
        f"/api/study/subjects/{_S_ENGLISH}/practice/start",
        json={"mode": "interactive_practice", "scope": "topics", "topic_ids": [UB, UC],
              "question_count": 10},
    )
    assert resp.status_code == 200
    assert resp.json()["route"] == "/app/study/mocks/attempts/att-x"
    # UC is locked but not practicable: dropped, as the section set drops it.
    assert calls["select"]["topic_ids"] == [UB]
    assert calls["select"]["limit"] == 10
    assert calls["start"]["practice_mode"] == "topic_set"
    assert calls["start"]["target_id"] == _S_ENGLISH

    # Order follows weakest first, not the request's order.
    resp = _client(SBStub(_seed())).post(
        f"/api/study/subjects/{_S_ENGLISH}/practice/start",
        json={"mode": "interactive_practice", "scope": "topics", "topic_ids": [UB, UA]},
    )
    assert resp.status_code == 200
    assert calls["select"]["topic_ids"] == [UA, UB] and calls["select"]["limit"] == 20


def test_topics_scope_refuses_foreign_ids_and_empty_pools(monkeypatch):
    _stubs(monkeypatch, topics=_ids_topics(), order=[UA, UB])
    resp = _client(SBStub(_seed())).post(
        f"/api/study/subjects/{_S_ENGLISH}/practice/start",
        json={"mode": "interactive_practice", "scope": "topics", "topic_ids": [UA, UX]},
    )
    assert resp.status_code == 422
    resp = _client(SBStub(_seed())).post(
        f"/api/study/subjects/{_S_ENGLISH}/practice/start",
        json={"mode": "interactive_practice", "scope": "topics", "topic_ids": [UC]},
    )
    assert resp.status_code == 409


@pytest.mark.parametrize("body", [
    {"mode": "interactive_practice", "scope": "topics"},
    {"mode": "interactive_practice", "scope": "topics", "topic_ids": []},
    {"mode": "interactive_practice", "scope": "topics", "topic_ids": [UA], "topic_id": UA},
    {"mode": "interactive_practice", "scope": "subject", "topic_ids": [UA]},
    {"mode": "interactive_practice", "topic_id": UA, "topic_ids": [UA]},
    {"mode": "topic_pyq", "topic_id": UA, "topic_ids": [UA]},
    {"mode": "interactive_practice", "scope": "topics", "topic_ids": [UA] * 61},
    {"mode": "interactive_practice", "scope": "daily_mix", "question_count": 10},
    {"mode": "interactive_practice", "scope": "daily_mix", "band": "officer"},
    {"mode": "interactive_practice", "scope": "daily_mix", "topic_id": UA},
])
def test_bad_multi_topic_and_daily_mix_bodies_are_422(monkeypatch, body):
    _stubs(monkeypatch, topics=_ids_topics(), order=[UA, UB])
    resp = _client(SBStub(_seed())).post(f"/api/study/subjects/{_S_ENGLISH}/practice/start", json=body)
    assert resp.status_code == 422


def test_daily_mix_is_english_only(monkeypatch):
    calls = _stubs(monkeypatch, topics=_ids_topics(), order=[UA, UB])
    resp = _client(SBStub(_seed())).post(
        f"/api/study/subjects/{_S_QUANT}/practice/start",
        json={"mode": "interactive_practice", "scope": "daily_mix"},
    )
    assert resp.status_code == 422
    assert "units" not in calls and "start" not in calls


def test_daily_mix_launch(monkeypatch):
    calls = _stubs(monkeypatch, topics=_ids_topics(), order=[UA, UB])
    resp = _client(SBStub(_seed())).post(
        f"/api/study/subjects/{_S_ENGLISH}/practice/start",
        json={"mode": "interactive_practice", "scope": "daily_mix", "presentation_mode": "timed"},
    )
    assert resp.status_code == 200
    body = resp.json()
    # Practise, whatever the client asked; no counts in the response.
    assert body == {
        "kind": "pyq_practice", "route": "/app/study/mocks/attempts/att-x",
        "attempt_id": "att-x", "presentation_mode": "practise",
    }
    assert calls["units"]["topic_ids"] == [UA, UB]
    assert calls["start"]["practice_mode"] == "daily_mix"
    assert calls["start"]["presentation_mode"] == "practise"
    assert [r["id"] for r in calls["start"]["rows"]] in ([f"{UA}-row", f"{UB}-row"], [f"{UB}-row", f"{UA}-row"])


def test_daily_mix_with_nothing_practicable_is_409(monkeypatch):
    _stubs(monkeypatch, topics=[], order=[])
    resp = _client(SBStub(_seed())).post(
        f"/api/study/subjects/{_S_ENGLISH}/practice/start",
        json={"mode": "interactive_practice", "scope": "daily_mix"},
    )
    assert resp.status_code == 409


# ── E5: Answer writing presence (no counts) ──────────────────────────────────

from app.study_os import descriptive as descriptive_service  # noqa: E402


def _corpus(monkeypatch, papers, questions, calls=None):
    def _fake(_sb, exam_id):
        if calls is not None:
            calls.append(exam_id)
        return (papers, questions) if questions is not None else None
    monkeypatch.setattr(descriptive_service, "_exam_corpus", _fake)


def test_english_descriptive_presence(monkeypatch):
    paper = {"id": "p1", "metadata": {"paper_kind": "subject"}}
    _corpus(monkeypatch, [paper], [{"id": "q1", "pyq_paper_id": "p1", "metadata": {"optional_subject": "English"}}])
    assert descriptive_service.has_verified_english_descriptive(None, "e-1") is True
    _corpus(monkeypatch, [paper], [{"id": "q1", "pyq_paper_id": "p1", "metadata": {"optional_subject": "Sociology"}}])
    assert descriptive_service.has_verified_english_descriptive(None, "e-1") is False
    _corpus(monkeypatch, [paper], None)  # unreadable corpus fails closed
    assert descriptive_service.has_verified_english_descriptive(None, "e-1") is False
    assert descriptive_service.has_verified_english_descriptive(None, None) is False


def test_availability_read_carries_answer_writing_for_english_only(monkeypatch):
    monkeypatch.setattr(
        subject_practice, "subject_practice_availability",
        lambda *a: {"topics": [], "section": {"practicable": False, "bands": []}, "suggested": [], "order": []},
    )
    monkeypatch.setattr(subject_practice, "has_verified_english_descriptive", lambda _sb, exam_id: True)
    eng = _client(SBStub(_seed())).get(f"/api/study/subjects/{_S_ENGLISH}/practice/topics")
    assert eng.status_code == 200 and eng.json()["answer_writing"] is True
    quant = _client(SBStub(_seed())).get(f"/api/study/subjects/{_S_QUANT}/practice/topics")
    assert quant.status_code == 200 and "answer_writing" not in quant.json()
