"""EWP-SW-2 (SW2-c) — authored sequence records + the QRE-ENG-SW items.

Pins:
  * an authored record built by ``build_authored_record`` validates and freezes,
    re-keyed from ``option_index`` to the frozen bank option ids;
  * a record whose order or correct index disagrees with the frozen MCQ key,
    or whose digest is tampered with, freezes nothing (plain MCQ);
  * PYQ records, their digest and their frozen block are byte-identical to main;
  * ``get_attempt`` withholds ``correct_order``; the check route reveals it;
  * grading follows the MCQ key;
  * a topic launch serves Precise word (plain MCQ) and Combine (sequence) rows
    together; mocks (no ``freeze_interaction``) keep Combine rows plain;
  * every Combine item in ``QRE-ENG-SW.json`` carries a record that validates.
"""
from __future__ import annotations

import copy
import json
from collections import Counter
from pathlib import Path

import pytest

from app.study_os import mock_engine as engine
from app.study_os import pyq_practice as svc
from app.study_os import sequence_order as so
from tests.study_os.test_authored_pool_scope import (
    SEBI,
    SUBJ_COST,
    T_COST,
    _authored,
    _db,
)

CORPUS = Path(__file__).resolve().parents[4] / "workbench" / "corpus" / "qre" / "out" / "QRE-ENG-SW.json"
QUESTIONS = json.loads(CORPUS.read_text(encoding="utf-8"))["questions"]
COMBINE = [q for q in QUESTIONS if so.METADATA_KEY in q["metadata"]]
PRECISE = [q for q in QUESTIONS if so.METADATA_KEY not in q["metadata"]]


def _bank_row(q: dict) -> tuple[dict, list[dict]]:
    """A corpus item as the importer stores it: ``metadata.corpus_id`` + the
    row's own metadata, options at ``option_index`` 0..3 (scripts/reg_corpus_to_import.py)."""
    qid = q["id"]
    correct = next(i for i, o in enumerate(q["options"]) if o["is_correct"])
    row = _authored(qid, T_COST, SUBJ_COST, correct_option_id=f"opt-{qid}-{correct}",
                    question_text=q["stem"], metadata={"corpus_id": qid, **copy.deepcopy(q["metadata"])})
    opts = [{"id": f"opt-{qid}-{i}", "question_id": qid, "option_text": o["text"], "option_index": i,
             "is_correct": o["is_correct"], "display_order": None} for i, o in enumerate(q["options"])]
    return row, opts


def _sb(items: list[dict]):
    rows, opts = zip(*(_bank_row(q) for q in items))
    sb = _db(list(rows))
    sb.db["mock_question_options"] = [o for group in opts for o in group]
    return sb


def _launch(items, presentation_mode="practise"):
    sb = _sb(items)
    res = svc.start_pyq_practice(sb, user_id="u1", mode="topic", target_id=T_COST, exam_id=SEBI,
                                 presentation_mode=presentation_mode)
    assert res["outcome"] == "ready", res
    snaps = {r["question_id"]: r["question_snapshot"]
             for r in sb.db["mock_attempt_responses"] if r["attempt_id"] == res["attempt_id"]}
    return sb, res["attempt_id"], snaps


def _record(q):
    return copy.deepcopy(q["metadata"][so.METADATA_KEY])


def _frozen_options(q):
    return _bank_row(q)[1]


def _correct_id(q):
    return _bank_row(q)[0]["correct_option_id"]


CMB = COMBINE[0]
PW = PRECISE[0]


# ── the authored record ──────────────────────────────────────────────────────

def test_authored_record_validates_and_freezes_rekeyed_to_bank_option_ids():
    rec = _record(CMB)
    assert so.validate_authored_record(rec, CMB["id"])
    frozen = so.freeze_authored_sequence(rec, corpus_id=CMB["id"], options=_frozen_options(CMB),
                                         correct_option_id=_correct_id(CMB))
    assert frozen is not None
    assert set(frozen["option_orders"]) == {f"opt-{CMB['id']}-{i}" for i in range(4)}
    assert frozen["option_orders"][_correct_id(CMB)] == frozen["correct_order"] == rec["order"]
    assert frozen["lead"] == rec["lead"] and frozen["segments"] == rec["segments"]
    # Each option's order spells that option's sentence from the segments.
    text = {s["label"]: s["text"] for s in rec["segments"]}
    for o in _frozen_options(CMB):
        words = " ".join(text[lb] for lb in frozen["option_orders"][o["id"]]).replace(" ,", ",").replace(" ;", ";")
        assert o["option_text"].lower().rstrip(".") == words.lower()


