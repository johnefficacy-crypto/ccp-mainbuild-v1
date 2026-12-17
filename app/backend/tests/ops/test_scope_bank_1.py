"""SCOPE-BANK-1 operator script — scripts/scope_bank_1.py with a stubbed CMS API."""
from __future__ import annotations

import copy
import importlib.util
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[4]
_spec = importlib.util.spec_from_file_location("scope_bank_1", _ROOT / "scripts" / "scope_bank_1.py")
sb1 = importlib.util.module_from_spec(_spec)
sys.modules["scope_bank_1"] = sb1
_spec.loader.exec_module(sb1)

SUBJ = {"banking": "s-bank", "financial-awareness": "s-fa", "costing": "s-cost"}


def _t(tid, subject, exams=None, *, parent=None, active=True, **meta):
    m = dict(meta)
    if exams is not None:
        m["exams"] = exams
    return {"id": tid, "subject_id": SUBJ[subject], "parent_topic_id": parent, "name": tid,
            "level": "microtopic" if parent else "topic", "is_active": active, "metadata": m,
            "slug": tid, "description": "keep me"}


def _world():
    return [
        _t("b1", "banking", ["ifsca"], source="cat"),
        _t("b1m", "banking", ["ifsca"], parent="b1"),
        _t("b2", "banking", ["ifsca", "bank"]),               # already done
        _t("b3", "banking", ["sebi"]),                         # no ifsca
        _t("b4", "banking", None),                             # no exams list
        _t("b5", "banking", ["ifsca"], active=False),          # inactive
        _t("f1", "financial-awareness", ["ifsca"]),
        _t("f1m", "financial-awareness", ["ifsca"], parent="f1"),
        _t("c1", "costing", ["sebi", "pfrda", "ifsca"]),       # other subject: never read
    ]


class FakeApi:
    def __init__(self, topics):
        self.topics = {t["id"]: t for t in topics}
        self.patches = []

    def wake(self, *a, **k):
        pass

    def offset_pages(self, path, params=None, limit=200):
        if path.endswith("/subjects"):
            return [{"id": v, "slug": k} for k, v in SUBJ.items()]
        return [copy.deepcopy(t) for t in self.topics.values() if t["subject_id"] == params["subject_id"]]

    def patch(self, path, body):
        tid = path.rsplit("/", 1)[1]
        self.patches.append((tid, body))
        assert set(body["payload"]) == {"metadata"}
        self.topics[tid]["metadata"] = copy.deepcopy(body["payload"]["metadata"])
        return {"row": copy.deepcopy(self.topics[tid])}


def _plan(api):
    return sb1.build_plan(*sb1.load(api, log=lambda *_: None))


def test_plan_appends_only_active_ifsca_topics_without_bank():
    plan = _plan(FakeApi(_world()))
    kinds = {s.topic["id"]: s.kind for s in plan.steps}
    assert kinds == {"b1": "append", "b1m": "append", "b2": "done", "b3": "skip_no_ifsca",
                     "b4": "skip_no_ifsca", "b5": "skip_inactive", "f1": "append", "f1m": "append"}
    assert "c1" not in kinds


def test_live_appends_only_bank_and_keeps_every_other_key(capsys):
    api = FakeApi(_world())
    before = copy.deepcopy(api.topics)
    sha = _plan(api).sha
    assert sb1.main(["--live", "--plan-sha", sha, "--no-wake"], api=api) == 0
    assert sorted(t for t, _ in api.patches) == ["b1", "b1m", "f1", "f1m"]
    for tid, t in api.topics.items():
        old = before[tid]
        if tid in {"b1", "b1m", "f1", "f1m"}:
            assert t["metadata"]["exams"] == [*old["metadata"]["exams"], "bank"]
            assert {k: v for k, v in t["metadata"].items() if k != "exams"} == \
                   {k: v for k, v in old["metadata"].items() if k != "exams"}
        else:
            assert t == old
        assert {k: v for k, v in t.items() if k != "metadata"} == {k: v for k, v in old.items() if k != "metadata"}
    assert {b["reason"] for _, b in api.patches} == {sb1.REASON}
    assert "Re-read: to append 0" in capsys.readouterr().out


def test_rerun_is_idempotent():
    api = FakeApi(_world())
    sb1.main(["--live", "--plan-sha", _plan(api).sha, "--no-wake"], api=api)
    n = len(api.patches)
    plan = _plan(api)
    assert plan.of("append") == []
    assert sb1.main(["--live", "--plan-sha", plan.sha, "--no-wake"], api=api) == 0
    assert len(api.patches) == n


def test_live_refuses_on_plan_sha_drift():
    api = FakeApi(_world())
    sha = _plan(api).sha
    api.topics["f1"]["metadata"]["note"] = "edited since the dry run"
    assert sb1.main(["--live", "--plan-sha", sha, "--no-wake"], api=api) == 3
    assert api.patches == []


def test_live_needs_a_plan_sha():
    assert sb1.main(["--live", "--no-wake"], api=FakeApi(_world())) == 2


def test_dry_run_writes_nothing():
    api = FakeApi(_world())
    assert sb1.main(["--no-wake"], api=api) == 0
    assert api.patches == []


def test_missing_subject_stops():
    with pytest.raises(sb1.Stop, match="financial-awareness"):
        sb1.build_plan({"banking": {"id": "s-bank"}}, {})


def test_appended_metadata_refuses_a_topic_without_ifsca():
    with pytest.raises(sb1.Stop):
        sb1.appended_metadata(_t("x", "banking", ["sebi"]))
