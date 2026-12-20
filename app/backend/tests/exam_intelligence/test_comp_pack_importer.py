"""EI-VC-3 — competition pack routes: stage, evidence check, commit, review.

Against the in-memory ``CompPackSB``. The SQL of ``commit_competition_pack``,
its atomicity and the real review gate are in
``test_ei_vc_3_migration_integration.py``.
"""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import admin_exam_intel_competition_packs as packs_api
from app.api import admin_exam_intel_documents as docs_api
from app.api.admin_exam_intelligence import ADMIN_PERM
from app.core.auth import get_current_user
from app.exam_eligibility.packs.text import split_pages
from tests.exam_intelligence._comp_pack_stub import CompPackSB

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "competition_packs"
PACK_BYTES = (FIXTURES / "synthetic-officers-2026.json").read_bytes()
MANIFEST_BYTES = (FIXTURES / "synthetic-officers-2026.manifest.json").read_bytes()
TEXT_BYTES = (FIXTURES / "synthetic-officers-2026.txt").read_bytes()
SERVER_TEXT_BYTES = (FIXTURES / "synthetic-officers-2026.server.txt").read_bytes()
# No PDF is committed (VC-D12): these are the bytes the synthetic manifest hashes.
FAKE_PDF = b"%PDF-1.4 EI-VC-3 SYNTHETIC competition pack fixture (not a real PDF)\n"

EXAM = "11111111-1111-4111-8111-1111111111e3"
CYCLE = "c1c1c1c1-0000-4000-8000-0000000000e3"
PRELIMS = "a1a1a1a1-0000-4000-8000-0000000000e3"
GENERAL = "5a5a5a5a-0000-4000-8000-0000000000e3"
ADMIN = {"id": "admin-1", "email": "one@example.invalid", "role": "admin", "permissions": [ADMIN_PERM]}
REASON = "Checked every value against the synthetic notice."
_BASE = "/api/admin/exam-intelligence/competition-packs"
_APP_ROOT = Path(__file__).resolve().parents[2] / "app"
_IMPORTER = _APP_ROOT / "exam_intelligence" / "competition_packs" / "importer.py"


def _world() -> dict:
    return {
        "exams": [{"id": EXAM, "slug": "synthetic-officers", "name": "Synthetic Officers"}],
        "exam_cycles": [{"id": CYCLE, "exam_id": EXAM, "cycle_name": "Synthetic Officers 2026", "year": 2026,
                         "status": "open"}],
        "exam_phases": [{"id": PRELIMS, "exam_id": EXAM, "exam_cycle_id": CYCLE, "phase_slug": "prelims",
                         "stream_id": None}],
        "exam_streams": [{"id": GENERAL, "exam_id": EXAM, "stream_key": "general", "name": "General",
                          "is_active": True, "metadata": {"provenance": "seed"}}],
        "reservation_categories": [{"id": f"rc-{c}", "code": c, "is_active": True}
                                   for c in ("general", "ews", "obc", "sc", "st")],
        "exam_competition_metrics": [], "exam_competition_metric_evidence": [],
        "document_assets": [], "document_pages": [], "document_processing_jobs": [],
        "competition_pack_imports": [], "admin_audit_logs": [],
    }


