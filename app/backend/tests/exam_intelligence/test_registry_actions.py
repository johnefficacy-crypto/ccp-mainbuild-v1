"""Tests for exam_registry_actions — corrigendum review → exam lifecycle update.

Coverage:
  1. Operator apply: corrigendum_detected report → operator maps to an
     exam_cycle date → cycle updates via existing service; exam_registry_actions
     row written with report_id; audit row written.

  2. TRUST GUARD (named): asserts the ONLY writer from event/report →
     exam_cycles / exam_phases / exam_policy_updates is the operator action,
     and every such mutation carries a report_id. Regression guard against
     auto-apply drift.

  3. Timeline untouched: /api/study/plan/timeline contract still reads
     only exam-intelligence tables; no recruitment_events wired in.

  4. Negatives:
       - apply without operator submit does nothing
       - report_id omitted → rejected (NOT NULL enforced)
       - mapping to non-existent cycle/phase → 404
       - action with no target → 422 (CHECK guard)
       - unknown action_type → 422
"""
from __future__ import annotations

import importlib
import inspect
import sys
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import admin_verification_reports as vr_api
from app.core.auth import get_current_user
from tests.persona_questions._stub import SBStub


# ── Test helpers ─────────────────────────────────────────────────────────


_ADMIN = {
    "id": "admin-uuid-1",
    "email": "admin@test.local",
    "role": "admin",
    "permissions": ["recruitments.manage", "exam_intelligence.cms"],
}
_ADMIN_NO_CMS = {
    "id": "admin-uuid-2",
    "email": "review-only@test.local",
    "role": "admin",
    "permissions": ["recruitments.manage"],  # no exam_intelligence.cms
}
_REPORT_ID = "report-uuid-1"
_CYCLE_ID = "cycle-uuid-1"
_PHASE_ID = "phase-uuid-1"
_POLICY_ID = "policy-uuid-1"
_EVENT_ID = "event-uuid-1"


def _build_app(sb: SBStub, *, actor: dict | None = None) -> TestClient:
    app = FastAPI()
    app.include_router(vr_api.router, prefix="/api")
    vr_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    _actor = actor if actor is not None else _ADMIN
    app.dependency_overrides[get_current_user] = lambda: _actor

    # Patch the service module's supabase calls to use the same stub.
    import app.exam_intelligence.registry_action_service as svc
    svc._safe_select.__globals__  # noqa: B018  (ensure module loaded)

    return TestClient(app, raise_server_exceptions=False)


def _seeded_db(*, with_cycle=True, with_phase=True, with_policy=True) -> dict:
    data: dict[str, list] = {
        "recruitment_verification_reports": [
            {
                "id": _REPORT_ID,
                "trigger_reason": "corrigendum_detected",
                "lifecycle_status": "stale_source_changed",
            }
        ],
        "recruitment_events": [{"id": _EVENT_ID, "event_type": "corrigendum"}],
        "admin_audit_logs": [],
        "exam_registry_actions": [],
    }
    if with_cycle:
        data["exam_cycles"] = [
            {
                "id": _CYCLE_ID,
                "exam_id": "exam-uuid-1",
                "cycle_name": "2025",
                "year": 2025,
                "status": "expected",
            }
        ]
    if with_phase:
        data["exam_phases"] = [
            {
                "id": _PHASE_ID,
                "exam_id": "exam-uuid-1",
                "exam_cycle_id": _CYCLE_ID,
                "phase_name": "Prelims",
                "phase_slug": "prelims",
                "phase_order": 1,
            }
        ]
    if with_policy:
        data["exam_policy_updates"] = [
            {
                "id": _POLICY_ID,
                "exam_id": "exam-uuid-1",
                "update_type": "date_change",
                "title": "Exam dates revised",
                "reviewer_status": "pending",
            }
        ]
    return data


# ── 1. Operator apply: cycle date update ─────────────────────────────────


