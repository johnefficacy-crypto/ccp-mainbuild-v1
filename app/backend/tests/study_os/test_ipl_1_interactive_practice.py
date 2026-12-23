"""IPL-1 — ``interactive_practice`` runtime mode, presentation mode, leaf resolution.

Covers:
  * registry: the mode is wired for exactly the english, quant and reasoning
    families, with a launch handler;
  * hub inventory per family (snapshot of emitted types; TOPIC-ROUTE-1 switched
    the "Practice" entry on);
  * launch: 422 on a bad ``presentation_mode``; default ``practise``; the value
    and the runtime marker frozen into ``template_snapshot``;
    ``stimulus_set_key`` frozen for a PYQ stimulus row and an authored
    ``stimulus_group`` row, absent otherwise;
  * IPL-p: an authored row (``microtopic_id`` NULL) and a post-270 projected row
    resolve to the same leaf, and a topic launch selects both shapes;
  * regression: a ``topic_pyq`` launch freezes the same record as before.
"""
from __future__ import annotations

import copy
import json

import pytest

from app.api import subject_practice
from app.study_os import pyq_practice as svc
from app.study_os import subject_runtime_policy as srp
from app.study_os.topic_leaf import resolve_leaf_topic_id
from tests.study_os.test_authored_pool_scope import (
    SEBI,
    SUBJ_COST,
    T_COST,
    _authored,
    _db,
    _pyq,
)
from tests.study_os.test_subject_practice_endpoint import (
    _S_ENGLISH,
    _S_QUANT,
    _S_REASONING,
    _T_ENGLISH,
    _T_QUANT,
    _T_REASONING,
    _client,
    _seed,
)
from tests.persona_questions._stub import SBStub

_PARENT = "c0510000-0000-0000-0000-0000000000f0"

# The template keys a topic practice attempt froze before IPL-1. A topic_pyq
# launch must still freeze exactly these.
_PRE_IPL_TEMPLATE_KEYS = {
    "source", "exam_id", "exam_phase_id", "generated", "practice", "practice_mode",
    "practice_target_id", "question_ids", "sections", "interface_mode",
    "allow_switching", "negative_marking", "marks_per_correct", "marks_per_wrong",
    "total_questions", "section_locks_enabled",
}


# ── registry ─────────────────────────────────────────────────────────────────

def test_mode_string_is_byte_stable():
    assert srp.MODE_INTERACTIVE_PRACTICE == "interactive_practice"
    assert srp.is_wired_mode("interactive_practice")
    assert "interactive_practice" in subject_practice._LAUNCH_HANDLERS


def test_mode_is_wired_for_exactly_three_families():
    wired = {
        fam for fam, pol in srp.SUBJECT_RUNTIME_POLICIES.items()
        if srp.MODE_INTERACTIVE_PRACTICE in pol.wired_runtime_modes
    }
    assert wired == {srp.FAMILY_ENGLISH, srp.FAMILY_QUANT, srp.FAMILY_REASONING}
    assert srp.MODE_INTERACTIVE_PRACTICE not in srp.policy_for_family(None).wired_runtime_modes


_FULL_CTX = srp.InventoryContext(
    eng_available=True,
    available_topic_ids=("t-a", "t-b"),
    mastery={"t-a": 40.0},
    error_topics=frozenset({"t-b"}),
)

# Hub inventory per family, for a context where every mode is eligible.
# TOPIC-ROUTE-1 switched the hub on: English, Quant and Reasoning show one
# "Practice" (interactive_practice) entry in place of topic_pyq / timed_practice;
# GA and the generic policy are unchanged. PRACTICE-1 removed the
# "Mock section practice" (mock_section) companion everywhere.
_HUB_SNAPSHOT = {
    srp.FAMILY_ENGLISH: ["english_writing", "error_lab", "interactive_practice"],
    srp.FAMILY_QUANT: ["interactive_practice", "calculation_gym"],
    srp.FAMILY_REASONING: ["interactive_practice"],
    srp.FAMILY_GENERAL_AWARENESS: ["weekly_current_affairs"],
    None: ["english_writing", "error_lab", "topic_pyq"],
}


@pytest.mark.parametrize("family", list(_HUB_SNAPSHOT))
def test_hub_inventory_for_every_family(family):
    entries = srp.policy_for_family(family).inventory_resolver(_FULL_CTX)
    assert [e["type"] for e in entries] == _HUB_SNAPSHOT[family]


def test_emitter_targets_the_weakest_topic():
    entries = srp._MODE_EMITTERS[srp.MODE_INTERACTIVE_PRACTICE](_FULL_CTX)
    assert entries[0]["launch_mode"] == "interactive_practice"
    assert entries[0]["target_topic_id"] == "t-a"


