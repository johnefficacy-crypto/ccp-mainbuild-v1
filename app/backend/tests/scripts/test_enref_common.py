"""EN-REF-1 — English builder helpers (enref_common) on synthetic reference fixtures only.

No coaching text is used: every reference record below is invented for the test. Covers novelty
rule (iv) (target word + answer pairing), the vendored rule (iii) (shared option sets), per-item
vocabulary families, rule families, the family cap, and RC families that must not span microtopics.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[4]
_BUILDERS = _ROOT / "workbench" / "corpus" / "qre" / "builders"
_spec = importlib.util.spec_from_file_location("enref_common", _BUILDERS / "enref_common.py")
ec = importlib.util.module_from_spec(_spec)
sys.modules["enref_common"] = ec
_spec.loader.exec_module(ec)

SYN = "eng-synonyms-6113204e"
ANT = "eng-antonyms-1a2b3c4d"
JMB = "eng-sentence-rearrangement-para-jumble-66cc898f"
MI = "eng-main-idea-and-central-theme-59263450"
ED = "eng-explicit-detail-retrieval-5825931a"

REF = [
    {"file": "synthetic-vocab.txt", "microtopic_guess": [SYN],
     "text": "Pick the word nearest in meaning to the given word.",
     "target_word": "Lucid", "answer": "clear", "options": ["clear", "dim", "loud", "late"]},
    {"file": "synthetic-jumble.txt", "microtopic_guess": JMB,
     "text": "Put the parts in a sensible order.",
     "options": ["PQRS", "QPSR", "SRQP", "RSPQ"]},
]


@pytest.fixture
def recs(tmp_path):
    (tmp_path / "index.jsonl").write_text("\n".join(json.dumps(r) for r in REF), encoding="utf-8")
    return ec.NC.load_index(tmp_path)


def _item(micro, key, wrongs, qid="T-001", stem="Choose the word closest in meaning.", target=None,
          rule=None, group=None):
    q = {"id": qid, "microtopic_slug": micro, "stem": stem, "metadata": {"band": 1},
         "options": [{"text": key, "is_correct": True}] + [{"text": w, "is_correct": False} for w in wrongs]}
    if target:
        q["_target"] = target
    if rule:
        q["_rule"] = rule
    if group:
        q["stimulus_group"] = group
    return q


# ---------------- rule (iv): target word AND answer ----------------
def test_rule_iv_hit_same_word_same_answer(recs):
    q = _item(SYN, "Clear", ["Bright", "Noisy", "Early"], target="lucid")
    hits = ec.pairing_hits([q], recs)
    assert [h["test"] for h in hits] == ["pairing"] and hits[0]["id"] == "T-001"


def test_rule_iv_passes_same_word_different_answer(recs):
    q = _item(SYN, "Transparent", ["Bright", "Noisy", "Early"], target="lucid")
    assert ec.pairing_hits([q], recs) == []


def test_rule_iv_passes_in_another_microtopic(recs):
    q = _item(ANT, "Clear", ["Bright", "Noisy", "Early"], target="lucid")
    assert ec.pairing_hits([q], recs) == []


def test_rule_iv_ignores_items_without_target(recs):
    q = _item(SYN, "Clear", ["Bright", "Noisy", "Early"])
    assert ec.pairing_hits([q], recs) == []


# ---------------- rule (iii), vendored: 3+ of 4 options shared with one source question ----------------
def test_rule_iii_vendored_hit_three_of_four(recs):
    q = _item(JMB, "QPSR", ["PQRS", "SRQP", "TPQR"])
    hits = ec.options_hits([q], recs)
    assert hits and hits[0]["test"] == "options" and hits[0]["file"] == "synthetic-jumble.txt"


def test_rule_iii_vendored_passes_two_of_four(recs):
    q = _item(JMB, "QPSR", ["PQRS", "RPQS", "SQPR"])
    assert ec.options_hits([q], recs) == []


def test_rule_iii_vendored_is_scoped_to_the_microtopic(recs):
    q = _item(MI, "QPSR", ["PQRS", "SRQP", "RSPQ"])
    assert ec.options_hits([q], recs) == []


# ---------------- families (ENR-d) ----------------
def test_vocabulary_families_are_per_target_not_per_stem():
    a = _item(SYN, "Frank", ["Shy", "Rude", "Late"], qid="T-1", target="candid")
    b = _item(SYN, "Brave", ["Timid", "Rude", "Late"], qid="T-2", target="valiant")
    c = _item(SYN, "Open", ["Shy", "Rude", "Late"], qid="T-3", target="candid")
    sizes = ec.assign_families([a, b, c], "VOC")
    fa, fb, fc = (q["metadata"]["variant_family"] for q in (a, b, c))
    assert fa == "VOC-synonyms-candid" and fb == "VOC-synonyms-valiant"
    assert fa != fb, "a shared stock stem must not merge two targets into one family"
    assert fa == fc and sizes[fa] == 2


def test_rule_families_group_by_rule():
    qs = [_item(JMB, "PQRS", ["QPRS", "RQPS", "SQRP"], qid=f"T-{i}", rule="jm-time") for i in range(3)]
    sizes = ec.assign_families(qs, "JMB")
    assert set(sizes) == {"JMB-jm-time"} and sizes["JMB-jm-time"] == 3


def test_family_cap_rejects_a_ninth_item():
    qs = [_item(JMB, "PQRS", ["QPRS", "RQPS", "SQRP"], qid=f"T-{i}", rule="jm-pronoun") for i in range(9)]
    with pytest.raises(AssertionError, match="families above 8"):
        ec.assign_families(qs, "JMB")


def test_rc_set_families_never_span_microtopics():
    rc = [_item(MI, "A", ["B", "C", "D"], qid="R-1", group="ENRRC-P01"),
          _item(ED, "A", ["B", "C", "D"], qid="R-2", group="ENRRC-P01")]
    ec.assign_families(rc, "RC")
    fams = [q["metadata"]["variant_family"] for q in rc]
    assert fams == ["ENRRC-P01-main-idea-and-central-theme", "ENRRC-P01-explicit-detail-retrieval"]


def test_single_microtopic_set_is_one_family():
    cloze = [_item(SYN, "A", ["B", "C", "D"], qid=f"C-{i}", group="ENRCLZ-P1") for i in range(4)]
    sizes = ec.assign_families(cloze, "CLZ")
    assert dict(sizes) == {"ENRCLZ-P1": 4}


def test_micro_short_strips_hash_suffix():
    assert ec.micro_short(SYN) == "synonyms"
    assert ec.micro_short("eng-phrasal-verbs") == "phrasal-verbs"