def test_operator_apply_cycle_date_update_writes_action_row():
    sb = SBStub(_seeded_db())
    client = _build_app(sb)

    r = client.post(
        f"/api/admin/verification-reports/{_REPORT_ID}/apply-registry-action",
        json={
            "action_type": "cycle_date_update",
            "exam_cycle_id": _CYCLE_ID,
            "patch": {"exam_start": "2025-06-01", "exam_end": "2025-06-15"},
            "reason": "Official corrigendum shifts exam window to June 2025",
        },
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["ok"] is True
    assert body["report_id"] == _REPORT_ID
    assert body["action_type"] == "cycle_date_update"

    # exam_registry_actions row written
    actions = sb.db.get("exam_registry_actions", [])
    assert len(actions) == 1
    action = actions[0]
    assert action["report_id"] == _REPORT_ID, "report_id must be set — trust gate"
    assert action["exam_cycle_id"] == _CYCLE_ID
    assert action["action_type"] == "cycle_date_update"
    assert action["applied_by"] == _ADMIN["id"]

    # exam_cycles row patched
    cycle = sb.db["exam_cycles"][0]
    assert cycle["exam_start"] == "2025-06-01"
    assert cycle["exam_end"] == "2025-06-15"

    # audit written
    audits = sb.db.get("admin_audit_logs", [])
    assert len(audits) == 1
    assert audits[0]["action"] == "registry_action.cycle_date_update"
    assert audits[0]["entity_id"] == _CYCLE_ID


def test_cycle_date_update_demotes_reviewed_cycle_to_draft():
    db = _seeded_db()
    db["exam_cycles"][0].update({
        "reviewer_status": "reviewed",
        "reviewed_by": "reviewer-1",
        "reviewed_at": "2026-07-14T00:00:00Z",
    })
    sb = SBStub(db)
    client = _build_app(sb)

    r = client.post(
        f"/api/admin/verification-reports/{_REPORT_ID}/apply-registry-action",
        json={
            "action_type": "cycle_date_update",
            "exam_cycle_id": _CYCLE_ID,
            "patch": {"exam_start": "2025-06-01"},
            "reason": "Official corrigendum invalidates the reviewed cycle date",
        },
    )
    assert r.status_code == 200, r.text
    cycle = sb.db["exam_cycles"][0]
    assert cycle["reviewer_status"] == "draft"
    assert cycle["reviewed_by"] is None
    assert cycle["reviewed_at"] is None


def test_operator_apply_phase_date_update_writes_action_row():
    sb = SBStub(_seeded_db())
    client = _build_app(sb)

    r = client.post(
        f"/api/admin/verification-reports/{_REPORT_ID}/apply-registry-action",
        json={
            "action_type": "phase_date_update",
            "exam_phase_id": _PHASE_ID,
            "patch": {"phase_start": "2025-06-01", "phase_end": "2025-06-02"},
            "reason": "Corrigendum confirmed Prelims window 1–2 June 2025",
        },
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["ok"] is True

    actions = sb.db.get("exam_registry_actions", [])
    assert len(actions) == 1
    assert actions[0]["report_id"] == _REPORT_ID
    assert actions[0]["exam_phase_id"] == _PHASE_ID

    phase = sb.db["exam_phases"][0]
    assert phase["phase_start"] == "2025-06-01"


def test_operator_apply_policy_update_create_writes_action_and_pending_row():
    sb = SBStub(_seeded_db())
    client = _build_app(sb)

    r = client.post(
        f"/api/admin/verification-reports/{_REPORT_ID}/apply-registry-action",
        json={
            "action_type": "policy_update_create",
            "patch": {
                "exam_id": "exam-uuid-1",
                "update_type": "date_change",
                "title": "2025 exam rescheduled per official corrigendum",
            },
            "reason": "Operator confirmed official corrigendum PDF",
        },
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["ok"] is True

    # Created policy_update is at reviewer_status='pending' (trust gate)
    policies = sb.db.get("exam_policy_updates", [])
    new_policy = next(
        (p for p in policies if p.get("title") == "2025 exam rescheduled per official corrigendum"),
        None,
    )
    assert new_policy is not None
    assert new_policy["reviewer_status"] == "pending", \
        "policy_update created via apply action must land at pending, not auto-published"

    actions = sb.db.get("exam_registry_actions", [])
    assert any(a["report_id"] == _REPORT_ID for a in actions)


def test_operator_apply_policy_update_edit_writes_action_row():
    sb = SBStub(_seeded_db())
    client = _build_app(sb)

    r = client.post(
        f"/api/admin/verification-reports/{_REPORT_ID}/apply-registry-action",
        json={
            "action_type": "policy_update_edit",
            "policy_update_id": _POLICY_ID,
            "patch": {"title": "Exam dates revised — corrigendum 2025-05-15"},
            "reason": "Correcting title to match official corrigendum text",
        },
    )
    assert r.status_code == 200, r.text

    policy = next(p for p in sb.db["exam_policy_updates"] if p["id"] == _POLICY_ID)
    assert policy["title"] == "Exam dates revised — corrigendum 2025-05-15"

    actions = sb.db.get("exam_registry_actions", [])
    assert actions[0]["report_id"] == _REPORT_ID
    assert actions[0]["policy_update_id"] == _POLICY_ID


def test_event_source_id_recorded_when_provided():
    sb = SBStub(_seeded_db())
    client = _build_app(sb)

    r = client.post(
        f"/api/admin/verification-reports/{_REPORT_ID}/apply-registry-action",
        json={
            "action_type": "cycle_date_update",
            "exam_cycle_id": _CYCLE_ID,
            "event_source_id": _EVENT_ID,
            "patch": {"exam_start": "2025-07-01"},
            "reason": "Corrigendum from source event confirms July start",
        },
    )
    assert r.status_code == 200, r.text
    action = sb.db["exam_registry_actions"][0]
    assert action.get("event_source_id") == _EVENT_ID


# ── 2. TRUST GUARD — only the operator action is the event→registry writer ─


def test_TRUST_GUARD_no_auto_apply_path_exists():
    """Assert that nothing in the scraping/runner/gateway code touches
    exam_cycles, exam_phases, or exam_policy_updates directly.

    This test walks the source of every module under app.scraping and
    app.api that is NOT the admin_verification_reports endpoint and
    asserts it contains no direct .table("exam_cycles") /
    .table("exam_phases") / .table("exam_policy_updates") writes
    (update/insert) that bypass the operator gate.

    A failure here means a new code path has been added that auto-applies
    event data to the registry, which is a trust invariant violation.
    """
    import ast
    import os

    _GUARDED_TABLES = {"exam_cycles", "exam_phases", "exam_policy_updates"}
    _WRITE_METHODS = {"insert", "update", "upsert"}

    violations: list[str] = []

    backend_root = os.path.join(
        os.path.dirname(__file__), "..", "..", "app"
    )
    backend_root = os.path.normpath(backend_root)

    # Modules explicitly allowed to write these tables.
    # - registry_action_service: the operator-gated corrigendum apply path
    # - admin_exam_intel_cms: CMS lifecycle CRUD (operator-only creation/edit)
    # - admin_exam_intelligence: review-lifecycle promotion (reviewer_status
    #   updates on existing rows — not corrigendum auto-apply)
    # - cycle_bulk_import (CYC-1): operator-only CSV import. Allowed ONLY while
    #   all of these hold, each pinned by a test below:
    #     * it is reachable only from the admin route
    #       api/admin_exam_cycle_bulk_import.py, which requires
    #       exam_intelligence.cms + exam_intelligence.review (super_admin
    #       bypasses); no scraper / runner / gateway imports it;
    #     * promotion happens only through the review_exam_cycle RPC
    #       (migration 261), which enforces reviewer != author (created_by); it
    #       never writes reviewer_status='verified' into an exam_cycles payload;
    #     * the whole file is validated before any write (apply_plan refuses a
    #       plan with any row error).
    # - packs/importer (ELIG-3): operator-only eligibility pack import. It
    #   promotes a cycle, and so is listed here, ONLY while all of these hold,
    #   each pinned by a test below (section 2c):
    #     * it is reachable only from the admin route
    #       api/admin_exam_eligibility_packs.py, every route of which requires
    #       exam_eligibility.manage; no scraper / runner / gateway imports it;
    #     * promotion happens only through the four review RPCs (migration 318
    #       signatures) — it never writes a guarded table, and no payload it
    #       writes carries reviewer_status or trust_status;
    #     * rules are written only by the commit_eligibility_pack RPC, from an
    #       import whose pack was linted in full and whose evidence was checked
    #       against the server's own extraction (commit refuses any status but
    #       'ready').
    _ALLOWED_MODULES = {
        "exam_intelligence/registry_action_service.py",
        "api/admin_exam_intel_cms.py",
        "api/admin_exam_intelligence.py",
        "exam_intelligence/cycle_bulk_import.py",
        "exam_eligibility/packs/importer.py",
    }

    for dirpath, _dirnames, filenames in os.walk(backend_root):
        for fname in filenames:
            if not fname.endswith(".py"):
                continue
            full = os.path.join(dirpath, fname)
            rel = os.path.relpath(full, backend_root)
            if any(rel.endswith(allowed) for allowed in _ALLOWED_MODULES):
                continue
            try:
                src = open(full, encoding="utf-8").read()
            except OSError:
                continue

            # Quick text scan — if none of the guarded table names appear,
            # skip the expensive AST parse.
            if not any(t in src for t in _GUARDED_TABLES):
                continue

            try:
                tree = ast.parse(src, filename=full)
            except SyntaxError:
                continue

            # Look for .table("guarded_table").update/insert/upsert chains.
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                func = node.func
                if not isinstance(func, ast.Attribute):
                    continue
                if func.attr not in _WRITE_METHODS:
                    continue
                # Walk up the chain to find .table("...") call
                chain = func.value
                while isinstance(chain, ast.Call):
                    if (
                        isinstance(chain.func, ast.Attribute)
                        and chain.func.attr == "table"
                        and chain.args
                        and isinstance(chain.args[0], ast.Constant)
                        and chain.args[0].value in _GUARDED_TABLES
                    ):
                        violations.append(
                            f"{rel}:{node.lineno} — "
                            f".table({chain.args[0].value!r}).{func.attr}() "
                            "outside the operator gate"
                        )
                        break
                    chain = chain.func.value if isinstance(chain.func, ast.Attribute) else None
                    if chain is None:
                        break

    assert not violations, (
        "TRUST GUARD: found direct writes to guarded exam-registry tables "
        "outside the operator gate (registry_action_service / admin_exam_intel_cms):\n"
        + "\n".join(violations)
    )



# ── 2b. CYC-1 allowlist pins — the conditions under which cycle_bulk_import ─
#        may write exam_cycles. If one of these fails, the allowlist entry in
#        test_TRUST_GUARD_no_auto_apply_path_exists no longer holds.

_APP_ROOT = __import__("pathlib").Path(__file__).resolve().parents[2] / "app"
_CYC_MODULE = _APP_ROOT / "exam_intelligence" / "cycle_bulk_import.py"
_CYC_ROUTE_MODULE = "api/admin_exam_cycle_bulk_import.py"


def _cyc_tree():
    import ast

    return ast.parse(_CYC_MODULE.read_text(encoding="utf-8"), filename=str(_CYC_MODULE))


def _exam_cycles_write_payloads(tree):
    """Yield (enclosing function name, lineno, payload node) for every
    ``.table("exam_cycles").insert/update/upsert(payload)`` call."""
    import ast

    for fn in ast.walk(tree):
        if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for node in ast.walk(fn):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr in {"insert", "update", "upsert"}):
                continue
            chain = node.func.value
            while isinstance(chain, ast.Call) and isinstance(chain.func, ast.Attribute):
                if (chain.func.attr == "table" and chain.args
                        and isinstance(chain.args[0], ast.Constant)
                        and chain.args[0].value == "exam_cycles"):
                    yield fn.name, node.lineno, (node.args[0] if node.args else None)
                    break
                chain = chain.func.value


def test_CYC1_PIN_never_writes_reviewer_status_verified_to_exam_cycles():
    """Promotion goes only through review_exam_cycle. No exam_cycles payload may
    carry reviewer_status='verified', and a non-literal reviewer_status is
    allowed only in _rollback (restoring the state a row held before the run)."""
    import ast

    tree = _cyc_tree()
    found = list(_exam_cycles_write_payloads(tree))
    assert found, "expected exam_cycles writes in cycle_bulk_import (the guard test lists them)"

    problems: list[str] = []
    for fn_name, lineno, payload in found:
        for d in ast.walk(payload) if payload is not None else ():
            if not isinstance(d, ast.Dict):
                continue
            for k, v in zip(d.keys, d.values):
                if not (isinstance(k, ast.Constant) and k.value == "reviewer_status"):
                    continue
                if isinstance(v, ast.Constant):
                    if v.value == "verified":
                        problems.append(f"{fn_name}:{lineno} writes reviewer_status='verified'")
                elif fn_name != "_rollback":
                    problems.append(f"{fn_name}:{lineno} writes a computed reviewer_status")
    # Indirect payloads: a variable passed as a write payload (e.g. ``patch``)
    # must never get a reviewer_status key, and the CSV-derived state that is
    # spread into the insert (_desired_state) must never carry one.
    payload_vars = {p.id for _f, _l, p in found if isinstance(p, ast.Name)}
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "_desired_state":
            if any(isinstance(c, ast.Constant) and c.value == "reviewer_status"
                   for c in ast.walk(node)):
                problems.append("_desired_state carries reviewer_status")
        if (isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Store)
                and isinstance(node.value, ast.Name) and node.value.id in payload_vars
                and isinstance(node.slice, ast.Constant) and node.slice.value == "reviewer_status"):
            problems.append(f"line {node.lineno}: {node.value.id}[\"reviewer_status\"] in a write payload")
    # The planned reviewer_status diff is report-only: apply_plan strips it
    # before building the update patch.
    apply_src = ast.unparse(next(n for n in ast.walk(tree)
                                 if isinstance(n, ast.FunctionDef) and n.name == "apply_plan"))
    if "- {'reviewer_status'}" not in apply_src:
        problems.append("apply_plan no longer strips reviewer_status from the update patch")
    assert not problems, "\n".join(problems)

    rpcs = {
        n.args[0].value
        for n in ast.walk(tree)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
        and n.func.attr == "rpc" and n.args and isinstance(n.args[0], ast.Constant)
    }
    assert rpcs == {"review_exam_cycle"}, rpcs


def test_CYC1_PIN_whole_file_validated_before_any_write():
    import ast

    tree = _cyc_tree()
    apply_plan = next(n for n in ast.walk(tree)
                      if isinstance(n, ast.FunctionDef) and n.name == "apply_plan")
    body = [s for s in apply_plan.body
            if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))]
    first = body[0]
    assert isinstance(first, ast.If) and isinstance(first.body[0], ast.Raise), (
        "apply_plan must refuse a plan with row errors before it writes anything"
    )
    assert "plan[\"ok\"]" in ast.unparse(first.test).replace("'", '"')


