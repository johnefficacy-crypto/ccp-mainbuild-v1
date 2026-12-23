"""ELIG-3 L3 — pack importer routes: stage, evidence check, commit, review."""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import admin_exam_eligibility_packs as packs_api
from app.api import admin_exam_intel_documents as docs_api
from app.core.auth import get_current_user
from app.exam_eligibility.packs.text import split_pages
from app.library import text_extract
from tests.exam_eligibility._pack_stub import PackSB

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "eligibility_packs"
PACK_BYTES = (FIXTURES / "rbi-grade-b-2026.json").read_bytes()
MANIFEST_BYTES = (FIXTURES / "rbi-grade-b-2026.manifest.json").read_bytes()
TEXT_BYTES = (FIXTURES / "rbi-grade-b-2026.txt").read_bytes()
SERVER_TEXT_BYTES = (FIXTURES / "rbi-grade-b-2026.server.txt").read_bytes()
# No PDF is committed (ELIG-D14): these are the bytes the fixture manifest hashes.
FAKE_PDF = b"%PDF-1.4 ELIG-3 fixture: RBI Grade B 2026 notification (not a real PDF)\n"

EXAM = "11111111-1111-4111-8111-111111111111"
CYCLE = "c1c1c1c1-0000-4000-8000-000000000001"
GENERAL = "5a5a5a5a-0000-4000-8000-000000000001"
ADMIN = {"id": "admin-1", "email": "one@example.invalid", "role": "admin",
         "permissions": ["exam_eligibility.manage"]}
SECOND = {"id": "admin-2", "email": "two@example.invalid", "role": "admin",
          "permissions": ["exam_eligibility.manage"]}
REASON = "Checked every rule against the notification."
_BASE = "/api/admin/exam-eligibility/packs"


def _world() -> dict:
    return {
        "exams": [{"id": EXAM, "slug": "rbi-grade-b", "name": "RBI Grade B"}],
        "exam_streams": [{"id": GENERAL, "exam_id": EXAM, "stream_key": "general", "name": "General",
                          "is_active": True, "metadata": {"provenance": "seed"}}],
        "exam_cycles": [{"id": CYCLE, "exam_id": EXAM, "cycle_name": "RBI Grade B 2026", "year": 2026,
                         "status": "open", "reviewer_status": "draft", "created_by": "admin-1",
                         "notification_date": "2026-04-29"}],
        "exam_cycle_streams": [], "exam_cycle_stream_eligibility": [], "exam_eligibility_rules": [],
        "syllabus_documents": [], "document_assets": [], "document_pages": [],
        "document_processing_jobs": [], "eligibility_pack_imports": [], "admin_audit_logs": [],
    }


def _extraction_pending(*_a, **_kw):
    raise text_extract.ExtractConflict("extraction has not run yet")


