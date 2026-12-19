"""IPL-4 — ``metadata.interaction`` + ``metadata.stretch`` + set-safe cap.

Covers:
  * per-kind validators: valid records pass; out-of-range shapes, cross-check
    mismatches, spans outside the text and unknown kinds are refused;
  * strippers: ``public`` never carries a key; ``get_attempt`` JSON for one item
    of each kind holds no ``error_index`` / ``accept`` / ``reasons`` / ``spans``;
  * ``interaction_reveal`` only in ``check_answer`` and ``get_review``, and the
    private block never leaves inside ``question_snapshot``;
  * fallback: an invalid record freezes nothing and serves a plain MCQ;
  * mocks (generated, PYQ paper replay, default snapshot) freeze no interaction;
  * authored import / CRUD refuse invalid interaction and non-boolean stretch;
    rows without either are byte-identical;
  * ``stretch`` is never serialised;
  * ``_cap_topic_rows`` never splits a PYQ or authored set.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.admin import authored_content as authored
from app.admin.mock_import import _parse_row
from app.study_os import interaction_meta as im
from app.study_os import mock_engine as engine
from app.study_os import pyq_practice as svc
from tests.study_os.test_authored_pool_scope import SEBI, SUBJ_COST, T_COST, _authored, _db, _pyq

_PARENT = "c0510000-0000-0000-0000-0000000000f0"
PASSAGE = "The river rose. Farmers 🌾 moved inland before the rains."
PRIVATE_KEYS = ("error_index", "accept", "reasons", "spans")


def _q(options=None, correct=1, stimuli=None) -> dict:
    """A frozen-shaped question: options "Option 0..3", key on index ``correct``."""
    opts = options or [
        {"id": f"o{i}", "option_text": f"Option {i}", "option_index": i, "pyq_option_id": f"po{i}"}
        for i in range(4)
    ]
    return {
        "options": opts,
        "correct_option_id": opts[correct]["id"] if correct is not None else None,
        "stimuli": stimuli if stimuli is not None else [
            {"id": "st-1", "pyq_stimulus_id": "pst-1", "content_text": PASSAGE, "display_order": 1},
        ],
    }


TOKEN = {"kind": "token_select", "tokens": ["Option 0", "Option 1", "Option 2", "Option 3"], "error_index": 1}
TEXT = {"kind": "text_entry", "accept": ["Option 1", "option one"], "max_len": 20}
REASONS = {"kind": "reasoned_elimination",
           "reasons": {"o0": "too_broad", "po2": "not_supported", "3": "extreme_language"}}
PIN = {"kind": "evidence_pin", "stimulus_id": "pst-1", "spans": [{"start": 0, "end": 15}]}
VALID = {"token_select": TOKEN, "text_entry": TEXT, "reasoned_elimination": REASONS, "evidence_pin": PIN}


# ── validators ───────────────────────────────────────────────────────────────

@pytest.mark.parametrize("kind", sorted(VALID))
def test_each_kind_validates_and_freezes(kind):
    q = _q()
    assert im.validate(VALID[kind]) and im.validate(VALID[kind], q)
    frozen = im.freeze(VALID[kind], q)
    assert frozen and frozen["kind"] == kind


def test_reasoned_elimination_rekeys_every_reference_to_the_option_id():
    assert im.freeze(REASONS, _q())["reasons"] == {"o0": "too_broad", "o2": "not_supported", "o3": "extreme_language"}


def test_evidence_pin_freezes_the_frozen_stimulus_id():
    assert im.freeze(PIN, _q())["stimulus_id"] == "st-1"
    assert im.freeze({**PIN, "stimulus_id": 0}, _q())["stimulus_id"] == "st-1"


@pytest.mark.parametrize("record", [
    None, [], "token_select", {"kind": "drag_board"}, {"kind": None},
    # token_select
    {**TOKEN, "tokens": ["one"]},
    {**TOKEN, "tokens": [f"t{i}" for i in range(13)], "error_index": 0},
    {**TOKEN, "tokens": ["a", " "]},
    {**TOKEN, "error_index": 4},
    {**TOKEN, "error_index": True},
    {k: v for k, v in TOKEN.items() if k != "error_index"},
    {**TOKEN, "hint": "x"},
    # text_entry
    {**TEXT, "accept": []},
    {**TEXT, "accept": [f"w{i}" for i in range(11)]},
    {**TEXT, "max_len": 0},
    {**TEXT, "max_len": 61},
    {**TEXT, "accept": ["much too long for the limit"], "max_len": 5},
    {**TEXT, "accept": ["Same", "same "]},
    # reasoned_elimination
    {**REASONS, "reasons": {}},
    {**REASONS, "reasons": {"o0": "because"}},
    # evidence_pin
    {**PIN, "spans": []},
    {**PIN, "spans": [{"start": 5, "end": 5}]},
    {**PIN, "spans": [{"start": 0, "end": 4}, {"start": 2, "end": 6}]},
    {**PIN, "spans": [{"start": 0, "end": 4, "label": "x"}]},
    {**PIN, "stimulus_id": ""},
])
def test_malformed_records_are_refused(record):
    assert not im.validate(record)
    assert im.freeze(record, _q()) is None


@pytest.mark.parametrize("record, question", [
    # token_select mirrored by text names the wrong segment.
    ({**TOKEN, "error_index": 2}, _q()),
    # "no error" claimed while the key names a segment.
    ({**TOKEN, "error_index": None}, _q()),
    # Positional mirror (labels + "No error"): key is (b), record says (c).
    ({"kind": "token_select", "tokens": ["The boys", "has gone", "home", "today"], "error_index": 2},
     _q(options=[{"id": f"o{i}", "option_text": t, "option_index": i}
                 for i, t in enumerate(["(a)", "(b)", "(c)", "(d)", "No error"])])),
    # reasoned_elimination: a reason for the correct option.
    ({**REASONS, "reasons": {**REASONS["reasons"], "o1": "too_narrow"}}, _q()),
    # ... or a wrong option left without one.
    ({"kind": "reasoned_elimination", "reasons": {"o0": "too_broad", "o2": "not_supported"}}, _q()),
    # ... or a key that names no option.
    ({**REASONS, "reasons": {**REASONS["reasons"], "o9": "too_narrow"}}, _q()),
    # evidence_pin: span past the end of the text (UTF-16: the emoji is 2 units).
    ({**PIN, "spans": [{"start": 0, "end": im.utf16_len(PASSAGE) + 1}]}, _q()),
    # ... or a stimulus the question does not have.
    ({**PIN, "stimulus_id": "pst-9"}, _q()),
    ({**PIN, "stimulus_id": 0}, _q(stimuli=[])),
])
def test_cross_check_mismatch_falls_back_to_mcq(record, question):
    assert im.validate(record)  # well-shaped on its own
    assert not im.validate(record, question)
    assert im.freeze(record, question) is None


def test_token_select_cross_checks_positional_no_error_and_unmirrored_options():
    labels = _q(options=[{"id": f"o{i}", "option_text": t, "option_index": i}
                         for i, t in enumerate(["(a)", "(b)", "(c)", "(d)", "No error"])], correct=4)
    rec = {"kind": "token_select", "tokens": ["The boys", "have gone", "home", "today"], "error_index": None}
    assert im.validate(rec, labels)
    assert not im.validate({**rec, "error_index": 0}, labels)
    # Options that mirror the tokens neither by text nor by count: nothing to check.
    two = _q(options=[{"id": "o0", "option_text": "yes", "option_index": 0},
                      {"id": "o1", "option_text": "no", "option_index": 1}])
    assert im.validate(rec, two)


def test_evidence_pin_end_at_exact_utf16_length_is_inside():
    end = im.utf16_len(PASSAGE)
    assert end == len(PASSAGE) + 1  # the emoji is a surrogate pair
    assert im.validate({**PIN, "spans": [{"start": 0, "end": end}]}, _q())


# ── strippers ────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("kind", sorted(VALID))
def test_public_never_carries_the_key_and_reveal_does(kind):
    frozen = im.freeze(VALID[kind], _q())
    pub = json.dumps(im.public(frozen))
    for k in PRIVATE_KEYS:
        assert f'"{k}"' not in pub, k
    rev = im.reveal(frozen)
    assert rev["kind"] == kind
    keyed = {"token_select": "error_index", "text_entry": "answer",
             "reasoned_elimination": "reasons", "evidence_pin": "spans"}[kind]
    assert keyed in rev


def test_text_entry_reveal_shows_only_the_display_answer():
    rev = im.reveal(im.freeze(TEXT, _q()))
    assert rev == {"kind": "text_entry", "max_len": 20, "answer": "Option 1"}
    assert "option one" not in json.dumps(rev)


def test_reasoned_elimination_public_is_the_vocabulary():
    assert im.public(im.freeze(REASONS, _q())) == {
        "kind": "reasoned_elimination", "vocabulary": list(im.REASON_CODES),
    }


@pytest.mark.parametrize("junk", [None, {}, {"kind": "nope"}, {"kind": "token_select"}, "x"])
def test_public_and_reveal_of_junk_are_none(junk):
    assert im.public(junk) is None and im.reveal(junk) is None


# ── freeze + serve through a real practice launch ────────────────────────────

def _projected(qid: str, year: int) -> dict:
    row = _pyq(qid, SEBI, _PARENT, year)
    row.update(subject_id=SUBJ_COST, microtopic_id=T_COST)
    return row


def _bank_with_interactions(stretch: bool = True) -> tuple[list[dict], list[dict]]:
    """One authored item per kind, plus an invalid record and a plain item.

    The option-id references use the 0-based index (what an author writes)."""
    def item(qid, interaction):
        meta = {"rubric_level": "L3", "interaction": interaction}
        if stretch:
            meta["stretch"] = True
        return _authored(qid, T_COST, SUBJ_COST, metadata=meta)

    bank = [
        item("i-token", TOKEN),
        item("i-text", TEXT),
        item("i-elim", {"kind": "reasoned_elimination",
                           "reasons": {"0": "too_broad", "2": "not_supported", "3": "extreme_language"}}),
        item("i-pin", {"kind": "evidence_pin", "stimulus_id": "0", "spans": [{"start": 4, "end": 9}]}),
        item("i-bad", {**TOKEN, "error_index": 3}),
        _authored("i-plain", T_COST, SUBJ_COST),
    ]
    stimuli = [{"id": "s-pin", "mock_question_id": "i-pin", "pyq_stimulus_id": None,
                "stimulus_type": "passage", "content_text": PASSAGE, "language": "en", "display_order": 1}]
    return bank, stimuli


def _launch(presentation_mode="practise", bank=None, stimuli=None):
    if bank is None:
        bank, stimuli = _bank_with_interactions()
    sb = _db(bank, stimuli=stimuli)
    kw = {"presentation_mode": presentation_mode} if presentation_mode else {}
    res = svc.start_pyq_practice(sb, user_id="u1", mode="topic", target_id=T_COST,
                                 exam_id=SEBI, **kw)
    assert res["outcome"] == "ready", res
    return sb, res["attempt_id"]


def _snapshots(sb, aid):
    return {r["question_id"]: r["question_snapshot"]
            for r in sb.db["mock_attempt_responses"] if r["attempt_id"] == aid}


def test_practice_freezes_valid_records_and_drops_invalid_ones():
    sb, aid = _launch()
    snaps = _snapshots(sb, aid)
    assert {q: s.get("interaction", {}).get("kind") for q, s in snaps.items() if "interaction" in s} == {
        "i-token": "token_select", "i-text": "text_entry",
        "i-elim": "reasoned_elimination", "i-pin": "evidence_pin",
    }
    assert snaps["i-elim"]["interaction"]["reasons"] == {
        "opt-i-elim-0": "too_broad", "opt-i-elim-2": "not_supported", "opt-i-elim-3": "extreme_language",
    }
    assert snaps["i-pin"]["interaction"]["stimulus_id"] == "s-pin"
    assert "interaction" not in snaps["i-bad"] and "interaction" not in snaps["i-plain"]


@pytest.mark.parametrize("pm", [None, "learn", "practise", "timed"])
def test_get_attempt_serves_public_views_and_no_key_or_stretch(pm):
    sb, aid = _launch(pm)
    out = engine.get_attempt(sb, "u1", aid)
    by = {q["question_id"]: q for q in out["questions"]}
    assert by["i-token"]["interaction"] == {"kind": "token_select", "tokens": TOKEN["tokens"]}
    assert by["i-text"]["interaction"] == {"kind": "text_entry", "max_len": 20}
    assert by["i-elim"]["interaction"]["vocabulary"] == list(im.REASON_CODES)
    assert by["i-pin"]["interaction"] == {"kind": "evidence_pin", "stimulus_id": "s-pin"}
    # Fallback: an invalid record and a plain item read exactly as a plain MCQ.
    assert "interaction" not in by["i-bad"] and "interaction" not in by["i-plain"]
    assert set(by["i-bad"]) == set(by["i-plain"])
    blob = json.dumps(out)
    for k in (*(f'"{p}"' for p in PRIVATE_KEYS), '"stretch"', '"interaction_reveal"', "option one"):
        assert k not in blob, k


def test_check_reveals_only_the_checked_items_key_and_never_the_private_block():
    sb, aid = _launch("practise")
    engine.save_answer(sb, "u1", aid, "i-text", "opt-i-text-1", False, 1, 5)
    out = engine.check_answer(sb, "u1", aid, "i-text")
    assert out["interaction_reveal"] == {"kind": "text_entry", "max_len": 20, "answer": "Option 1"}
    assert "interaction" not in out["question_snapshot"]
    blob = json.dumps(out)
    assert "option one" not in blob and '"accept"' not in blob and "stretch" not in blob
    # A plain item's check carries no reveal key at all.
    engine.save_answer(sb, "u1", aid, "i-plain", "opt-i-plain-1", False, 1, 5)
    assert "interaction_reveal" not in engine.check_answer(sb, "u1", aid, "i-plain")
    # The check exposed nothing new in the attempt read.
    assert "interaction_reveal" not in json.dumps(engine.get_attempt(sb, "u1", aid))


def test_review_reveals_each_key_beside_a_stripped_snapshot():
    sb, aid = _launch(None)
    engine.submit_attempt(sb, "u1", aid)
    review = engine.get_review(sb, "u1", aid)
    by = {q["question_id"]: q for q in review["questions"]}
    assert by["i-token"]["interaction_reveal"]["error_index"] == 1
    assert by["i-elim"]["interaction_reveal"]["reasons"]["opt-i-elim-0"] == "too_broad"
    assert by["i-pin"]["interaction_reveal"]["spans"] == [{"start": 4, "end": 9}]
    assert by["i-text"]["interaction_reveal"]["answer"] == "Option 1"
    assert "interaction_reveal" not in by["i-bad"] and "interaction_reveal" not in by["i-plain"]
    assert all("interaction" not in q["question_snapshot"] for q in review["questions"])
    blob = json.dumps(review)
    assert "option one" not in blob and "stretch" not in blob


def test_grading_is_unchanged_by_an_interaction():
    sb, aid = _launch(None)
    engine.save_answer(sb, "u1", aid, "i-token", "opt-i-token-1", False, 1, 5)
    engine.save_answer(sb, "u1", aid, "i-plain", "opt-i-plain-2", False, 1, 5)
    engine.submit_attempt(sb, "u1", aid)
    by = {q["question_id"]: q for q in engine.get_review(sb, "u1", aid)["questions"]}
    assert by["i-token"]["is_correct"] is True and by["i-plain"]["is_correct"] is False


def test_projected_pyq_reads_its_source_pyq_interaction():
    bank = [_projected("p-1", 2024), _projected("p-2", 2023)]
    sb = _db(bank)
    sb.db["pyq_questions"] = [
        {"id": "pyqq-p-1", "metadata": {"interaction": TEXT}},
        {"id": "pyqq-p-2", "metadata": {"interaction": {"kind": "mystery"}}},
    ]
    res = svc.start_pyq_practice(sb, user_id="u1", mode="topic", target_id=T_COST, exam_id=SEBI)
    snaps = _snapshots(sb, res["attempt_id"])
    assert snaps["p-1"]["interaction"]["kind"] == "text_entry"
    assert "interaction" not in snaps["p-2"]


# ── mocks stay plain ─────────────────────────────────────────────────────────

def test_default_snapshot_never_freezes_interaction():
    row = _authored("x", T_COST, SUBJ_COST, metadata={"interaction": TEXT, "stretch": True})
    row["options"] = [{"id": f"opt-x-{i}", "option_text": f"Option {i}", "option_index": i} for i in range(4)]
    snap = engine._question_snapshot(row, marks_per_correct=1, marks_per_wrong=0)
    assert "interaction" not in snap and "stretch" not in json.dumps(snap)
    assert "interaction" in engine._question_snapshot(
        row, marks_per_correct=1, marks_per_wrong=0, freeze_interaction=True)


def test_pyq_paper_replay_freezes_no_interaction():
    paper = "c0510000-0000-0000-0000-0000000000e1"
    bank = [_projected("p-1", 2024), _projected("p-2", 2024)]
    for r in bank:
        r["metadata"] = {"interaction": TEXT}
        r["pyq_paper_id"] = paper
    sb = _db(bank)
    res = svc.start_pyq_practice(sb, user_id="u1", mode="paper", target_id=paper, exam_id=SEBI)
    assert res["outcome"] == "ready", res
    assert all("interaction" not in s for s in _snapshots(sb, res["attempt_id"]).values())


def test_generated_mock_freezes_no_interaction():
    from tests.study_os.test_tier_1_fallback import _build, _rows, _sb, _snapshots as gen_snapshots

    rows = _rows("officer", 25, "o")
    for r in rows:
        r["metadata"]["interaction"] = TEXT
        r["metadata"]["stretch"] = True
    sb = _sb(SEBI, "sebi-grade-a", rows)
    payload = _build(sb, SEBI)
    snaps = gen_snapshots(sb, payload, SEBI)
    assert snaps and all("interaction" not in s for s in snaps.values())
    assert "stretch" not in json.dumps(snaps)


# ── authored validation ─────────────────────────────────────────────────────

def test_normalise_metadata_accepts_valid_and_is_identical_without_either():
    base = {"rubric_level": "L2", "exam_tier": "officer"}
    assert authored.normalise_metadata(base=base) == base
    out = authored.normalise_metadata(base={**base, "interaction": TEXT, "stretch": False})
    assert out["interaction"] == TEXT and out["stretch"] is False
    assert authored.normalise_metadata(interaction=TOKEN, stretch=True)["stretch"] is True
    assert "interaction" not in authored.normalise_metadata(base={"interaction": TEXT}, interaction=None)


@pytest.mark.parametrize("meta", [
    {"interaction": {"kind": "drag_board"}},
    {"interaction": {**TEXT, "max_len": 0}},
    {"interaction": "token_select"},
    {"stretch": "true"}, {"stretch": 1}, {"stretch": None}, {"stretch": "yes"},
])
def test_normalise_metadata_refuses_invalid_interaction_or_stretch(meta):
    with pytest.raises(ValueError):
        authored.normalise_metadata(base=meta)


def _import_row(**over) -> dict:
    row = {
        "question_text": "Spot the error.", "option_1": "The boys", "option_2": "has gone",
        "option_3": "home", "option_4": "today", "option_5": "No error",
        "correct_option": "2", "difficulty": "medium",
    }
    row.update(over)
    return row


# Rows with neither key. Their parsed output was captured from the pre-IPL-4
# parser (origin/main) into tests/fixtures/ipl_4_import_plain_rows.json.
PLAIN_ROWS = [
    {"question_text": "Plain MCQ.", "option_1": "a", "option_2": "b", "option_3": "c", "option_4": "d",
     "correct_option": "3", "difficulty": "easy"},
    {"question_text": "With metadata.", "option_1": "a", "option_2": "b", "correct_option": "1",
     "metadata": {"rubric_level": "L2", "exam_tier": "officer", "custom": {"k": 1}}},
    {"question_text": "Case row.", "option_1": "x", "option_2": "y", "option_3": "z", "correct_option": "2",
     "rubric_level": "l4", "stimulus_group": "CASE-1", "stimulus_text": "| A | 1 |", "stimulus_type": "table",
     "common_trap": "Mixing units.", "solution_steps": "[\"one\", \"two\"]", "option_1_rationale": "No."},
    {"question_text": "Integer.", "question_type": "integer",
     "numeric_answer": "{\"value\": 2.5, \"tolerance\": 0.1}"},
    {"question_text": "Bad row.", "option_1": "only", "correct_option": "9"},
]


def test_import_rows_without_interaction_or_stretch_are_byte_identical():
    fixture = Path(__file__).resolve().parents[1] / "fixtures" / "ipl_4_import_plain_rows.json"
    now = json.dumps([_parse_row(dict(r), i) for i, r in enumerate(PLAIN_ROWS, 1)],
                     sort_keys=True, default=str, indent=1)
    assert now + "\n" == fixture.read_text(encoding="utf-8")


def test_import_accepts_a_record_that_agrees_with_the_key():
    rec = {"kind": "token_select", "tokens": ["The boys", "has gone", "home", "today"], "error_index": 1}
    parsed, errors = _parse_row(_import_row(metadata={"interaction": rec, "stretch": True}), 1)
    assert not errors, errors
    assert parsed["metadata"]["interaction"] == rec and parsed["metadata"]["stretch"] is True


@pytest.mark.parametrize("meta, fragment", [
    ({"interaction": {"kind": "token_select", "tokens": ["The boys", "has gone", "home", "today"],
                      "error_index": 2}}, "does not agree"),
    ({"interaction": {"kind": "reasoned_elimination", "reasons": {"0": "too_broad"}}}, "does not agree"),
    ({"interaction": {"kind": "evidence_pin", "stimulus_id": "0", "spans": [{"start": 0, "end": 3}]}},
     "does not agree"),
    ({"interaction": {"kind": "nope"}}, "interaction.kind"),
    ({"stretch": "true"}, "stretch must be true or false"),
])
def test_import_reports_invalid_interaction_or_stretch_as_a_row_error(meta, fragment):
    parsed, errors = _parse_row(_import_row(metadata=meta), 1)
    assert parsed is None
    assert any(fragment in e for e in errors), errors


def test_import_evidence_pin_checks_spans_against_the_rows_own_stimulus():
    ok = {"kind": "evidence_pin", "stimulus_id": "0", "spans": [{"start": 0, "end": 9}]}
    row = _import_row(stimulus_text="The river rose.", metadata={"interaction": ok})
    assert not _parse_row(row, 1)[1]
    far = {**ok, "spans": [{"start": 0, "end": 99}]}
    assert _parse_row(_import_row(stimulus_text="The river rose.", metadata={"interaction": far}), 1)[1]


# ── set-safe cap ─────────────────────────────────────────────────────────────

def _row(qid, *, pyq=True, group=None):
    if pyq:
        return {"id": qid, "pyq_question_id": f"pyqq-{qid}"}
    return {"id": qid, "pyq_question_id": None, "metadata": {"stimulus_group": group} if group else {}}


def _ids(rows):
    return [r["id"] for r in rows]


def test_cap_drops_a_pyq_set_that_straddles_it_whole():
    rows = [_row("a"), _row("s1"), _row("s2"), _row("s3"), _row("s4"), _row("b"), _row("c")]
    anchors = {f"s{i}": (2024, "s1") for i in range(1, 5)}
    assert _ids(svc._cap_topic_rows(rows, 4, anchors)) == ["a", "b", "c"]
    assert _ids(svc._cap_topic_rows(rows, 5, anchors)) == ["a", "s1", "s2", "s3", "s4"]


def test_cap_drops_an_authored_set_that_straddles_it_whole():
    rows = [_row("a"), *[_row(f"g{i}", pyq=False, group="G") for i in range(4)], _row("b", pyq=False)]
    assert _ids(svc._cap_topic_rows(rows, 4)) == ["a", "b"]


def test_cap_serves_a_first_set_larger_than_the_cap_whole():
    rows = [*[_row(f"s{i}") for i in range(5)], _row("b")]
    anchors = {f"s{i}": (2024, "s0") for i in range(5)}
    assert _ids(svc._cap_topic_rows(rows, 3, anchors)) == ["s0", "s1", "s2", "s3", "s4"]
    authored_rows = [_row(f"g{i}", pyq=False, group="G") for i in range(4)]
    assert _ids(svc._cap_topic_rows(authored_rows, 2)) == ["g0", "g1", "g2", "g3"]


def test_cap_only_the_first_set_may_exceed_it():
    rows = [_row("a"), *[_row(f"s{i}") for i in range(5)]]
    anchors = {f"s{i}": (2024, "s0") for i in range(5)}
    assert _ids(svc._cap_topic_rows(rows, 3, anchors)) == ["a"]


@pytest.mark.parametrize("limit", [1, 3, 5, 10])
def test_cap_without_sets_is_byte_identical(limit):
    rows = [_row(f"r{i}") for i in range(7)]
    assert svc._cap_topic_rows(rows, limit, {}) == rows[:limit]
    assert svc._cap_topic_rows(rows, limit) == rows[:limit]


def test_topic_launch_never_splits_a_pyq_set_at_the_cap():
    bank = [_projected("p-new", 2025), *[_projected(f"p-s{i}", 2024) for i in range(4)], _projected("p-old", 2020)]
    stimuli = [{"id": f"s-{i}", "mock_question_id": f"p-s{i}", "pyq_stimulus_id": "pst-A",
                "stimulus_type": "passage", "content_text": "Passage.", "language": "en", "display_order": 1}
               for i in range(4)]
    rows = svc.select_practice_rows(_db(bank, stimuli=stimuli), mode="topic", exam_id=SEBI,
                                    target_id=T_COST, limit=3)
    assert _ids(rows) == ["p-new", "p-old"]


# ── CRUD create / update ─────────────────────────────────────────────────────

def _crud_actor() -> dict:
    return {"id": "author-1", "role": "admin", "permissions": ["mock_questions:author"]}


def _crud_body(**over) -> dict:
    body = {
        "question_text": "Spot the error.",
        "options": [{"option_text": t, "is_correct": i == 1}
                    for i, t in enumerate(["The boys", "has gone", "home", "today", "No error"])],
    }
    body.update(over)
    return body


def test_crud_create_stores_a_valid_record_and_refuses_a_disagreeing_one():
    from app.admin.mock_questions import create_question
    from tests.persona_questions._stub import SBStub

    rec = {"kind": "token_select", "tokens": ["The boys", "has gone", "home", "today"], "error_index": 1}
    sb = SBStub()
    created = create_question(sb, _crud_actor(), _crud_body(interaction=rec, stretch=True))
    row = next(r for r in sb.db["mock_question_bank"] if r["id"] == created["id"])
    assert row["metadata"]["interaction"] == rec and row["metadata"]["stretch"] is True
    with pytest.raises(ValueError, match="does not agree"):
        create_question(SBStub(), _crud_actor(), _crud_body(interaction={**rec, "error_index": 3}))
    with pytest.raises(ValueError, match="stretch"):
        create_question(SBStub(), _crud_actor(), _crud_body(stretch="yes"))
    # A body without either writes the metadata it always did.
    plain = SBStub()
    create_question(plain, _crud_actor(), _crud_body(interaction=None, stretch=None))
    assert "metadata" not in plain.db["mock_question_bank"][0]


def test_crud_update_shape_checks_interaction_and_stretch():
    from app.admin.mock_questions import create_question, update_question
    from tests.persona_questions._stub import SBStub

    sb = SBStub()
    q = create_question(sb, _crud_actor(), _crud_body())
    update_question(sb, _crud_actor(), q["id"], {"interaction": TEXT, "stretch": False})
    row = next(r for r in sb.db["mock_question_bank"] if r["id"] == q["id"])
    assert row["metadata"] == {"interaction": TEXT, "stretch": False}
    with pytest.raises(ValueError):
        update_question(sb, _crud_actor(), q["id"], {"interaction": {"kind": "nope"}})


def test_api_models_take_stretch_only_as_a_strict_boolean():
    from pydantic import ValidationError

    from app.api.admin_mocks import CreateQuestionIn, UpdateQuestionIn

    assert UpdateQuestionIn(stretch=True).stretch is True
    for bad in ("true", 1, "yes"):
        with pytest.raises(ValidationError):
            UpdateQuestionIn(stretch=bad)
        with pytest.raises(ValidationError):
            CreateQuestionIn(question_text="Q", options=[{"option_text": "A", "is_correct": True},
                                                         {"option_text": "B"}], stretch=bad)