def test_digest_binds_the_corpus_id():
    assert not so.validate_authored_record(_record(CMB), COMBINE[1]["id"])
    assert not so.validate_authored_record(_record(CMB), None)


def test_builder_refuses_a_record_that_would_not_validate():
    rec = _record(CMB)
    with pytest.raises(ValueError):
        so.build_authored_record(corpus_id=CMB["id"], segments=rec["segments"], order=rec["order"],
                                 option_orders=rec["option_orders"],
                                 correct_option_index=(rec["correct_option_index"] + 1) % 4,
                                 accepted_orders=rec["accepted_orders"])


# ── fail to plain MCQ ────────────────────────────────────────────────────────

def _resign(rec, corpus_id):
    rec["digest"] = so.authored_record_digest(rec, corpus_id)
    return rec


def test_order_disagreeing_with_the_frozen_key_is_plain_mcq():
    rec = _record(CMB)
    wrong = next(i for i in range(4) if i != rec["correct_option_index"])
    # A self-consistent, correctly signed record that names another option than the bank key.
    moved = _resign({**rec, "correct_option_index": wrong, "order": rec["option_orders"][str(wrong)],
                     "accepted_orders": [rec["option_orders"][str(wrong)]]}, CMB["id"])
    assert so.validate_authored_record(moved, CMB["id"])
    assert so.freeze_authored_sequence(moved, corpus_id=CMB["id"], options=_frozen_options(CMB),
                                       correct_option_id=_correct_id(CMB)) is None
    # The record's own order disagreeing with its correct option is refused outright.
    inconsistent = _resign({**rec, "order": rec["option_orders"][str(wrong)]}, CMB["id"])
    assert not so.validate_authored_record(inconsistent, CMB["id"])


def test_launch_freezes_the_key_mismatch_as_plain_mcq():
    q = copy.deepcopy(CMB)
    rec = q["metadata"][so.METADATA_KEY]
    wrong = next(i for i in range(4) if i != rec["correct_option_index"])
    q["metadata"][so.METADATA_KEY] = _resign(
        {**rec, "correct_option_index": wrong, "order": rec["option_orders"][str(wrong)]}, q["id"])
    _, _, snaps = _launch([q])
    assert snaps[q["id"]]["sequence"] is None
    assert snaps[q["id"]]["correct_option_id"] == _correct_id(CMB)


@pytest.mark.parametrize("tamper", [
    lambda r: r["segments"][0].update(text=r["segments"][0]["text"] + " today"),
    lambda r: r.update(digest="sha256:" + "0" * 64),
    lambda r: r.update(lead="Arrange these."),
    lambda r: r["option_orders"].update({"0": list(reversed(r["option_orders"]["0"]))}),
    lambda r: r.update(verified=False),
    lambda r: r.update(correct_option_index=True),
    lambda r: r["option_orders"].update({"7": r["option_orders"].pop("3")}),
])
def test_tampered_record_is_plain_mcq(tamper):
    rec = _record(CMB)
    tamper(rec)
    assert not so.validate_authored_record(rec, CMB["id"])
    assert so.freeze_authored_sequence(rec, corpus_id=CMB["id"], options=_frozen_options(CMB),
                                       correct_option_id=_correct_id(CMB)) is None


def test_unmapped_option_index_is_plain_mcq():
    opts = _frozen_options(CMB)
    opts[2] = {**opts[2], "option_index": 9}
    assert so.freeze_authored_sequence(_record(CMB), corpus_id=CMB["id"], options=opts,
                                       correct_option_id=_correct_id(CMB)) is None


def test_records_never_cross_validate():
    rec = _record(CMB)
    assert not so.validate_record(rec, CMB["id"])  # authored record as a PYQ record
    pyq = _pyq_record()
    assert not so.validate_authored_record(pyq, "pyq-q-1")  # PYQ record as an authored one


