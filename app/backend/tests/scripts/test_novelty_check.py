"""QA-REF-1 — novelty gate (QR-f) on synthetic reference fixtures only.

No coaching text is used: every reference record below is invented for the test.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[4]
_spec = importlib.util.spec_from_file_location(
    "novelty_check", _ROOT / "workbench" / "corpus" / "qre" / "builders" / "novelty_check.py")
nc = importlib.util.module_from_spec(_spec)
sys.modules["novelty_check"] = nc
_spec.loader.exec_module(nc)

PCT = "qa-percentage-increase-and-decrease-85f661e1"
TW = "qa-individual-and-combined-work-rates-f1d3f896"

REF = [
    {"file": "synthetic-a.txt", "microtopic_guess": [PCT],
     "text": "A shopkeeper raised the price of a lamp by 15 percent and then the lamp sold quickly at the fair.",
     "numbers": ["15"]},
    {"file": "synthetic-b.txt", "microtopic_guess": PCT,
     "text": "Meera saves part of her pay each month in a small tin box.",
     "numbers": ["37", "412", "9"]},
]


def _item(stem, micro=PCT, options=("10", "20", "30", "40"), qid="T-001"):
    return {"id": qid, "microtopic_slug": micro, "stem": stem,
            "options": [{"text": t, "is_correct": i == 0} for i, t in enumerate(options)]}


@pytest.fixture
def ref_dir(tmp_path):
    (tmp_path / "index.jsonl").write_text("\n".join(json.dumps(r) for r in REF), encoding="utf-8")
    return tmp_path


@pytest.fixture
def recs(ref_dir):
    return nc.load_index(ref_dir)


def test_eight_gram_hit(recs):
    q = _item("Raised the price of a lamp by 15 percent and then the lamp sold quickly; find the new price.")
    hits = nc.check([q], recs)
    assert [h["test"] for h in hits] == ["8-gram"]
    assert hits[0]["file"] == "synthetic-a.txt" and hits[0]["id"] == "T-001"


def test_number_placeholder_hit(recs):
    """Changing only the figure does not escape the 8-gram test: numbers become #."""
    # The shared run is "raised the price of a lamp by # percent and then the lamp":
    # every shared 8-word window spans the number, so only the # placeholder can match.
    q = _item("Mohan raised the price of a lamp by 22.5 percent and then the lamp went unsold. Find the new price.")
    hits = nc.check([q], recs)
    assert [h["test"] for h in hits] == ["8-gram"]
    assert "#" in hits[0]["evidence"]


def test_number_multiset_hit(recs):
    q = _item("Ravi pays 412 rupees for 9 kg; a tenth item costs 37 rupees. Find the change in average cost.")
    hits = nc.check([q], recs)
    assert [(h["test"], h["file"]) for h in hits] == [("numbers", "synthetic-b.txt")]
    assert hits[0]["evidence"] == "9 37 412"


def test_clean_item_passes(recs):
    q = _item("Kiran's bus fare went up from 48 to 54 rupees. By what percentage did it rise?")
    assert nc.check([q], recs) == []


def test_same_numbers_in_a_different_microtopic_are_not_flagged(recs):
    q = _item("Pipes fill 412 litres in 9 hours; a leak drains 37 litres. Find the net rate.", micro=TW)
    assert nc.check([q], recs) == []


def test_number_only_windows_are_not_word_sequences(tmp_path):
    """A table row / series shares placeholders, not wording: fewer than MIN_WORDS words -> not compared."""
    (tmp_path / "index.jsonl").write_text(json.dumps(
        {"file": "synthetic-c.txt", "microtopic_guess": PCT, "text": "Row: 11 12 13 14 15 16 17 18 and 19 20 is", "numbers": []}))
    q = _item("Data: 2 4 6 8 10 12 14 16 and 18 20 is what? Pick one.")
    assert nc.check([q], nc.load_index(tmp_path)) == []


def test_a_subset_of_a_source_multiset_is_not_the_same_multiset(recs):
    q = _item("A tin holds 412 coins; 9 of them are bent and 37 are new, while 5 are lost. Find the share.")
    assert nc.check([q], recs) == []