@pytest.fixture
def ctx(monkeypatch):
    sb = CompPackSB(_world())
    state = SimpleNamespace(sb=sb, user=ADMIN)
    monkeypatch.setattr(packs_api, "get_supabase_admin", lambda: sb)
    monkeypatch.setattr(docs_api, "get_supabase_admin", lambda: sb)
    monkeypatch.setattr(packs_api, "_invalidate", lambda: None)
    app = FastAPI()
    app.include_router(packs_api.router, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: state.user
    state.client = TestClient(app, raise_server_exceptions=False)
    return state


def _stage(ctx, pack: bytes = PACK_BYTES, pdf: bytes = FAKE_PDF):
    files = {"pack": ("pack.json", pack, "application/json"),
             "pdf": ("synthetic-officers-2026.pdf", pdf, "application/pdf"),
             "manifest": ("m.json", MANIFEST_BYTES, "application/json"),
             "source_text": ("t.txt", TEXT_BYTES, "text/plain"),
             "server_text": ("s.txt", SERVER_TEXT_BYTES, "text/plain")}
    return ctx.client.post(f"{_BASE}/stage", files=files)


def _imp(ctx, import_id: str) -> dict:
    return next(i for i in ctx.sb.db["competition_pack_imports"] if i["id"] == import_id)


def _extract(ctx, import_id: str, pages: list[str] | None = None) -> None:
    """The server's own extraction of the uploaded PDF finishes."""
    doc = next(d for d in ctx.sb.db["document_assets"] if d["id"] == _imp(ctx, import_id)["document_id"])
    doc["status"] = "processed"
    pages = pages if pages is not None else split_pages(SERVER_TEXT_BYTES.decode("utf-8"))
    ctx.sb.db["document_pages"] = [
        {"id": f"pg-{n}", "document_id": doc["id"], "page_number": n, "text_content": text,
         "char_count": len(text), "extraction_status": "extracted"}
        for n, text in enumerate(pages, start=1)]


def _ready(ctx, pack: bytes = PACK_BYTES) -> str:
    r = _stage(ctx, pack)
    assert r.status_code == 200, r.text
    import_id = r.json()["import_id"]
    _extract(ctx, import_id)
    assert ctx.client.get(f"{_BASE}/{import_id}").json()["status"] == "ready"
    return import_id


def _committed(ctx) -> str:
    import_id = _ready(ctx)
    r = ctx.client.post(f"{_BASE}/{import_id}/commit")
    assert r.status_code == 200, r.text
    return import_id


def _variant(edit) -> bytes:
    pack = json.loads(PACK_BYTES)
    edit(pack)
    return json.dumps(pack).encode()


def _metrics(ctx) -> list[dict]:
    return ctx.sb.db["exam_competition_metrics"]


# ── stage ───────────────────────────────────────────────────────────────────

def test_stage_registers_the_pdf_and_waits_for_extraction(ctx):
    r = _stage(ctx)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "awaiting_extraction" and body["existing"] is False
    assert body["report"]["lint"]["ok"] is True and body["report"]["lint"]["warnings"] == []
    plan = body["report"]["plan"]
    assert [(s["stream_key"], s["create"]) for s in plan["streams"]] == [("general", False), ("technical", True)]
    assert [m["exam_phase_id"] for m in plan["metrics"]] == [None, None, PRELIMS]
    assert plan["evidence_kind"] == "official_result" and plan["occupied_scopes"] == []

    doc = ctx.sb.db["document_assets"][0]
    assert doc["source_kind"] == "official_archive" and doc["document_kind"] == "other"
    assert doc["metadata"]["competition_doc_kind"] == "cutoff_notice"
    assert doc["metadata"]["pack_import_id"] == body["import_id"]
    assert doc["metadata"]["exam_id"] == EXAM and doc["metadata"]["exam_cycle_id"] == CYCLE
    assert body["report"]["document"] == {"document_id": doc["id"], "reused": False, "document_kind": "other"}
    assert doc["content_hash"] == hashlib.sha256(FAKE_PDF).hexdigest()
    assert ctx.sb.storage.objects[doc["storage_path"]] == FAKE_PDF
    assert _metrics(ctx) == []  # nothing reaches the metric table before commit
    assert [a["action"] for a in ctx.sb.db["admin_audit_logs"] if a["action"].startswith("competition_pack")] \
        == ["competition_pack.stage"]


def test_stage_same_pack_returns_the_existing_import(ctx):
    first = _stage(ctx).json()["import_id"]
    again = _stage(ctx).json()
    assert again["existing"] is True and again["import_id"] == first
    assert len(ctx.sb.db["document_assets"]) == 1


def test_stage_refuses_a_pdf_that_is_not_the_manifests(ctx):
    r = _stage(ctx, pdf=b"%PDF-1.4 something else\n")
    assert r.status_code == 422 and r.json()["detail"]["error"] == "pdf_mismatch"
    assert ctx.sb.db["competition_pack_imports"] == [] and ctx.sb.db["document_assets"] == []


def test_stage_lints_against_the_active_categories(ctx):
    ctx.sb.db["reservation_categories"] = [r for r in ctx.sb.db["reservation_categories"] if r["code"] != "st"]
    r = _stage(ctx)
    assert r.status_code == 422
    assert [e["code"] for e in r.json()["detail"]["report"]["errors"]] == ["invalid_metric"]


def test_stage_refuses_an_unresolved_phase(ctx):
    ctx.sb.db["exam_phases"] = []
    r = _stage(ctx)
    assert r.status_code == 422 and r.json()["detail"]["error"] == "phase_not_resolved"
    assert ctx.sb.db["competition_pack_imports"] == [] and ctx.sb.db["document_assets"] == []


def test_stage_resolves_a_stream_specific_phase(ctx):
    ctx.sb.db["exam_phases"] = [
        {"id": "ph-gen", "exam_id": EXAM, "exam_cycle_id": CYCLE, "phase_slug": "prelims", "stream_id": GENERAL},
        {"id": "ph-other", "exam_id": EXAM, "exam_cycle_id": CYCLE, "phase_slug": "prelims", "stream_id": "x"},
    ]
    r = _stage(ctx)
    assert r.status_code == 200, r.text
    assert r.json()["report"]["plan"]["metrics"][2]["exam_phase_id"] == "ph-gen"


def test_stage_refuses_an_unresolved_exam_or_cycle(ctx):
    r = _stage(ctx, _variant(lambda p: p["cycle"].update(year=2025)))
    assert r.status_code == 422 and r.json()["detail"]["error"] == "cycle_not_resolved"
    r = _stage(ctx, _variant(lambda p: p.update(exam_slug="nope")))
    assert r.status_code == 422 and r.json()["detail"]["error"] == "exam_not_resolved"


def test_stage_refuses_non_json_and_schema_invalid_packs(ctx):
    assert _stage(ctx, b"{not json").json()["detail"]["error"] == "pack_not_json"
    r = _stage(ctx, _variant(lambda p: p.update(extra=1)))
    assert r.status_code == 422 and r.json()["detail"]["error"] == "pack_lint_failed"



# ── document_kind of the registered PDF (EI-VC-3-FIX) ──────────────────────

@pytest.mark.parametrize("pack_kind, asset_kind", [
    ("cutoff_notice", "other"), ("final_result", "other"), ("marks_notice", "other"),
    ("vacancy_notice", "notification"), ("notification", "notification"),
])
def test_each_pack_kind_maps_to_its_document_kind(ctx, pack_kind, asset_kind):
    r = _stage(ctx, _variant(lambda p: p["source"].update(document_kind=pack_kind)))
    assert r.status_code == 200, r.text
    (doc,) = ctx.sb.db["document_assets"]
    assert doc["document_kind"] == asset_kind
    assert doc["metadata"]["pack_import_id"] == r.json()["import_id"]
    if asset_kind == "other":
        assert doc["metadata"]["competition_doc_kind"] == pack_kind
    else:
        assert "competition_doc_kind" not in doc["metadata"]
    # The evidence kind still follows the pack kind.
    expected = "official_result" if asset_kind == "other" else "official_notification"
    assert r.json()["report"]["plan"]["evidence_kind"] == expected


def test_admin_upload_paths_still_refuse_other(ctx):
    from fastapi import HTTPException

    from app.api.admin_exam_intel_cms import _flag_enabled

    assert "other" not in docs_api.ADMIN_DOC_KINDS
    with pytest.raises(HTTPException) as exc:
        docs_api.register_server_upload(
            ctx.sb, ADMIN, exam_id=EXAM, exam_cycle_id=CYCLE, document_kind="other", title="t",
            filename="x.pdf", data=FAKE_PDF, source_kind="official_archive")
    assert exc.value.status_code == 422
    assert ctx.sb.db["document_assets"] == []

    app = FastAPI()
    app.include_router(docs_api.router, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: {**ADMIN, "role": "super_admin"}
    app.dependency_overrides[_flag_enabled] = lambda: None
    r = TestClient(app).post("/api/admin/exam-intelligence-cms/documents/upload-url", json={
        "exam_id": EXAM, "document_kind": "other", "filename": "x.pdf",
        "mime_type": "application/pdf", "size_bytes": 10})
    assert r.status_code == 422 and "document_kind must be one of" in r.text


def test_an_existing_document_is_reused_with_its_kind(ctx):
    ctx.sb.db["document_assets"].append({
        "id": "doc-existing", "scope": "admin_exam_intelligence", "status": "processed",
        "content_hash": hashlib.sha256(FAKE_PDF).hexdigest(), "document_kind": "notification",
        "source_kind": "official_archive", "metadata": {"exam_id": EXAM, "exam_cycle_id": CYCLE}})
    body = _stage(ctx).json()  # a cutoff_notice pack: would register as 'other'
    assert body["document_id"] == "doc-existing"
    assert body["report"]["document"] == {"document_id": "doc-existing", "reused": True,
                                          "document_kind": "notification",
                                          "pack_kind_would_register_as": "other"}
    (doc,) = ctx.sb.db["document_assets"]
    assert doc["document_kind"] == "notification" and "competition_doc_kind" not in doc["metadata"]
    assert ctx.sb.storage.objects == {}


def test_extraction_starts_for_an_other_document(ctx):
    body = _stage(ctx).json()
    (doc,) = ctx.sb.db["document_assets"]
    assert doc["document_kind"] == "other"
    jobs = [j for j in ctx.sb.db["document_processing_jobs"] if j["document_id"] == doc["id"]]
    assert [j["job_type"] for j in jobs] == ["text_extract"]
    assert doc["status"] != "uploaded"  # complete-upload moved it on and attempted extraction
    # Once the server's pages exist the evidence check runs as for any kind.
    _extract(ctx, body["import_id"])
    assert ctx.client.get(f"{_BASE}/{body['import_id']}").json()["status"] == "ready"

# ── refresh: the server-side evidence check ────────────────────────────────

def test_status_stays_awaiting_until_extraction_completes(ctx):
    import_id = _stage(ctx).json()["import_id"]
    ctx.sb.db["document_assets"][0]["status"] = "uploaded"
    body = ctx.client.get(f"{_BASE}/{import_id}").json()
    assert body["status"] == "awaiting_extraction"
    assert body["report"]["extraction"]["document_status"] == "uploaded"


def test_matching_quotes_make_the_import_ready(ctx):
    import_id = _ready(ctx)
    evidence = _imp(ctx, import_id)["report"]["evidence"]
    assert evidence == {**evidence, "ok": True, "entries_checked": 8, "failures": [],
                        "source": "server_extraction"}


def test_a_missing_quote_fails_with_the_entry(ctx):
    import_id = _stage(ctx).json()["import_id"]
    pages = split_pages(SERVER_TEXT_BYTES.decode("utf-8"))
    _extract(ctx, import_id, [pages[0], pages[1].replace("OBC           91.00", "OBC 90.00")])
    body = ctx.client.get(f"{_BASE}/{import_id}").json()
    assert body["status"] == "failed"
    (failure,) = body["report"]["evidence"]["failures"]
    assert failure["path"] == "metrics.2.evidence.1" and failure["reason"] == "evidence_quote_not_found"
    assert failure["category_code"] == "obc"


def test_a_quote_found_only_without_whitespace_is_ready_and_recorded(ctx):
    import_id = _stage(ctx).json()["import_id"]
    pages = split_pages(SERVER_TEXT_BYTES.decode("utf-8"))
    assert "OBC           91.00" in pages[1]
    _extract(ctx, import_id, [pages[0], pages[1].replace("OBC           91.00", "O BC 91.00")])
    body = ctx.client.get(f"{_BASE}/{import_id}").json()
    assert body["status"] == "ready"
    (match,) = body["report"]["evidence"]["matches"]
    assert match["path"] == "metrics.2.evidence.1" and match["match"] == "whitespace_normalised"


def test_a_page_the_server_did_not_extract_fails(ctx):
    import_id = _stage(ctx).json()["import_id"]
    _extract(ctx, import_id, split_pages(SERVER_TEXT_BYTES.decode("utf-8"))[:1])
    body = ctx.client.get(f"{_BASE}/{import_id}").json()
    assert body["status"] == "failed"
    assert {f["reason"] for f in body["report"]["evidence"]["failures"]} == {"page_not_extracted"}


# ── commit ──────────────────────────────────────────────────────────────────

def test_commit_refuses_an_import_that_is_not_ready(ctx):
    import_id = _stage(ctx).json()["import_id"]
    r = ctx.client.post(f"{_BASE}/{import_id}/commit")
    assert r.status_code == 409 and r.json()["detail"]["code"] == "IMPORT_NOT_READY"
    assert _metrics(ctx) == []


def test_commit_writes_draft_metrics_evidence_and_streams(ctx):
    import_id = _committed(ctx)
    imp = _imp(ctx, import_id)
    assert imp["status"] == "committed"
    commit = imp["report"]["commit"]
    assert commit["evidence_count"] == 8 and commit["evidence_kind"] == "official_result"
    assert commit["reused_stream_ids"] == [] and len(commit["created_stream_ids"]) == 1
    (technical,) = [s for s in ctx.sb.db["exam_streams"] if s["stream_key"] == "technical"]
    assert technical["is_active"] is True and technical["metadata"]["provenance"] == "competition_pack"

    rows = _metrics(ctx)
    assert {(r["metric_kind"], r["stream_id"], r["exam_phase_id"]) for r in rows} == {
        ("cycle_summary", None, None), ("cycle_summary", technical["id"], None),
        ("phase_cutoff", GENERAL, PRELIMS)}
    assert {(r["reviewer_status"], r["version_no"], r["source_kind"], r["source_basis"]) for r in rows} \
        == {("draft", 1, "bulk_import", "official")}
    assert {r["pack_import_id"] for r in rows} == {import_id}
    cut = next(r for r in rows if r["metric_kind"] == "phase_cutoff")
    assert cut["source_page"] == 2
    ev = [e for e in ctx.sb.db["exam_competition_metric_evidence"] if e["metric_id"] == cut["id"]]
    assert sorted(e["claim_value"]["marks"] for e in ev) == [91, 98.5]
    assert {e["evidence_role"] for e in ev} == {"primary"}

    rpc_plan = next(p for n, p in ctx.sb.rpc_calls if n == "commit_competition_pack")["p_plan"]
    assert rpc_plan["metrics"][0]["evidence"][0]["claim_value"] == 120  # integral -> int
    assert isinstance(rpc_plan["metrics"][0]["evidence"][0]["claim_value"], int)


def test_commit_refuses_an_occupied_scope_and_writes_nothing(ctx):
    import_id = _ready(ctx)
    ctx.sb.db["exam_competition_metrics"].append({
        "id": "old", "exam_id": EXAM, "exam_cycle_id": CYCLE, "exam_phase_id": PRELIMS, "stream_id": GENERAL,
        "metric_kind": "phase_cutoff", "reviewer_status": "reviewed", "is_current_published": True})
    r = ctx.client.post(f"{_BASE}/{import_id}/commit")
    assert r.status_code == 409
    detail = r.json()["detail"]
    assert detail["code"] == "SCOPE_OCCUPIED"
    assert detail["scopes"] == [{"key": "phase_cutoff:prelims:general", "metric_id": "old",
                                 "reviewer_status": "reviewed", "is_current_published": True}]
    assert len(_metrics(ctx)) == 1 and _imp(ctx, import_id)["status"] == "ready"
    assert not [s for s in ctx.sb.db["exam_streams"] if s["stream_key"] == "technical"]


def test_commit_maps_an_rpc_scope_refusal(ctx, monkeypatch):
    """A row that lands between the dry run and the transaction: the RPC refuses."""
    from app.exam_intelligence.competition_packs import importer

    import_id = _ready(ctx)
    real = importer.build_plan

    def stale(sb, imp):
        plan, summary = real(sb, imp)
        return plan, {**summary, "occupied_scopes": []}
    monkeypatch.setattr(importer, "build_plan", stale)
    ctx.sb.db["exam_competition_metrics"].append({
        "id": "late", "exam_id": EXAM, "exam_cycle_id": CYCLE, "exam_phase_id": None, "stream_id": None,
        "metric_kind": "cycle_summary", "reviewer_status": "draft"})
    r = ctx.client.post(f"{_BASE}/{import_id}/commit")
    assert r.status_code == 409 and r.json()["detail"]["code"] == "SCOPE_OCCUPIED"
    assert len(_metrics(ctx)) == 1


def test_a_second_pack_reuses_the_stream_the_first_created(ctx):
    first = _committed(ctx)
    created = _imp(ctx, first)["report"]["commit"]["created_stream_ids"]

    def edit(p):
        p["streams"] = [{"stream_key": "technical", "name": "Technical (synthetic)"}]
        p["metrics"] = [{"kind": "phase_cutoff", "phase_slug": "prelims", "stream_key": "technical",
                         "cutoff_by_category": {"general": {"marks": 98.5}},
                         "evidence": [{"claim_field": "cutoff_by_category", "category_code": "general",
                                       "claim_value": 98.5, "page_start": 2, "page_end": 2,
                                       "quote": "UR 98.50"}]}]
    second_pack = _variant(edit)
    staged = _stage(ctx, second_pack).json()
    assert staged["report"]["plan"]["streams"] == [
        {"stream_key": "technical", "create": False, "stream_id": created[0]}]
    _extract(ctx, staged["import_id"])
    assert ctx.client.get(f"{_BASE}/{staged['import_id']}").json()["status"] == "ready"
    r = ctx.client.post(f"{_BASE}/{staged['import_id']}/commit")
    assert r.status_code == 200, r.text
    assert r.json()["commit"]["created_stream_ids"] == []
    assert len([s for s in ctx.sb.db["exam_streams"] if s["stream_key"] == "technical"]) == 1
    assert _imp(ctx, first)["status"] == "committed"  # a committed import is never superseded


# ── review ──────────────────────────────────────────────────────────────────

def test_review_submit_then_publish(ctx):
    import_id = _committed(ctx)
    r = ctx.client.post(f"{_BASE}/{import_id}/review", json={"mode": "submit", "reason": REASON})
    assert r.status_code == 200, r.text
    assert r.json()["review"]["ok"] is True
    assert {m["reviewer_status"] for m in _metrics(ctx)} == {"pending_review"}

    r = ctx.client.post(f"{_BASE}/{import_id}/review", json={"mode": "publish", "reason": REASON})
    assert r.json()["review"]["ok"] is True
    assert {m["reviewer_status"] for m in _metrics(ctx)} == {"reviewed"}
    calls = [p for n, p in ctx.sb.rpc_calls if n == "cms_review_competition_metric"]
    assert len(calls) == 6 and {c["p_reviewer_notes"] for c in calls} == {REASON}
    assert {c["p_actor_user_id"] for c in calls} == {"admin-1"}  # VC-D14: one operator does both

    detail = ctx.client.get(f"{_BASE}/{import_id}").json()
    assert {m["reviewer_status"] for m in detail["metrics"]} == {"reviewed"}
    # Running publish again is a no-op, not a failure.
    again = ctx.client.post(f"{_BASE}/{import_id}/review", json={"mode": "publish", "reason": REASON}).json()
    assert again["review"]["ok"] is True
    assert {s["result"] for s in again["review"]["steps"]} == {"already_reviewed"}


def test_review_stops_at_the_first_refusal(ctx):
    import_id = _committed(ctx)
    ids = [m["id"] for m in _imp(ctx, import_id)["report"]["commit"]["metrics"]]
    ctx.client.post(f"{_BASE}/{import_id}/review", json={"mode": "submit", "reason": REASON})
    second = next(m for m in _metrics(ctx) if m["id"] == ids[1])
    second["reviewer_status"] = "rejected"
    body = ctx.client.post(f"{_BASE}/{import_id}/review", json={"mode": "publish", "reason": REASON}).json()
    review = body["review"]
    assert review["ok"] is False
    assert [s["ok"] for s in review["steps"]] == [True, False]
    assert review["steps"][1]["metric_id"] == ids[1]
    assert review["steps"][1]["error"].startswith("transition_not_allowed")
    third = next(m for m in _metrics(ctx) if m["id"] == ids[2])
    assert third["reviewer_status"] == "pending_review"  # never reached
    assert _imp(ctx, import_id)["report"]["reviews"][-1]["ok"] is False


def test_review_reports_an_rpc_refusal(ctx, monkeypatch):
    import_id = _committed(ctx)
    real = ctx.sb.rpc

    def refuse(name, params=None):
        if name == "cms_review_competition_metric":
            raise RuntimeError("P0422: missing_or_stale_evidence: cutoff_by_category[obc]")
        return real(name, params)
    monkeypatch.setattr(ctx.sb, "rpc", refuse)
    review = ctx.client.post(f"{_BASE}/{import_id}/review",
                             json={"mode": "submit", "reason": REASON}).json()["review"]
    assert review["ok"] is False and len(review["steps"]) == 1
    assert review["steps"][0]["error"] == "missing_or_stale_evidence: cutoff_by_category[obc]"


def test_review_needs_a_committed_import_and_a_valid_body(ctx):
    import_id = _ready(ctx)
    r = ctx.client.post(f"{_BASE}/{import_id}/review", json={"mode": "submit", "reason": REASON})
    assert r.status_code == 409 and r.json()["detail"]["code"] == "IMPORT_NOT_COMMITTED"
    assert ctx.client.post(f"{_BASE}/{import_id}/review", json={"mode": "verify", "reason": REASON}).status_code == 422
    assert ctx.client.post(f"{_BASE}/{import_id}/review", json={"mode": "submit", "reason": "short"}).status_code == 422


# ── reads and permission ───────────────────────────────────────────────────

def test_list_and_unknown_import(ctx):
    _stage(ctx)
    items = ctx.client.get(_BASE).json()["items"]
    assert [(i["exam_slug"], i["metric_count"], i["document_kind"]) for i in items] == [
        ("synthetic-officers", 3, "cutoff_notice")]
    assert ctx.client.get(f"{_BASE}/00000000-0000-4000-8000-000000000000").status_code == 404


def test_every_route_needs_the_review_permission(ctx):
    ctx.user = {"id": "u-1", "role": "user", "permissions": []}
    assert _stage(ctx).status_code == 403
    assert ctx.client.get(_BASE).status_code == 403
    some = "00000000-0000-4000-8000-000000000000"
    assert ctx.client.post(f"{_BASE}/{some}/commit").status_code == 403
    assert ctx.client.post(f"{_BASE}/{some}/review", json={"mode": "submit", "reason": REASON}).status_code == 403

    routes = [r for r in packs_api.router.routes if getattr(r, "path", "")]
    assert len(routes) == 5
    for route in routes:
        perms = {cell.cell_contents for dep in route.dependant.dependencies
                 for cell in (getattr(dep.call, "__closure__", None) or ())
                 if isinstance(cell.cell_contents, str)}
        assert ADMIN_PERM in perms, (route.path, perms)


# ── trust pins on the importer source ──────────────────────────────────────

def _tree():
    return ast.parse(_IMPORTER.read_text(encoding="utf-8"))


def test_PIN_importer_writes_only_its_table_and_audit():
    tables = set()
    for node in ast.walk(_tree()):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                and node.func.attr in {"insert", "update", "upsert", "delete"}:
            chain = node.func.value
            while isinstance(chain, ast.Call) and isinstance(chain.func, ast.Attribute):
                if chain.func.attr == "table" and chain.args:
                    arg = chain.args[0]
                    tables.add(arg.value if isinstance(arg, ast.Constant) else ast.unparse(arg))
                    break
                chain = chain.func.value
    assert tables == {"TABLE", "admin_audit_logs"}, tables
    assert 'TABLE = "competition_pack_imports"' in _IMPORTER.read_text(encoding="utf-8")


def test_PIN_importer_rpcs_are_commit_and_the_review_gate():
    names = {node.args[0].value for node in ast.walk(_tree())
             if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
             and node.func.attr == "rpc" and node.args and isinstance(node.args[0], ast.Constant)}
    assert names == {"commit_competition_pack", "cms_review_competition_metric"}


def test_PIN_no_safe_wrapper_on_the_new_write_paths():
    for path in (_IMPORTER, _APP_ROOT / "api" / "admin_exam_intel_competition_packs.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        used = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {
            n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)} | {
            a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) for a in n.names}
        assert not {u for u in used if u.startswith("_safe")}, path