@pytest.fixture
def ctx(monkeypatch):
    sb = PackSB(_world())
    state = SimpleNamespace(sb=sb, user=ADMIN, flag=False)
    monkeypatch.setattr(packs_api, "get_supabase_admin", lambda: sb)
    monkeypatch.setattr(docs_api, "get_supabase_admin", lambda: sb)
    monkeypatch.setattr(packs_api, "_single_operator_enabled", lambda: state.flag)
    monkeypatch.setattr(packs_api, "invalidate_eligibility_rules_cache", lambda: None)
    # By default the server's extraction never gets to run: the import waits
    # until a test finishes it with _extract (or uses the `extraction` fixture).
    monkeypatch.setattr(text_extract, "run_text_extract_job", _extraction_pending)
    app = FastAPI()
    app.include_router(packs_api.router, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: state.user
    state.client = TestClient(app, raise_server_exceptions=False)
    return state


def _stage(ctx, pack: bytes = PACK_BYTES, pdf: bytes = FAKE_PDF, with_sources: bool = False):
    files = {"pack": ("pack.json", pack, "application/json"),
             "pdf": ("rbi-grade-b-2026.pdf", pdf, "application/pdf")}
    if with_sources:
        files["manifest"] = ("m.json", MANIFEST_BYTES, "application/json")
        files["source_text"] = ("t.txt", TEXT_BYTES, "text/plain")
        files["server_text"] = ("s.txt", SERVER_TEXT_BYTES, "text/plain")
    return ctx.client.post(f"{_BASE}/stage", files=files)


def _extract(ctx, import_id: str, pages: list[str] | None = None) -> None:
    """The server's own extraction of the uploaded PDF finishes."""
    imp = next(i for i in ctx.sb.db["eligibility_pack_imports"] if i["id"] == import_id)
    doc = next(d for d in ctx.sb.db["document_assets"] if d["id"] == imp["document_id"])
    doc["status"] = "processed"
    pages = pages if pages is not None else split_pages(TEXT_BYTES.decode("utf-8"))
    ctx.sb.db["document_pages"] = [
        {"id": f"pg-{n}", "document_id": doc["id"], "page_number": n, "text_content": text,
         "char_count": len(text), "extraction_status": "extracted"}
        for n, text in enumerate(pages, start=1)]


def _ready(ctx) -> str:
    import_id = _stage(ctx).json()["import_id"]
    _extract(ctx, import_id)
    assert ctx.client.get(f"{_BASE}/{import_id}").json()["status"] == "ready"
    return import_id


def _committed(ctx) -> str:
    import_id = _ready(ctx)
    r = ctx.client.post(f"{_BASE}/{import_id}/commit", json={"supersede": False})
    assert r.status_code == 200, r.text
    return import_id


def _variant(**rule_patch) -> bytes:
    pack = json.loads(PACK_BYTES)
    pack["rules"][0].update(rule_patch)
    return json.dumps(pack).encode()


def _audits(ctx, action: str) -> list[dict]:
    return [a for a in ctx.sb.db["admin_audit_logs"] if a["action"] == action]


# ── stage ───────────────────────────────────────────────────────────────────

def test_stage_registers_the_pdf_and_returns_a_dry_run(ctx):
    r = _stage(ctx)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "awaiting_extraction" and body["existing"] is False
    assert body["report"]["lint"]["ok"] is True
    plan = body["report"]["plan"]
    assert len(plan["rules_to_create"]) == 10 and plan["rules_to_replace"] == []
    assert [(s["stream_key"], s["create"]) for s in plan["streams"]] == [
        ("general", False), ("depr", True), ("dsim", True)]
    assert plan["verified_rules_superseded"] == []

    doc = ctx.sb.db["document_assets"][0]
    assert doc["source_kind"] == "official_archive" and doc["document_kind"] == "notification"
    assert doc["uploaded_by"] == "admin-1" and doc["scope"] == "admin_exam_intelligence"
    assert doc["metadata"]["exam_id"] == EXAM and doc["metadata"]["exam_cycle_id"] == CYCLE
    assert doc["content_hash"] == hashlib.sha256(FAKE_PDF).hexdigest()
    assert ctx.sb.storage.objects[doc["storage_path"]] == FAKE_PDF
    assert [j["job_type"] for j in ctx.sb.db["document_processing_jobs"]] == ["text_extract"]
    # Staging writes no rule, stream, link or syllabus document.
    assert ctx.sb.db["exam_cycle_stream_eligibility"] == [] and ctx.sb.db["exam_eligibility_rules"] == []
    assert len(ctx.sb.db["exam_streams"]) == 1 and ctx.sb.db["syllabus_documents"] == []
    assert len(_audits(ctx, "eligibility_pack.stage")) == 1


def test_stage_accepts_the_source_files_in_the_request(ctx):
    assert _stage(ctx, with_sources=True).status_code == 200


def test_stage_rejects_a_pdf_that_is_not_the_manifests(ctx):
    r = _stage(ctx, pdf=b"%PDF-1.4 some other file")
    assert r.status_code == 422
    assert r.json()["detail"]["error"] == "pdf_mismatch"
    assert ctx.sb.db["eligibility_pack_imports"] == [] and ctx.sb.db["document_assets"] == []


def test_stage_rejects_a_pack_that_fails_the_linter(ctx):
    r = _stage(ctx, pack=_variant(evidence_quote="this sentence is not in the notification text"))
    assert r.status_code == 422
    detail = r.json()["detail"]
    assert detail["error"] == "pack_lint_failed"
    assert [e["code"] for e in detail["report"]["errors"]] == ["evidence_quote_not_found"]
    assert ctx.sb.db["eligibility_pack_imports"] == []
    assert _stage(ctx, pack=b"{").json()["detail"]["error"] == "pack_not_json"
    assert _stage(ctx, pack=b'{"pack_version": 1}').json()["detail"]["error"] == "pack_lint_failed"


def test_stage_needs_exactly_one_exam_and_cycle_and_the_same_notification_date(ctx):
    pack = json.loads(PACK_BYTES)
    pack["cycle"]["cycle_name"] = "RBI Grade B 2026 (phase II)"
    r = _stage(ctx, pack=json.dumps(pack).encode())
    assert r.status_code == 422 and r.json()["detail"]["error"] == "cycle_not_resolved"

    ctx.sb.db["exam_cycles"][0]["notification_date"] = "2026-05-02"
    r = _stage(ctx)
    assert r.status_code == 422 and r.json()["detail"]["error"] == "notification_date_mismatch"

    ctx.sb.db["exams"][0]["slug"] = "rbi-grade-b-dr"
    r = _stage(ctx)
    assert r.status_code == 422 and r.json()["detail"]["error"] == "exam_not_resolved"


def test_restaging_the_same_pack_returns_the_existing_import(ctx):
    first = _stage(ctx).json()
    again = _stage(ctx).json()
    assert again["import_id"] == first["import_id"] and again["existing"] is True
    assert len(ctx.sb.db["eligibility_pack_imports"]) == 1 and len(ctx.sb.db["document_assets"]) == 1


def test_a_new_pack_supersedes_older_uncommitted_imports_and_reuses_the_document(ctx):
    first = _stage(ctx).json()["import_id"]
    second = _stage(ctx, pack=_variant(explainer="Born 2 April 1996 to 1 April 2005.")).json()
    assert second["import_id"] != first and second["report"]["superseded_imports"] == [first]
    statuses = {i["id"]: i["status"] for i in ctx.sb.db["eligibility_pack_imports"]}
    assert statuses == {first: "superseded", second["import_id"]: "awaiting_extraction"}
    assert len(ctx.sb.db["document_assets"]) == 1
    # A committed import is never superseded.
    committed = _committed_from(ctx, second["import_id"])
    third = _stage(ctx, pack=_variant(explainer="A third wording.")).json()
    statuses = {i["id"]: i["status"] for i in ctx.sb.db["eligibility_pack_imports"]}
    assert statuses[committed] == "committed" and statuses[third["import_id"]] == "awaiting_extraction"


def _committed_from(ctx, import_id: str) -> str:
    _extract(ctx, import_id)
    assert ctx.client.get(f"{_BASE}/{import_id}").json()["status"] == "ready"
    assert ctx.client.post(f"{_BASE}/{import_id}/commit", json={"supersede": False}).status_code == 200
    return import_id


def test_routes_need_the_eligibility_permission(ctx):
    ctx.user = {"id": "u-1", "role": "user", "permissions": []}
    assert _stage(ctx).status_code == 403
    assert ctx.client.get(_BASE).status_code == 403
    ctx.user = {"id": "admin-3", "role": "admin", "permissions": ["exam_intelligence.cms"]}
    assert ctx.client.get(_BASE).status_code == 403


# ── evidence check against the server's pages ───────────────────────────────

def test_import_waits_while_the_server_has_not_extracted_the_pdf(ctx):
    import_id = _stage(ctx).json()["import_id"]
    body = ctx.client.get(f"{_BASE}/{import_id}").json()
    assert body["status"] == "awaiting_extraction"
    assert body["report"]["extraction"]["document_status"] != "processed"
    assert "evidence" not in body["report"] and body["pages"] == {}


def test_quotes_found_on_the_servers_pages_make_the_import_ready(ctx):
    import_id = _stage(ctx).json()["import_id"]
    _extract(ctx, import_id)
    body = ctx.client.get(f"{_BASE}/{import_id}").json()
    assert body["status"] == "ready"
    assert body["report"]["evidence"] == {
        "ok": True, "checked_at": body["report"]["evidence"]["checked_at"], "rules_checked": 10,
        "source": "server_extraction", "failures": []}
    assert sorted(body["pages"]) == ["1", "2", "3"]
    assert len(body["rules"]) == 10 and body["rules"][0]["rule_id"] is None
    assert body["not_modelled"][0]["clause_ref"] == "Note-I"


def test_a_quote_missing_from_the_servers_pages_fails_the_import_without_falling_back(ctx):
    import_id = _stage(ctx).json()["import_id"]
    pages = split_pages(TEXT_BYTES.decode("utf-8"))
    # The server's extraction lost the vacancy table; the repository text still has it.
    pages[2] = pages[2].split("4. Vacancies")[0]
    _extract(ctx, import_id, pages[:2] + [pages[2]])
    body = ctx.client.get(f"{_BASE}/{import_id}").json()
    assert body["status"] == "failed"
    failures = body["report"]["evidence"]["failures"]
    assert [(f["key"], f["page_start"], f["reason"]) for f in failures] == [
        ("posts-general", 3, "quote_not_found"), ("posts-depr", 3, "quote_not_found"),
        ("posts-dsim", 3, "quote_not_found")]
    r = ctx.client.post(f"{_BASE}/{import_id}/commit", json={"supersede": True})
    assert r.status_code == 409 and r.json()["detail"]["code"] == "IMPORT_NOT_READY"


def test_a_quote_found_only_without_whitespace_is_ready_recorded_and_stored_as_authored(ctx):
    import_id = _stage(ctx).json()["import_id"]
    pages = split_pages(TEXT_BYTES.decode("utf-8"))
    assert "2nd April 1996" in pages[0]
    pages[0] = pages[0].replace("2nd April 1996", "2nd Ap ril 1996")
    _extract(ctx, import_id, pages)
    body = ctx.client.get(f"{_BASE}/{import_id}").json()
    assert body["status"] == "ready"
    evidence = body["report"]["evidence"]
    assert evidence["failures"] == []
    assert evidence["matches"] == [
        {"key": "dob-window", "page_start": 1, "page_end": 1, "match": "whitespace_normalised"}]
    quote = next(r["evidence_quote"] for r in body["rules"] if r["key"] == "dob-window")
    assert "2nd April 1996" in quote


def test_a_cited_page_the_server_did_not_extract_fails_the_import(ctx):
    import_id = _stage(ctx).json()["import_id"]
    _extract(ctx, import_id, split_pages(TEXT_BYTES.decode("utf-8"))[:2])
    failures = ctx.client.get(f"{_BASE}/{import_id}").json()["report"]["evidence"]["failures"]
    assert {f["reason"] for f in failures} == {"page_not_extracted"}
    assert all(f["pages"] == [3] for f in failures)


# ── commit ──────────────────────────────────────────────────────────────────

def test_commit_only_from_ready(ctx):
    import_id = _stage(ctx).json()["import_id"]
    r = ctx.client.post(f"{_BASE}/{import_id}/commit", json={"supersede": False})
    assert r.status_code == 409 and r.json()["detail"]["code"] == "IMPORT_NOT_READY"
    assert ctx.sb.db["exam_cycle_stream_eligibility"] == []


def test_commit_writes_drafts_authored_by_the_caller(ctx):
    import_id = _ready(ctx)
    r = ctx.client.post(f"{_BASE}/{import_id}/commit", json={"supersede": False})
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "committed" and len(r.json()["commit"]["rules"]) == 10

    cycle_rules = ctx.sb.db["exam_cycle_stream_eligibility"]
    baseline = ctx.sb.db["exam_eligibility_rules"]
    assert len(cycle_rules) == 9 and len(baseline) == 1
    doc_id = ctx.sb.db["document_assets"][0]["id"]
    for rule in cycle_rules + baseline:
        assert rule["reviewer_status"] == "draft" and rule["created_by"] == "admin-1"
        assert rule["pack_import_id"] == import_id and rule["evidence_verified_at"]
        assert rule["evidence_quote"] and rule["source_document_id"] == doc_id
    streams = {s["stream_key"]: s for s in ctx.sb.db["exam_streams"]}
    assert streams["depr"]["is_active"] is False and streams["dsim"]["is_active"] is False
    assert streams["depr"]["metadata"]["provenance"] == "draft"
    assert {(l["stream_id"], l["availability"], l["vacancy_count"]) for l in ctx.sb.db["exam_cycle_streams"]} == {
        (GENERAL, "offered", 40), (streams["depr"]["id"], "offered", 10), (streams["dsim"]["id"], "offered", 10)}
    posts = next(r for r in cycle_rules if r["rule_type"] == "reserved_posts" and r["stream_id"] == streams["dsim"]["id"])
    assert posts["value_json"]["st"] == 0
    syl = ctx.sb.db["syllabus_documents"][0]
    assert syl["trust_status"] == "pending" and syl["document_type"] == "notification"
    assert ctx.sb.db["exam_cycles"][0]["reviewer_status"] == "draft"      # commit verifies nothing
    name, params = ctx.sb.rpc_calls[-1]
    assert name == "commit_eligibility_pack" and params["p_supersede"] is False
    assert params["p_actor_id"] == "admin-1"


def _verified_rules(ctx, import_id: str) -> tuple[dict, dict]:
    """A verified cycle rule with the pack's dob-window key and one the pack drops."""
    doc_id = next(i for i in ctx.sb.db["eligibility_pack_imports"] if i["id"] == import_id)["document_id"]
    same_key = {"id": "old-dob", "exam_cycle_id": CYCLE, "stream_id": None, "scope": "all",
                "rule_type": "dob_window", "reviewer_status": "verified", "created_by": "admin-9",
                "value_json": {"born_on_or_after": "1995-09-02", "born_on_or_before": "2004-09-01",
                               "age_as_on": "2025-09-01"}, "source_document_id": doc_id}
    dropped = {"id": "old-exp", "exam_cycle_id": CYCLE, "stream_id": None, "scope": "all",
               "rule_type": "experience_min_years", "value_num": 2, "reviewer_status": "verified",
               "created_by": "admin-9", "source_document_id": doc_id}
    ctx.sb.db["exam_cycle_stream_eligibility"].extend([same_key, dropped])
    return same_key, dropped


def test_commit_without_supersede_refuses_when_verified_rules_exist(ctx):
    import_id = _ready(ctx)
    _verified_rules(ctx, import_id)
    r = ctx.client.post(f"{_BASE}/{import_id}/commit", json={"supersede": False})
    assert r.status_code == 409
    detail = r.json()["detail"]
    assert detail["code"] == "VERIFIED_RULES_EXIST"
    assert {(x["id"], x["action"]) for x in detail["rules"]} == {("old-dob", "replaced"), ("old-exp", "archived")}
    assert len(ctx.sb.db["exam_cycle_stream_eligibility"]) == 2          # nothing written
    assert ctx.sb.db["eligibility_pack_imports"][0]["status"] == "ready"
    assert not [c for c in ctx.sb.rpc_calls if c[0] == "commit_eligibility_pack"]


def test_commit_with_supersede_replaces_and_archives_with_audit(ctx):
    import_id = _ready(ctx)
    same_key, dropped = _verified_rules(ctx, import_id)
    r = ctx.client.post(f"{_BASE}/{import_id}/commit", json={"supersede": True})
    assert r.status_code == 200, r.text
    assert {(s["id"], s["action"]) for s in r.json()["commit"]["superseded"]} == {
        ("old-dob", "replaced"), ("old-exp", "archived")}
    assert same_key["reviewer_status"] == "draft" and same_key["pack_import_id"] == import_id
    assert same_key["value_json"]["age_as_on"] == "2026-04-01" and same_key["created_by"] == "admin-1"
    assert dropped["reviewer_status"] == "archived"
    assert len(ctx.sb.db["exam_cycle_stream_eligibility"]) == 10          # 9 pack rules + the archived one
    replaced = _audits(ctx, "eligibility_pack.replace_rule")
    assert len(replaced) == 1 and replaced[0]["old_value"]["value_json"]["age_as_on"] == "2025-09-01"
    assert not [r for r in ctx.sb.db["exam_cycle_stream_eligibility"] if r["reviewer_status"] == "verified"]


def test_a_verified_baseline_rule_with_a_pack_key_is_superseded_too(ctx):
    import_id = _ready(ctx)
    ctx.sb.db["exam_eligibility_rules"].extend([
        {"id": "old-edu", "exam_id": EXAM, "stream_id": GENERAL, "scope": "all",
         "rule_type": "education_min_level", "value_text": "post_graduate", "reviewer_status": "verified"},
        {"id": "other", "exam_id": EXAM, "stream_id": None, "scope": "all", "rule_type": "nationality",
         "value_text": "indian", "reviewer_status": "verified"}])
    r = ctx.client.post(f"{_BASE}/{import_id}/commit", json={"supersede": False})
    assert [x["id"] for x in r.json()["detail"]["rules"]] == ["old-edu"]
    assert ctx.client.post(f"{_BASE}/{import_id}/commit", json={"supersede": True}).status_code == 200
    rules = {r["id"]: r for r in ctx.sb.db["exam_eligibility_rules"]}
    assert rules["old-edu"]["value_text"] == "graduate" and rules["old-edu"]["reviewer_status"] == "draft"
    assert rules["other"]["reviewer_status"] == "verified"                # a baseline key the pack does not touch


# ── review ──────────────────────────────────────────────────────────────────

def _review(ctx, import_id: str, mode: str, reason: str = REASON):
    return ctx.client.post(f"{_BASE}/{import_id}/review",
                           json={"status": "verified", "reason": reason, "mode": mode})


def test_single_operator_is_refused_while_the_flag_is_off(ctx):
    import_id = _committed(ctx)
    r = _review(ctx, import_id, "single_operator")
    assert r.status_code == 403 and r.json()["detail"]["code"] == "SINGLE_OPERATOR_REVIEW_DISABLED"
    assert not [c for c in ctx.sb.rpc_calls if c[0].startswith("review_")]
    assert ctx.sb.db["syllabus_documents"][0]["trust_status"] == "pending"


def test_single_operator_verifies_the_fixture_pack_end_to_end(ctx):
    import_id = _committed(ctx)
    ctx.flag = True
    r = _review(ctx, import_id, "single_operator")
    assert r.status_code == 200, r.text
    review = r.json()["review"]
    assert review["ok"] is True and review["mode"] == "single_operator"
    assert [s["step"] for s in review["steps"]][:4] == ["syllabus_document", "cycle", "stream", "stream"]
    assert len(review["steps"]) == 14 and all(s["ok"] for s in review["steps"])

    assert ctx.sb.db["syllabus_documents"][0]["trust_status"] == "verified"
    assert ctx.sb.db["exam_cycles"][0]["reviewer_status"] == "verified"
    assert all(s["is_active"] for s in ctx.sb.db["exam_streams"])
    rules = ctx.sb.db["exam_cycle_stream_eligibility"] + ctx.sb.db["exam_eligibility_rules"]
    assert len(rules) == 10 and all(r["reviewer_status"] == "verified" and r["verified_by"] == "admin-1"
                                    for r in rules)
    reviews = [c for c in ctx.sb.rpc_calls if c[0].startswith("review_")]
    assert [c[0] for c in reviews][:3] == ["review_syllabus_document", "review_exam_cycle", "review_exam_cycle"]
    assert all(c[1]["p_review_mode"] == "single_operator" and c[1]["p_actor_id"] == "admin-1" for c in reviews)
    assert [(c[1]["p_expected_status"], c[1]["p_target_status"]) for c in reviews[1:3]] == [
        ("draft", "reviewed"), ("reviewed", "verified")]
    audit = _audits(ctx, "eligibility_pack.review")[0]
    assert audit["new_value"]["mode"] == "single_operator" and audit["new_value"]["ok"] is True

    body = ctx.client.get(f"{_BASE}/{import_id}").json()
    assert all(r["reviewer_status"] == "verified" and r["rule_id"] for r in body["rules"])
    assert body["report"]["reviews"][-1]["mode"] == "single_operator"
    assert body["single_operator_enabled"] is True


def test_single_operator_needs_a_twenty_character_reason(ctx):
    import_id = _committed(ctx)
    ctx.flag = True
    r = _review(ctx, import_id, "single_operator", reason="checked all")
    assert r.status_code == 422 and r.json()["detail"]["error"] == "invalid_reason"


def test_two_person_review_by_the_author_stops_at_the_first_step(ctx):
    import_id = _committed(ctx)
    r = _review(ctx, import_id, "two_person")
    assert r.status_code == 200
    review = r.json()["review"]
    assert review["ok"] is False and len(review["steps"]) == 1
    assert review["steps"][0]["step"] == "syllabus_document"
    assert "reviewer_is_uploader" in review["steps"][0]["error"]
    assert ctx.sb.db["syllabus_documents"][0]["trust_status"] == "pending"
    assert all(r["reviewer_status"] == "draft" for r in ctx.sb.db["exam_cycle_stream_eligibility"])


def test_two_person_review_by_a_second_admin_verifies_everything(ctx):
    import_id = _committed(ctx)
    ctx.user = SECOND
    review = _review(ctx, import_id, "two_person").json()["review"]
    assert review["ok"] is True, review
    rules = ctx.sb.db["exam_cycle_stream_eligibility"] + ctx.sb.db["exam_eligibility_rules"]
    assert all(r["reviewer_status"] == "verified" and r["verified_by"] == "admin-2" for r in rules)
    assert all(c[1]["p_review_mode"] == "two_person" for c in ctx.sb.rpc_calls if c[0].startswith("review_"))


def test_review_stops_at_the_first_refusal_and_keeps_what_it_verified(ctx):
    import_id = _committed(ctx)
    ctx.flag = True
    # One rule lost its evidence stamp (an edit after the import).
    broken = next(r for r in ctx.sb.db["exam_cycle_stream_eligibility"] if r["rule_type"] == "marks_policy")
    broken["evidence_verified_at"] = None
    review = _review(ctx, import_id, "single_operator").json()["review"]
    assert review["ok"] is False
    failed = review["steps"][-1]
    assert failed["step"] == "rule:marks-policy" and "single_operator_not_allowed" in failed["error"]
    assert ctx.sb.db["syllabus_documents"][0]["trust_status"] == "verified"
    assert ctx.sb.db["exam_cycles"][0]["reviewer_status"] == "verified"
    statuses = [r["reviewer_status"] for r in ctx.sb.db["exam_cycle_stream_eligibility"]]
    assert statuses.count("verified") == 4 and statuses.count("draft") == 5
    # A second run picks up where the first stopped once the cause is gone.
    broken["evidence_verified_at"] = "2026-12-04T00:00:00+00:00"
    assert _review(ctx, import_id, "single_operator").json()["review"]["ok"] is True


def test_review_needs_a_committed_import(ctx):
    import_id = _ready(ctx)
    r = _review(ctx, import_id, "two_person")
    assert r.status_code == 409 and r.json()["detail"]["code"] == "IMPORT_NOT_COMMITTED"


def test_reject_archives_a_draft_and_demotes_a_verified_rule(ctx):
    import_id = _committed(ctx)
    rule = next(r for r in ctx.sb.db["exam_cycle_stream_eligibility"] if r["rule_type"] == "attempts_max")
    r = ctx.client.post(f"{_BASE}/{import_id}/rules/{rule['id']}/reject",
                        json={"reason": "The clause counts Phase-I only."})
    assert r.status_code == 200, r.text
    assert r.json()["reviewer_status"] == "archived" and rule["reviewer_status"] == "archived"
    assert _audits(ctx, "eligibility_pack.reject_rule")[0]["new_value"]["key"] == "attempts-general"

    ctx.flag = True
    review = _review(ctx, import_id, "single_operator").json()["review"]
    assert review["ok"] is True
    assert next(s for s in review["steps"] if s["step"] == "rule:attempts-general")["result"] == "skipped_rejected"
    assert rule["reviewer_status"] == "archived"

    verified = next(r for r in ctx.sb.db["exam_cycle_stream_eligibility"] if r["rule_type"] == "dob_window")
    r = ctx.client.post(f"{_BASE}/{import_id}/rules/{verified['id']}/reject",
                        json={"reason": "Window needs a second look."})
    assert r.json()["from_status"] == "verified" and verified["reviewer_status"] == "draft"
    r = ctx.client.post(f"{_BASE}/{import_id}/rules/{rule['id']}/reject", json={"reason": "Again, please."})
    assert r.status_code == 409 and r.json()["detail"]["code"] == "RULE_ALREADY_REJECTED"
    other = "7a7a7a7a-0000-4000-8000-000000000001"
    r = ctx.client.post(f"{_BASE}/{import_id}/rules/{other}/reject", json={"reason": "Not in this import."})
    assert r.status_code == 404


def test_list_shows_imports_newest_first(ctx):
    import_id = _committed(ctx)
    body = ctx.client.get(_BASE).json()
    assert body["single_operator_enabled"] is False
    assert [(i["import_id"], i["status"], i["exam_slug"], i["rule_count"], i["cycle_name"])
            for i in body["items"]] == [(import_id, "committed", "rbi-grade-b", 10, "RBI Grade B 2026")]
    assert "pack" not in body["items"][0]


def test_stage_refuses_uploaded_sources_without_the_server_text(ctx):
    # ELIG-PACK-2: an uploaded manifest is never paired with a server text from disk.
    files = {"pack": ("pack.json", PACK_BYTES, "application/json"),
             "pdf": ("rbi-grade-b-2026.pdf", FAKE_PDF, "application/pdf"),
             "manifest": ("m.json", MANIFEST_BYTES, "application/json"),
             "source_text": ("t.txt", TEXT_BYTES, "text/plain")}
    r = ctx.client.post(f"{_BASE}/stage", files=files)
    assert r.status_code == 422, r.text
    detail = r.json()["detail"]
    assert detail["error"] == "pack_lint_failed"
    assert [e["code"] for e in detail["report"]["errors"]] == ["server_text_missing"]
    assert not ctx.sb.db["eligibility_pack_imports"]


# ── resumable server extraction (ELIG-EXTRACT-1) ────────────────────────────

class _Clock:
    now = 1000.0

    def __call__(self) -> float:
        return self.now


class _Page:
    def __init__(self, text: str, clock: _Clock, cost: float):
        self.text, self.clock, self.cost = text, clock, cost

    def extract_text(self) -> str:
        self.clock.now += self.cost
        return self.text


@pytest.fixture
def extraction(ctx, monkeypatch):
    """The real extractor against a fake PDF whose pages are the fixture's
    server text: ``extraction.cost`` seconds per page on a patched clock."""
    clock = _Clock()
    state = SimpleNamespace(cost=31.0, broken=False)
    pages = split_pages(SERVER_TEXT_BYTES.decode("utf-8"))

    def open_pages(_raw):
        if state.broken:
            return None                         # pypdf cannot open it -> fallback parser
        return [_Page(text, clock, state.cost) for text in pages]

    def broken_parser(_raw):
        raise ValueError("broken xref table")

    monkeypatch.setattr(text_extract, "run_text_extract_job", _REAL_RUN)
    monkeypatch.setattr(text_extract, "_monotonic", clock)
    monkeypatch.setattr(text_extract, "_open_pdf_pages", open_pages)
    monkeypatch.setattr(text_extract, "parse_pdf_pages", broken_parser)
    state.pages = pages
    return state


_REAL_RUN = text_extract.run_text_extract_job


def _job(ctx) -> dict:
    (job,) = ctx.sb.db["document_processing_jobs"]
    return job


def test_status_reads_advance_a_long_extraction_to_ready(ctx, extraction):
    assert len(extraction.pages) == 3
    staged = _stage(ctx).json()               # the upload's inline run stores page 1
    import_id = staged["import_id"]
    assert staged["status"] == "awaiting_extraction"
    assert _job(ctx)["status"] == "queued" and _job(ctx)["metrics"]["next_page"] == 2

    first = ctx.client.get(f"{_BASE}/{import_id}").json()
    assert first["status"] == "awaiting_extraction"
    assert first["report"]["extraction"]["progress"] == {"pages_stored": 2, "page_count": 3}
    assert first["report"]["extraction"]["document_status"] == "processing"

    second = ctx.client.get(f"{_BASE}/{import_id}").json()
    assert second["status"] == "ready", second["report"]
    assert second["report"]["extraction"]["progress"] == {"pages_stored": 3, "page_count": 3}
    assert second["report"]["evidence"]["ok"] is True
    stored = sorted(ctx.sb.db["document_pages"], key=lambda p: p["page_number"])
    assert [p["text_content"] for p in stored] == extraction.pages   # the server text, unchanged
    assert _job(ctx)["status"] == "succeeded"


def test_a_parse_error_fails_the_import_and_retry_requeues_it(ctx, extraction):
    extraction.broken = True
    import_id = _stage(ctx).json()["import_id"]
    failed_job = dict(_job(ctx))
    assert failed_job["status"] == "failed" and failed_job["error_code"] == "parser_crash"

    body = ctx.client.get(f"{_BASE}/{import_id}").json()
    assert body["status"] == "failed"
    assert body["report"]["failures"] == [{"reason": "extraction_failed", "error_code": "parser_crash",
                                           "error_message": "broken xref table"}]
    assert "evidence" not in body["report"]
    r = ctx.client.post(f"{_BASE}/{import_id}/commit", json={"supersede": False})
    assert r.status_code == 409

    extraction.broken, extraction.cost = False, 1.0
    retried = ctx.client.post(f"{_BASE}/{import_id}/retry-extraction")
    assert retried.status_code == 200, retried.text
    body = retried.json()
    assert body["status"] == "ready" and "failures" not in body["report"]
    assert _job(ctx)["id"] == failed_job["id"] and _job(ctx)["status"] == "succeeded"
    (audit,) = _audits(ctx, "eligibility_pack.retry_extraction")
    assert audit["old_value"] == {"status": "failed"} and audit["new_value"]["requeued"] is True


def test_a_timeout_before_any_page_is_a_stall_not_a_failure(ctx, extraction, monkeypatch):
    real_download = text_extract._download_object

    def slow_download(*args):
        text_extract._monotonic.now += 31
        return real_download(*args)

    monkeypatch.setattr(text_extract, "_download_object", slow_download)
    import_id = _stage(ctx).json()["import_id"]
    assert _job(ctx)["error_code"] == "extract_timeout"
    assert _job(ctx)["metrics"]["likely_needs_ocr"] is False

    body = ctx.client.get(f"{_BASE}/{import_id}").json()
    assert body["status"] == "awaiting_extraction"            # reported, not failed
    assert body["report"]["extraction"]["job"]["error_code"] == "extract_timeout"
    assert body["report"]["extraction"]["progress"] == {"pages_stored": 0, "page_count": 3}

    monkeypatch.setattr(text_extract, "_download_object", real_download)
    extraction.cost = 1.0
    retried = ctx.client.post(f"{_BASE}/{import_id}/retry-extraction").json()
    assert retried["status"] == "ready"


def test_retry_refuses_an_import_that_failed_on_evidence(ctx):
    import_id = _stage(ctx).json()["import_id"]
    _extract(ctx, import_id, split_pages(TEXT_BYTES.decode("utf-8"))[:2])
    assert ctx.client.get(f"{_BASE}/{import_id}").json()["status"] == "failed"
    r = ctx.client.post(f"{_BASE}/{import_id}/retry-extraction")
    assert r.status_code == 409 and r.json()["detail"]["code"] == "IMPORT_NOT_RETRYABLE"
    ctx.user = {"id": "u-1", "role": "user", "permissions": []}
    assert ctx.client.post(f"{_BASE}/{import_id}/retry-extraction").status_code == 403
