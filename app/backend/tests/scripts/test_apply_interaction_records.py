"""CNT-IPL-2 (CI2-e) — scripts/apply_interaction_records.py.

The live bank is the shared in-memory ``SBStub`` seeded the way the importer
seeds it: each corpus item becomes a ``mock_question_bank`` row (question text,
``metadata.batch`` / ``metadata.corpus_id``, ``correct_option_id``) plus its
``mock_question_options``, built with the converter's own ``to_import_row`` and
the importer's own ``_parse_row``. Records are removed from the seeded metadata
(rows imported before CNT-IPL-2 carry none).

Pins: plan building; the hash guard blocks a changed row; the merge keeps every
other metadata key; a plan-sha mismatch refuses; a dry run writes nothing; an
already-current row is "unchanged".
"""
from __future__ import annotations

import copy
import importlib.util
import json
import sys
import uuid
from pathlib import Path

import pytest

from tests.persona_questions._stub import SBStub

_ROOT = Path(__file__).resolve().parents[4]
_SPEC = importlib.util.spec_from_file_location("apply_interaction_records", _ROOT / "scripts" / "apply_interaction_records.py")
air = importlib.util.module_from_spec(_SPEC)
sys.modules.setdefault("apply_interaction_records", air)
_SPEC.loader.exec_module(air)

QRE_OUT = _ROOT / "workbench" / "corpus" / "qre" / "out"
BATCH = "QRE-GIR-REF-DIR"
_WRITE_OPS = ("insert", "update", "upsert", "delete")


class _RecQuery:
    def __init__(self, inner, name, log):
        self._inner, self._name, self._log = inner, name, log

    def __getattr__(self, attr):
        target = getattr(self._inner, attr)
        if not callable(target):
            return target

        def call(*a, **k):
            if attr in _WRITE_OPS:
                self._log.append((self._name, attr))
            out = target(*a, **k)
            return self if out is self._inner else out

        return call


class RecordingSB(SBStub):
    def __init__(self, db):
        super().__init__(db)
        self.writes: list[tuple[str, str]] = []

    def table(self, name):
        return _RecQuery(super().table(name), name, self.writes)