def test_CYC1_PIN_only_the_admin_route_imports_cycle_bulk_import():
    """No scraper / runner / gateway (or any other app module) may reach the
    importer; only the admin route module does."""
    import ast

    importers: set[str] = set()
    for path in _APP_ROOT.rglob("*.py"):
        rel = path.relative_to(_APP_ROOT).as_posix()
        if rel == "exam_intelligence/cycle_bulk_import.py":
            continue
        src = path.read_text(encoding="utf-8")
        if "cycle_bulk_import" not in src:
            continue
        for node in ast.walk(ast.parse(src, filename=str(path))):
            names: list[str] = []
            if isinstance(node, ast.ImportFrom):
                names = [f"{node.module or ''}.{a.name}" for a in node.names] + [node.module or ""]
            elif isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            if any(n.endswith("cycle_bulk_import") and "admin_exam_cycle_bulk_import" not in n
                   for n in names):
                importers.add(rel)
    forbidden = {r for r in importers
                 if r.startswith(("scraping/", "runners/")) or "runner" in r or "gateway" in r}
    assert not forbidden, f"scraper/runner/gateway imports cycle_bulk_import: {sorted(forbidden)}"
    assert importers == {_CYC_ROUTE_MODULE}, sorted(importers)


def test_CYC1_PIN_route_requires_cms_and_review_permissions():
    """The bulk-import route carries both permission dependencies.
    Behaviour (403 for user / partial permission / anonymous) is covered by
    test_cycle_bulk_import.py::test_non_admin_or_partial_permission_is_403."""
    from app.api import admin_exam_cycle_bulk_import as bulk_api
    from app.api.admin_exam_intel_cms import PERM_CMS, PERM_REVIEW

    route = next(r for r in bulk_api.router.routes
                 if getattr(r, "path", "").endswith("/exam-cycles/bulk-import"))
    perms: set[str] = set()
    for dep in route.dependant.dependencies:
        for cell in getattr(dep.call, "__closure__", None) or ():
            if isinstance(cell.cell_contents, str):
                perms.add(cell.cell_contents)
    assert {PERM_CMS, PERM_REVIEW} <= perms, perms


