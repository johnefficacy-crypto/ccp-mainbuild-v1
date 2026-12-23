"""PRACTICE-1 L4 — question_count, band and whole-section sets for
``interactive_practice``, and the per-topic availability read.

Pins: omitted fields reproduce today's launch exactly; count caps the set;
band filters authored rows by ``metadata.band`` (PYQ rows carry none); a
whole-section set spreads units across topics without splitting a set; the
readiness probe reports bands from the same cached probe; the availability
read returns no counts; and no hub entry is "Mock section practice".
"""
from __future__ import annotations

import pytest

from app.api import subject_practice
from app.study_os import pyq_practice as svc
from app.study_os import subject_runtime_policy as srp
from app.study_os import subjects as subjects_service
from tests.persona_questions._stub import SBStub
from tests.study_os.test_authored_pool_scope import (
    SEBI,
    SUBJ_CA,
    SUBJ_COST,
    T_CA,
    T_COST,
    _authored,
    _db,
)
from tests.study_os.test_subject_practice_endpoint import (
    _S_ENGLISH,
    _S_QUANT,
    _T_ENGLISH,
    _T_QUANT,
    _client,
    _seed,
)


def _banded(qid: str, topic: str, subject: str, band, **over) -> dict:
    row = _authored(qid, topic, subject, **over)
    if band is not None:
        row["metadata"] = {**row["metadata"], "band": band}
    return row


def _bank() -> list[dict]:
    return [
        _banded("a-f1", T_COST, SUBJ_COST, 1),
        _banded("a-o1", T_COST, SUBJ_COST, 2),
        _banded("a-o2", T_COST, SUBJ_COST, "2"),
        _banded("a-s1", T_COST, SUBJ_COST, 3),
        _banded("a-n1", T_COST, SUBJ_COST, None),
        _banded("c-o1", T_CA, SUBJ_CA, 2),
        _banded("c-o2", T_CA, SUBJ_CA, 2),
        _banded("c-n1", T_CA, SUBJ_CA, None),
    ]


def _ids(rows):
    return sorted(r["id"] for r in rows)


@pytest.fixture(autouse=True)
def _fresh_cache():
    svc.clear_practiceable_cache()
    yield
    svc.clear_practiceable_cache()


# ── selection ────────────────────────────────────────────────────────────────

def test_mixed_band_is_todays_selection():
    sb = _db(_bank())
    mixed = svc.select_practice_rows(sb, mode="topic", exam_id=SEBI, target_id=T_COST, limit=100)
    default = svc.select_practice_rows(
        sb, mode="topic", exam_id=SEBI, target_id=T_COST, limit=100, band=None,
    )
    assert [r["id"] for r in mixed] == [r["id"] for r in default]
    assert _ids(mixed) == ["a-f1", "a-n1", "a-o1", "a-o2", "a-s1"]


@pytest.mark.parametrize("band,expected", [
    ("foundation", ["a-f1"]), ("officer", ["a-o1", "a-o2"]), ("stretch", ["a-s1"]),
])
def test_band_keeps_only_that_bands_rows(band, expected):
    rows = svc.select_practice_rows(
        _db(_bank()), mode="topic", exam_id=SEBI, target_id=T_COST, limit=100, band=band,
    )
    assert _ids(rows) == expected


def test_count_caps_the_set():
    rows = svc.select_practice_rows(_db(_bank()), mode="topic", exam_id=SEBI, target_id=T_COST, limit=2)
    assert len(rows) == 2


def test_band_is_refused_outside_topic_mode_and_when_unknown():
    with pytest.raises(svc.PracticeInputError):
        svc.select_practice_rows(_db([]), mode="paper", exam_id=SEBI, target_id=T_COST, limit=10, band="officer")
    with pytest.raises(svc.PracticeInputError):
        svc.select_practice_rows(_db([]), mode="topic", exam_id=SEBI, target_id=T_COST, limit=10, band="hard")


def test_row_band_ignores_pyq_rows_and_junk():
    assert svc._row_band({"pyq_question_id": "p", "metadata": {"band": 2}}) is None
    assert svc._row_band({"metadata": {"band": "x"}}) is None
    assert svc._row_band({"metadata": {"band": True}}) is None
    assert svc._row_band({"metadata": {"band": 3}}) == "stretch"


def test_section_set_takes_turns_across_topics():
    rows = svc.select_subject_practice_rows(
        _db(_bank()), exam_id=SEBI, topic_ids=[T_CA, T_COST], limit=4,
    )
    assert len(rows) == 4
    topics = [r["topic_id"] for r in rows]
    assert topics == [T_CA, T_COST, T_CA, T_COST]


def test_section_set_with_band_and_unknown_topics():
    rows = svc.select_subject_practice_rows(
        _db(_bank()), exam_id=SEBI, topic_ids=[T_COST, T_CA], limit=40, band="officer",
    )
    assert _ids(rows) == ["a-o1", "a-o2", "c-o1", "c-o2"]
    assert svc.select_subject_practice_rows(_db(_bank()), exam_id=SEBI, topic_ids=[], limit=10) == []


