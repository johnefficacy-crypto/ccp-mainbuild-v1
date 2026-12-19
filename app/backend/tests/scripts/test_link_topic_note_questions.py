"""NOTES-2 — scripts/link_topic_note_questions.py.

In-memory ``SBStub`` wrapped in a write/RPC recorder. Pins:

  * dry run (the default) writes nothing
  * each blocked reason, and any blocked row means nothing is written
  * a verified (or rejected) link is never changed
  * insert sets reviewer_status='pending' and relevance='primary'
  * an existing pending link with another key is updated, guarded
  * links with a null section_key are never touched
  * the script never calls a review RPC and never writes content_cards
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

from tests.persona_questions._stub import SBStub

_ROOT = Path(__file__).resolve().parents[4]
_SPEC = importlib.util.spec_from_file_location(
    "link_topic_note_questions", _ROOT / "scripts" / "link_topic_note_questions.py")
ltq = importlib.util.module_from_spec(_SPEC)
sys.modules.setdefault("link_topic_note_questions", ltq)
_SPEC.loader.exec_module(ltq)

_WRITE_OPS = ("insert", "update", "upsert", "delete")
CARD = "00000000-0000-4000-8000-0000000000c1"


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
        self.rpcs: list[str] = []

    def table(self, name):
        return _RecQuery(super().table(name), name, self.writes)

    def rpc(self, name, params=None):
        self.rpcs.append(name)
        return super().rpc(name, params)


def _card(**over):
    row = {
        "id": CARD, "card_code": "fin-tvm-annuities", "content_type": "topic_note",
        "body": {"sections": [{"key": "ordinary-annuity"}, {"key": "rates"}]},
        "reviewer_status": "pending", "is_active": False,
    }
    row.update(over)
    return row


def _q(qid, code="fin-tvm-annuities", key="rates", **meta):
    md = {"rubric_level": "L2", **meta}
    if code is not None or key is not None:
        md["source_note"] = {"card_code": code, "section_key": key}
    return {"id": qid, "metadata": md}


def _link(qid, *, key="rates", status="pending", card=CARD):
    return {"id": f"l-{qid}", "question_id": qid, "card_id": card, "section_key": key,
            "relevance": "primary", "reviewer_status": status}


def _db(questions=(), cards=None, links=()):
    return {
        "mock_question_bank": list(questions),
        "content_cards": [_card()] if cards is None else list(cards),
        "content_card_links": [dict(l) for l in links],
    }


def _run(sb, *extra):
    return ltq.main(list(extra), supabase=sb)


def test_dry_run_is_the_default_and_writes_nothing():
    sb = RecordingSB(_db([_q("q1"), _q("q2", key="ordinary-annuity")]))
    assert _run(sb) == 0
    assert sb.writes == [] and sb.rpcs == []
    assert sb.db["content_card_links"] == []


def test_insert_sets_pending_and_primary():
    sb = RecordingSB(_db([_q("q1"), _q("q2", key="ordinary-annuity")]))
    assert _run(sb, "--live") == 0
    assert sb.writes == [("content_card_links", "insert")] * 2
    rows = sorted(sb.db["content_card_links"], key=lambda r: r["question_id"])
    assert [(r["question_id"], r["section_key"]) for r in rows] == [("q1", "rates"), ("q2", "ordinary-annuity")]
    for r in rows:
        assert r["card_id"] == CARD
        assert r["reviewer_status"] == "pending"
        assert r["relevance"] == "primary"


def test_questions_without_source_note_are_ignored():
    plain = {"id": "q-plain", "metadata": {"rubric_level": "L1"}}
    sb = RecordingSB(_db([plain, {"id": "q-none", "metadata": None}, _q("q1")]))
    assert _run(sb, "--live") == 0
    assert [r["question_id"] for r in sb.db["content_card_links"]] == ["q1"]


def test_unchanged_link_writes_nothing():
    sb = RecordingSB(_db([_q("q1")], links=[_link("q1", key="rates")]))
    assert _run(sb, "--live") == 0
    assert sb.writes == []


def test_pending_link_with_other_key_is_updated():
    sb = RecordingSB(_db([_q("q1", key="ordinary-annuity")], links=[_link("q1", key="rates")]))
    assert _run(sb, "--live") == 0
    assert sb.writes == [("content_card_links", "update")]
    [link] = sb.db["content_card_links"]
    assert link["section_key"] == "ordinary-annuity"
    assert link["reviewer_status"] == "pending"


@pytest.mark.parametrize("status", ["verified", "rejected"])
def test_reviewed_link_is_never_changed(status):
    sb = RecordingSB(_db([_q("q1", key="ordinary-annuity")], links=[_link("q1", key="rates", status=status)]))
    assert _run(sb, "--live") == 1
    assert sb.writes == []
    assert sb.db["content_card_links"][0]["section_key"] == "rates"
    assert sb.db["content_card_links"][0]["reviewer_status"] == status


def test_verified_link_with_same_key_is_unchanged_not_blocked():
    sb = RecordingSB(_db([_q("q1")], links=[_link("q1", key="rates", status="verified")]))
    assert _run(sb, "--live") == 0
    assert sb.writes == []


def test_null_section_key_link_is_never_touched():
    sb = RecordingSB(_db([_q("q1")], links=[_link("q1", key=None)]))
    assert _run(sb, "--live") == 1
    assert sb.writes == []
    assert sb.db["content_card_links"][0]["section_key"] is None


def test_unrelated_null_key_links_are_left_alone():
    other = _link("q-strategy", key=None, card="strategy-card")
    sb = RecordingSB(_db([_q("q1")], links=[other]))
    assert _run(sb, "--live") == 0
    assert sb.db["content_card_links"][0] == other


@pytest.mark.parametrize("db,reason", [
    (_db([_q("q1", code="no-such-card")]), "not found"),
    (_db([_q("q1")], cards=[_card(content_type="reasoning_strategy", body=None)]), "not a topic_note"),
    (_db([_q("q1", key="ghost-key")]), "is not a section"),
    (_db([_q("q1", key="Bad_Key")]), "malformed source_note"),
    (_db([{"id": "q1", "metadata": {"source_note": "fin-tvm-annuities#rates"}}]), "malformed source_note"),
    (_db([_q("q1", key="ordinary-annuity")], links=[_link("q1", status="verified")]), "never changed"),
    (_db([_q("q1")], links=[_link("q1", key=None)]), "card-level link"),
])
def test_each_blocked_reason(db, reason):
    sb = RecordingSB(db)
    plan = ltq.build_plan(sb, ltq.read_source_questions(sb))
    [row] = plan
    assert row.action == "blocked"
    assert any(reason in r for r in row.reasons), row.reasons


def test_any_blocked_row_means_nothing_is_written():
    sb = RecordingSB(_db([_q("q1"), _q("q2", code="no-such-card"), _q("q3", key="ordinary-annuity")]))
    assert _run(sb, "--live") == 1
    assert sb.writes == []
    assert sb.db["content_card_links"] == []


def test_write_plan_refuses_a_blocked_plan():
    sb = RecordingSB(_db([_q("q1", code="nope")]))
    plan = ltq.build_plan(sb, ltq.read_source_questions(sb))
    with pytest.raises(ltq.LinkError):
        ltq.write_plan(sb, plan)


def test_never_reviews_and_never_writes_cards():
    sb = RecordingSB(_db([_q("q1"), _q("q2", key="ordinary-annuity")], links=[_link("q2", key="rates")]))
    assert _run(sb, "--live") == 0
    assert sb.rpcs == []
    assert {t for t, _op in sb.writes} == {"content_card_links"}
    assert all(l["reviewer_status"] == "pending" for l in sb.db["content_card_links"])
    code = (_ROOT / "scripts" / "link_topic_note_questions.py").read_text(encoding="utf-8").split('"""', 2)[2]
    assert ".rpc(" not in code
    assert '"verified"' not in code