# ── 2c. ELIG-3 allowlist pins — the conditions under which packs/importer ──
#        is on the allowlist of test_TRUST_GUARD_no_auto_apply_path_exists.

_PACK_MODULE = _APP_ROOT / "exam_eligibility" / "packs" / "importer.py"
_PACK_ROUTE_MODULE = "api/admin_exam_eligibility_packs.py"
_PACK_REVIEW_RPCS = {
    "review_syllabus_document", "review_exam_cycle",
    "review_exam_cycle_eligibility_rule", "review_exam_eligibility_rule",
}


def _pack_tree():
    import ast

    return ast.parse(_PACK_MODULE.read_text(encoding="utf-8"), filename=str(_PACK_MODULE))


def _table_writes(tree):
    """Yield (table, method, lineno, payload node) for every
    ``.table("<t>").insert/update/upsert/delete(...)`` call."""
    import ast

    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr in {"insert", "update", "upsert", "delete"}):
            continue
        chain = node.func.value
        while isinstance(chain, ast.Call) and isinstance(chain.func, ast.Attribute):
            if chain.func.attr == "table" and chain.args:
                arg = chain.args[0]
                table = arg.value if isinstance(arg, ast.Constant) else ast.unparse(arg)
                yield table, node.func.attr, node.lineno, (node.args[0] if node.args else None)
                break
            chain = chain.func.value