# ── PYQ records stay byte-identical ──────────────────────────────────────────

PYQ_SEGMENTS = [{"label": "P", "text": "the river rose"}, {"label": "Q", "text": "after three days of rain"},
                {"label": "R", "text": "and the bridge closed"}]
PYQ_OPTION_ORDERS = {"pyq-a": ["P", "Q", "R"], "pyq-b": ["Q", "P", "R"], "pyq-c": ["R", "Q", "P"], "pyq-d": ["P", "R", "Q"]}
# Computed by origin/main (1f9b471) before EWP-SW-2.
PYQ_GOLDEN_DIGEST = "sha256:eab70b8a5faa4666fcad77188f897a19c54b82f211c96aeb82e3f69d2d89931e"
PYQ_GOLDEN_FROZEN = (
    '{"correct_order": ["P", "Q", "R"], "lead": "Lead.", "option_orders": {"b-a": ["P", "Q", "R"], '
    '"b-b": ["Q", "P", "R"], "b-c": ["R", "Q", "P"], "b-d": ["P", "R", "Q"]}, "segments": '
    '[{"label": "P", "text": "the river rose"}, {"label": "Q", "text": "after three days of rain"}, '
    '{"label": "R", "text": "and the bridge closed"}], "tail": ""}'
)


def _pyq_record():
    return {"version": 1, "verified": True, "segments": PYQ_SEGMENTS, "order": ["P", "Q", "R"], "lead": "Lead.",
            "tail": "", "option_orders": PYQ_OPTION_ORDERS, "correct_pyq_option_id": "pyq-a",
            "digest": PYQ_GOLDEN_DIGEST}


def test_pyq_digest_and_frozen_block_are_byte_identical_to_main():
    assert so.sequence_digest(pyq_question_id="pyq-q-1", order=["P", "Q", "R"], segments=PYQ_SEGMENTS,
                              lead="Lead.", tail="", option_orders=PYQ_OPTION_ORDERS,
                              correct_pyq_option_id="pyq-a") == PYQ_GOLDEN_DIGEST
    opts = [{"id": f"b-{k}", "pyq_option_id": f"pyq-{k}", "option_index": i} for i, k in enumerate("abcd")]
    frozen = so.freeze_sequence(_pyq_record(), pyq_question_id="pyq-q-1", options=opts, correct_option_id="b-a")
    assert json.dumps(frozen, sort_keys=True) == PYQ_GOLDEN_FROZEN


def test_projected_pyq_never_reads_a_bank_correct_order():
    """A PYQ row carrying metadata.correct_order is not an authored row: only
    pyq_questions.metadata.correct_order (the reviewed record) can freeze it."""
    assert so.authored_record_of({"pyq_question_id": "x", "metadata": {"correct_order": _record(CMB)}}) == (None, None)


# ── serve, check, grade ──────────────────────────────────────────────────────

def test_topic_launch_serves_both_kinds():
    _sb, _aid, snaps = _launch([PW, CMB])
    assert set(snaps) == {PW["id"], CMB["id"]}
    assert all(s["question_type"] == "mcq" and len(s["options"]) == 4 for s in snaps.values())
    assert snaps[PW["id"]]["sequence"] is None
    assert snaps[CMB["id"]]["sequence"]["correct_order"] == _record(CMB)["order"]


def test_variant_families_interleave_combine_siblings():
    """VARIANT-SEL-1: every family's first member is served before any second member."""
    fam = Counter(q["metadata"]["variant_family"] for q in COMBINE)
    family, _ = fam.most_common(1)[0]
    siblings = sorted((q for q in COMBINE if q["metadata"]["variant_family"] == family), key=lambda q: q["id"])[:2]
    others = [q for q in COMBINE if q["metadata"]["variant_family"] != family][:2]
    sb, aid, _ = _launch(siblings + others)
    attempt = next(a for a in sb.db["mock_attempts"] if a["id"] == aid)
    order = attempt["template_snapshot"]["question_ids"]
    assert order.index(siblings[1]["id"]) > max(order.index(q["id"]) for q in [siblings[0], *others])


