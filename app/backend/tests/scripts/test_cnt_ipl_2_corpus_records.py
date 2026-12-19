"""CNT-IPL-2 — board records in the QR-REF reasoning corpus (workbench/corpus/qre/out).

CI2-b  Every changed batch is byte-identical to its pre-CNT-IPL-2 content apart
       from ``metadata.interaction``: the canonical JSON of the batch with that
       key removed hashes to the value pinned from origin/main before this change.
       The six untouched batches carry no record and hash to their pinned value
       as they stand.
CI2-c  Every record passes the runtime's ``interaction_meta.validate`` and
       ``cross_check_error`` against the question as the importer stores it, and
       the importer itself (converter row -> ``_parse_row``, which runs
       ``authored_content.check_interaction``) accepts every row.
CI2-a  Each batch carries only its group's kinds; a set board (seating / grid)
       sits on every question of its set, identically.
"""
from __future__ import annotations

import copy
import hashlib
import json
import sys
from pathlib import Path

import pytest

from app.study_os import interaction_meta

_ROOT = Path(__file__).resolve().parents[4]
OUT = _ROOT / "workbench" / "corpus" / "qre" / "out"
sys.path.insert(0, str(_ROOT / "scripts"))
import reg_corpus_to_import as conv  # noqa: E402

KEY = "interaction"
# sha256(json.dumps(batch, sort_keys=True, ensure_ascii=False)) of origin/main before CNT-IPL-2.
PINNED = {
    "ARR": "44bafb28fc2277e879beadd6139fbb6a46694548f9f4f8bd44892f3e3e07cb30",
    "PUZ": "05f0f63f6e2d8b511fb3c61455142cdab3c5dce75f3f56d76659f46e39556448",
    "SYL": "b4c6b1a6c06508aa18a721e09106bd391cb14c8c861b588b85ca3ab41ce79d69",
    "INQ": "b624e719634cff68a6a1e7c5a1b53f2f70c440042415a11114f69a0e9e61a796",
    "BLD": "bf70c341cc717947d6b5abb3fe218bddc20db8f8321b0a65e6641a0658a3914f",
    "DIR": "3a6d657e3fef588ad281d7e6aec8d93cd456e9dd391ba260d3f125eb15dd9fe6",
    "COD": "b157776f5326ec61d4e4e4a3f424dd86020a40248605a318e7027725ee89d765",
    "ANA": "001e92573db380563160a8eed73800a26579d3bc2f1f9b9fc98896b7069c0c82",
    "CLR": "6f4f4b4f9a261262d4cfec09bce2f46797f4bd36246b0bbc19b95b48509ccba0",
    "CRT": "2ce478abe8681c8874209eb5aea758e74baec96d0d9bce123bd797f06dd3c6a5",
    "MAC": "4dc0a32e6032f963b526a734763c08e5ba04ca3eee05b780a84b3af2ba93fa64",
    "ORD": "50f3c2503fd0755dc260366bd1e6d0463f9af0c6aec9cc910ff16e5182049f95",
    "SER": "081cb395810e3cf7117bcd720e0510d78f8205e0eb96d9148e64e6908c2d3054",
}
KINDS = {
    "ARR": {"board_seating"},
    "PUZ": {"board_seating", "board_grid"},
    "SYL": {"syllogism"},
    "INQ": {"inequality_chain"},
    "BLD": {"family_tree"},
    "DIR": {"direction_plot"},
    "COD": {"code_map"},
}
UNTOUCHED = ("ANA", "CLR", "CRT", "MAC", "ORD", "SER")
# Record counts at the time of CNT-IPL-2 (REVIEW.md, QR-REF reasoning section).
COUNTS = {"ARR": 184, "PUZ": 208, "SYL": 106, "INQ": 112, "BLD": 65, "DIR": 88, "COD": 24}


def _load(group: str) -> dict:
    return json.loads((OUT / f"QRE-GIR-REF-{group}.json").read_text(encoding="utf-8"))


def _sha(doc: dict) -> str:
    return hashlib.sha256(json.dumps(doc, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def _strip(doc: dict) -> dict:
    doc = copy.deepcopy(doc)
    for q in doc["questions"]:
        (q.get("metadata") or {}).pop(KEY, None)
    return doc


def _bank_question(q: dict) -> dict:
    """The question as authored_content.check_interaction builds it for an imported row."""
    opts = q.get("options") or []
    key = next((i for i, o in enumerate(opts) if o.get("is_correct")), None)
    return {"options": [{"id": f"option:{i}", "option_index": i, "option_text": o["text"]} for i, o in enumerate(opts)],
            "correct_option_id": f"option:{key}" if key is not None else None, "stimuli": []}


@pytest.mark.parametrize("group", sorted(KINDS))
def test_ci2_b_items_byte_identical_apart_from_interaction(group):
    assert _sha(_strip(_load(group))) == PINNED[group]


@pytest.mark.parametrize("group", UNTOUCHED)
def test_untouched_batches_unchanged_and_without_records(group):
    doc = _load(group)
    assert _sha(doc) == PINNED[group]
    assert not any(KEY in (q.get("metadata") or {}) for q in doc["questions"])


@pytest.mark.parametrize("group", sorted(KINDS))
def test_ci2_c_every_record_validates_against_its_question(group):
    recs = [(q, q["metadata"][KEY]) for q in _load(group)["questions"] if KEY in (q.get("metadata") or {})]
    assert len(recs) == COUNTS[group]
    for q, rec in recs:
        bq = _bank_question(q)
        assert rec["kind"] in KINDS[group], q["id"]
        assert interaction_meta.validate(rec, bq), q["id"]
        assert interaction_meta.cross_check_error(rec, bq) is None, q["id"]


@pytest.mark.parametrize("group", sorted(KINDS))
def test_ci2_c_importer_accepts_every_row(group):
    batch = f"QRE-GIR-REF-{group}"
    questions = conv.load_corpus(OUT, [batch])[batch]
    splits, errors = conv.case_splits(questions)
    assert not errors
    for q in questions:
        if KEY not in (q.get("metadata") or {}):
            continue
        row = conv.to_import_row(q, subject_id="00000000-0000-4000-8000-000000000001",
                                 topic_id="00000000-0000-4000-8000-000000000002",
                                 split=splits.get(q["id"]), batch=batch)
        assert row["metadata"][KEY] == q["metadata"][KEY]  # the converter carries the record through
        parsed, errs = conv._parse_row(row, 2)
        assert not errs, (q["id"], errs)


@pytest.mark.parametrize("group", ["ARR", "PUZ"])
def test_set_board_identical_on_every_question_of_its_set(group):
    sets: dict[str, list] = {}
    for q in _load(group)["questions"]:
        rec = (q.get("metadata") or {}).get(KEY)
        if rec:
            assert q.get("stimulus_group"), q["id"]
            sets.setdefault(q["stimulus_group"], []).append(rec)
    assert sets
    for gid, recs in sets.items():
        assert len(recs) >= 2 and all(r == recs[0] for r in recs), gid
        assert recs[0]["kind"] in interaction_meta.SET_LEVEL_KINDS