def test_ELIG3_PIN_promotion_only_through_the_review_rpcs():
    """The importer writes only its own table, stream activation and audit rows;
    no payload carries a review status; every promotion is a review RPC."""
    import ast

    tree = _pack_tree()
    writes = list(_table_writes(tree))
    tables = {t for t, _m, _l, _p in writes}
    assert tables == {"TABLE", "admin_audit_logs", "exam_streams"}, tables
    assert "TABLE = \"eligibility_pack_imports\"" in _PACK_MODULE.read_text(encoding="utf-8")
    assert not [w for w in writes if w[1] == "delete"]

    problems: list[str] = []
    for table, method, lineno, payload in writes:
        for d in ast.walk(payload) if payload is not None else ():
            if not isinstance(d, ast.Dict):
                continue
            for k in d.keys:
                if isinstance(k, ast.Constant) and k.value in {"reviewer_status", "trust_status",
                                                               "verified_by", "verified_at"}:
                    problems.append(f"line {lineno}: {table}.{method} payload carries {k.value}")
    for node in ast.walk(tree):
        if (isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Store)
                and isinstance(node.slice, ast.Constant)
                and node.slice.value in {"reviewer_status", "trust_status"}):
            problems.append(f"line {node.lineno}: assigns [{node.slice.value!r}]")
    assert not problems, "\n".join(problems)

    # Every rpc() call names one of the review functions (directly, through the
    # per-layer map, or through _review_call) or the commit function.
    names: set[str] = set()
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "rpc" and node.args):
            arg = node.args[0]
            names.add(arg.value if isinstance(arg, ast.Constant) else ast.unparse(arg))
    assert names == {"commit_eligibility_pack", "rpc"}, names
    from app.exam_eligibility.packs import importer

    assert set(importer._RULE_RPC.values()) | {"review_syllabus_document", "review_exam_cycle"} == _PACK_REVIEW_RPCS
    literal_rpcs = {
        n.args[2].value for n in ast.walk(tree)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "_review_call"
        and isinstance(n.args[2], ast.Constant)
    }
    assert literal_rpcs == {"review_syllabus_document", "review_exam_cycle"}, literal_rpcs


