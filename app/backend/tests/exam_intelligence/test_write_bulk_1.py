"""WRITE-BULK-1: bulk review of writing prompts, and prompt rotation at launch.

Bulk review (``POST /api/admin/content-studio/writing-prompts/bulk-review``):
  * runs every row through the SAME helpers as the single review / activate
    endpoints, so the RPC calls (and therefore the audit rows the RPCs write)
    are identical to doing it by hand;
  * rows are independent: a row that fails is reported, the others go ahead;
  * needs content_studio.review, plus content_studio.activate for
    verify_activate; at most 200 ids per call; reason required.

The RPC stub below mirrors the parts of ``cms_review_writing_prompt`` (migration
215) and ``cms_activate_writing_prompt`` (migration 226) the router relies on:
the CAS on updated_at + expected status, the audit row, and the activation
blockers. Their real behaviour is proven against Postgres in
``tests/study_os/test_content_studio_ops_pg_behaviour.py`` and
``tests/study_os/test_ewp_activation_lifecycle_pg_behaviour.py``.

Rotation: ``subject_launch.pick_least_recent`` picks a never-started prompt
first, then the oldest, so successive launches walk every live prompt.
"""
from __future__ import annotations

import itertools

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import content_studio as cs
from app.api import writing_practice as wp
from app.core.auth import get_current_user
from app.study_os.writing_practice import subject_launch
from tests.exam_intelligence.test_content_studio_writing_prompts import CSSBStub, _CSQuery
from tests.persona_questions._stub import SBStub, _Exec

_URL = "/api/admin/content-studio/writing-prompts/bulk-review"
REVIEW, ACTIVATE, AUTHOR = cs.PERM_REVIEW, cs.PERM_ACTIVATE, cs.PERM_AUTHOR
_REASON = "Read through: clear, correct and on-syllabus."
_T0 = "2026-12-01T00:00:00+00:00"
_clock = itertools.count(1)


def _pid(n: int) -> str:
    return f"00000000-0000-0000-0000-{n:012d}"


def _prompt(n: int, *, status="pending", active=False, target=True, exercise_type="sentence_construction"):
    return {"id": _pid(n), "reviewer_status": status, "is_active": active, "updated_at": _T0,
            "exercise_type": exercise_type, "subject_id": "s1", "topic_id": None, "metadata": {},
            "_target": target}


class _Rpc:
    def __init__(self, stub, fn, params):
        self.stub, self.fn, self.params = stub, fn, params

    def execute(self):
        self.stub.rpc_calls.append((self.fn, dict(self.params)))
        return _Exec(getattr(self.stub, "_" + self.fn)(self.params))


class BulkStub(CSSBStub):
    """CSSBStub whose two RPCs behave like the real ones on the in-memory rows."""

    def rpc(self, fn_name, params=None):
        return _Rpc(self, fn_name, params or {})

    def table(self, name):
        return _CSQuery(name, self.db)

    def _row(self, pid):
        return next((r for r in self.db["writing_prompts"] if r["id"] == pid), None)

    def _audit(self, p, action, old, new):
        self.db["admin_audit_logs"].append({
            "actor_id": p["p_actor_user_id"], "actor_email": p["p_actor_email"], "action": action,
            "entity_type": "writing_prompt", "entity_id": p["p_prompt_id"],
            "old_value": old, "new_value": new, "notes": p["p_reason"]})

    def _touch(self, row):
        row["updated_at"] = f"2026-12-02T00:00:{next(_clock) % 60:02d}+00:00#{next(_clock)}"

    def _cms_review_writing_prompt(self, p):
        row = self._row(p["p_prompt_id"])
        if row is None:
            raise RuntimeError("not_found: writing_prompt does not exist")
        if row["updated_at"] != p["p_expected_updated_at"] or row["reviewer_status"] != p["p_expected_status"]:
            raise RuntimeError("concurrent_modification: prompt changed since read")
        old = row["reviewer_status"]
        row["reviewer_status"] = p["p_new_status"]
        if p["p_new_status"] != "verified":
            row["is_active"] = False
        self._touch(row)
        self._audit(p, "writing_prompt_status_transition", {"reviewer_status": old},
                    {"reviewer_status": p["p_new_status"]})
        return {"ok": True, "audit_id": "aud", "prompt_id": row["id"], "prev_status": old,
                "new_status": p["p_new_status"], "is_active": row["is_active"]}

    def _cms_activate_writing_prompt(self, p):
        row = self._row(p["p_prompt_id"])
        if row is None:
            raise RuntimeError("not_found: writing_prompt does not exist")
        if row["updated_at"] != p["p_expected_updated_at"]:
            raise RuntimeError("concurrent_modification: prompt changed since read")
        blockers = []
        if row["reviewer_status"] != "verified":
            blockers.append("prompt_not_verified")
        if row["is_active"]:
            blockers.append("already_active")
        if not row["_target"]:
            blockers.append("no_active_applicability_target")
        if row["exercise_type"] != "sentence_construction":
            blockers.append("semantic_evaluator_not_live")
        if blockers:
            return {"eligible": False, "prompt_id": row["id"], "blockers": blockers}
        row["is_active"] = True
        self._touch(row)
        self._audit(p, "writing_prompt_activate", {"is_active": False}, {"is_active": True})
        return {"eligible": True, "ok": True, "audit_id": "aud", "prompt_id": row["id"], "is_active": True}


