"""IMP-NUM-1 — the authored import accepts integer (type-in) questions.

An integer row carries ``question_type: "integer"`` and ``numeric_answer``
(``{"value", "tolerance"}`` or a bare number), no options and no
``correct_option``. It dry-runs, commits with no option rows, freezes through
``mock_engine._question_snapshot`` and grades through ``_grade_response``.
MCQ rows are pinned byte-identical to main on the REG-CORPUS-CST fixture.
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import pytest

from app.admin.mock_import import _parse_row, commit_import, dry_run
from app.study_os.mock_engine import _grade_response, _question_snapshot
from tests.persona_questions._stub import SBStub

_ROOT = Path(__file__).resolve().parents[4]
FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "reg_corpus_cst_sample.json"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


conv = _load("reg_corpus_to_import", _ROOT / "scripts" / "reg_corpus_to_import.py")
reglib = _load("reglib_imp_num_1", _ROOT / "workbench" / "corpus" / "qre" / "reglib.py")


def _actor() -> dict:
    return {"id": "author-1", "role": "admin", "permissions": ["mock_questions:author"],
            "email": "author@example.com"}


def _integer_row(**over) -> dict:
    row = {
        "question_text": "A sum doubles in 8 years at simple interest. Find the rate (% p.a.).",
        "question_type": "integer",
        "numeric_answer": {"value": 12.5, "tolerance": 0.05},
        "difficulty": "medium",
        "rubric_level": "L2",
        "metadata": {"exam_tier": "officer", "corpus_id": "QA-T-001"},
        "common_trap": "Using 100/8 as the doubling amount, not the rate.",
        "structured_explanation": {
            "solution_steps": ["SI = P after 8 years", "R = 100/8"],
            "formula_used": ["SI = PRT/100"],
            "common_traps": ["Using 100/8 as the doubling amount, not the rate."],
        },
        "stimuli": [{"stimulus_type": "passage", "content_text": "Simple interest, annual rests."}],
        "source_kind": "authored",
        "external_id": "QA-T-001",
    }
    row.update(over)
    return row


def _dry(rows: list[dict]) -> dict:
    return dry_run(SBStub(), _actor(), json.dumps(rows).encode("utf-8"), "application/json")


# ── parse / dry-run / commit ─────────────────────────────────────────────────

def test_integer_row_dry_runs_clean_and_keeps_every_authored_field():
    parsed, errors = _parse_row(_integer_row(), 2)
    assert errors == []
    assert parsed["question_type"] == "integer"
    assert parsed["numeric_answer"] == {"value": 12.5, "tolerance": 0.05}
    assert parsed["options"] == []
    assert parsed["metadata"] == {"exam_tier": "officer", "corpus_id": "QA-T-001", "rubric_level": "L2"}
    assert parsed["common_trap"].startswith("Using 100/8")
    assert parsed["stimuli"][0]["content_text"] == "Simple interest, annual rests."
    assert parsed["structured_explanation"]["option_rationales"] == {}
    preview = _dry([_integer_row()])
    assert preview["ok_count"] == 1 and preview["error_count"] == 0, preview


def test_bare_number_normalises_to_the_object_form():
    parsed, errors = _parse_row(_integer_row(numeric_answer=42), 2)
    assert errors == []
    assert parsed["numeric_answer"] == {"value": 42.0, "tolerance": 0.0}


def test_csv_cells_parse_as_number_or_json_object():
    a, ea = _parse_row(_integer_row(numeric_answer="42", correct_option=""), 2)
    b, eb = _parse_row(_integer_row(numeric_answer='{"value": 42, "tolerance": 1}'), 2)
    assert ea == [] and eb == []
    assert a["numeric_answer"] == {"value": 42.0, "tolerance": 0.0}
    assert b["numeric_answer"] == {"value": 42.0, "tolerance": 1.0}


def test_commit_writes_numeric_answer_and_no_options():
    sb = SBStub()
    preview = dry_run(sb, _actor(), json.dumps([_integer_row()]).encode("utf-8"), "application/json")
    res = commit_import(sb, _actor(), preview["import_token"])
    assert res["created"] == 1 and res["failed"] == 0, res
    [bank] = sb.db["mock_question_bank"]
    assert bank["question_type"] == "integer"
    assert bank["numeric_answer"] == {"value": 12.5, "tolerance": 0.05}
    assert bank["reviewer_status"] == "draft"
    assert bank.get("correct_option_id") is None
    assert sb.db.get("mock_question_options", []) == []
    [expl] = sb.db["pyq_question_explanations"]
    assert expl["option_rationales"] == {}
    assert expl["final_answer_mock_option_id"] is None
    assert len(sb.db["mock_question_stimuli"]) == 1


@pytest.mark.parametrize(
    ("submitted", "bucket"),
    [(12.5, "correct"), (12.54, "correct"), (12.46, "correct"), (12.6, "wrong"),
     (13, "wrong"), (None, "unattempted")],
)
def test_committed_integer_row_freezes_and_grades(submitted, bucket):
    sb = SBStub()
    preview = dry_run(sb, _actor(), json.dumps([_integer_row()]).encode("utf-8"), "application/json")
    commit_import(sb, _actor(), preview["import_token"])
    bank = dict(sb.db["mock_question_bank"][0], options=[])  # the loaders attach [] when none
    snap = _question_snapshot(bank, marks_per_correct=2.0, marks_per_wrong=0.0)
    assert snap["question_type"] == "integer"
    assert snap["options"] == []
    assert snap["numeric_answer"] == {"value": 12.5, "tolerance": 0.05}
    assert _grade_response(snap, {"id": "r1", "numeric_answer": submitted})[0] == bucket


# ── refusals ─────────────────────────────────────────────────────────────────

@pytest.mark.parametrize(
    ("over", "needle"),
    [
        ({"option_1": "12.5", "option_2": "8"}, "must have no options"),
        ({"correct_option": "1"}, "must not carry correct_option"),
        ({"numeric_answer": None}, "requires numeric_answer"),
        ({"numeric_answer": {"tolerance": 1}}, "numeric_answer.value is required"),
        ({"numeric_answer": float("nan")}, "finite"),
        ({"numeric_answer": {"value": float("inf")}}, "finite"),
        ({"numeric_answer": "NaN"}, "finite"),
        ({"numeric_answer": True}, "finite"),
        ({"numeric_answer": "twelve"}, "finite"),
        ({"numeric_answer": {"value": 12, "tolerance": -0.5}}, "tolerance must be >= 0"),
        ({"question_type": "msq"}, "question_type must be mcq|integer"),
        ({"question_type": "descriptive"}, "question_type must be mcq|integer"),
    ],
)
def test_bad_integer_rows_are_row_errors(over, needle):
    parsed, errors = _parse_row(_integer_row(**over), 2)
    assert parsed is None
    assert any(needle in e for e in errors), errors
    preview = _dry([_integer_row(**over)])
    assert preview["ok_count"] == 0 and preview["error_count"] == 1


def test_integer_rationale_is_refused_there_are_no_options():
    row = _integer_row()
    row["structured_explanation"] = dict(row["structured_explanation"], option_rationales={"0": "x"})
    parsed, errors = _parse_row(row, 2)
    assert parsed is None and any("out of range for 0 options" in e for e in errors)


# ── fingerprint ──────────────────────────────────────────────────────────────

def test_integer_fingerprint_uses_the_canonical_value():
    fp = lambda **o: _parse_row(_integer_row(**o), 2)[0]["fingerprint"]  # noqa: E731
    assert fp(numeric_answer=12.5) == fp(numeric_answer="12.5") == fp(numeric_answer={"value": 12.50})
    assert fp(numeric_answer=2) == fp(numeric_answer=2.0)
    assert fp(numeric_answer=12.5) != fp(numeric_answer=12.6)
    # stem whitespace/case folds as for MCQ
    assert fp(question_text="  A SUM doubles in 8 years at simple interest.  Find the rate (% p.a.).") == fp()
    # an MCQ row with the same stem never collides with the integer row
    mcq, _ = _parse_row(_integer_row(question_type="mcq", numeric_answer=None,
                                     option_1="12.5", option_2="8", correct_option="1"), 2)
    assert mcq["fingerprint"] != fp()


def test_reimporting_the_same_integer_question_is_a_duplicate():
    """The existing bank-fingerprint dedupe applies; tolerance is not identity."""
    sb = SBStub()
    first = dry_run(sb, _actor(), json.dumps([_integer_row()]).encode("utf-8"), "application/json")
    commit_import(sb, _actor(), first["import_token"])
    again = _integer_row(numeric_answer={"value": 12.5, "tolerance": 1})
    preview = dry_run(sb, _actor(), json.dumps([again]).encode("utf-8"), "application/json")
    assert preview["ok_count"] == 0 and preview["duplicate_count"] == 1, preview


# ── MCQ regression: byte-identical to main on the REG-CORPUS-CST fixture ─────
# Pinned from origin/main (0bdae4a) with the same payload construction.

_MAIN_PAYLOAD_SHA = "35bcd8e544e56fbaa55b1d1195f4113e8f17e0090d85cd0e09990b1819d34d80"
_MAIN_DRY_RUN_SHA = "69c09b6f01d520c728f642eca1ed2db8463fc38deacc11c228234e3da400ab4d"
_MAIN_FINGERPRINTS = {
    "CST-020": "b5273b2a5d34e381aa3f65ae099c164435b740a3a552a729cd682b1e3735931c",
    "CST-003": "480f3b8e890119b3c0c3de4f30670202a158e8d0523dd22043609e18a02a438a",
    "CST-065": "63de0e28dc20f61d17fa767a557cc9bff7f70b4609ad838e21d657346a8f08b7",
    "CST-066": "3c709b8fa99473c76814cf44b7dbaaebb9b109f563cce57dd2cb9441c780b4b3",
    "CST-067": "d7c54a419a89f243a9fa66bcda22cc33de73a5a640cca714c61be18d94ebefdc",
    "CST-068": "dcff7f269ac7196912d39af0e3fe481eb75a9eef21f28044225135a3a821a18e",
}


def _cst_rows() -> list[dict]:
    qs = json.loads(FIXTURE.read_text(encoding="utf-8"))["questions"]
    splits, _ = conv.case_splits(qs)
    return [conv.to_import_row(q, subject_id="S", topic_id="T", split=splits.get(q["id"]),
                               batch="REG-CORPUS-CST") for q in qs]


def test_mcq_converter_output_fingerprints_and_dry_run_are_unchanged():
    rows = _cst_rows()
    payload = json.dumps(rows).encode()
    assert hashlib.sha256(payload).hexdigest() == _MAIN_PAYLOAD_SHA
    assert {r["external_id"]: _parse_row(r, 2)[0]["fingerprint"] for r in rows} == _MAIN_FINGERPRINTS
    preview = dry_run(SBStub(), {"id": "a"}, payload, "application/json")
    assert hashlib.sha256(json.dumps(preview, sort_keys=True, default=str).encode()).hexdigest() == _MAIN_DRY_RUN_SHA
    for r in rows:
        parsed, _ = _parse_row(r, 2)
        assert parsed["question_type"] == "mcq" and "numeric_answer" not in parsed


def test_explicit_mcq_question_type_is_the_same_row():
    row = _cst_rows()[0]
    assert _parse_row(dict(row, question_type="mcq"), 2) == _parse_row(row, 2)
    assert _parse_row(dict(row, question_type="MCQ"), 2) == _parse_row(row, 2)


# ── converter ────────────────────────────────────────────────────────────────

def _tita_corpus_row() -> dict:
    q = copy.deepcopy(json.loads(FIXTURE.read_text(encoding="utf-8"))["questions"][0])
    q.pop("options"), q.pop("correct_label", None)
    q.update(question_kind="tita", numeric_answer={"value": 1250.0, "tolerance": 0.5},
             exam_tier="officer", stimulus_group=None)
    return q


def test_converter_tita_row_becomes_an_integer_import_row():
    q = _tita_corpus_row()
    row = conv.to_import_row(q, subject_id="S", topic_id="T", batch="QRE-QA-T")
    assert row["question_type"] == "integer"
    assert row["numeric_answer"] == {"value": 1250.0, "tolerance": 0.5}
    assert "correct_option" not in row
    assert not any(k.startswith("option_") for k in row)
    assert row["structured_explanation"]["option_rationales"] == {}
    assert row["metadata"]["exam_tier"] == "officer"
    assert row["rubric_level"] == q["rubric_level"]
    parsed, errors = _parse_row(row, 2)
    assert errors == [] and parsed["numeric_answer"] == {"value": 1250.0, "tolerance": 0.5}


def test_converter_mcq_row_has_no_integer_keys():
    for row in _cst_rows():
        assert "question_type" not in row and "numeric_answer" not in row
        assert row["correct_option"] and row["option_1"]


# ── reglib.Batch.add_tita ────────────────────────────────────────────────────

@pytest.fixture()
def batch(tmp_path):
    lst = tmp_path / "qa.tsv"
    lst.write_text("slug\tname\texams\nqa-si\tSimple interest\tnabard-a\n", encoding="utf-8")
    return reglib.Batch("QRE-TEST", subject="qa", prefix="QAT", list_file=str(lst))


_TITA = dict(micro="qa-si", level="L2", stem="Find R.", steps=["R = 100/8"],
             formula="SI = PRT/100", trap="t", tier="officer")


def test_add_tita_stores_kind_and_numeric_answer_and_no_options(batch):
    qid = batch.add_tita(value=12.5, tolerance=0.05, **_TITA)
    [q] = batch.Q
    assert q["id"] == qid and q["question_kind"] == "tita"
    assert q["numeric_answer"] == {"value": 12.5, "tolerance": 0.05}
    assert "options" not in q and "_correct" not in q and "_wrongs" not in q
    batch._finalise()  # an all-TITA batch finalises with no key balancing
    assert "options" not in batch.Q[0]
    row = conv.to_import_row(batch.Q[0], subject_id="S", topic_id="T", batch="QRE-TEST")
    assert _parse_row(row, 2)[1] == []


@pytest.mark.parametrize(
    ("value", "tolerance"),
    [(float("nan"), 0), (float("inf"), 0), ("12", 0), (True, 0), (12, -1), (12, float("nan")), (12, None)],
)
def test_add_tita_asserts(batch, value, tolerance):
    with pytest.raises(AssertionError):
        batch.add_tita(value=value, tolerance=tolerance, **_TITA)


def test_add_tita_asserts_tier_and_slug(batch):
    with pytest.raises(AssertionError):
        batch.add_tita(value=1, tolerance=0, **dict(_TITA, tier=None))
    with pytest.raises(AssertionError):
        batch.add_tita(value=1, tolerance=0, **dict(_TITA, micro="nope"))
