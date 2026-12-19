"""IPL-3 — backend reads for the shared practice shell.

Covers:
  * ``get_attempt`` exposes ``presentation_mode`` (attempt level) and
    ``stimulus_set_key`` + ``checked`` (per question) from the frozen record,
    and still withholds every answer key;
  * a ``topic_pyq`` attempt exposes neither (no Check, no grouping);
  * PYQ set contiguity in topic order (IPL-c): rows sharing a stimulus are
    adjacent; a pool with no shared stimulus orders byte-identically to the
    pre-IPL-3 key; ungrouped rows keep their relative order.
"""
from __future__ import annotations

import json

import pytest

from app.study_os import mock_engine as engine
from app.study_os import pyq_practice as svc
from tests.study_os.test_authored_pool_scope import SEBI, SUBJ_COST, T_COST, _authored, _db, _pyq

_PARENT = "c0510000-0000-0000-0000-0000000000f0"


def _projected(qid: str, year: int) -> dict:
    row = _pyq(qid, SEBI, _PARENT, year)
    row.update(subject_id=SUBJ_COST, microtopic_id=T_COST)
    return row


def _stim(qid: str, sid: str | None, order: int = 1) -> dict:
    return {
        "id": f"s-{qid}-{order}", "mock_question_id": qid, "pyq_stimulus_id": sid,
        "stimulus_type": "passage", "content_text": f"Passage {sid or qid}.",
        "language": "en", "display_order": order,
    }


def _old_key(r: dict) -> tuple:
    """The pre-IPL-3 ``_topic_order_key``, verbatim."""
    if r.get("pyq_question_id"):
        return (0, -(r.get("pyq_year") or 0), "", str(r.get("id")))
    meta = r.get("metadata") if isinstance(r.get("metadata"), dict) else {}
    group = meta.get("stimulus_group")
    return (1, 0, str(group) if group else str(r.get("id")), str(r.get("id")))


# ── get_attempt ──────────────────────────────────────────────────────────────

def _launch(presentation_mode=None, mode_kw=True):
    bank = [
        _projected("p-1", 2024), _projected("p-2", 2024), _projected("p-3", 2023),
        _authored("a-case-1", T_COST, SUBJ_COST, group="CASE"),
        _authored("a-case-2", T_COST, SUBJ_COST, group="CASE"),
        _authored("a-solo", T_COST, SUBJ_COST),
    ]
    stimuli = [_stim("p-1", "pst-A"), _stim("p-2", "pst-A"), _stim("a-case-1", None), _stim("a-case-2", None)]
    sb = _db(bank, stimuli=stimuli)
    kw = {"presentation_mode": presentation_mode} if presentation_mode else {}
    res = svc.start_pyq_practice(sb, user_id="u1", mode="topic", target_id=T_COST, exam_id=SEBI, **kw)
    assert res["outcome"] == "ready"
    return sb, res["attempt_id"]


@pytest.mark.parametrize("pm", ["learn", "practise", "timed"])
def test_get_attempt_exposes_presentation_mode_and_set_keys(pm):
    sb, aid = _launch(pm)
    out = engine.get_attempt(sb, "u1", aid)
    assert out["presentation_mode"] == pm
    keys = {q["question_id"]: q["stimulus_set_key"] for q in out["questions"]}
    assert keys == {
        "p-1": "pyq_stimulus:pst-A",
        "p-2": "pyq_stimulus:pst-A",
        "p-3": None,
        "a-case-1": "stimulus_group:CASE",
        "a-case-2": "stimulus_group:CASE",
        "a-solo": None,
    }
    assert all(q["checked"] is False for q in out["questions"])


def test_get_attempt_checked_flag_follows_a_check():
    sb, aid = _launch("practise")
    opt = "opt-p-1-2"
    engine.save_answer(sb, "u1", aid, "p-1", opt, False, 1, 5)
    engine.check_answer(sb, "u1", aid, "p-1")
    flags = {q["question_id"]: q["checked"] for q in engine.get_attempt(sb, "u1", aid)["questions"]}
    assert flags["p-1"] is True
    assert sum(flags.values()) == 1


def test_get_attempt_still_withholds_every_key():
    sb, aid = _launch("learn")
    engine.save_answer(sb, "u1", aid, "p-1", "opt-p-1-1", False, 1, 5)
    engine.check_answer(sb, "u1", aid, "p-1")
    blob = json.dumps(engine.get_attempt(sb, "u1", aid))
    for leak in ("correct_option_id", "correct_order", "is_correct", "explanation",
                 "numeric_answer_spec", "checked_at", '"tolerance"', "is_correct"):
        assert leak not in blob, leak


def test_topic_pyq_attempt_has_no_presentation_mode_or_set_keys():
    sb, aid = _launch(None)
    out = engine.get_attempt(sb, "u1", aid)
    assert out["presentation_mode"] is None
    assert all(q["stimulus_set_key"] is None for q in out["questions"])


