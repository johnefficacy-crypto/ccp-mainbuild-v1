"""EWP-SW-3 — scripts/load_learner_text_prompts.py.

Pins:
  a  dry run performs zero writes and prints a plan sha
  b  --live needs --plan-sha; a different sha writes nothing
  c  live insert shape: four prompts, metadata.source='learner_text',
     reviewer_status='pending', is_active=False; one GLOBAL active target for
     sentence_construction only; paragraph prompts carry the paragraph_release
     note; precis/summary reference the seeded rubric
  d  re-run is idempotent: everything 'exists', nothing written
  e  a missing topic blocks the plan and nothing is written
  f  never calls an RPC (no review, no activation), never updates or deletes
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from tests.persona_questions._stub import SBStub

_ROOT = Path(__file__).resolve().parents[4]
_SPEC = importlib.util.spec_from_file_location(
    "load_learner_text_prompts", _ROOT / "scripts" / "load_learner_text_prompts.py")
ltp = importlib.util.module_from_spec(_SPEC)
sys.modules.setdefault("load_learner_text_prompts", ltp)
_SPEC.loader.exec_module(ltp)

SUBJ = "00000000-0000-4000-8000-0000000000e1"
TOPICS = {
    "sentence-construction": "00000000-0000-4000-8000-000000000101",
    "paragraph-writing": "00000000-0000-4000-8000-000000000102",
    "precis-writing": "00000000-0000-4000-8000-000000000103",
    "comprehension-summary": "00000000-0000-4000-8000-000000000104",
}


class RecordingSB(SBStub):
    def __init__(self, db):
        super().__init__(db)
        self.ops: list[tuple[str, str]] = []
        self.rpcs: list[str] = []

    def table(self, name):
        q = super().table(name)
        log = self.ops
        for op in ("insert", "update", "upsert", "delete"):
            orig = getattr(q, op)

            def wrapped(*a, _orig=orig, _op=op, **k):
                log.append((name, _op))
                return _orig(*a, **k)
            setattr(q, op, wrapped)
        return q

    def rpc(self, name, params=None):
        self.rpcs.append(name)
        return super().rpc(name, params)


def _db(drop_topic: str | None = None):
    return {
        "subjects": [{"id": SUBJ, "slug": "english-language", "is_active": True}],
        "topics": [
            {"id": tid, "slug": slug, "subject_id": SUBJ, "level": "topic", "is_active": True}
            for slug, tid in TOPICS.items() if slug != drop_topic
        ],
        "writing_prompts": [],
        "writing_prompt_targets": [],
        "writing_rubrics": [],
    }


def _sha(sb, capsys) -> str:
    assert ltp.main([], supabase=sb) == 0
    out = capsys.readouterr().out
    return out.split("plan sha: ")[1].split()[0]


def test_dry_run_writes_nothing(capsys):
    sb = RecordingSB(_db())
    sha = _sha(sb, capsys)
    assert len(sha) == 16
    assert sb.ops == [] and sb.rpcs == []


def test_live_requires_matching_sha(capsys):
    sb = RecordingSB(_db())
    assert ltp.main(["--live"], supabase=sb) == 2
    assert ltp.main(["--live", "--plan-sha", "deadbeefdeadbeef"], supabase=sb) == 1
    assert sb.ops == []


def test_live_insert_shape(capsys):
    sb = RecordingSB(_db())
    sha = _sha(sb, capsys)
    assert ltp.main(["--live", "--plan-sha", sha], supabase=sb) == 0
    assert sb.rpcs == []
    assert {op for _t, op in sb.ops} == {"insert"}

    prompts = {p["exercise_type"]: p for p in sb.db["writing_prompts"]}
    assert set(prompts) == {"sentence_construction", "paragraph_writing",
                            "precis_practice", "summary_writing"}
    for p in prompts.values():
        assert p["metadata"]["source"] == "learner_text"
        assert p["metadata"]["external_key"] == ltp.external_key(p["exercise_type"])
        assert p["reviewer_status"] == "pending" and p["is_active"] is False
        assert p["subject_id"] == SUBJ and p["prompt_text"].strip()
        assert p["required_sentence_count"] == 1
        assert not any(k.startswith("_") for k in p)

    sc = prompts["sentence_construction"]
    assert (sc["min_words"], sc["max_words"]) == (15, 80)
    assert sc["metadata"]["max_sentences"] == 3
    assert sc["topic_id"] == TOPICS["sentence-construction"]
    assert "note" not in sc["metadata"]

    for t in ("paragraph_writing", "precis_practice", "summary_writing"):
        assert "paragraph_release" in prompts[t]["metadata"]["note"]

    (rubric,) = sb.db["writing_rubrics"]
    assert prompts["precis_practice"]["rubric_id"] == rubric["id"]
    assert prompts["summary_writing"]["rubric_id"] == rubric["id"]
    assert prompts["paragraph_writing"]["rubric_id"] is None
    assert prompts["precis_practice"]["metadata"]["compression_band"] == [0.30, 0.40]

    (target,) = sb.db["writing_prompt_targets"]
    assert target["prompt_id"] == sc["id"]
    assert target["is_global"] is True and target["applicability_status"] == "active"
    assert target["exam_id"] is target["exam_family_id"] is target["exam_phase_id"] is None


def test_rerun_is_idempotent(capsys):
    sb = RecordingSB(_db())
    sha = _sha(sb, capsys)
    assert ltp.main(["--live", "--plan-sha", sha], supabase=sb) == 0
    capsys.readouterr()
    sb.ops.clear()
    plan = ltp.build_plan(sb)
    assert {r.action for r in plan.rows} == {"exists"}
    sha2 = _sha(sb, capsys)
    assert ltp.main(["--live", "--plan-sha", sha2], supabase=sb) == 0
    assert sb.ops == []
    assert len(sb.db["writing_prompts"]) == 4 and len(sb.db["writing_prompt_targets"]) == 1


def test_existing_prompt_without_target_gets_target_only(capsys):
    sb = RecordingSB(_db())
    sha = _sha(sb, capsys)
    ltp.main(["--live", "--plan-sha", sha], supabase=sb)
    sb.db["writing_prompt_targets"].clear()
    plan = ltp.build_plan(sb)
    assert [(r.kind, r.action) for r in plan.rows if r.action == "insert"] == [("target", "insert")]


def test_missing_topic_blocks_everything(capsys):
    sb = RecordingSB(_db(drop_topic="precis-writing"))
    assert ltp.main([], supabase=sb) == 1
    assert "blocked: topic 'precis-writing'" in capsys.readouterr().out
    assert ltp.main(["--live", "--plan-sha", "x"], supabase=sb) == 1
    assert sb.ops == []


def test_foreign_row_under_key_blocks(capsys):
    db = _db()
    db["writing_prompts"].append({
        "id": "p-x", "subject_id": SUBJ, "exercise_type": "paragraph_writing",
        "metadata": {"external_key": ltp.external_key("sentence_construction")},
    })
    sb = RecordingSB(db)
    assert ltp.main([], supabase=sb) == 1
    assert sb.ops == []