def _client(sb, *, permissions=(REVIEW, ACTIVATE), role="admin"):
    app = FastAPI()
    app.include_router(cs.router, prefix="/api")
    cs.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    app.dependency_overrides[cs._flag_enabled] = lambda: None
    app.dependency_overrides[get_current_user] = lambda: {
        "id": "op-1", "email": "op@example.com", "role": role,
        "permissions": list(permissions), "is_anonymous": False}
    return TestClient(app, raise_server_exceptions=False)


def _stub(*prompts):
    return BulkStub({"writing_prompts": list(prompts), "writing_prompt_targets": [], "admin_audit_logs": []})


def _body(sb, ids, action="verify_activate", reason=_REASON):
    tokens = {r["id"]: r["updated_at"] for r in sb.db["writing_prompts"] if r["id"] in ids}
    return {"ids": ids, "action": action, "reason": reason, "expected_updated_at": tokens}


# ── Bulk review ─────────────────────────────────────────────────────────────


def test_verify_activate_three_pending_prompts_all_go_live():
    sb = _stub(_prompt(1), _prompt(2), _prompt(3))
    ids = [_pid(1), _pid(2), _pid(3)]
    res = _client(sb).post(_URL, json=_body(sb, ids))
    assert res.status_code == 200, res.text
    out = res.json()
    assert (out["requested"], out["succeeded"], out["failed"]) == (3, 3, 0)
    assert [r["id"] for r in out["results"]] == ids
    assert all(r["ok"] and r["is_active"] and r["reviewer_status"] == "verified" for r in out["results"])
    assert all(r["reviewer_status"] == "verified" and r["is_active"] for r in sb.db["writing_prompts"])
    # One review audit row and one activation audit row per prompt.
    actions = sorted(a["action"] for a in sb.db["admin_audit_logs"])
    assert actions == ["writing_prompt_activate"] * 3 + ["writing_prompt_status_transition"] * 3


def test_mixed_batch_rejected_row_fails_others_succeed():
    sb = _stub(_prompt(1), _prompt(2, status="rejected"), _prompt(3))
    res = _client(sb).post(_URL, json=_body(sb, [_pid(1), _pid(2), _pid(3)]))
    assert res.status_code == 200
    out = res.json()
    assert (out["succeeded"], out["failed"]) == (2, 1)
    bad = out["results"][1]
    assert bad["id"] == _pid(2) and not bad["ok"] and bad["status_code"] == 422
    assert "rejected" in bad["error"] and "not allowed" in bad["error"]
    assert sb._row(_pid(2))["reviewer_status"] == "rejected"
    assert sb._row(_pid(1))["is_active"] and sb._row(_pid(3))["is_active"]


def test_activation_blockers_are_reported_and_verify_stands():
    # Live DB today: pending prompts have no applicability target.
    sb = _stub(_prompt(1, target=False), _prompt(2, exercise_type="sentence_correction"))
    out = _client(sb).post(_URL, json=_body(sb, [_pid(1), _pid(2)])).json()
    assert out["succeeded"] == 0
    r1, r2 = out["results"]
    assert r1["error"] == "not_activated" and r1["blockers"] == ["no_active_applicability_target"]
    assert r2["blockers"] == ["semantic_evaluator_not_live"]
    assert r1["reviewer_status"] == "verified" and r1["is_active"] is False
    assert [r["reviewer_status"] for r in sb.db["writing_prompts"]] == ["verified", "verified"]


def test_verify_activate_on_already_verified_prompt_only_activates():
    sb = _stub(_prompt(1, status="verified"))
    out = _client(sb).post(_URL, json=_body(sb, [_pid(1)])).json()
    assert out["succeeded"] == 1
    assert [c[0] for c in sb.rpc_calls] == ["cms_activate_writing_prompt"]


def test_verify_only_does_not_activate():
    sb = _stub(_prompt(1), _prompt(2))
    out = _client(sb, permissions=(REVIEW,)).post(_URL, json=_body(sb, [_pid(1), _pid(2)], "verify")).json()
    assert out["succeeded"] == 2
    assert {c[0] for c in sb.rpc_calls} == {"cms_review_writing_prompt"}
    assert all(r["reviewer_status"] == "verified" and not r["is_active"] for r in sb.db["writing_prompts"])