def test_ELIG3_PIN_commit_refuses_anything_but_a_ready_import():
    import ast

    tree = _pack_tree()
    commit = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "commit")
    body = [s for s in commit.body
            if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))]
    guard = body[1]
    assert isinstance(guard, ast.If) and isinstance(guard.body[0], ast.Raise), (
        "commit must refuse an import that is not ready before it plans or writes")
    assert "!= 'ready'" in ast.unparse(guard.test)
    refresh = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "refresh")
    src = ast.unparse(refresh)
    assert "_server_pages" in src and "REPO_ROOT" not in src and "read_sources" not in src, (
        "the evidence check must read the server's extraction, never the repository text")


def test_ELIG3_PIN_only_the_admin_route_imports_the_pack_importer():
    import ast

    importers: set[str] = set()
    for path in _APP_ROOT.rglob("*.py"):
        rel = path.relative_to(_APP_ROOT).as_posix()
        if rel == "exam_eligibility/packs/importer.py":
            continue
        src = path.read_text(encoding="utf-8")
        if "importer" not in src or "packs" not in src:
            continue
        for node in ast.walk(ast.parse(src, filename=str(path))):
            if isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                if mod == "app.exam_eligibility.packs.importer" or (
                        mod == "app.exam_eligibility.packs" and any(a.name == "importer" for a in node.names)):
                    importers.add(rel)
            elif isinstance(node, ast.Import):
                if any(a.name == "app.exam_eligibility.packs.importer" for a in node.names):
                    importers.add(rel)
    assert importers == {_PACK_ROUTE_MODULE}, sorted(importers)


def test_ELIG3_PIN_every_pack_route_requires_the_eligibility_permission():
    """Behaviour (403 without the permission) is covered by
    tests/exam_eligibility/test_pack_importer.py."""
    from app.api import admin_exam_eligibility_packs as packs_api
    from app.api.admin_exam_eligibility import ADMIN_PERM

    routes = [r for r in packs_api.router.routes if getattr(r, "path", "")]
    assert len(routes) == 7  # + retry-extraction (ELIG-EXTRACT-1)
    for route in routes:
        perms: set[str] = set()
        for dep in route.dependant.dependencies:
            for cell in getattr(dep.call, "__closure__", None) or ():
                if isinstance(cell.cell_contents, str):
                    perms.add(cell.cell_contents)
        assert ADMIN_PERM in perms, (route.path, perms)


def test_TRUST_GUARD_every_action_row_carries_report_id():
    """Assert that every exam_registry_actions insert sets report_id.

    The NOT NULL constraint on the column is structural, but this test
    pins the application-layer guarantee: the apply endpoint always
    sets report_id before inserting, so no future refactor can
    accidentally omit it and hide behind Postgres defaulting to NULL
    if the constraint were ever weakened.
    """
    sb = SBStub(_seeded_db())
    client = _build_app(sb)

    client.post(
        f"/api/admin/verification-reports/{_REPORT_ID}/apply-registry-action",
        json={
            "action_type": "cycle_date_update",
            "exam_cycle_id": _CYCLE_ID,
            "patch": {"exam_start": "2025-06-01"},
            "reason": "Trust guard pin: report_id must always be set",
        },
    )

    for action in sb.db.get("exam_registry_actions", []):
        assert action.get("report_id") is not None, \
            "exam_registry_actions row missing report_id — trust gate violated"
        assert action["report_id"] != "", \
            "exam_registry_actions row has empty report_id"


# ── 3. Timeline untouched ─────────────────────────────────────────────────