def test_section_set_never_splits_a_case_set():
    bank = [
        _banded(f"g-{i}", T_COST, SUBJ_COST, 2, group="case-1") for i in range(3)
    ] + [_banded("solo", T_CA, SUBJ_CA, 2)]
    rows = svc.select_subject_practice_rows(_db(bank), exam_id=SEBI, topic_ids=[T_COST, T_CA], limit=2)
    # The first unit is served whole even past the cap; the set is never cut.
    assert _ids(rows) == ["g-0", "g-1", "g-2"]


# ── readiness probe: bands ride on the same cached probe ─────────────────────

def test_probe_reports_ready_bands_per_topic():
    sb = _db(_bank())
    bands = svc.practiceable_topic_bands(sb, exam_id=SEBI, topic_ids=[T_COST, T_CA])
    assert bands == {T_COST: ("foundation", "officer", "stretch"), T_CA: ("officer",)}
    assert svc.practiceable_topic_ids(sb, exam_id=SEBI, topic_ids=[T_COST, T_CA]) == {T_COST, T_CA}


def test_unready_band_slice_drops_only_that_band(monkeypatch):
    bank = _bank()
    # A stretch row with no correct option: the stretch slice cannot freeze.
    bank[3]["correct_option_id"] = None
    sb = _db(bank)
    # The mixed slice (limit 1) is the first row in topic order, which is ready.
    first = svc.select_practice_rows(sb, mode="topic", exam_id=SEBI, target_id=T_COST, limit=1)
    assert first[0]["id"] != "a-s1"
    bands = svc.practiceable_topic_bands(sb, exam_id=SEBI, topic_ids=[T_COST], limit=1)
    assert bands == {T_COST: ("foundation", "officer")}


def test_bands_and_topics_share_one_cached_probe(monkeypatch):
    calls = []
    real = svc._practiceable_uncached

    def counting(sb_, **kw):
        calls.append(1)
        return real(sb_, **kw)

    monkeypatch.setattr(svc, "_practiceable_uncached", counting)
    sb = _db(_bank())
    svc.practiceable_topic_ids(sb, exam_id=SEBI, topic_ids=[T_COST, T_CA])
    svc.practiceable_topic_bands(sb, exam_id=SEBI, topic_ids=[T_CA, T_COST])
    assert len(calls) == 1


# ── launch endpoint ──────────────────────────────────────────────────────────

def _capture(monkeypatch):
    seen: dict = {}

    def _fake(*a, **k):
        seen.clear()
        seen.update(k)
        return {"outcome": "ready", "attempt_id": "att-p1"}

    monkeypatch.setattr(subject_practice, "start_pyq_practice", _fake)
    return seen


def test_defaults_reproduce_todays_launch(monkeypatch):
    seen = _capture(monkeypatch)
    resp = _client(SBStub(_seed())).post(
        f"/api/study/subjects/{_S_QUANT}/practice/start",
        json={"mode": "interactive_practice", "topic_id": _T_QUANT},
    )
    assert resp.status_code == 200
    assert resp.json() == {
        "kind": "pyq_practice", "route": "/app/study/mocks/attempts/att-p1",
        "attempt_id": "att-p1", "presentation_mode": "practise",
    }
    # Exactly the pre-PRACTICE-1 call: limit 100, no band key at all.
    assert seen == {
        "user_id": "u-1", "mode": "topic", "target_id": _T_QUANT,
        "exam_id": "44444444-4444-4444-4444-444444444444", "limit": 100,
        "seconds_per_question": None, "include_other_tier": False,
        "presentation_mode": "practise",
    }


def test_count_and_band_reach_the_selection(monkeypatch):
    seen = _capture(monkeypatch)
    resp = _client(SBStub(_seed())).post(
        f"/api/study/subjects/{_S_QUANT}/practice/start",
        json={"mode": "interactive_practice", "topic_id": _T_QUANT, "presentation_mode": "timed",
              "question_count": 20, "band": "officer", "scope": "topic"},
    )
    assert resp.status_code == 200
    assert (seen["limit"], seen["band"], seen["presentation_mode"]) == (20, "officer", "timed")


@pytest.mark.parametrize("body", [
    {"mode": "interactive_practice", "topic_id": _T_QUANT, "question_count": 15},
    {"mode": "interactive_practice", "topic_id": _T_QUANT, "band": "hard"},
    {"mode": "interactive_practice", "topic_id": _T_QUANT, "scope": "paper"},
    {"mode": "interactive_practice", "topic_id": _T_QUANT, "scope": "subject"},
    {"mode": "topic_pyq", "topic_id": _T_QUANT, "question_count": 20},
    {"mode": "calculation_gym", "band": "officer"},
])
def test_bad_set_options_are_422(monkeypatch, body):
    _capture(monkeypatch)
    resp = _client(SBStub(_seed())).post(f"/api/study/subjects/{_S_QUANT}/practice/start", json=body)
    assert resp.status_code == 422