def test_reject_needs_a_reason_and_rejects():
    sb = _stub(_prompt(1), _prompt(2, status="needs_correction"))
    ids = [_pid(1), _pid(2)]
    c = _client(sb, permissions=(REVIEW,))
    assert c.post(_URL, json=_body(sb, ids, "reject", reason="")).status_code == 422
    assert c.post(_URL, json={k: v for k, v in _body(sb, ids, "reject").items() if k != "reason"}).status_code == 422
    out = c.post(_URL, json=_body(sb, ids, "reject", reason="Ambiguous: two answers fit.")).json()
    assert out["succeeded"] == 2
    assert [r["reviewer_status"] for r in sb.db["writing_prompts"]] == ["rejected", "rejected"]


def test_non_admin_gets_403():
    sb = _stub(_prompt(1))
    for perms in ((), (AUTHOR,)):
        assert _client(sb, permissions=perms, role="user").post(_URL, json=_body(sb, [_pid(1)])).status_code == 403
    assert sb.rpc_calls == []


def test_verify_activate_needs_activate_permission_up_front():
    sb = _stub(_prompt(1), _prompt(2))
    res = _client(sb, permissions=(REVIEW,)).post(_URL, json=_body(sb, [_pid(1), _pid(2)]))
    assert res.status_code == 403 and ACTIVATE in res.text
    assert sb.rpc_calls == []  # refused whole, nothing half-applied
    assert _client(sb, permissions=(), role="super_admin").post(
        _URL, json=_body(sb, [_pid(1), _pid(2)])).json()["succeeded"] == 2


def test_cap_of_200_is_enforced():
    prompts = [_prompt(n) for n in range(1, 202)]
    sb = _stub(*prompts)
    ids = [p["id"] for p in prompts]
    res = _client(sb).post(_URL, json=_body(sb, ids))
    assert res.status_code == 422 and "200" in res.text
    assert sb.rpc_calls == []
    assert _client(sb).post(_URL, json=_body(sb, ids[:200])).json()["succeeded"] == 200


def test_body_validation():
    sb = _stub(_prompt(1))
    c = _client(sb)
    ok = _body(sb, [_pid(1)])
    assert c.post(_URL, json={**ok, "ids": []}).status_code == 422
    assert c.post(_URL, json={**ok, "ids": [_pid(1), _pid(1)]}).status_code == 422
    assert c.post(_URL, json={**ok, "action": "activate"}).status_code == 422
    assert c.post(_URL, json={**ok, "expected_updated_at": {}}).status_code == 422
    assert c.post(_URL, json={**ok, "extra": 1}).status_code == 422
    assert sb.rpc_calls == []


def test_stale_token_and_missing_prompt_fail_only_their_row():
    sb = _stub(_prompt(1), _prompt(2))
    body = _body(sb, [_pid(1), _pid(2)])
    body["ids"].append(_pid(99))
    body["expected_updated_at"][_pid(99)] = _T0
    body["expected_updated_at"][_pid(1)] = "2026-11-30T00:00:00+00:00"  # stale
    out = _client(sb).post(_URL, json=body).json()
    r1, r2, r99 = out["results"]
    assert r1["status_code"] == 409 and not r1["ok"]
    assert r2["ok"]
    assert r99 == {"id": _pid(99), "ok": False, "error": "not_found"}
    assert sb._row(_pid(1))["reviewer_status"] == "pending"


def test_bulk_makes_the_same_rpc_calls_and_audit_rows_as_the_single_path():
    sb = _stub(_prompt(1), _prompt(2))
    c = _client(sb)
    # Single path, by hand: review, then activate with the new token.
    assert c.post(f"/api/admin/content-studio/writing-prompts/{_pid(1)}/review", json={
        "status": "verified", "expected_status": "pending", "expected_updated_at": _T0,
        "reason": _REASON}).status_code == 200
    assert c.post(f"/api/admin/content-studio/writing-prompts/{_pid(1)}/activate", json={
        "expected_updated_at": sb._row(_pid(1))["updated_at"], "reason": _REASON}).json()["result"]["is_active"]
    single_calls, sb.rpc_calls = sb.rpc_calls, []
    single_audit = list(sb.db["admin_audit_logs"])
    sb.db["admin_audit_logs"].clear()

    assert c.post(_URL, json=_body(sb, [_pid(2)])).json()["succeeded"] == 1

    def norm_calls(calls):
        return [(fn, {k: v for k, v in p.items() if k not in ("p_prompt_id", "p_expected_updated_at")})
                for fn, p in calls]

    def norm_audit(rows):
        return [{k: v for k, v in r.items() if k != "entity_id"} for r in rows]

    assert norm_calls(sb.rpc_calls) == norm_calls(single_calls)
    assert norm_audit(sb.db["admin_audit_logs"]) == norm_audit(single_audit)
    assert [r["entity_id"] for r in sb.db["admin_audit_logs"]] == [_pid(2), _pid(2)]


