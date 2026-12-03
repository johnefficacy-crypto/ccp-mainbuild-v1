"""ELIG-2 L4 — admin route linking a stream to a cycle (``exam_cycle_streams``).

Create / duplicate / cross-exam / patch-demotes, all audited and dropping the
evaluator's rules cache. There is no DELETE: a stream a cycle does not offer is
linked with ``availability='not_offered'``.
"""
from __future__ import annotations

import pytest

from app.api import admin_exam_eligibility as admin_api
from tests.exam_eligibility.test_admin_elig_1 import (
    _BASE,
    CYCLE,
    FOREIGN_STREAM,
    LOOSE_STREAM,
    STREAM,
    _audits,
    _client,
    _RpcStub,
    _verified_rule,
    _world,
)

_URL = f"{_BASE}/cycles/{CYCLE}/streams"
_UNKNOWN = "99999999-0000-4000-8000-000000000009"


@pytest.fixture
def cache_drops(monkeypatch):
    calls = {"n": 0}
    monkeypatch.setattr(admin_api, "invalidate_eligibility_rules_cache",
                        lambda: calls.__setitem__("n", calls["n"] + 1))
    return calls


def _link(sb, stream_id=STREAM):
    return next(r for r in sb.db["exam_cycle_streams"]
                if r["exam_cycle_id"] == CYCLE and r["stream_id"] == stream_id)


def test_create_cycle_stream(cache_drops):
    sb = _RpcStub(_world())
    r = _client(sb).post(_URL, json={"stream_id": LOOSE_STREAM, "availability": "offered",
                                     "vacancy_count": 12, "metadata": {"note": "Advt 01/2026"}})
    assert r.status_code == 200, r.text
    row = r.json()["cycle_stream"]
    assert (row["exam_cycle_id"], row["stream_id"], row["availability"], row["vacancy_count"],
            row["metadata"]) == (CYCLE, LOOSE_STREAM, "offered", 12, {"note": "Advt 01/2026"})
    assert _link(sb, LOOSE_STREAM)["availability"] == "offered"
    audit = _audits(sb, "exam_cycle_stream.create")
    assert len(audit) == 1 and audit[0]["entity_type"] == "exam_cycle_stream"
    assert audit[0]["actor_id"] == "admin-1" and cache_drops["n"] == 1


def test_create_cycle_stream_duplicate_is_409(cache_drops):
    sb = _RpcStub(_world())
    r = _client(sb).post(_URL, json={"stream_id": STREAM, "availability": "expected"})
    assert r.status_code == 409
    assert r.json()["detail"]["code"] == "CYCLE_STREAM_EXISTS"
    assert len(sb.db["exam_cycle_streams"]) == 1
    assert not _audits(sb, "exam_cycle_stream.create") and cache_drops["n"] == 0


def test_create_cycle_stream_cross_exam_is_422(cache_drops):
    sb = _RpcStub(_world())
    c = _client(sb)
    for stream_id in (FOREIGN_STREAM, _UNKNOWN):
        r = c.post(_URL, json={"stream_id": stream_id, "availability": "offered"})
        assert r.status_code == 422, r.text
        assert r.json()["detail"]["error"] == "stream_not_in_exam"
        assert r.json()["detail"]["errors"][0]["path"] == "stream_id"
    assert len(sb.db["exam_cycle_streams"]) == 1 and cache_drops["n"] == 0


@pytest.mark.parametrize("body", [
    {"stream_id": LOOSE_STREAM, "availability": "maybe"},
    {"stream_id": LOOSE_STREAM, "availability": "offered", "vacancy_count": -1},
    {"stream_id": LOOSE_STREAM, "availability": "offered", "vacancy_count": 1.5},
    {"stream_id": LOOSE_STREAM, "availability": "offered", "metadata": ["x"]},
    {"stream_id": LOOSE_STREAM, "availability": "offered", "status": "active"},
    {"stream_id": LOOSE_STREAM},
    {"availability": "offered"},
])
def test_create_cycle_stream_rejects_bad_input(body):
    sb = _RpcStub(_world())
    assert _client(sb).post(_URL, json=body).status_code == 422
    assert len(sb.db["exam_cycle_streams"]) == 1