def test_timeline_contract_does_not_import_registry_action_service():
    """The /api/study/plan/timeline handler must not import
    registry_action_service or reference exam_registry_actions.

    This pins the contract that the timeline reads only trusted
    exam-intelligence tables and is not wired to the corrigendum flow.
    """
    import ast
    import importlib.util
    import os

    timeline_candidates = [
        os.path.join(
            os.path.dirname(__file__), "..", "..", "app", "api", "study_plan.py"
        ),
        os.path.join(
            os.path.dirname(__file__), "..", "..", "app", "api", "study_os.py"
        ),
        os.path.join(
            os.path.dirname(__file__), "..", "..", "app", "study_os", "timeline.py"
        ),
    ]

    _FORBIDDEN_SYMBOLS = {"registry_action_service", "exam_registry_actions"}

    for path in timeline_candidates:
        path = os.path.normpath(path)
        if not os.path.exists(path):
            continue
        src = open(path).read()
        for symbol in _FORBIDDEN_SYMBOLS:
            assert symbol not in src, (
                f"Timeline module {os.path.basename(path)} references "
                f"{symbol!r} — timeline must read only trusted exam-intelligence "
                "tables, not the corrigendum action layer"
            )


def test_recruitment_events_not_in_timeline_query():
    """recruitment_events must not appear in any timeline-related query.

    Discovery evidence never mutates planner truth directly; only
    operator-reviewed actions update the exam registry that the
    timeline consumes.
    """
    import os

    timeline_candidates = [
        os.path.join(
            os.path.dirname(__file__), "..", "..", "app", "api", "study_plan.py"
        ),
        os.path.join(
            os.path.dirname(__file__), "..", "..", "app", "study_os", "timeline.py"
        ),
    ]

    for path in timeline_candidates:
        path = os.path.normpath(path)
        if not os.path.exists(path):
            continue
        src = open(path).read()
        assert "recruitment_events" not in src, (
            f"{os.path.basename(path)} references recruitment_events — "
            "timeline must read only exam-intelligence tables"
        )


# ── 4. Negative cases ─────────────────────────────────────────────────────


def test_apply_without_operator_submit_does_nothing():
    """A GET on the apply URL does nothing; no action row is created."""
    sb = SBStub(_seeded_db())
    client = _build_app(sb)
    r = client.get(
        f"/api/admin/verification-reports/{_REPORT_ID}/apply-registry-action"
    )
    # GET on a POST-only endpoint must return 405 Method Not Allowed.
    assert r.status_code == 405
    assert sb.db.get("exam_registry_actions", []) == []


def test_report_id_missing_from_unknown_report_rejected():
    """If the report_id doesn't resolve to a real report, the action is rejected."""
    sb = SBStub(_seeded_db())
    client = _build_app(sb)

    r = client.post(
        "/api/admin/verification-reports/nonexistent-report/apply-registry-action",
        json={
            "action_type": "cycle_date_update",
            "exam_cycle_id": _CYCLE_ID,
            "patch": {"exam_start": "2025-06-01"},
            "reason": "This report does not exist and must be rejected",
        },
    )
    assert r.status_code == 404
    assert sb.db.get("exam_registry_actions", []) == []
    assert sb.db.get("admin_audit_logs", []) == []


def test_mapping_to_nonexistent_cycle_rejected():
    """Targeting a cycle that doesn't exist must return 404."""
    sb = SBStub(_seeded_db(with_cycle=False))
    # Manually add cycles as empty so _safe_select returns None
    sb.db["exam_cycles"] = []
    client = _build_app(sb)

    r = client.post(
        f"/api/admin/verification-reports/{_REPORT_ID}/apply-registry-action",
        json={
            "action_type": "cycle_date_update",
            "exam_cycle_id": "does-not-exist",
            "patch": {"exam_start": "2025-06-01"},
            "reason": "Targeting a cycle that does not exist",
        },
    )
    assert r.status_code == 404
    assert sb.db.get("exam_registry_actions", []) == []


def test_mapping_to_nonexistent_phase_rejected():
    """Targeting a phase that doesn't exist must return 404."""
    sb = SBStub(_seeded_db(with_phase=False))
    sb.db["exam_phases"] = []
    client = _build_app(sb)

    r = client.post(
        f"/api/admin/verification-reports/{_REPORT_ID}/apply-registry-action",
        json={
            "action_type": "phase_date_update",
            "exam_phase_id": "does-not-exist",
            "patch": {"phase_start": "2025-06-01"},
            "reason": "Targeting a phase that does not exist",
        },
    )
    assert r.status_code == 404
    assert sb.db.get("exam_registry_actions", []) == []