def test_pre_write_shape_is_checked(recs):
    """Builders run the gate before Batch.write(): options are still _correct/_wrongs."""
    q = {"id": "T-009", "microtopic_slug": PCT, "stem": "Find the rise.",
         "_correct": "raised the price of a lamp by 15 percent and then the lamp",
         "_wrongs": [("a", "e"), ("b", "e"), ("c", "e")]}
    assert [h["test"] for h in nc.check([q], recs)] == ["8-gram"]


def test_cli_exit_codes(ref_dir, tmp_path, capsys):
    clean = tmp_path / "clean.json"
    clean.write_text(json.dumps({"questions": [_item("Kiran's fare rose from 48 to 54. Find the rise.")]}))
    dirty = tmp_path / "dirty.json"
    dirty.write_text(json.dumps({"questions": [_item("Meera bought 9 pens for 412 and 37 more.", qid="T-002")]}))
    assert nc.main(["--ref", str(ref_dir), "--batch", str(clean)]) == 0
    assert nc.main(["--ref", str(ref_dir), "--batch", str(dirty)]) == 1
    out = capsys.readouterr().out
    assert "T-002\tnumbers\tsynthetic-b.txt\t9 37 412" in out
    assert nc.main(["--ref", str(tmp_path / "missing"), "--batch", str(clean)]) == 2


def test_tokens_normalise_numbers_and_punctuation():
    assert nc.tokens("Rs. 1,20,000 (at 12.5%)!") == ["rs", "#", "at", "#"]
    assert nc.numbers("1,20,000 and 2.50 and 07") == ["120000", "2.5", "7"]


# ── QR-REF-1: rule (iii) option-set echo, behind --options ─────────────────────

SYL = "reas-two-statement-syllogism-7f65e035"
REF_OPT = [
    {"file": "synthetic-opt.txt", "microtopic_guess": [SYL],
     "text": "Statements: every kettle is a teapot. Conclusions follow or not.",
     "numbers": [], "options": ["Only conclusion I follows", "Only conclusion II follows",
                                "Both conclusions follow", "Neither conclusion follows"]},
]


@pytest.fixture
def opt_recs(tmp_path):
    (tmp_path / "index.jsonl").write_text("\n".join(json.dumps(r) for r in REF_OPT), encoding="utf-8")
    return nc.load_index(tmp_path)


def _opt_item(options, micro=SYL):
    return _item("Statements: every lamp is a candle. Decide which conclusion holds.", micro=micro, options=options)


def test_options_three_of_four_matching_is_a_hit(opt_recs):
    q = _opt_item(("Only conclusion I follows.", "ONLY conclusion II follows", "Both conclusions follow!", "Conclusion I alone holds"))
    hits = nc.check([q], opt_recs, options=True)
    assert [(h["test"], h["file"]) for h in hits] == [("options", "synthetic-opt.txt")]


def test_options_two_of_four_matching_passes(opt_recs):
    q = _opt_item(("Only conclusion I follows", "Only conclusion II follows", "Conclusion I alone holds", "Neither holds"))
    assert nc.check([q], opt_recs, options=True) == []


def test_options_match_in_a_different_microtopic_passes(opt_recs):
    q = _opt_item(("Only conclusion I follows", "Only conclusion II follows", "Both conclusions follow", "x"), micro=PCT)
    assert nc.check([q], opt_recs, options=True) == []


def test_options_flag_off_keeps_old_behaviour(opt_recs, recs):
    q = _opt_item(("Only conclusion I follows", "Only conclusion II follows", "Both conclusions follow", "Neither conclusion follows"))
    assert nc.check([q], opt_recs) == []
    a = _item("Kiran's bus fare went up from 48 to 54 rupees. By what percentage did it rise?")
    assert nc.check([a], recs) == nc.check([a], recs, options=False) == []


def test_numeric_options_compare_literally_not_as_placeholders(tmp_path):
    rec = {"file": "synthetic-num.txt", "microtopic_guess": [SYL], "text": "Count the members of the set here.",
           "numbers": [], "options": ["12", "15", "18", "21"]}
    (tmp_path / "index.jsonl").write_text(json.dumps(rec), encoding="utf-8")
    recs_ = nc.load_index(tmp_path)
    assert nc.check([_opt_item(("13", "16", "19", "22"))], recs_, options=True) == []
    assert [h["test"] for h in nc.check([_opt_item(("12", "15", "18", "20"))], recs_, options=True)] == ["options"]