# ── PYQ set contiguity ───────────────────────────────────────────────────────

def _pool_ids(bank, stimuli):
    sb = _db(bank, stimuli=stimuli)
    rows = svc.select_practice_rows(sb, mode="topic", exam_id=SEBI, target_id=T_COST, limit=100)
    return [r["id"] for r in rows]


def test_shared_stimulus_pyq_rows_are_adjacent():
    # Same year; ids interleave the set with ungrouped rows.
    bank = [_projected(q, 2024) for q in ("q-a", "q-b", "q-c", "q-d", "q-e")]
    bank.append(_projected("q-z", 2022))
    stimuli = [_stim("q-a", "pst-1"), _stim("q-c", "pst-1"), _stim("q-e", "pst-1"), _stim("q-d", "pst-solo")]
    ids = _pool_ids(bank, stimuli)
    assert ids == ["q-a", "q-c", "q-e", "q-b", "q-d", "q-z"]
    # Ungrouped rows keep their pre-IPL-3 relative order.
    old = [r["id"] for r in sorted(bank, key=_old_key)]
    assert [i for i in ids if i in {"q-b", "q-d", "q-z"}] == [i for i in old if i in {"q-b", "q-d", "q-z"}]


def test_set_anchors_at_its_newest_year_and_lowest_id():
    bank = [_projected("q-1", 2021), _projected("q-2", 2024), _projected("q-3", 2023), _projected("q-4", 2021)]
    stimuli = [_stim("q-1", "pst-x"), _stim("q-4", "pst-x")]
    assert _pool_ids(bank, stimuli) == ["q-2", "q-3", "q-1", "q-4"]


def test_first_stimulus_in_display_order_decides_the_set():
    bank = [_projected(q, 2024) for q in ("q-a", "q-b", "q-c")]
    stimuli = [
        _stim("q-a", "pst-2", order=2), _stim("q-a", "pst-1", order=1),
        _stim("q-b", "pst-2"), _stim("q-c", "pst-1"),
    ]
    # q-a's set is pst-1 (display_order 1) → joins q-c; q-b's pst-2 is alone.
    assert _pool_ids(bank, stimuli) == ["q-a", "q-c", "q-b"]


@pytest.mark.parametrize("stimuli", [
    [],                                                            # no stimuli at all
    [_stim("q-b", "pst-1"), _stim("q-d", "pst-2")],                # singletons only
    [_stim("q-a", None), _stim("q-c", None)],                      # no lineage id
])
def test_pool_without_shared_stimuli_orders_byte_identically(stimuli):
    bank = [_projected(q, y) for q, y in (("q-a", 2024), ("q-b", 2023), ("q-c", 2024), ("q-d", 2023))]
    bank += [_authored("a-1", T_COST, SUBJ_COST), _authored("a-0", T_COST, SUBJ_COST, group="G")]
    old = [r["id"] for r in sorted(bank, key=_old_key)]
    assert _pool_ids(bank, stimuli) == old


def test_authored_order_unchanged_by_pyq_sets():
    bank = [_projected("q-a", 2024), _projected("q-b", 2024),
            _authored("a-2", T_COST, SUBJ_COST, group="G"), _authored("a-1", T_COST, SUBJ_COST),
            _authored("a-3", T_COST, SUBJ_COST, group="G")]
    ids = _pool_ids(bank, [_stim("q-a", "pst-1"), _stim("q-b", "pst-1")])
    old = [r["id"] for r in sorted(bank, key=_old_key)]
    assert [i for i in ids if i.startswith("a-")] == [i for i in old if i.startswith("a-")]


def test_stimulus_read_failure_fails_closed():
    bank = [_projected("q-a", 2024), _projected("q-b", 2024)]
    sb = _db(bank)
    real = sb.table

    def _table(name):
        if name == "mock_question_stimuli":
            raise RuntimeError("down")
        return real(name)

    sb.table = _table  # type: ignore[method-assign]
    with pytest.raises(RuntimeError, match="stimulus sets"):
        svc.select_practice_rows(sb, mode="topic", exam_id=SEBI, target_id=T_COST, limit=10)


def test_launch_freezes_set_contiguously():
    bank = [_projected(q, 2024) for q in ("q-a", "q-b", "q-c")]
    sb = _db(bank, stimuli=[_stim("q-a", "pst-1"), _stim("q-c", "pst-1")])
    res = svc.start_pyq_practice(sb, user_id="u1", mode="topic", target_id=T_COST, exam_id=SEBI,
                                 presentation_mode="practise")
    out = engine.get_attempt(sb, "u1", res["attempt_id"])
    assert [(q["question_id"], q["stimulus_set_key"]) for q in out["questions"]] == [
        ("q-a", "pyq_stimulus:pst-1"), ("q-c", "pyq_stimulus:pst-1"), ("q-b", None),
    ]
