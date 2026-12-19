"""EI-PERF-2: work_queue.aggregate(include_details=False) is one RPC.

No database: a recording client proves the call shape and the fail-closed
mapping. SQL-vs-Python parity on real Postgres lives in
test_ei_perf_2_console_aggregate_integration.py.
"""
from __future__ import annotations

import pytest

from app.core.errors import DatabaseError
from app.exam_intelligence import work_queue as wq
from tests.persona_questions._stub import SBStub


def _row(eid, **over):
    base = dict.fromkeys(wq._SLOT_KEYS, 0)
    base.update(over)
    return {"exam_id": eid, **base}


class _Rec:
    def __init__(self, data=None, exc=None):
        self.data, self.exc = data, exc
        self.rpc_calls: list[tuple[str, dict]] = []
        self.table_calls: list[str] = []

    def rpc(self, name, params):
        self.rpc_calls.append((name, params))
        rec = self

        class _Call:
            @staticmethod
            def execute():
                if rec.exc:
                    raise rec.exc

                class _E:
                    data = rec.data
                return _E

        return _Call

    def table(self, name):
        self.table_calls.append(name)
        raise AssertionError(f"unexpected table read {name}")


def test_one_rpc_no_table_reads_and_slot_shape():
    sb = _Rec([_row("b", phase_count=2, stale_review_count=1), _row("a", verified_pyq_count=3)])
    agg = wq.aggregate(sb, [{"id": "b"}, {"id": "a"}, {"id": None}, {"id": "b"}])
    assert sb.rpc_calls == [("exam_intel_console_aggregate", {"p_exam_ids": ["a", "b"]})]
    assert sb.table_calls == []
    assert list(agg) == ["b", "a"]
    assert agg["b"] == {**dict.fromkeys(wq._SLOT_KEYS, 0), "phase_count": 2, "stale_review_count": 1}
    assert agg["a"] == {**dict.fromkeys(wq._SLOT_KEYS, 0), "verified_pyq_count": 3}
    assert all(set(v) == set(wq._SLOT_KEYS) for v in agg.values())


def test_no_exams_makes_no_call():
    sb = _Rec([])
    assert wq.aggregate(sb, []) == {}
    assert sb.rpc_calls == [] and sb.table_calls == []


def test_missing_exam_in_result_fails_closed():
    sb = _Rec([_row("a")])
    with pytest.raises(DatabaseError):
        wq.aggregate(sb, [{"id": "a"}, {"id": "b"}])


def test_rpc_failure_raises_databaseerror():
    sb = _Rec(exc=RuntimeError("boom"))
    with pytest.raises(DatabaseError):
        wq.aggregate(sb, [{"id": "a"}])


def test_include_details_path_stays_python():
    db = {t: [] for t in ("exam_phases", "exam_topic_coverage", "syllabus_topic_mentions",
                          "exam_policy_updates", "pyq_papers", "pyq_questions",
                          "pyq_question_topic_tags", "pyq_options")}
    db["exam_phases"] = [{"id": "p1", "exam_id": "e"}]

    class _NoRpc(SBStub):
        def rpc(self, name, params=None):
            raise AssertionError("include_details=True must not call the RPC")

    agg = wq.aggregate(_NoRpc(db), [{"id": "e"}], include_details=True)
    assert agg["e"]["phase_count"] == 1 and "pending_by_area" in agg["e"]