@pytest.fixture
def corpus_dir(tmp_path: Path) -> Path:
    """A small DIR batch: six items with a record, two without."""
    data = json.loads((QRE_OUT / f"{BATCH}.json").read_text(encoding="utf-8"))
    with_rec = [q for q in data["questions"] if "interaction" in (q.get("metadata") or {})][:6]
    without = [q for q in data["questions"] if "interaction" not in (q.get("metadata") or {})][:2]
    data["questions"] = with_rec + without
    (tmp_path / f"{BATCH}.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return tmp_path


def _seed(corpus_dir: Path, *, skip: int = 0) -> tuple[dict, dict]:
    """The live bank for the batch, imported before the records existed. ``skip`` items are left out."""
    conv = air.conv
    db = {"mock_question_bank": [], "mock_question_options": []}
    records = {}
    questions = conv.load_corpus(corpus_dir, [BATCH])[BATCH]
    splits, _ = conv.case_splits(questions)
    for q in questions[skip:]:
        row = conv.to_import_row(q, subject_id=air._DUMMY_SUBJECT, topic_id=air._DUMMY_TOPIC,
                                 split=splits.get(q["id"]), batch=BATCH)
        parsed, errors = air._parse_row(row, 2)
        assert not errors, errors
        meta = copy.deepcopy(parsed["metadata"])
        rec = meta.pop("interaction", None)
        if rec:
            records[q["id"]] = rec
        meta["band"] = meta.get("band", 1)  # a key the applier must keep
        qid = str(uuid.uuid4())
        bank = {"id": qid, "question_text": parsed["question_text"], "metadata": meta,
                "numeric_answer": parsed.get("numeric_answer"), "correct_option_id": None,
                "reviewer_status": "draft", "updated_at": "2026-12-01T00:00:00+00:00",
                "explanation": parsed.get("explanation")}
        for o in parsed["options"]:
            oid = str(uuid.uuid4())
            db["mock_question_options"].append({"id": oid, "question_id": qid, **o})
            if o["is_correct"]:
                bank["correct_option_id"] = oid
        db["mock_question_bank"].append(bank)
    return db, records


def _run(sb, corpus_dir, *argv):
    return air.main(["--batch", BATCH, *argv], supabase=sb, corpus_dirs=[corpus_dir])


def _plan(sb, corpus_dir):
    return air.build_plan(sb, air.corpus_items([BATCH], [corpus_dir]))


def test_plan_lists_every_record_as_update_or_missing(corpus_dir):
    db, records = _seed(corpus_dir, skip=1)
    plan = _plan(RecordingSB(db), corpus_dir)
    assert len(plan) == 6 and len(records) == 5
    assert air.counts(plan) == {"update": 5, "unchanged": 0, "blocked": 0, "missing": 1}
    assert all(r.row_id for r in plan if r.action == "update")
    assert {r.kind for r in plan} == {"direction_plot"}


def test_dry_run_writes_nothing(corpus_dir, capsys):
    db, _ = _seed(corpus_dir)
    sb = RecordingSB(db)
    before = copy.deepcopy(db)
    assert _run(sb, corpus_dir) == 0
    assert sb.writes == [] and db == before
    out = capsys.readouterr().out
    assert "DRY RUN" in out and "plan sha: " in out


def test_live_merges_only_the_interaction_key(corpus_dir):
    db, records = _seed(corpus_dir)
    sb = RecordingSB(db)
    sha = air.plan_sha(_plan(sb, corpus_dir))
    before = {r["id"]: copy.deepcopy(r) for r in db["mock_question_bank"]}
    opts_before = copy.deepcopy(db["mock_question_options"])
    assert _run(sb, corpus_dir, "--live", "--plan-sha", sha) == 0
    assert set(sb.writes) == {("mock_question_bank", "update")} and len(sb.writes) == 6
    assert db["mock_question_options"] == opts_before
    for row in db["mock_question_bank"]:
        old = before[row["id"]]
        cid = old["metadata"]["corpus_id"]
        expect_meta = dict(old["metadata"])
        if cid in records:
            expect_meta["interaction"] = records[cid]
        assert row["metadata"] == expect_meta  # every other metadata key kept
        assert {k: v for k, v in row.items() if k != "metadata"} == {k: v for k, v in old.items() if k != "metadata"}


def test_current_row_is_unchanged_and_not_written(corpus_dir):
    db, records = _seed(corpus_dir)
    for row in db["mock_question_bank"]:
        cid = row["metadata"]["corpus_id"]
        if cid in records:
            row["metadata"]["interaction"] = copy.deepcopy(records[cid])
    sb = RecordingSB(db)
    plan = _plan(sb, corpus_dir)
    assert air.counts(plan) == {"update": 0, "unchanged": 6, "blocked": 0, "missing": 0}
    assert _run(sb, corpus_dir, "--live", "--plan-sha", air.plan_sha(plan)) == 0
    assert sb.writes == []


@pytest.mark.parametrize("change", ["stem", "option", "key"])
def test_guard_blocks_a_changed_row(corpus_dir, change):
    db, records = _seed(corpus_dir)
    row = next(r for r in db["mock_question_bank"]
               if r["metadata"]["corpus_id"] in records and r["correct_option_id"])
    opts = [o for o in db["mock_question_options"] if o["question_id"] == row["id"]]
    if change == "stem":
        row["question_text"] += " (edited)"
    elif change == "option":
        next(o for o in opts if o["id"] != row["correct_option_id"])["option_text"] += "!"
    else:
        row["correct_option_id"] = next(o for o in opts if o["id"] != row["correct_option_id"])["id"]
    sb = RecordingSB(db)
    plan = _plan(sb, corpus_dir)
    blocked = [r for r in plan if r.action == "blocked"]
    assert [r.row_id for r in blocked] == [row["id"]]
    assert "guard" in blocked[0].reasons[0]
    # the blocked row is never written, even live
    assert _run(sb, corpus_dir, "--live", "--plan-sha", air.plan_sha(plan)) == 1
    assert "interaction" not in row["metadata"]
    assert len(sb.writes) == 5


def test_plan_sha_mismatch_refuses_every_write(corpus_dir, capsys):
    db, _ = _seed(corpus_dir)
    sb = RecordingSB(db)
    sha = air.plan_sha(_plan(sb, corpus_dir))
    db["mock_question_bank"][0]["metadata"]["interaction"] = {"kind": "direction_plot"}  # live drift after the dry run
    assert _run(sb, corpus_dir, "--live", "--plan-sha", sha) == 1
    assert sb.writes == []
    assert "plan sha mismatch" in capsys.readouterr().out


def test_live_without_plan_sha_is_a_usage_error(corpus_dir):
    db, _ = _seed(corpus_dir)
    sb = RecordingSB(db)
    assert _run(sb, corpus_dir, "--live") == 2
    assert sb.writes == []


def test_two_live_rows_for_one_key_block(corpus_dir):
    db, _ = _seed(corpus_dir)
    dup = copy.deepcopy(db["mock_question_bank"][0])
    dup["id"] = str(uuid.uuid4())
    db["mock_question_bank"].append(dup)
    plan = _plan(RecordingSB(db), corpus_dir)
    assert air.counts(plan)["blocked"] == 1
    assert "2 live rows" in next(r for r in plan if r.action == "blocked").reasons[0]


def test_default_batches_are_the_seven_reasoning_groups():
    assert air.DEFAULT_BATCHES == tuple(f"QRE-GIR-REF-{g}" for g in ("ARR", "PUZ", "SYL", "INQ", "BLD", "DIR", "COD"))