def test_action_with_no_target_rejected():
    """An apply request with all three target FKs null must be rejected (CHECK guard)."""
    sb = SBStub(_seeded_db())
    client = _build_app(sb)

    r = client.post(
        f"/api/admin/verification-reports/{_REPORT_ID}/apply-registry-action",
        json={
            "action_type": "cycle_date_update",
            # No exam_cycle_id, no exam_phase_id, no policy_update_id
            "patch": {"exam_start": "2025-06-01"},
            "reason": "No target specified — should be rejected before any DB write",
        },
    )
    assert r.status_code == 422
    assert sb.db.get("exam_registry_actions", []) == []


def test_unknown_action_type_rejected():
    """An unknown action_type must be rejected with 422."""
    sb = SBStub(_seeded_db())
    client = _build_app(sb)

    r = client.post(
        f"/api/admin/verification-reports/{_REPORT_ID}/apply-registry-action",
        json={
            "action_type": "auto_promote_everything",
            "exam_cycle_id": _CYCLE_ID,
            "patch": {},
            "reason": "Trying to sneak in an unknown action type",
        },
    )
    assert r.status_code == 422
    assert sb.db.get("exam_registry_actions", []) == []


def test_cycle_date_update_missing_target_id_field_rejected():
    """cycle_date_update without exam_cycle_id must be rejected with 422."""
    sb = SBStub(_seeded_db())
    client = _build_app(sb)

    r = client.post(
        f"/api/admin/verification-reports/{_REPORT_ID}/apply-registry-action",
        json={
            "action_type": "cycle_date_update",
            "exam_phase_id": _PHASE_ID,  # wrong target type for cycle_date_update
            "patch": {"exam_start": "2025-06-01"},
            "reason": "cycle_date_update needs exam_cycle_id not exam_phase_id",
        },
    )
    assert r.status_code == 422


def test_admin_without_cms_permission_rejected():
    """An admin without exam_intelligence.cms must be denied the apply endpoint."""
    sb = SBStub(_seeded_db())
    client = _build_app(sb, actor=_ADMIN_NO_CMS)

    r = client.post(
        f"/api/admin/verification-reports/{_REPORT_ID}/apply-registry-action",
        json={
            "action_type": "cycle_date_update",
            "exam_cycle_id": _CYCLE_ID,
            "patch": {"exam_start": "2025-06-01"},
            "reason": "This admin lacks exam_intelligence.cms — must be rejected",
        },
    )
    assert r.status_code == 403
    assert sb.db.get("exam_registry_actions", []) == []
    assert sb.db.get("admin_audit_logs", []) == []


def test_stale_event_source_id_rejected_before_write():
    """A stale event_source_id must be caught before any registry mutation.

    This is the atomicity guard: if event_source_id doesn't resolve, we
    reject before the target write so the registry is never mutated without
    a corresponding exam_registry_actions row.
    """
    sb = SBStub(_seeded_db())
    # recruitment_events table is empty — the ID doesn't exist
    sb.db["recruitment_events"] = []
    client = _build_app(sb)

    r = client.post(
        f"/api/admin/verification-reports/{_REPORT_ID}/apply-registry-action",
        json={
            "action_type": "cycle_date_update",
            "exam_cycle_id": _CYCLE_ID,
            "event_source_id": "stale-event-uuid",
            "patch": {"exam_start": "2025-06-01"},
            "reason": "Stale event_source_id must be rejected before cycle write",
        },
    )
    assert r.status_code == 422
    # Registry must be untouched — no partial mutation
    assert sb.db.get("exam_registry_actions", []) == []
    cycle = sb.db["exam_cycles"][0]
    assert "exam_start" not in cycle or cycle.get("exam_start") != "2025-06-01", \
        "exam_cycles must not be mutated when event_source_id validation fails"


def test_policy_update_create_forced_to_pending():
    """A policy_update_create action must land at reviewer_status='pending'
    regardless of what's in the patch, so it never auto-publishes."""
    sb = SBStub(_seeded_db())
    client = _build_app(sb)

    r = client.post(
        f"/api/admin/verification-reports/{_REPORT_ID}/apply-registry-action",
        json={
            "action_type": "policy_update_create",
            "patch": {
                "exam_id": "exam-uuid-1",
                "update_type": "corrigendum",
                "title": "Official corrigendum 2025",
                "reviewer_status": "locked",  # caller tries to bypass review
            },
            "reason": "Adversarial: caller tries to create a locked policy update",
        },
    )
    assert r.status_code == 200, r.text
    policies = sb.db.get("exam_policy_updates", [])
    new_policy = next(
        (p for p in policies if p.get("title") == "Official corrigendum 2025"),
        None,
    )
    assert new_policy is not None
    # Must be pending regardless of what caller sent
    assert new_policy["reviewer_status"] == "pending", \
        "reviewer_status must be forced to 'pending' — trust invariant"
    assert new_policy["reviewer_status"] != "locked"