# ── launch endpoint ──────────────────────────────────────────────────────────

def _capture(monkeypatch):
    seen: dict = {}

    def _fake(*a, **k):
        seen.clear()
        seen.update(k)
        return {"outcome": "ready", "attempt_id": "att-ip"}

    monkeypatch.setattr(subject_practice, "start_pyq_practice", _fake)
    return seen


@pytest.mark.parametrize("subject,topic", [
    (_S_ENGLISH, _T_ENGLISH), (_S_QUANT, _T_QUANT), (_S_REASONING, _T_REASONING),
])
def test_launch_defaults_to_practise(monkeypatch, subject, topic):
    seen = _capture(monkeypatch)
    resp = _client(SBStub(_seed())).post(
        f"/api/study/subjects/{subject}/practice/start",
        json={"mode": "interactive_practice", "topic_id": topic},
    )
    assert resp.status_code == 200
    assert resp.json() == {
        "kind": "pyq_practice",
        "route": "/app/study/mocks/attempts/att-ip",
        "attempt_id": "att-ip",
        "presentation_mode": "practise",
    }
    # Same assembly as topic_pyq: topic mode, no server timer, tier flag passed.
    assert seen["mode"] == "topic" and seen["target_id"] == topic
    assert seen["presentation_mode"] == "practise"
    assert seen["seconds_per_question"] is None
    assert seen["include_other_tier"] is False


@pytest.mark.parametrize("pm", ["learn", "practise", "timed"])
def test_launch_forwards_each_presentation_mode(monkeypatch, pm):
    seen = _capture(monkeypatch)
    resp = _client(SBStub(_seed())).post(
        f"/api/study/subjects/{_S_ENGLISH}/practice/start",
        json={"mode": "interactive_practice", "topic_id": _T_ENGLISH,
              "presentation_mode": pm, "include_other_tier": True},
    )
    assert resp.status_code == 200
    assert resp.json()["presentation_mode"] == pm
    assert seen["presentation_mode"] == pm
    # timed only records the value: no countdown is added.
    assert seen["seconds_per_question"] is None
    assert seen["include_other_tier"] is True


@pytest.mark.parametrize("bad", ["Timed", "exam", "", "practice"])
def test_launch_rejects_bad_presentation_mode(monkeypatch, bad):
    seen = _capture(monkeypatch)
    resp = _client(SBStub(_seed())).post(
        f"/api/study/subjects/{_S_ENGLISH}/practice/start",
        json={"mode": "interactive_practice", "topic_id": _T_ENGLISH, "presentation_mode": bad},
    )
    assert resp.status_code == 422
    assert "presentation_mode" in resp.json()["detail"]
    assert seen == {}


def test_launch_rejected_for_ga_family():
    sb = SBStub(_seed())
    resp = _client(sb).post(
        f"/api/study/subjects/{srp.CURRENT_AFFAIRS_VIRTUAL_SUBJECT_ID}/practice/start",
        json={"mode": "interactive_practice"},
    )
    assert resp.status_code == 422


def test_topic_pyq_call_is_unchanged(monkeypatch):
    # topic_pyq never passes presentation_mode, and ignores one in the body.
    seen = _capture(monkeypatch)
    resp = _client(SBStub(_seed())).post(
        f"/api/study/subjects/{_S_QUANT}/practice/start",
        json={"mode": "topic_pyq", "topic_id": _T_QUANT, "presentation_mode": "bogus"},
    )
    assert resp.status_code == 200
    assert "presentation_mode" not in seen
    assert "presentation_mode" not in resp.json()


# ── freeze (real assembly over the in-memory stub) ───────────────────────────

def _projected_split(qid: str, year: int) -> dict:
    """A post-270 projected row: leaf in microtopic_id, parent in topic_id."""
    row = _pyq(qid, SEBI, _PARENT, year)
    row.update(subject_id=SUBJ_COST, microtopic_id=T_COST)
    return row


def _bank() -> tuple[list[dict], list[dict]]:
    bank = [
        _projected_split("p-stim", 2024),
        _projected_split("p-plain", 2023),
        _authored("a-case-1", T_COST, SUBJ_COST, group="CST-CASE"),
        _authored("a-case-2", T_COST, SUBJ_COST, group="CST-CASE"),
        _authored("a-solo", T_COST, SUBJ_COST),
    ]
    stimuli = [
        {"id": "s-p", "mock_question_id": "p-stim", "pyq_stimulus_id": "pst-1",
         "stimulus_type": "passage", "content_text": "Read this.", "language": "en",
         "display_order": 1},
        {"id": "s-a1", "mock_question_id": "a-case-1", "pyq_stimulus_id": None,
         "stimulus_type": "table", "content_text": "| A |", "language": "en",
         "display_order": 1},
        {"id": "s-a2", "mock_question_id": "a-case-2", "pyq_stimulus_id": None,
         "stimulus_type": "table", "content_text": "| A |", "language": "en",
         "display_order": 1},
    ]
    return bank, stimuli