def test_PIN_only_the_admin_route_imports_the_importer():
    importers = set()
    for path in _APP_ROOT.rglob("*.py"):
        src = path.read_text(encoding="utf-8")
        if "competition_packs" not in src:
            continue
        for node in ast.walk(ast.parse(src)):
            if isinstance(node, ast.ImportFrom) and (
                    node.module == "app.exam_intelligence.competition_packs.importer"
                    or (node.module == "app.exam_intelligence.competition_packs"
                        and any(a.name == "importer" for a in node.names))):
                importers.add(path.relative_to(_APP_ROOT).as_posix())
    assert importers == {"api/admin_exam_intel_competition_packs.py"}, importers


def test_PIN_offline_check_uses_the_shared_evidence_check():
    from app.exam_intelligence.competition_packs import evidence, importer

    assert importer.check_evidence is evidence.check_evidence
    path = _APP_ROOT / "exam_intelligence" / "competition_packs" / "offline_check.py"
    imports = {(node.module, a.name) for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
               if isinstance(node, ast.ImportFrom) for a in node.names}
    assert ("app.exam_intelligence.competition_packs.evidence", "check_evidence") in imports, imports
    assert not {i for i in imports if i[0] == "app.exam_intelligence.competition_packs.importer"
                or i == ("app.exam_intelligence.competition_packs", "importer")}, imports


def test_PIN_commit_refuses_anything_but_ready_before_planning():
    commit = next(n for n in ast.walk(_tree()) if isinstance(n, ast.FunctionDef) and n.name == "commit")
    guard = commit.body[1]
    assert isinstance(guard, ast.If) and "!= 'ready'" in ast.unparse(guard.test)
    refresh = next(n for n in ast.walk(_tree()) if isinstance(n, ast.FunctionDef) and n.name == "refresh")
    src = ast.unparse(refresh)
    assert "_server_pages" in src and "read_sources" not in src and "REPO_ROOT" not in src