def test_single_endpoints_still_behave_after_the_refactor():
    sb = _stub(_prompt(1, status="rejected"))
    c = _client(sb)
    res = c.post(f"/api/admin/content-studio/writing-prompts/{_pid(1)}/review", json={
        "status": "verified", "expected_status": "rejected", "expected_updated_at": _T0, "reason": _REASON})
    assert res.status_code == 422 and "not allowed" in res.text
    res = c.post(f"/api/admin/content-studio/writing-prompts/{_pid(1)}/activate", json={
        "expected_updated_at": _T0, "reason": _REASON})
    assert res.json()["result"]["blockers"] == ["prompt_not_verified"]


# ── Rotation at launch ──────────────────────────────────────────────────────


def _launch_db(n_prompts: int):
    prompts = [{"id": f"wp-{i:02d}", "subject_id": "s1", "topic_id": None,
                "exercise_type": "sentence_construction", "reviewer_status": "verified",
                "is_active": True, "metadata": {}} for i in range(1, n_prompts + 1)]
    return {
        "exams": [{"id": "exam-1", "exam_family_id": None}],
        "writing_prompts": prompts,
        "writing_prompt_targets": [
            {"prompt_id": p["id"], "is_global": True, "exam_family_id": None, "exam_id": None,
             "exam_phase_id": None, "applicability_status": "active"} for p in prompts],
        "writing_sessions": [],
    }


def _run_launches(n_prompts: int, launches: int) -> list[str]:
    sb = SBStub(_launch_db(n_prompts))
    picked = []
    for i in range(launches):
        pid = subject_launch.resolve_launch_prompt_id(
            sb, subject_id="s1", topic_id=None, exam_id="exam-1", exam_phase_id=None, user_id="u1")
        picked.append(pid)
        sb.db["writing_sessions"].append(
            {"id": f"ws-{i}", "user_id": "u1", "prompt_id": pid, "started_at": f"2026-12-25T10:{i:02d}:00Z"})
    return picked


def test_ten_live_prompts_give_ten_distinct_prompts_in_a_row():
    picked = _run_launches(10, 10)
    assert len(set(picked)) == 10
    # The 11th launch goes back to the one started longest ago.
    assert _run_launches(10, 11)[10] == picked[0]


def test_two_live_prompts_alternate_with_no_back_to_back_repeat():
    picked = _run_launches(2, 4)
    assert picked == ["wp-01", "wp-02", "wp-01", "wp-02"]


def test_other_learners_history_does_not_count():
    sb = SBStub(_launch_db(3))
    sb.db["writing_sessions"].append({"id": "x", "user_id": "u2", "prompt_id": "wp-01", "started_at": "2026-12-25T09:00:00Z"})
    assert subject_launch.pick_least_recent(sb, ["wp-01", "wp-02", "wp-03"], user_id="u1") == "wp-01"


def test_no_user_or_one_prompt_keeps_the_smallest_id():
    sb = SBStub(_launch_db(3))
    assert subject_launch.pick_least_recent(sb, ["wp-03", "wp-02"], user_id=None) == "wp-02"
    assert subject_launch.pick_least_recent(sb, ["wp-03"], user_id="u1") == "wp-03"
    assert subject_launch.pick_least_recent(sb, [], user_id="u1") is None


def test_history_read_failure_falls_back_to_smallest_id():
    class Boom(SBStub):
        def table(self, name):
            if name == "writing_sessions":
                raise RuntimeError("down")
            return super().table(name)
    assert subject_launch.pick_least_recent(Boom({}), ["wp-02", "wp-01"], user_id="u1") == "wp-01"


def test_planner_launch_selection_rotates_too():
    sb = SBStub(_launch_db(3))
    sb.db["subjects"] = []
    task = {"id": "t1", "topic_id": None, "launch_context": {"exercise_type": "sentence_construction"}}
    picked = []
    for i in range(3):
        pid = wp._select_launch_prompt(sb, task, exam_id="exam-1", exam_phase_id=None, user_id="u1")
        picked.append(pid)
        sb.db["writing_sessions"].append(
            {"id": f"ws-{i}", "user_id": "u1", "prompt_id": pid, "started_at": f"2026-12-25T10:0{i}:00Z"})
    assert sorted(picked) == ["wp-01", "wp-02", "wp-03"]