def _launch(presentation_mode=None):
    bank, stimuli = _bank()
    sb = _db(bank, stimuli=stimuli)
    calls: list[dict] = []
    real_rpc = sb.rpc

    def _rpc(name, params=None):
        if name == "start_attempt_from_blueprint":
            calls.append(copy.deepcopy(params))
        return real_rpc(name, params)

    sb.rpc = _rpc  # type: ignore[method-assign]
    kw = {} if presentation_mode is None else {"presentation_mode": presentation_mode}
    res = svc.start_pyq_practice(
        sb, user_id="u1", mode="topic", target_id=T_COST, exam_id=SEBI, **kw,
    )
    assert res["outcome"] == "ready"
    assert len(calls) == 1
    return calls[0]


def test_topic_launch_selects_both_row_shapes():
    params = _launch()
    ids = [r["question_id"] for r in params["p_response_rows"]]
    assert set(ids) == {"p-stim", "p-plain", "a-case-1", "a-case-2", "a-solo"}
    leaves = {resolve_leaf_topic_id(r["question_snapshot"]) for r in params["p_response_rows"]}
    assert leaves == {T_COST}


def test_interactive_freezes_marker_presentation_and_set_keys():
    params = _launch("learn")
    tpl = params["p_template_snapshot"]
    assert tpl["runtime_mode"] == "interactive_practice"
    assert tpl["presentation_mode"] == "learn"
    assert "duration_sec" not in tpl
    # The blueprint carries the same frozen template.
    assert params["p_blueprint"]["template_snapshot"] == tpl
    keys = {r["question_id"]: r["question_snapshot"].get("stimulus_set_key")
            for r in params["p_response_rows"]}
    assert keys == {
        "p-stim": "pyq_stimulus:pst-1",
        "p-plain": None,
        "a-case-1": "stimulus_group:CST-CASE",
        "a-case-2": "stimulus_group:CST-CASE",
        "a-solo": None,
    }
    plain = next(r for r in params["p_response_rows"] if r["question_id"] == "a-solo")
    assert "stimulus_set_key" not in plain["question_snapshot"]


def test_timed_presentation_records_value_only():
    tpl = _launch("timed")["p_template_snapshot"]
    assert tpl["presentation_mode"] == "timed"
    assert "duration_sec" not in tpl


def test_service_rejects_bad_presentation_mode():
    with pytest.raises(svc.PracticeInputError):
        svc.start_pyq_practice(
            _db([]), user_id="u1", mode="topic", target_id=T_COST, exam_id=SEBI,
            presentation_mode="exam",
        )


def test_topic_pyq_freeze_is_byte_identical():
    base = _launch()
    assert set(base["p_template_snapshot"]) == _PRE_IPL_TEMPLATE_KEYS
    for r in base["p_response_rows"]:
        assert "stimulus_set_key" not in r["question_snapshot"]

    interactive = _launch("practise")
    stripped = copy.deepcopy(interactive)
    for k in ("runtime_mode", "presentation_mode"):
        # deepcopy keeps the RPC's aliasing: the blueprint and the attempt share
        # one template dict, so one pop clears both.
        stripped["p_template_snapshot"].pop(k)
        assert k not in stripped["p_blueprint"]["template_snapshot"]
    for r in stripped["p_response_rows"]:
        r["question_snapshot"].pop("stimulus_set_key", None)

    def _canon(p):
        p = copy.deepcopy(p)
        p.pop("p_expires_at")  # wall clock
        return json.dumps(p, sort_keys=True, default=str)

    assert _canon(stripped) == _canon(base)
    # Same seed, two topic_pyq launches: identical frozen payload.
    assert _canon(_launch()) == _canon(base)


# ── IPL-p helper ─────────────────────────────────────────────────────────────

def test_leaf_resolution_shapes():
    authored = {"topic_id": T_COST, "microtopic_id": None}
    projected = {"topic_id": _PARENT, "microtopic_id": T_COST}
    assert resolve_leaf_topic_id(authored) == resolve_leaf_topic_id(projected) == T_COST
    assert resolve_leaf_topic_id({"topic_id": None, "microtopic_id": None}) is None
    assert resolve_leaf_topic_id(None) is None
    assert svc._row_level_id(projected) == T_COST