def test_cycle_stream_unknown_cycle_is_404():
    c = _client(_RpcStub(_world()))
    base = f"{_BASE}/cycles/{_UNKNOWN}/streams"
    assert c.get(base).status_code == 404
    assert c.post(base, json={"stream_id": STREAM, "availability": "offered"}).status_code == 404
    assert c.patch(f"{base}/{STREAM}", json={"availability": "offered"}).status_code == 404
    assert c.patch(f"{_URL}/{LOOSE_STREAM}", json={"availability": "offered"}).status_code == 404


def test_list_cycle_streams():
    sb = _RpcStub(_world())
    c = _client(sb)
    c.post(_URL, json={"stream_id": LOOSE_STREAM, "availability": "not_offered"})
    items = c.get(_URL).json()["items"]
    assert [(i["stream_id"], i.get("availability")) for i in items] == [
        (STREAM, None), (LOOSE_STREAM, "not_offered")]


def test_patch_availability_demotes_verified_rules_of_that_stream(cache_drops):
    sb = _RpcStub(_world())
    _link(sb)["availability"] = "offered"
    _verified_rule(sb, stream_id=STREAM)                           # verified, this stream
    _verified_rule(sb, id="r-wide", stream_id=None)                # cycle-wide: untouched
    _verified_rule(sb, id="r-draft", stream_id=STREAM, reviewer_status="draft",
                   rule_type="reserved_posts")
    r = _client(sb).patch(f"{_URL}/{STREAM}", json={"availability": "not_offered"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["cycle_stream"]["availability"] == "not_offered"
    rules = {x["id"]: x for x in sb.db["exam_cycle_stream_eligibility"]}
    demoted = [k for k, v in rules.items() if k not in ("r-wide", "r-draft")]
    assert body["demoted_rule_ids"] == demoted and len(demoted) == 1
    assert rules[demoted[0]]["reviewer_status"] == "draft"
    assert rules[demoted[0]]["verified_at"] is None and rules[demoted[0]]["verified_by"] is None
    assert rules["r-wide"]["reviewer_status"] == "verified"
    audit = _audits(sb, "eligibility_cycle_rule.demote")
    assert len(audit) == 1 and audit[0]["entity_id"] == demoted[0]
    assert audit[0]["old_value"]["reviewer_status"] == "verified"
    assert "offered -> not_offered" in audit[0]["notes"]
    assert len(_audits(sb, "exam_cycle_stream.update")) == 1 and cache_drops["n"] == 1


def test_patch_without_availability_change_keeps_rules_verified(cache_drops):
    sb = _RpcStub(_world())
    _link(sb)["availability"] = "offered"
    _verified_rule(sb, stream_id=STREAM)
    c = _client(sb)
    r = c.patch(f"{_URL}/{STREAM}", json={"vacancy_count": 40, "metadata": {"pwbd": "A"},
                                          "availability": "offered"})
    assert r.status_code == 200, r.text
    assert r.json()["demoted_rule_ids"] == []
    assert (_link(sb)["vacancy_count"], _link(sb)["metadata"]) == (40, {"pwbd": "A"})
    assert sb.db["exam_cycle_stream_eligibility"][0]["reviewer_status"] == "verified"
    assert not _audits(sb, "eligibility_cycle_rule.demote")
    # vacancy_count can be cleared; an empty patch is rejected.
    assert c.patch(f"{_URL}/{STREAM}", json={"vacancy_count": None}).status_code == 200
    assert _link(sb)["vacancy_count"] is None
    assert c.patch(f"{_URL}/{STREAM}", json={}).status_code == 422
    assert c.patch(f"{_URL}/{STREAM}", json={"availability": "gone"}).status_code == 422


def test_there_is_no_delete_route():
    r = _client(_RpcStub(_world())).delete(f"{_URL}/{STREAM}")
    assert r.status_code == 405