def _section_stubs(monkeypatch, *, topics, order):
    calls: dict = {}
    monkeypatch.setattr(
        subject_practice, "subject_practice_availability",
        lambda *a: {"topics": topics, "section": {}, "suggested": order[:3], "order": order},
    )

    def _select(_sb, **kw):
        calls["select"] = kw
        return [{"id": "row-1", "exam_id": kw["exam_id"]}]

    def _start(_sb, **kw):
        calls["start"] = kw
        return {"outcome": "ready", "attempt_id": "att-sec"}

    monkeypatch.setattr(subject_practice, "select_subject_practice_rows", _select)
    monkeypatch.setattr(subject_practice, "start_practice_from_rows", _start)
    return calls


def test_whole_section_set(monkeypatch):
    topics = [
        {"topic_id": "t-a", "practicable": True, "bands": ["officer"], "mastery": 10},
        {"topic_id": "t-b", "practicable": True, "bands": [], "mastery": 50},
    ]
    calls = _section_stubs(monkeypatch, topics=topics, order=["t-a", "t-b"])
    resp = _client(SBStub(_seed())).post(
        f"/api/study/subjects/{_S_QUANT}/practice/start",
        json={"mode": "interactive_practice", "scope": "subject", "presentation_mode": "timed"},
    )
    assert resp.status_code == 200
    assert resp.json()["route"] == "/app/study/mocks/attempts/att-sec"
    assert calls["select"]["topic_ids"] == ["t-a", "t-b"]
    assert calls["select"]["limit"] == 20 and calls["select"]["band"] is None
    assert calls["start"]["practice_mode"] == "subject"
    assert calls["start"]["target_id"] == _S_QUANT
    assert calls["start"]["presentation_mode"] == "timed"

    # A band narrows the topics to those that can serve it.
    resp = _client(SBStub(_seed())).post(
        f"/api/study/subjects/{_S_QUANT}/practice/start",
        json={"mode": "interactive_practice", "scope": "subject", "band": "officer", "question_count": 40},
    )
    assert resp.status_code == 200
    assert calls["select"]["topic_ids"] == ["t-a"] and calls["select"]["limit"] == 40


def test_whole_section_set_with_nothing_ready_is_409(monkeypatch):
    _section_stubs(monkeypatch, topics=[], order=[])
    resp = _client(SBStub(_seed())).post(
        f"/api/study/subjects/{_S_QUANT}/practice/start",
        json={"mode": "interactive_practice", "scope": "subject"},
    )
    assert resp.status_code == 409


# ── availability read ────────────────────────────────────────────────────────

def _availability(monkeypatch, ready, bands):
    calls = []

    def _ready(_sb, *, exam_id, topic_ids):
        calls.append(sorted(topic_ids))
        return set(ready)

    monkeypatch.setattr(subjects_service, "practiceable_topic_ids", _ready)
    monkeypatch.setattr(subjects_service, "practiceable_topic_bands", lambda _sb, **kw: dict(bands))
    return calls


def test_availability_read(monkeypatch):
    calls = _availability(monkeypatch, {_T_QUANT}, {_T_QUANT: ("stretch", "officer")})
    seed = _seed()
    seed["user_topic_mastery"] = [
        {"user_id": "u-1", "topic_id": _T_QUANT, "exam_id": None, "mastery_score": 41.6},
    ]
    resp = _client(SBStub(seed)).get(f"/api/study/subjects/{_S_QUANT}/practice/topics")
    assert resp.status_code == 200
    assert resp.json() == {
        "subject_id": _S_QUANT,
        "topics": [{"topic_id": _T_QUANT, "practicable": True, "bands": ["officer", "stretch"], "mastery": 42}],
        "section": {"practicable": True, "bands": ["officer", "stretch"]},
        "suggested": [_T_QUANT],
    }
    # The probe ran over the exam's whole scoped coverage: the hub's cache key.
    assert len(calls[0]) == 3


def test_availability_for_unpractised_subject_and_unknown_subject(monkeypatch):
    _availability(monkeypatch, set(), {})
    body = _client(SBStub(_seed())).get(f"/api/study/subjects/{_S_ENGLISH}/practice/topics").json()
    assert body["topics"] == [{"topic_id": _T_ENGLISH, "practicable": False, "bands": [], "mastery": None}]
    assert body["section"] == {"practicable": False, "bands": []}
    assert body["suggested"] == []
    missing = "99999999-9999-9999-9999-999999999999"
    assert _client(SBStub(_seed())).get(f"/api/study/subjects/{missing}/practice/topics").status_code == 404


def test_suggested_is_up_to_three_weakest():
    ids = ["t1", "t2", "t3", "t4"]
    order = srp.weakest_first(ids, {"t1": 80.0, "t2": 10.0, "t4": 30.0}, {"t3"})
    assert order[:3] == ["t2", "t4", "t1"]


def test_no_mock_section_practice_anywhere():
    ctx = srp.InventoryContext(eng_available=True, available_topic_ids=("t",))
    for slug, group in [("english-language", "verbal"), ("quantitative-aptitude", "numerical"),
                        ("general-intelligence-reasoning", "reasoning"), ("upsc-polity", "gs")]:
        modes = srp.resolve_subject_modes(slug=slug, subject_group=group, ctx=ctx)
        assert all(m["type"] != "mock_section" for m in modes)
        assert all(m["label"] != "Mock section practice" for m in modes)