def test_get_attempt_withholds_the_order_and_check_reveals_it():
    sb, aid, _ = _launch([PW, CMB])
    out = engine.get_attempt(sb, "u1", aid)
    by = {q["question_id"]: q for q in out["questions"]}
    seq = by[CMB["id"]]["sequence"]
    assert seq["segments"] == _record(CMB)["segments"] and len(seq["option_orders"]) == 4
    assert "correct_order" not in seq and by[PW["id"]]["sequence"] is None
    assert "correct_order" not in json.dumps(out) and "correct_option_index" not in json.dumps(out)
    assert "digest" not in json.dumps(out)

    key = _correct_id(CMB)
    engine.save_answer(sb, "u1", aid, CMB["id"], key, False, 1, 5)
    checked = engine.check_answer(sb, "u1", aid, CMB["id"])
    assert checked["correct_order"] == _record(CMB)["order"]
    assert checked["is_correct"] is True
    # The check revealed nothing new in the attempt read.
    assert "correct_order" not in json.dumps(engine.get_attempt(sb, "u1", aid))


def test_check_without_answer_reveals_nothing():
    sb, aid, _ = _launch([CMB])
    with pytest.raises(engine.CheckNotAllowedError):
        engine.check_answer(sb, "u1", aid, CMB["id"])


def test_grading_follows_the_mcq_key():
    q2 = COMBINE[1]
    sb, aid, _ = _launch([CMB, q2, PW], presentation_mode=None)
    wrong = next(o["id"] for o in _frozen_options(q2) if o["id"] != _correct_id(q2))
    engine.save_answer(sb, "u1", aid, CMB["id"], _correct_id(CMB), False, 1, 5)
    engine.save_answer(sb, "u1", aid, q2["id"], wrong, False, 1, 5)
    engine.save_answer(sb, "u1", aid, PW["id"], _correct_id(PW), False, 1, 5)
    engine.submit_attempt(sb, "u1", aid)
    by = {q["question_id"]: q for q in engine.get_review(sb, "u1", aid)["questions"]}
    assert by[CMB["id"]]["is_correct"] is True
    assert by[q2["id"]]["is_correct"] is False
    assert by[PW["id"]]["is_correct"] is True
    assert by[CMB["id"]]["question_snapshot"]["sequence"]["correct_order"] == _record(CMB)["order"]


def test_mock_snapshot_keeps_authored_combine_plain():
    row, opts = _bank_row(CMB)
    row["options"] = opts
    assert engine._question_snapshot(row, marks_per_correct=1, marks_per_wrong=0)["sequence"] is None
    assert engine._question_snapshot(row, marks_per_correct=1, marks_per_wrong=0,
                                     freeze_interaction=True)["sequence"] is not None


# ── the corpus ───────────────────────────────────────────────────────────────

def test_every_combine_record_validates_and_precise_word_has_none():
    assert len(COMBINE) == 80 and len(PRECISE) == 120
    for q in COMBINE:
        rec = q["metadata"][so.METADATA_KEY]
        assert so.validate_authored_record(rec, q["id"]), q["id"]
        correct = next(i for i, o in enumerate(q["options"]) if o["is_correct"])
        assert rec["correct_option_index"] == correct, q["id"]
        assert 3 <= len(rec["segments"]) <= 5, q["id"]
        assert q["metadata"]["variant_family"].startswith("SW-CMB-"), q["id"]
    for q in PRECISE:
        assert q["metadata"]["variant_family"] == q["id"]
        assert q["stem"].count("**") == 2 and q["explanation"]["formula_used"], q["id"]


def test_counts_per_microtopic_and_band():
    by = Counter((q["microtopic_name"], q["metadata"]["band"]) for q in QUESTIONS)
    for name in ("Single-word contextual fit", "Formal and business register"):
        assert [by[(name, b)] for b in (1, 2, 3)] == [20, 20, 20]
    for name in ("Connector-based completion", "Correlative conjunctions and parallelism"):
        assert [by[(name, b)] for b in (1, 2, 3)] == [16, 16, 8]
    assert all((q["metadata"].get("stretch") is True) == (q["metadata"]["band"] == 3) for q in QUESTIONS)


def test_answer_positions_are_balanced():
    for group in (PRECISE, COMBINE):
        pos = Counter(q["correct_label"] for q in group)
        assert max(pos.values()) <= 0.30 * len(group), dict(pos)
