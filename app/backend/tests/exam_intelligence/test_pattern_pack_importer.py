"""PATTERN-DATA-1 — pattern pack routes: stage, evidence check, commit, review.

Against the in-memory ``PatternPackSB``. The SQL of ``commit_pattern_pack``
(deletion rule, replace-by-label, orphan block, mapping rows, backfill) is in
``test_pattern_data_1_migration_integration.py``.

The world has a coverage-referenced live section (S_REF, "Quantitative
Aptitude") that the fixture pack does not list: the fixture pack is therefore
BLOCKED (FIX1 F6), and ``REPLACE_PACK`` — the same pack naming S_REF's label
in ``replaces_section_label`` — is the one that commits.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import admin_exam_intel_documents as docs_api
from app.api.admin_exam_intelligence import ADMIN_PERM
from app.core.auth import get_current_user
from app.exam_eligibility.packs.text import split_pages
from app.exam_intelligence.pattern_packs import importer
from app.exam_intelligence.pattern_packs import routes as packs_api
from tests.exam_intelligence._pattern_pack_stub import PatternPackSB

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "pattern_packs"
PACK_BYTES = (FIXTURES / "synthetic-pattern-2026.json").read_bytes()
MANIFEST_BYTES = (FIXTURES / "synthetic-pattern-2026.manifest.json").read_bytes()
TEXT_BYTES = (FIXTURES / "synthetic-pattern-2026.txt").read_bytes()
SERVER_TEXT_BYTES = (FIXTURES / "synthetic-pattern-2026.server.txt").read_bytes()
# No PDF is committed: these are the bytes the synthetic manifest hashes.
FAKE_PDF = b"%PDF-1.4 PATTERN-DATA-1 SYNTHETIC pattern pack fixture (not a real PDF)\n"

EXAM = "11111111-1111-4111-8111-1111111111f1"
OTHER_EXAM = "11111111-1111-4111-8111-1111111111f2"
CYCLE = "c1c1c1c1-0000-4000-8000-0000000000f1"
PH1 = "a1a1a1a1-0000-4000-8000-0000000000f1"
PH2 = "a1a1a1a1-0000-4000-8000-0000000000f2"
R = "a0000000-0000-4000-8000-0000000000b1"
Q = "a0000000-0000-4000-8000-0000000000b2"
D = "a0000000-0000-4000-8000-0000000000b3"
E = "a0000000-0000-4000-8000-0000000000b4"
S_KEEP, S_REF, S_OLD, S_ELEC = "5ec00000-0000-4000-8000-000000000001", "5ec00000-0000-4000-8000-000000000002", \
    "5ec00000-0000-4000-8000-000000000003", "5ec00000-0000-4000-8000-000000000004"
ADMIN = {"id": "admin-1", "email": "one@example.invalid", "role": "admin", "permissions": [ADMIN_PERM]}
REASON = "Checked every section against the synthetic notification."
_BASE = "/api/admin/exam-intelligence/pattern-packs"
_APP_ROOT = Path(__file__).resolve().parents[2] / "app"
_IMPORTER = _APP_ROOT / "exam_intelligence" / "pattern_packs" / "importer.py"


def _mcq(n: int, subject: str, *, exam: str = EXAM, status: str = "published", qtype: str = "mcq") -> list[dict]:
    return [{"id": f"mq-{subject[-2:]}-{exam[-2:]}-{status}-{qtype}-{k}", "exam_id": exam, "subject_id": subject,
             "reviewer_status": status, "question_type": qtype} for k in range(n)]


def _world() -> dict:
    def section(sid, subject, label, **kw):
        return {"id": sid, "exam_phase_id": PH1, "subject_id": subject, "section_label": label,
                "stream_id": None, "selection_kind": "compulsory", "question_count": 10, "marks": 10,
                "duration_mins": None, "negative_marking": "1/4", "sort_order": 9, "metadata": {"legacy": True},
                **kw}
    return {
        "exams": [{"id": EXAM, "slug": "synthetic-pattern", "name": "Synthetic Pattern"}],
        "exam_cycles": [{"id": CYCLE, "exam_id": EXAM, "cycle_name": "Synthetic Pattern 2026", "year": 2026,
                         "status": "open"}],
        "exam_phases": [
            {"id": PH1, "exam_id": EXAM, "exam_cycle_id": CYCLE, "phase_slug": "phase-i", "phase_name": "Phase I",
             "stream_id": None, "negative_marking": None},
            {"id": PH2, "exam_id": EXAM, "exam_cycle_id": CYCLE, "phase_slug": "phase-ii",
             "phase_name": "Phase II", "stream_id": None, "negative_marking": None}],
        "subjects": [{"id": R, "slug": "reasoning", "name": "Reasoning"},
                     {"id": Q, "slug": "quantitative-aptitude", "name": "Quantitative Aptitude"},
                     {"id": D, "slug": "data-interpretation", "name": "Data Interpretation"},
                     {"id": E, "slug": "essay", "name": "Essay"}],
        "exam_phase_sections": [
            section(S_KEEP, R, "Reasoning"),
            section(S_REF, Q, "Quantitative Aptitude"),
            section(S_OLD, R, "Obsolete Test"),
            section(S_ELEC, E, "Optional Paper", selection_kind="elective"),
        ],
        "exam_phase_section_subjects": [],
        "exam_topic_coverage": [{"id": "cov-1", "exam_id": EXAM, "section_id": S_REF}],
        "pyq_questions": [], "pyq_stimuli": [],
        "mock_question_bank": (_mcq(3, R) + _mcq(2, Q) + _mcq(1, D) + _mcq(4, R, status="draft")
                               + _mcq(5, R, exam=OTHER_EXAM) + _mcq(6, Q, qtype="descriptive")),
        "document_assets": [], "document_pages": [], "document_processing_jobs": [],
        "pattern_pack_imports": [], "admin_audit_logs": [],
    }


@pytest.fixture
def ctx(monkeypatch):
    sb = PatternPackSB(_world())
    state = SimpleNamespace(sb=sb, user=ADMIN)
    monkeypatch.setattr(packs_api, "get_supabase_admin", lambda: sb)
    monkeypatch.setattr(docs_api, "get_supabase_admin", lambda: sb)
    app = FastAPI()
    app.include_router(packs_api.router, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: state.user
    state.client = TestClient(app, raise_server_exceptions=False)
    return state


def _stage(ctx, pack: bytes = PACK_BYTES, pdf: bytes = FAKE_PDF):
    files = {"pack": ("pack.json", pack, "application/json"),
             "pdf": ("synthetic-pattern-2026.pdf", pdf, "application/pdf"),
             "manifest": ("m.json", MANIFEST_BYTES, "application/json"),
             "source_text": ("t.txt", TEXT_BYTES, "text/plain"),
             "server_text": ("s.txt", SERVER_TEXT_BYTES, "text/plain")}
    return ctx.client.post(f"{_BASE}/stage", files=files)


def _imp(ctx, import_id: str) -> dict:
    return next(i for i in ctx.sb.db["pattern_pack_imports"] if i["id"] == import_id)


def _extract(ctx, import_id: str, pages: list[str] | None = None) -> None:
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


def _variant(edit) -> bytes:
    pack = json.loads(PACK_BYTES)
    edit(pack)
    return json.dumps(pack).encode()


#: The fixture pack with its Quant + DI section replacing the live, referenced
#: "Quantitative Aptitude" section in place.
REPLACE_PACK = _variant(lambda p: p["phases"][0]["sections"][1].update(
    replaces_section_label="Quantitative Aptitude"))


def _commits(ctx) -> list[dict]:
    return [params for name, params in ctx.sb.rpc_calls if name == "commit_pattern_pack"]


def _section(ctx, sid):
    return next((s for s in ctx.sb.db["exam_phase_sections"] if s["id"] == sid), None)


# ── stage ───────────────────────────────────────────────────────────────────

def test_stage_registers_the_pdf_and_reports_the_live_plan(ctx):
    r = _stage(ctx)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "awaiting_extraction" and body["existing"] is False
    (doc,) = ctx.sb.db["document_assets"]
    assert doc["source_kind"] == "official_archive" and doc["document_kind"] == "notification"
    plan = body["report"]["plan"]["phases"]
    p1 = plan[0]
    assert p1["exam_phase_id"] == PH1 and p1["phase_name"] == "Phase I"
    reasoning, quant = p1["sections"]
    assert reasoning["action"] == "update" and reasoning["section_id"] == S_KEEP
    assert reasoning["negative_marking"] == "-0.6667"
    assert reasoning["live_pool_size"] == 3            # published MCQ, this exam, subject R
    assert quant["action"] == "insert"
    assert [(s["name"], s["primary"]) for s in quant["subjects"]] == [
        ("Quantitative Aptitude", True), ("Data Interpretation", False)]
    assert quant["live_pool_size"] == 3                # Q 2 + D 1; drafts, other exams, descriptive excluded
    assert [s["section_id"] for s in p1["sections_to_delete"]] == [S_OLD]
    assert [(s["section_id"], s["referenced_by"]) for s in p1["orphan_referenced"]] == [
        (S_REF, ["exam_topic_coverage"])]
    assert [s["section_id"] for s in p1["orphan_elective"]] == [S_ELEC]
    # The referenced orphan is reported as blocking before any commit.
    assert [(b["code"], b["section_id"]) for b in p1["blocking"]] == [("orphan_referenced", S_REF)]
    assert plan[1]["blocking"] == []
    essay = plan[1]["sections"][0]
    assert essay["negative_marking"] is None and essay["live_pool_size"] is None
    # Nothing outside the import, the document and the audit was written.
    assert _section(ctx, S_OLD) is not None and ctx.sb.db["exam_phase_section_subjects"] == []
    assert [a["action"] for a in ctx.sb.db["admin_audit_logs"]][-1] == "pattern_pack.stage"


def test_replace_reports_the_live_section_it_updates_in_place(ctx):
    r = _stage(ctx, REPLACE_PACK)
    assert r.status_code == 200, r.text
    p1 = r.json()["report"]["plan"]["phases"][0]
    quant = p1["sections"][1]
    assert (quant["action"], quant["section_id"], quant["replaces_section_label"]) == (
        "replace", S_REF, "Quantitative Aptitude")
    assert p1["orphan_referenced"] == [] and p1["blocking"] == []
    assert [s["section_id"] for s in p1["sections_to_delete"]] == [S_OLD]


def test_a_missing_or_ambiguous_replace_target_is_reported_as_blocking(ctx):
    r = _stage(ctx, _variant(lambda p: p["phases"][0]["sections"][1].update(replaces_section_label="Nope")))
    blocking = r.json()["report"]["plan"]["phases"][0]["blocking"]
    assert {b["code"] for b in blocking} == {"replace_target_missing", "orphan_referenced"}
    ctx.sb.db["exam_phase_sections"].append({**_section(ctx, S_OLD), "id": "5ec00000-0000-4000-8000-0000000000aa",
                                             "subject_id": Q})
    r = _stage(ctx, _variant(lambda p: p["phases"][0]["sections"][1].update(replaces_section_label="Obsolete Test")))
    blocking = r.json()["report"]["plan"]["phases"][0]["blocking"]
    assert "replace_target_ambiguous" in {b["code"] for b in blocking}


# ── live pool (F7: the selector's base pool) ───────────────────────────────

def test_the_live_pool_counts_authored_exam_less_rows_of_a_mapped_subject(ctx):
    # Q (quantitative-aptitude) is body-agnostic and a section subject of this
    # exam, so an authored exam_id-NULL row on a Q topic is in the selector's
    # base pool — and so in the check's pool size.
    ctx.sb.db["topics"] = [{"id": "t-q", "subject_id": Q, "metadata": {}}]
    ctx.sb.db["mock_question_bank"].append({
        "id": "mq-authored-1", "exam_id": None, "subject_id": Q, "topic_id": "t-q", "microtopic_id": None,
        "reviewer_status": "published", "question_type": "mcq", "source_kind": "authored",
        "source_type": "authored", "pyq_question_id": None, "metadata": {}})
    quant = _stage(ctx).json()["report"]["plan"]["phases"][0]["sections"][1]
    assert quant["live_pool_size"] == 4                # Q 2 + D 1 + the authored Q row


def _tiered_quant_rows(ctx, monkeypatch, exam_tier: str) -> None:
    """The synthetic exam gets ``exam_tier``; Q gets 1 officer and 60
    foundation authored rows on an unkeyed topic (TIER-1)."""
    from app.exam_intelligence import authored_scope

    monkeypatch.setitem(authored_scope.EXAM_TIERS, "synthetic-pattern", exam_tier)
    ctx.sb.db["topics"] = [{"id": "t-q", "subject_id": Q, "metadata": {}}]
    for tier, n in (("officer", 1), ("foundation", 60)):
        for k in range(n):
            row = _authored_row(f"mq-{tier}-{k:02d}", Q, "t-q")
            row["metadata"] = {"exam_tier": tier}
            ctx.sb.db["mock_question_bank"].append(row)


def test_an_officer_exam_check_reports_the_foundation_fallback(ctx, monkeypatch):
    _tiered_quant_rows(ctx, monkeypatch, "officer")
    reasoning, quant = _stage(ctx).json()["report"]["plan"]["phases"][0]["sections"]
    # Q 2 + D 1 + 1 officer row; 60 foundation rows fill the 50-question section.
    assert (quant["live_pool_same_tier"], quant["live_pool_other_tier"]) == (4, 60)
    assert quant["live_pool_size"] == 50 and quant["question_count"] == 50
    assert (reasoning["live_pool_same_tier"], reasoning["live_pool_other_tier"], reasoning["live_pool_size"]) == (3, 0, 3)


def test_a_foundation_exam_check_never_counts_officer_rows(ctx, monkeypatch):
    _tiered_quant_rows(ctx, monkeypatch, "foundation")
    quant = _stage(ctx).json()["report"]["plan"]["phases"][0]["sections"][1]
    assert quant["live_pool_size"] == 63               # Q 2 + D 1 + 60 foundation; the officer row is out
    assert "live_pool_same_tier" not in quant and "live_pool_other_tier" not in quant


@pytest.mark.parametrize("failure", ["raise", "none"])
def test_a_failed_pool_read_fails_the_check_and_is_never_reported_as_zero(ctx, monkeypatch, failure):
    from app.study_os import mock_blueprint_selection

    def broken(*_a, **_k):
        if failure == "raise":
            raise RuntimeError("statement timeout")
        return None
    monkeypatch.setattr(mock_blueprint_selection, "_exam_base_pool", broken)
    r = _stage(ctx)
    assert r.status_code == 503 and r.json()["detail"]["error"] == "pool_unavailable"
    assert ctx.sb.db["pattern_pack_imports"] == []


# ── authored rows (FIX2): mapped subjects, never a silent empty pool ───────

G = "a0000000-0000-4000-8000-0000000000b5"           # english-language: body-agnostic
AUTHORED_G = "mq-authored-english"
_POOL_ARGS = dict(selectable_statuses=["published"], verified_status="verified",
                  min_per_section=1, min_locked_coverage=1)


def _authored_row(row_id: str, subject: str, topic: str) -> dict:
    return {"id": row_id, "exam_id": None, "subject_id": subject, "topic_id": topic, "microtopic_id": None,
            "reviewer_status": "published", "question_type": "mcq", "source_kind": "authored",
            "source_type": "authored", "pyq_question_id": None, "metadata": {}, "difficulty": "medium",
            "is_current": False, "is_current_based": False, "valid_until": None}


def _secondary_english(ctx) -> None:
    """English is ONLY a secondary mapping of the live Reasoning section (no
    live section has it as its primary subject), with one authored exam_id-NULL
    row on an unkeyed English topic."""
    ctx.sb.db["subjects"].append({"id": G, "slug": "english-language", "name": "English Language"})
    ctx.sb.db["exam_phase_section_subjects"] = [
        {"section_id": S_KEEP, "subject_id": R, "is_primary": True},
        {"section_id": S_KEEP, "subject_id": G, "is_primary": False}]
    ctx.sb.db["topics"] = [{"id": "t-g", "subject_id": G, "metadata": {}}]
    ctx.sb.db["mock_question_bank"].append(_authored_row(AUTHORED_G, G, "t-g"))


def test_an_authored_row_of_a_secondary_mapped_subject_is_in_every_pool(ctx):
    from app.exam_intelligence.diagnostics import selectable_mcq_depth
    from app.study_os.mock_blueprint_selection import _exam_base_pool

    _secondary_english(ctx)
    pool = _exam_base_pool(ctx.sb, exam_id=EXAM, selectable_statuses=["published"], now_iso=importer._now())
    depth = selectable_mcq_depth(ctx.sb, EXAM, ["published"])
    # The pack maps English as a secondary subject of Reasoning, as live does.
    pack = _variant(lambda p: p["phases"][0]["sections"][0]["subjects"].append({"subject_slug": "english-language"}))
    reasoning = _stage(ctx, pack).json()["report"]["plan"]["phases"][0]["sections"][0]

    assert AUTHORED_G in {r["id"] for r in pool}                                       # selection
    assert sum(g["count"] for g in depth["base_depth"] if g["subject_id"] == G) == 1   # readiness depth
    assert reasoning["live_pool_size"] == 4                                            # check: R 3 + English 1


def test_without_the_secondary_mapping_the_authored_row_is_in_no_pool(ctx):
    from app.study_os.mock_blueprint_selection import _exam_base_pool

    _secondary_english(ctx)
    ctx.sb.db["exam_phase_section_subjects"] = []
    pool = _exam_base_pool(ctx.sb, exam_id=EXAM, selectable_statuses=["published"], now_iso=importer._now())
    assert AUTHORED_G not in {r["id"] for r in pool}


def _authored_read_down(monkeypatch) -> list:
    from app.exam_intelligence import diagnostics

    calls = []

    def broken(_query):
        calls.append(1)
        raise RuntimeError("canceling statement due to statement timeout")
    monkeypatch.setattr(diagnostics, "apply_authored_filters", broken)
    return calls


def test_a_failed_authored_read_raises_in_selection_and_readiness_and_fails_the_check(ctx, monkeypatch):
    from app.core.errors import DatabaseError
    from app.exam_intelligence.diagnostics import assemble_mock_readiness_report
    from app.study_os.mock_blueprint_selection import build_blueprint_with_selection

    calls = _authored_read_down(monkeypatch)   # this exam has a body-agnostic (Quant) section
    with pytest.raises(DatabaseError):
        build_blueprint_with_selection(ctx.sb, exam_id=EXAM, exam_phase_id=PH1, user_id="u", **_POOL_ARGS)
    with pytest.raises(DatabaseError):
        assemble_mock_readiness_report(ctx.sb, exam_id=EXAM, exam_phase_id=PH1, **_POOL_ARGS)
    r = _stage(ctx)
    assert r.status_code == 503 and r.json()["detail"]["error"] == "pool_unavailable"
    assert ctx.sb.db["pattern_pack_imports"] == [] and calls


def test_an_exam_with_no_key_and_no_body_agnostic_section_still_reads_no_authored_rows(ctx, monkeypatch):
    from app.exam_intelligence.diagnostics import authored_pool_rows

    calls = _authored_read_down(monkeypatch)
    ctx.sb.db["exams"].append({"id": OTHER_EXAM, "slug": "other-pattern", "name": "Other"})
    ctx.sb.db["exam_phases"].append({"id": "ph-other", "exam_id": OTHER_EXAM, "exam_cycle_id": CYCLE,
                                     "phase_slug": "phase-i", "phase_name": "Phase I", "stream_id": None})
    ctx.sb.db["exam_phase_sections"].append({**_section(ctx, S_KEEP), "id": "sec-other", "exam_phase_id": "ph-other"})
    assert authored_pool_rows(ctx.sb, exam_id=OTHER_EXAM, statuses=["published"]) == []
    assert calls == []                         # no read issued, so nothing to fail


@pytest.mark.parametrize("table", ["exams", "exam_phases", "exam_phase_sections", "exam_phase_section_subjects",
                                   "subjects", "topics"])
def test_every_scope_read_of_the_mock_pool_raises(ctx, table):
    from app.core.errors import DatabaseError
    from app.exam_intelligence.diagnostics import authored_pool_rows

    ctx.sb.db["topics"] = [{"id": "t-q", "subject_id": Q, "metadata": {}}]
    ctx.sb.db["mock_question_bank"].append(_authored_row("mq-authored-q", Q, "t-q"))
    assert [r["id"] for r in authored_pool_rows(ctx.sb, exam_id=EXAM, statuses=["published"])] == ["mq-authored-q"]
    real = ctx.sb.table

    def table_down(name):
        if name == table:
            raise RuntimeError(f"relation {name} is unavailable")
        return real(name)
    ctx.sb.table = table_down  # type: ignore[method-assign]
    with pytest.raises(DatabaseError):
        authored_pool_rows(ctx.sb, exam_id=EXAM, statuses=["published"])


def test_stage_same_pack_returns_the_existing_import(ctx):
    first = _stage(ctx).json()["import_id"]
    again = _stage(ctx).json()
    assert again["existing"] is True and again["import_id"] == first
    assert len(ctx.sb.db["pattern_pack_imports"]) == 1


def test_a_pack_for_other_phases_of_the_same_pdf_does_not_supersede(ctx):
    first = _stage(ctx).json()["import_id"]
    other = _variant(lambda p: (p["phases"].pop(0), p.update(evidence=[
        {**e, "field_path": e["field_path"].replace("phases.1.", "phases.0.")}
        for e in p["evidence"] if e["field_path"].startswith("phases.1.")])))
    r = _stage(ctx, other)
    assert r.status_code == 200, r.text
    assert _imp(ctx, first)["status"] == "awaiting_extraction"
    # The same phases with different bytes do supersede the uncommitted one.
    r = _stage(ctx, PACK_BYTES + b"\n")
    assert r.status_code == 200, r.text
    assert _imp(ctx, first)["status"] == "superseded"
    assert r.json()["report"]["superseded_imports"] == [first]


def test_stage_refuses_a_pdf_that_is_not_the_manifests(ctx):
    r = _stage(ctx, pdf=b"%PDF-1.4 something else")
    assert r.status_code == 422 and r.json()["detail"]["error"] == "pdf_mismatch"


def test_stage_refuses_a_phase_the_cycle_does_not_have(ctx):
    r = _stage(ctx, _variant(lambda p: p["phases"][1].update(phase_slug="phase-iii")))
    assert r.status_code == 422
    detail = r.json()["detail"]
    assert detail["error"] == "pack_lint_failed"
    assert [e["code"] for e in detail["report"]["errors"]] == ["unknown_phase_slug"]
    assert ctx.sb.db["pattern_pack_imports"] == [] and ctx.sb.db["document_assets"] == []


def test_stage_refuses_an_unresolved_subject(ctx):
    r = _stage(ctx, _variant(lambda p: p["phases"][0]["sections"][1]["subjects"][1].update(
        subject_slug="statistics")))
    assert r.status_code == 422
    assert r.json()["detail"] == {"error": "subject_not_resolved", "subjects": ["statistics"]}
    assert ctx.sb.db["pattern_pack_imports"] == []


def test_stage_refuses_an_unresolved_exam_or_cycle(ctx):
    ctx.sb.db["exam_cycles"].append({**ctx.sb.db["exam_cycles"][0], "id": "c2", "cycle_name": "Second 2026"})
    r = _stage(ctx)
    assert r.status_code == 422 and r.json()["detail"]["error"] == "cycle_not_resolved"
    ctx.sb.db["exams"] = []
    assert _stage(ctx).json()["detail"]["error"] == "exam_not_resolved"


def test_stage_refuses_non_json_and_schema_invalid_packs(ctx):
    assert _stage(ctx, b"{").json()["detail"]["error"] == "pack_not_json"
    r = _stage(ctx, _variant(lambda p: p.update(extra=1)))
    assert r.status_code == 422 and r.json()["detail"]["error"] == "pack_lint_failed"


# ── evidence check ──────────────────────────────────────────────────────────

def test_status_stays_awaiting_until_extraction_completes(ctx):
    import_id = _stage(ctx).json()["import_id"]
    ctx.sb.db["document_assets"][0]["status"] = "uploaded"
    body = ctx.client.get(f"{_BASE}/{import_id}").json()
    assert body["status"] == "awaiting_extraction"
    assert body["report"]["extraction"]["document_status"] == "uploaded"


def test_a_missing_quote_fails_with_the_entry(ctx):
    import_id = _stage(ctx).json()["import_id"]
    pages = split_pages(SERVER_TEXT_BYTES.decode("utf-8"))
    _extract(ctx, import_id, [pages[0].replace("Reasoning", "Logic"), pages[1]])
    body = ctx.client.get(f"{_BASE}/{import_id}").json()
    assert body["status"] == "failed"
    failures = body["report"]["evidence"]["failures"]
    assert {f["field_path"] for f in failures} == {"phases.0.sections.0.question_count",
                                                  "phases.0.sections.0.marks"}


def test_a_failed_extraction_fails_the_import_and_staging_again_retries_it(ctx):
    first = _stage(ctx).json()["import_id"]
    doc = next(d for d in ctx.sb.db["document_assets"] if d["id"] == _imp(ctx, first)["document_id"])
    doc["status"] = "failed"
    ctx.sb.db["document_processing_jobs"].append({
        "id": "job-1", "document_id": doc["id"], "job_type": "text_extract", "status": "failed",
        "error_code": "pdf_parse_error", "error_message": "could not parse the PDF",
        "created_at": "2999-01-01T00:00:00+00:00"})
    body = ctx.client.get(f"{_BASE}/{first}").json()
    assert body["status"] == "failed"                       # never left awaiting_extraction
    extraction = body["report"]["extraction"]
    assert (extraction["document_status"], extraction["failed"], extraction["error_code"]) == (
        "failed", True, "pdf_parse_error")

    again = _stage(ctx).json()
    assert again["existing"] is False and again["status"] == "awaiting_extraction"
    assert again["report"]["document"] == {"document_id": doc["id"], "reused": True, "extraction_requeued": True}
    assert doc["status"] == "processing"
    job = next(j for j in ctx.sb.db["document_processing_jobs"] if j["id"] == "job-1")
    assert job["status"] == "queued" and job["error_code"] is None    # the failed job itself, re-queued
    assert _imp(ctx, first)["status"] == "superseded"
    _extract(ctx, again["import_id"])
    assert ctx.client.get(f"{_BASE}/{again['import_id']}").json()["status"] == "ready"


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
    assert _commits(ctx) == []


def test_the_check_stores_the_plan_and_its_canonical_sha(ctx):
    import_id = _ready(ctx, REPLACE_PACK)
    imp = _imp(ctx, import_id)
    canonical = json.dumps(imp["plan"], sort_keys=True, separators=(",", ":")).encode("utf-8")
    assert imp["plan_sha256"] == importer._sha256(canonical) == importer.plan_sha256(imp["plan"])
    assert ctx.client.get(f"{_BASE}/{import_id}").json()["plan_sha256"] == imp["plan_sha256"]
    # Pool sizes live in the summary only: the commit's pool-less rebuild is the same plan.
    assert importer.build_plan(ctx.sb, imp, with_pool=False)[0] == imp["plan"]
    p1 = imp["plan"]["phases"][0]
    assert p1["delete_section_ids"] == [S_OLD]
    assert p1["sections"][1]["section_id"] == S_REF
    assert p1["sections"][1]["replaces_section_label"] == "Quantitative Aptitude"


def test_commit_refuses_a_referenced_orphan_before_the_rpc(ctx):
    import_id = _ready(ctx)
    r = ctx.client.post(f"{_BASE}/{import_id}/commit")
    assert r.status_code == 409
    detail = r.json()["detail"]
    assert detail["code"] == "commit_blocked"
    (phase,) = detail["blocking"]
    assert phase["phase_slug"] == "phase-i" and phase["blocking"][0]["section_id"] == S_REF
    assert _commits(ctx) == [] and _section(ctx, S_OLD) is not None
    assert _imp(ctx, import_id)["status"] == "ready"


def test_commit_applies_the_stored_plan_and_replaces_in_place(ctx):
    import_id = _ready(ctx, REPLACE_PACK)
    r = ctx.client.post(f"{_BASE}/{import_id}/commit")
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "committed"
    (params,) = _commits(ctx)
    # The RPC reads the stored plan: none is passed.
    assert set(params) == {"p_import_id", "p_reason", "p_actor_id", "p_actor_email"}
    assert params["p_actor_id"] == "admin-1"
    p1, p2 = _imp(ctx, import_id)["plan"]["phases"]
    assert (p1["negative_marking"], p1["total_questions"], p1["total_marks"]) == ("-0.6667", 100, 200)
    assert p1["negative_marking_source"] == {"form": "fraction", "value": "1/3"}
    assert p2["negative_marking"] == "0" and p2["negative_marking_source"] == {"form": "none"}
    assert p1["sections"][1]["subject_ids"] == [Q, D] and p1["sections"][1]["primary_subject_id"] == Q

    keep = _section(ctx, S_KEEP)
    assert (keep["question_count"], keep["marks"], keep["negative_marking"]) == (50, 100, "-0.6667")
    assert keep["metadata"]["negative_marking_source"] == {"form": "fraction", "value": "1/3"}
    assert keep["metadata"]["legacy"] is True
    replaced = _section(ctx, S_REF)                        # same id: its coverage still points at it
    assert replaced["section_label"] == "Quantitative Aptitude and Data Interpretation"
    assert (replaced["subject_id"], replaced["question_count"], replaced["negative_marking"]) == (Q, 50, "-0.6667")
    assert ctx.sb.db["exam_topic_coverage"][0]["section_id"] == S_REF
    assert sorted((m["subject_id"], m["is_primary"]) for m in ctx.sb.db["exam_phase_section_subjects"]
                  if m["section_id"] == S_REF) == [(Q, True), (D, False)]
    assert _section(ctx, S_OLD) is None                    # unreferenced, absent: deleted
    assert _section(ctx, S_ELEC) is not None               # elective: kept
    # No duplicate: the phase holds the pack's two sections and the elective.
    assert sorted(s["id"] for s in ctx.sb.db["exam_phase_sections"] if s["exam_phase_id"] == PH1) == sorted(
        [S_KEEP, S_REF, S_ELEC])
    phase = next(p for p in ctx.sb.db["exam_phases"] if p["id"] == PH1)
    assert phase["negative_marking"] == "-0.6667"
    commit = _imp(ctx, import_id)["report"]["commit"]
    assert commit["plan_sha256"] == _imp(ctx, import_id)["plan_sha256"]
    assert [(x["section_id"], x["action"]) for x in commit["phases"][0]["sections"]] == [
        (S_KEEP, "updated"), (S_REF, "replaced")]
    assert any(a["action"] == "pattern_pack.commit" for a in ctx.sb.db["admin_audit_logs"])


def test_a_section_with_varying_marks_stores_no_penalty_number(ctx):
    pack = _variant(lambda p: (p["phases"][0]["sections"][1].update(replaces_section_label="Quantitative Aptitude"),
                               p["phases"][0]["sections"][0].update(marks_per_question_varies=True)))
    import_id = _ready(ctx, pack)
    section = _imp(ctx, import_id)["plan"]["phases"][0]["sections"][0]
    assert section["negative_marking"] is None and section["marks_per_question_varies"] is True
    assert section["negative_marking_source"] == {"form": "fraction", "value": "1/3"}
    assert ctx.client.post(f"{_BASE}/{import_id}/commit").status_code == 200
    keep = _section(ctx, S_KEEP)
    assert keep["negative_marking"] is None
    assert keep["metadata"]["marks_per_question_varies"] is True
    assert keep["metadata"]["negative_marking_source"] == {"form": "fraction", "value": "1/3"}


def test_commit_refuses_a_plan_that_drifted_since_the_check(ctx):
    import_id = _ready(ctx, REPLACE_PACK)
    stray = {**_section(ctx, S_OLD), "id": "5ec00000-0000-4000-8000-0000000000bb", "section_label": "Added Later"}
    ctx.sb.db["exam_phase_sections"].append(stray)
    r = ctx.client.post(f"{_BASE}/{import_id}/commit")
    assert r.status_code == 409 and r.json()["detail"]["code"] == "plan_drift"
    assert _commits(ctx) == [] and _section(ctx, stray["id"]) is not None
    # Re-running the check stores the new plan (the operator sees the extra
    # deletion); the commit then applies it.
    before = _imp(ctx, import_id)["plan_sha256"]
    body = ctx.client.get(f"{_BASE}/{import_id}").json()
    assert body["plan_sha256"] != before
    assert stray["id"] in [d["section_id"] for d in body["report"]["plan"]["phases"][0]["sections_to_delete"]]
    assert ctx.client.post(f"{_BASE}/{import_id}/commit").status_code == 200
    assert _section(ctx, stray["id"]) is None


def test_only_a_successful_commit_drops_the_exam_caches(ctx, monkeypatch):
    from app.study_os import mission_control

    calls = []
    monkeypatch.setattr(mission_control, "invalidate_per_exam_intelligence", lambda target=None: calls.append(target))
    refused = _ready(ctx)                                    # referenced orphan: commit_blocked
    assert ctx.client.post(f"{_BASE}/{refused}/commit").status_code == 409
    assert calls == []
    import_id = _ready(ctx, REPLACE_PACK)
    assert ctx.client.post(f"{_BASE}/{import_id}/commit").status_code == 200
    assert calls == [None]


def test_commit_refuses_an_import_with_no_stored_plan(ctx):
    import_id = _ready(ctx, REPLACE_PACK)
    _imp(ctx, import_id)["plan"] = None
    r = ctx.client.post(f"{_BASE}/{import_id}/commit")
    assert r.status_code == 409 and r.json()["detail"]["code"] == "plan_missing"
    assert _commits(ctx) == []


def test_the_rpc_rolls_back_a_referenced_orphan_whole(ctx):
    # The SQL port refuses on its own, whatever the importer checked: a stored
    # plan that leaves S_REF behind aborts with nothing written.
    import_id = _ready(ctx)
    before = json.dumps({t: ctx.sb.db[t] for t in ("exam_phases", "exam_phase_sections",
                                                     "exam_phase_section_subjects")}, sort_keys=True, default=str)
    with pytest.raises(RuntimeError, match="orphan_referenced_blocks_commit"):
        ctx.sb.rpc("commit_pattern_pack", {"p_import_id": import_id, "p_reason": REASON,
                                           "p_actor_id": "admin-1", "p_actor_email": None}).execute()
    after = json.dumps({t: ctx.sb.db[t] for t in ("exam_phases", "exam_phase_sections",
                                                    "exam_phase_section_subjects")}, sort_keys=True, default=str)
    assert after == before and _imp(ctx, import_id)["status"] == "ready"


@pytest.mark.parametrize("message, status, code", [
    ("phase_not_in_cycle: phase-i", 409, "STALE_PLAN"),
    ("plan_missing: run the evidence check", 409, "plan_missing"),
    ("plan_drift: section phase-i:Reasoning resolves to a new row", 409, "plan_drift"),
    ("replace_target_missing: section x replaces \"y\"", 409, "replace_target_missing"),
    ("replace_target_ambiguous: 2 live sections", 409, "replace_target_ambiguous"),
    ("orphan_referenced_blocks_commit: phase phase-i would keep ...", 409, "orphan_referenced_blocks_commit"),
])
def test_commit_maps_rpc_refusals(ctx, monkeypatch, message, status, code):
    import_id = _ready(ctx, REPLACE_PACK)

    def boom(_name, _params=None):
        raise RuntimeError(message)
    monkeypatch.setattr(ctx.sb, "rpc", boom)
    r = ctx.client.post(f"{_BASE}/{import_id}/commit")
    assert r.status_code == status and r.json()["detail"]["code"] == code


def test_an_unexpected_rpc_failure_is_a_500(ctx, monkeypatch):
    import_id = _ready(ctx, REPLACE_PACK)

    def other(_name, _params=None):
        raise RuntimeError("connection reset")
    monkeypatch.setattr(ctx.sb, "rpc", other)
    assert ctx.client.post(f"{_BASE}/{import_id}/commit").status_code == 500


# ── review, list, permissions ───────────────────────────────────────────────

def test_review_records_the_operator_check(ctx):
    import_id = _ready(ctx, REPLACE_PACK)
    assert ctx.client.post(f"{_BASE}/{import_id}/review", json={"reason": REASON}).status_code == 409
    assert ctx.client.post(f"{_BASE}/{import_id}/commit").status_code == 200
    assert ctx.client.post(f"{_BASE}/{import_id}/review", json={"reason": "short"}).status_code == 422
    r = ctx.client.post(f"{_BASE}/{import_id}/review", json={"reason": REASON})
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "reviewed" and r.json()["review"]["reason"] == REASON
    again = ctx.client.post(f"{_BASE}/{import_id}/review", json={"reason": REASON})
    assert again.status_code == 200 and again.json()["status"] == "reviewed"
    assert [a["action"] for a in ctx.sb.db["admin_audit_logs"]].count("pattern_pack.review") == 1


def test_list_and_unknown_import(ctx):
    import_id = _stage(ctx).json()["import_id"]
    (item,) = ctx.client.get(_BASE).json()["items"]
    assert item["import_id"] == import_id and item["phases"] == ["phase-i", "phase-ii"]
    assert item["exam_slug"] == "synthetic-pattern" and item["year"] == 2026
    missing = "00000000-0000-4000-8000-000000000000"
    assert ctx.client.get(f"{_BASE}/{missing}").status_code == 404


def test_every_route_needs_the_review_permission(ctx):
    ctx.user = {"id": "u-1", "role": "user", "permissions": []}
    some = "00000000-0000-4000-8000-000000000000"
    assert _stage(ctx).status_code == 403
    assert ctx.client.get(_BASE).status_code == 403
    assert ctx.client.get(f"{_BASE}/{some}").status_code == 403
    assert ctx.client.post(f"{_BASE}/{some}/commit").status_code == 403
    assert ctx.client.post(f"{_BASE}/{some}/review", json={"reason": REASON}).status_code == 403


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
    assert 'TABLE = "pattern_pack_imports"' in _IMPORTER.read_text(encoding="utf-8")


def test_PIN_the_only_rpc_is_the_commit():
    names = {node.args[0].value for node in ast.walk(_tree())
             if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
             and node.func.attr == "rpc" and node.args and isinstance(node.args[0], ast.Constant)}
    assert names == {"commit_pattern_pack"}


def test_PIN_no_safe_wrapper_and_only_the_routes_import_the_importer():
    used = {n.id for n in ast.walk(_tree()) if isinstance(n, ast.Name)} | {
        n.attr for n in ast.walk(_tree()) if isinstance(n, ast.Attribute)}
    assert not {u for u in used if u.startswith("_safe")}
    importers = set()
    for path in _APP_ROOT.rglob("*.py"):
        src = path.read_text(encoding="utf-8")
        if "pattern_packs" not in src:
            continue
        for node in ast.walk(ast.parse(src)):
            if isinstance(node, ast.ImportFrom) and (
                    node.module == "app.exam_intelligence.pattern_packs.importer"
                    or (node.module == "app.exam_intelligence.pattern_packs"
                        and any(a.name == "importer" for a in node.names))):
                importers.add(path.relative_to(_APP_ROOT).as_posix())
    assert importers == {"exam_intelligence/pattern_packs/routes.py"}, importers


def test_PIN_server_mounts_the_router():
    server = (_APP_ROOT.parent / "server.py").read_text(encoding="utf-8")
    assert "from app.exam_intelligence.pattern_packs.routes import router as admin_exam_intel_pattern_packs_router" \
        in server
    assert "api.include_router(admin_exam_intel_pattern_packs_router)" in server


def test_resolve_phase_prefers_the_common_phase():
    phases = [{"id": "a", "phase_slug": "mains", "stream_id": "s1"},
              {"id": "b", "phase_slug": "mains", "stream_id": None}]
    assert importer.resolve_phase(phases, "mains")["id"] == "b"
    with pytest.raises(importer.PackImportError):
        importer.resolve_phase(phases, "prelims")