def test_reads_page_through_many_questions(monkeypatch):
    monkeypatch.setattr(ltq, "PAGE", 2)
    qs = [_q(f"q{i}") for i in range(5)]
    sb = RecordingSB(_db(qs))
    assert len(ltq.read_source_questions(sb)) == 5


def test_json_plan_report(tmp_path, monkeypatch):
    monkeypatch.setattr(ltq, "REPORT_DIR", tmp_path / "reports")
    sb = RecordingSB(_db([_q("q1")]))
    assert _run(sb, "--json") == 0
    [report] = list((tmp_path / "reports").glob("link_topic_note_questions_*.json"))
    data = json.loads(report.read_text(encoding="utf-8"))
    assert data["live"] is False
    [row] = data["plan"]
    assert (row["question_id"], row["action"], row["section_key"]) == ("q1", "insert", "rates")


def test_zero_rows_planned_when_nothing_is_authored(capsys):
    sb = RecordingSB(_db([{"id": "q1", "metadata": {}}], cards=[]))
    assert _run(sb) == 0
    assert "0 rows planned" in capsys.readouterr().out


def test_help_needs_no_network(capsys):
    with pytest.raises(SystemExit) as exc:
        ltq.main(["--help"])
    assert exc.value.code == 0
    assert "Dry run by default" in capsys.readouterr().out
