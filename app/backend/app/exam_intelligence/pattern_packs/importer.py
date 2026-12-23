"""Pattern pack importer (PATTERN-DATA-1): stage -> evidence check -> commit -> review.

Mirrors the competition pack importer (EI-VC-3). Trust boundaries:

  * reachable only from ``pattern_packs/routes.py``, whose routes require
    ``exam_intelligence.review`` (the competition packs' permission);
  * phase pattern fields, sections and their subject mappings are written only
    by ``commit_pattern_pack`` (migration 327), in one transaction;
  * the whole pack is linted against the cycle's live phase slugs before
    anything is stored, and an import becomes ``ready`` only after every
    evidence quote has been found, with its value, on its cited page(s) of the
    SERVER's extraction of the uploaded PDF;
  * a pack never creates a phase: every ``phase_slug`` must resolve to exactly
    one existing phase of the cycle (422 ``phase_not_resolved``).

The only tables this module writes directly are ``pattern_pack_imports`` and
``admin_audit_logs``. Every read and write raises on failure: there is no
``_safe()`` default on any path here.

Plan binding (PATTERN-DATA-1-FIX1): the evidence check builds the plan from
the pack and the live rows and STORES it on the import with the sha256 of its
canonical JSON; the operator reads that plan's summary. The commit rebuilds
the plan and refuses with 409 ``plan_drift`` when the sha differs, so what is
committed is exactly what was shown; ``commit_pattern_pack`` reads the stored
plan, never one passed by a caller.

Section rule (the RPC enforces it; the check reports it per phase under
``blocking`` before commit): the pack is authoritative for the phases it lists.
A live section of such a phase that the pack does not list is DELETED only when
nothing references it; a section referenced by exam_topic_coverage (whose FK
cascades), pyq_questions, pyq_stimuli or mock_question_bank (whose FKs null
out) BLOCKS the commit (``orphan_referenced``) — it would sit beside the pack's
section as a duplicate — until the pack names it in ``replaces_section_label``,
which updates that row in place; an elective section (migration 287) is left
in place and reported ``orphan_elective``.

PACK-SEL-1 (E1): a pack section that names ``selection_kind`` carries it (and
its ``elective_group``) in the plan and the summary, and ``commit_pattern_pack``
(migration 364) writes both to the section. A section that does not name it has
neither key in the plan — so the plan of a pack without selection kinds, and its
sha256, is exactly what it was — and the commit leaves the live values alone.

The live pool size per section is the generated-mock selector's base pool
(``mock_blueprint_selection._exam_base_pool``, authored exam_id-NULL rows
included) read once per exam and filtered to the section's mapped subjects. A
pool read that fails fails the check: it is never reported as 0.
TIER-1: when the exam's pool holds other-tier rows, each section also reports
``live_pool_same_tier`` and ``live_pool_other_tier`` (the other tier's authored rows, which only fill a
short section); ``live_pool_size`` is the usable pool
(``diagnostics.usable_pool``) and is what SHORT is judged on.
"""
from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from pydantic import ValidationError

from app.common.pagination import in_chunks
from app.exam_eligibility.packs.text import WHITESPACE_NORMALISED
from app.exam_intelligence.authored_scope import is_other_tier_row
from app.exam_intelligence.diagnostics import usable_pool
from app.exam_intelligence.pattern_packs.linter import (
    REPO_ROOT,
    OFFICIAL_DOCUMENT_LABEL,
    SECONDARY_LABEL,
    SourceFiles,
    evidence_match,
    lint_pack,
    quote_issues,
    read_sources,
    official_document_entries,
    secondary_entries,
)
from app.exam_intelligence.pattern_packs.models import Pack, PackPhase, PackSection
from app.exam_intelligence.pattern_packs.normalise import marking_source, per_question_penalty

logger = logging.getLogger("career_copilot.exam_intelligence.pattern_packs.importer")

TABLE = "pattern_pack_imports"
LIVE_STATUSES = ("staged", "awaiting_extraction", "ready", "committed", "reviewed")
UNCOMMITTED_STATUSES = ("staged", "awaiting_extraction", "ready", "failed")
ASSET_DOCUMENT_KIND = "notification"
_IMPORT_SELECT = (
    "id, exam_id, exam_cycle_id, pack_sha256, pdf_sha256, document_id, status, pack, report, "
    "plan, plan_sha256, created_by, created_at, updated_at, committed_at, reviewed_at"
)
#: Tables whose rows reference a section (FK on exam_phase_sections.id).
SECTION_REFERENCES = ("exam_topic_coverage", "pyq_questions", "pyq_stimuli", "mock_question_bank")
#: The generated-mock selector's statuses (generated_mock_attempt._SELECTABLE_STATUSES).
POOL_STATUSES = ("published",)


class PackImportError(Exception):
    """A refusal the route turns into an HTTP error (``status``, ``detail``)."""

    def __init__(self, status: int, detail: Any):
        super().__init__(str(detail))
        self.status = status
        self.detail = detail


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def plan_sha256(plan: dict[str, Any]) -> str:
    """sha256 of the plan's canonical JSON (sorted keys, no whitespace)."""
    return _sha256(json.dumps(plan, sort_keys=True, separators=(",", ":")).encode("utf-8"))


def _audit(sb, admin: dict, action: str, entity_id: str, *, after: Any = None) -> None:
    sb.table("admin_audit_logs").insert({
        "action": action, "entity_type": "pattern_pack_import", "entity_id": entity_id,
        "actor_id": admin.get("id"), "actor_email": admin.get("email"),
        "old_value": None, "new_value": after, "notes": "admin_exam_intelligence",
    }).execute()


def _rows(query) -> list[dict[str, Any]]:
    return query.execute().data or []


def _load_import(sb, import_id: str) -> dict[str, Any]:
    rows = _rows(sb.table(TABLE).select(_IMPORT_SELECT).eq("id", import_id).limit(1))
    if not rows:
        raise PackImportError(404, "pack_import_not_found")
    return rows[0]


def _save_import(sb, imp: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
    patch = {**patch, "updated_at": _now()}
    sb.table(TABLE).update(patch).eq("id", imp["id"]).execute()
    return {**imp, **patch}


def _pack_of(imp: dict[str, Any]) -> Pack:
    return Pack.model_validate(imp["pack"])


# ── resolution ──────────────────────────────────────────────────────────────

def _resolve_exam_and_cycle(sb, pack: Pack) -> tuple[dict[str, Any], dict[str, Any]]:
    exams = _rows(sb.table("exams").select("id, slug, name").eq("slug", pack.exam_slug).limit(5))
    if len(exams) != 1:
        raise PackImportError(422, {"error": "exam_not_resolved", "exam_slug": pack.exam_slug,
                                    "matches": len(exams)})
    exam = exams[0]
    query = (sb.table("exam_cycles").select("id, exam_id, cycle_name, year, status")
             .eq("exam_id", str(exam["id"])).eq("year", pack.cycle.year))
    if pack.cycle.cycle_name is not None:
        query = query.eq("cycle_name", pack.cycle.cycle_name)
    cycles = _rows(query.limit(5))
    if len(cycles) != 1:
        raise PackImportError(422, {"error": "cycle_not_resolved", "exam_slug": pack.exam_slug,
                                    "year": pack.cycle.year, "cycle_name": pack.cycle.cycle_name,
                                    "matches": len(cycles),
                                    "message": "give cycle.cycle_name when the year has several cycles"
                                    if len(cycles) > 1 else "no cycle for that year"})
    return exam, cycles[0]


def _cycle_phases(sb, exam_id: str, cycle_id: str) -> list[dict[str, Any]]:
    return _rows(sb.table("exam_phases")
                 .select("id, exam_id, exam_cycle_id, phase_slug, phase_name, stream_id")
                 .eq("exam_id", exam_id).eq("exam_cycle_id", cycle_id).limit(500))


def resolve_phase(phases: list[dict[str, Any]], phase_slug: str) -> dict[str, Any]:
    """The one existing cycle phase ``phase_slug`` names. Packs carry no stream:
    when several phases share the slug, the common (``stream_id`` NULL) one."""
    matches = [p for p in phases if p.get("phase_slug") == phase_slug]
    if len(matches) > 1:
        matches = [p for p in matches if not p.get("stream_id")]
    if len(matches) != 1:
        raise PackImportError(422, {"error": "phase_not_resolved", "phase_slug": phase_slug,
                                    "matches": len(matches),
                                    "message": "phase_slug must name exactly one existing phase of this "
                                               "cycle; packs never create phases"})
    return matches[0]


def _resolve_subjects(sb, pack: Pack) -> dict[str, dict[str, Any]]:
    """``{SubjectRef.key(): subjects row}``; 422 ``subject_not_resolved`` when a
    reference names no subject."""
    ids = sorted({str(s.subject_id) for p in pack.phases for sec in p.sections for s in sec.subjects
                  if s.subject_id is not None})
    slugs = sorted({s.subject_slug for p in pack.phases for sec in p.sections for s in sec.subjects
                    if s.subject_slug is not None})
    out: dict[str, dict[str, Any]] = {}
    if ids:
        for row in in_chunks(
            ids,
            lambda batch: _rows(sb.table("subjects").select("id, slug, name").in_("id", batch).limit(1000)),
        ):
            out[str(row["id"])] = row
    if slugs:
        for row in in_chunks(
            slugs,
            lambda batch: _rows(sb.table("subjects").select("id, slug, name").in_("slug", batch).limit(1000)),
        ):
            out[f"slug:{row['slug']}"] = row
    missing = [i for i in ids if i not in out] + [s for s in slugs if f"slug:{s}" not in out]
    if missing:
        raise PackImportError(422, {"error": "subject_not_resolved", "subjects": missing})
    return out


def _find_document(sb, exam_id: str, cycle_id: str, pdf_sha256: str) -> dict | None:
    """An already registered copy of this PDF for the exam cycle (reused as is)."""
    rows = _rows(sb.table("document_assets")
                 .select("id, scope, status, content_hash, document_kind, source_kind, metadata")
                 .eq("content_hash", pdf_sha256).eq("scope", "admin_exam_intelligence").limit(20))
    for row in rows:
        meta = row.get("metadata") or {}
        if (row.get("status") != "archived" and row.get("source_kind") == "official_archive"
                and str(meta.get("exam_id")) == exam_id and str(meta.get("exam_cycle_id")) == cycle_id):
            return row
    return None


# ── plan (dry run / commit payload) ─────────────────────────────────────────

def _num(value: float | None) -> float | int | None:
    """Whole marks as integers (``100``, not ``100.0``) in the plan."""
    return int(value) if value is not None and float(value).is_integer() else value


def _section_key(phase_slug: str, label: str) -> str:
    return f"{phase_slug}:{label}"


def _base_pool(sb, exam_id: str) -> list[dict[str, Any]]:
    """The generated-mock selector's base pool for the exam, read once per
    check. A failed read fails the check (503 ``pool_unavailable``): a pool size
    is never reported as 0 because the read did not happen."""
    from app.study_os.mock_blueprint_selection import _exam_base_pool

    try:
        pool = _exam_base_pool(sb, exam_id=exam_id, selectable_statuses=list(POOL_STATUSES), now_iso=_now())
    except Exception as exc:  # noqa: BLE001 — surfaced, never defaulted
        logger.exception("pattern pack check: base pool read failed for exam %s", exam_id)
        raise PackImportError(503, {"error": "pool_unavailable", "message": str(exc)}) from exc
    if pool is None:
        raise PackImportError(503, {"error": "pool_unavailable", "message": "the base pool read returned nothing"})
    return pool


def _live_sections(sb, phase_id: str) -> list[dict[str, Any]]:
    return _rows(sb.table("exam_phase_sections")
                 .select("id, exam_phase_id, subject_id, section_label, stream_id, selection_kind, "
                         "question_count, marks, duration_mins, negative_marking")
                 .eq("exam_phase_id", phase_id).limit(1000))


def _references(sb, section_ids: list[str]) -> dict[str, list[str]]:
    """``{section_id: [referencing table, ...]}``."""
    out: dict[str, list[str]] = {}
    if not section_ids:
        return out
    for table in SECTION_REFERENCES:
        for row in in_chunks(
            section_ids,
            lambda batch: _rows(sb.table(table).select("section_id").in_("section_id", batch).limit(10000)),
        ):
            sid = str(row.get("section_id"))
            if table not in out.setdefault(sid, []):
                out[sid].append(table)
    return out


def _match_section(live: list[dict[str, Any]], section, primary: str) -> tuple[dict | None, dict | None]:
    """``(live row, blocking entry)`` for one pack section: the live row named
    by ``replaces_section_label``, else the one with the same primary subject
    and label (``None`` → insert)."""
    if section.replaces_section_label is None:
        return next((s for s in live if str(s["subject_id"]) == primary
                     and s["section_label"] == section.section_label), None), None
    targets = [s for s in live if s["section_label"] == section.replaces_section_label]
    if len(targets) == 1:
        return targets[0], None
    return None, {"code": "replace_target_ambiguous" if targets else "replace_target_missing",
                  "section_label": section.section_label,
                  "replaces_section_label": section.replaces_section_label, "matches": len(targets)}


def _pool_split(pool: list[dict[str, Any]], wanted: set[str], count: Any, objective: bool,
                split: bool) -> dict[str, Any]:
    """A section's live pool. ``live_pool_size`` is the usable pool
    (``diagnostics.usable_pool``), which the SHORT flag reads; None for a
    section with no objective pool. With ``split`` (the exam's pool holds
    other-tier rows, TIER-1) it also reports ``live_pool_same_tier`` (today's
    eligible rows) and ``live_pool_other_tier`` (fallback only)."""
    out: dict[str, Any] = {"live_pool_size": None}
    if split:
        out.update({"live_pool_same_tier": None, "live_pool_other_tier": None})
    if not objective:
        return out
    rows = [r for r in pool if str(r.get("subject_id")) in wanted]
    other = sum(1 for r in rows if is_other_tier_row(r))
    same = len(rows) - other
    out["live_pool_size"] = usable_pool(same, other, count)
    if split:
        out.update({"live_pool_same_tier": same, "live_pool_other_tier": other})
    return out


def _plan(sb, pack: Pack, exam_id: str, cycle_id: str, *,
          with_pool: bool = True) -> tuple[dict[str, Any], dict[str, Any]]:
    phases_live = _cycle_phases(sb, exam_id, cycle_id)
    subjects = _resolve_subjects(sb, pack)
    needs_pool = with_pool and any(sec.answer_mode in ("objective", "mixed")
                                   for p in pack.phases for sec in p.sections)
    pool = _base_pool(sb, exam_id) if needs_pool else []
    split = any(is_other_tier_row(r) for r in pool)
    plan_phases: list[dict[str, Any]] = []
    summary_phases: list[dict[str, Any]] = []
    for phase in pack.phases:
        row = resolve_phase(phases_live, phase.phase_slug)
        phase_id = str(row["id"])
        stream_id = str(row["stream_id"]) if row.get("stream_id") else None
        live = [s for s in _live_sections(sb, phase_id)
                if (str(s["stream_id"]) if s.get("stream_id") else None) == stream_id]
        planned_sections: list[dict[str, Any]] = []
        kept: dict[str, str] = {}
        blocking: list[dict[str, Any]] = []
        summary_sections: list[dict[str, Any]] = []
        for section in phase.sections:
            mapped = [subjects[s.key()] for s in section.subjects]
            primary = str(mapped[0]["id"])
            match, block = _match_section(live, section, primary)
            if block is not None:
                blocking.append(block)
            if match is not None:
                if str(match["id"]) in kept:
                    blocking.append({"code": "replace_target_taken", "section_label": section.section_label,
                                     "section_id": str(match["id"]),
                                     "claimed_by": kept[str(match["id"])]})
                kept.setdefault(str(match["id"]), section.section_label)
                if section.replaces_section_label is not None:
                    clash = next((s for s in live if s is not match and str(s["subject_id"]) == primary
                                  and s["section_label"] == section.section_label), None)
                    if clash is not None:
                        blocking.append({"code": "replace_label_taken", "section_label": section.section_label,
                                         "section_id": str(clash["id"]),
                                         "message": "another live section already has this primary subject "
                                                    "and label"})
            varies = section.marks_per_question_varies
            nm = (per_question_penalty(section.negative_marking, section.marks, section.question_count,
                                       varies=varies)
                  if section.negative_marking is not None else None)
            subject_ids = [str(m["id"]) for m in mapped]
            planned_sections.append({
                **_paper_fields(phase, section),
                **_selection_fields(section),
                "key": _section_key(phase.phase_slug, section.section_label),
                "section_id": str(match["id"]) if match else None,
                "section_label": section.section_label,
                "replaces_section_label": section.replaces_section_label,
                "sort_order": section.sort_order,
                "answer_mode": section.answer_mode, "question_count": section.question_count,
                "marks": _num(section.marks), "duration_mins": section.duration_mins,
                "negative_marking": nm, "negative_marking_source": marking_source(section.negative_marking),
                "marks_per_question_varies": varies,
                "primary_subject_id": primary, "subject_ids": subject_ids,
            })
            if match is None:
                action = "insert"
            else:
                action = "replace" if section.replaces_section_label is not None else "update"
            wanted = set(subject_ids)
            summary_sections.append({
                "section_label": section.section_label, "action": action,
                "section_id": str(match["id"]) if match else None,
                "replaces_section_label": section.replaces_section_label,
                "subjects": [{"subject_id": str(m["id"]), "slug": m.get("slug"), "name": m.get("name"),
                              "primary": k == 0} for k, m in enumerate(mapped)],
                "question_count": section.question_count,
                "negative_marking": nm,
                "marks_per_question_varies": varies,
                **_paper_fields(phase, section),
                **_selection_fields(section),
                **_pool_split(pool, wanted, section.question_count,
                              needs_pool and section.answer_mode in ("objective", "mixed"), split),
            })
        absent = [s for s in live if str(s["id"]) not in kept]
        refs = _references(sb, [str(s["id"]) for s in absent])
        deletes, orphans_ref, orphans_elective = [], [], []
        for s in absent:
            entry = {"section_id": str(s["id"]), "section_label": s.get("section_label"),
                     "subject_id": str(s.get("subject_id"))}
            if refs.get(str(s["id"])):
                orphans_ref.append({**entry, "referenced_by": refs[str(s["id"])]})
                blocking.append({"code": "orphan_referenced", **entry, "referenced_by": refs[str(s["id"])],
                                 "message": "referenced and absent from the pack: name it in "
                                            "replaces_section_label"})
            elif s.get("selection_kind") == "elective":
                orphans_elective.append(entry)
            else:
                deletes.append(entry)
        phase_nm = (per_question_penalty(phase.negative_marking, phase.total_marks, phase.total_questions)
                    if phase.negative_marking is not None else None)
        plan_phases.append({
            "phase_slug": phase.phase_slug, "exam_phase_id": phase_id, "answer_mode": phase.answer_mode,
            "total_questions": phase.total_questions, "total_marks": _num(phase.total_marks),
            "duration_mins": phase.duration_mins, "negative_marking": phase_nm,
            "negative_marking_source": marking_source(phase.negative_marking),
            "delete_section_ids": sorted(d["section_id"] for d in deletes),
            "sections": planned_sections,
        })
        summary_phases.append({
            "phase_slug": phase.phase_slug, "exam_phase_id": phase_id, "phase_name": row.get("phase_name"),
            "stream_id": stream_id, "sections": summary_sections,
            "sections_to_delete": deletes, "orphan_referenced": orphans_ref,
            "orphan_elective": orphans_elective, "blocking": blocking,
        })
    return {"phases": plan_phases}, {"phases": summary_phases}


def _paper_fields(phase: PackPhase, section: PackSection) -> dict[str, Any]:
    """PAPER-TIME-1: ``paper_label`` / ``paper_duration_mins`` of a section that
    belongs to a phase paper (commit_pattern_pack, 333, writes them to the
    section's metadata). Absent for a section without a paper, so the plan of a
    pack without papers — and its sha256 — is exactly what it was before."""
    if section.paper is None:
        return {}
    key = section.paper.strip().lower()
    paper = next((p for p in phase.papers if p.label.strip().lower() == key), None)
    out: dict[str, Any] = {"paper_label": paper.label if paper else section.paper}
    if paper is not None and paper.duration_mins is not None:
        out["paper_duration_mins"] = paper.duration_mins
    return out


def _selection_fields(section: PackSection) -> dict[str, Any]:
    """PACK-SEL-1: ``selection_kind`` / ``elective_group`` of a section whose
    pack entry names ``selection_kind`` (commit_pattern_pack, 364, writes them
    to the section). Absent otherwise, so the plan of a pack without selection
    kinds — and its sha256 — is exactly what it was before."""
    if not section.names_selection:
        return {}
    return {"selection_kind": section.selection_kind, "elective_group": section.elective_group}


def _blocking(summary: dict[str, Any]) -> list[dict[str, Any]]:
    return [{"phase_slug": p["phase_slug"], "blocking": p["blocking"]}
            for p in summary.get("phases") or [] if p.get("blocking")]


def build_plan(sb, imp: dict[str, Any], *, with_pool: bool = True) -> tuple[dict[str, Any], dict[str, Any]]:
    """``(plan, summary)`` against the live rows: ``plan`` is what
    ``commit_pattern_pack`` applies once stored; ``summary`` is the dry-run
    report (with live pool sizes unless ``with_pool`` is False)."""
    return _plan(sb, _pack_of(imp), str(imp["exam_id"]), str(imp["exam_cycle_id"]), with_pool=with_pool)


# ── stage ───────────────────────────────────────────────────────────────────

def stage(
    sb,
    admin: dict,
    *,
    pack_bytes: bytes,
    pdf_bytes: bytes,
    pdf_filename: str,
    manifest_bytes: bytes | None = None,
    text_bytes: bytes | None = None,
    server_text_bytes: bytes | None = None,
    sources_root: Path | None = None,
) -> dict[str, Any]:
    """Lint against the cycle's phases, match the PDF, resolve every phase and
    subject, register the PDF and store the import as ``awaiting_extraction``.
    Nothing outside ``pattern_pack_imports`` is written here."""
    from app.api.admin_exam_intel_documents import register_server_upload

    try:
        raw = json.loads(pack_bytes.decode("utf-8-sig"))
    except ValueError as exc:
        raise PackImportError(422, {"error": "pack_not_json", "message": str(exc)}) from exc
    try:
        pack = Pack.model_validate(raw)
    except ValidationError:
        report = lint_pack(raw, sources=SourceFiles(manifest_bytes, text_bytes, server_text_bytes),
                           phase_slugs=())
        raise PackImportError(422, {"error": "pack_lint_failed", "report": report}) from None

    exam, cycle = _resolve_exam_and_cycle(sb, pack)
    exam_id, cycle_id = str(exam["id"]), str(cycle["id"])

    if manifest_bytes is None or text_bytes is None or server_text_bytes is None:
        on_disk, _ = read_sources(pack, sources_root or REPO_ROOT)
        if server_text_bytes is None and manifest_bytes is None:
            server_text_bytes = on_disk.server_text
        manifest_bytes = manifest_bytes if manifest_bytes is not None else on_disk.manifest
        text_bytes = text_bytes if text_bytes is not None else on_disk.text
    slugs = [p["phase_slug"] for p in _cycle_phases(sb, exam_id, cycle_id)]
    lint = lint_pack(raw, sources=SourceFiles(manifest_bytes, text_bytes, server_text_bytes),
                     phase_slugs=slugs)
    if not lint["ok"]:
        raise PackImportError(422, {"error": "pack_lint_failed", "report": lint})

    pdf_sha = _sha256(pdf_bytes)
    if pdf_sha != lint["manifest"]["pdf_sha256"] or pdf_sha != pack.source.pdf_sha256.lower():
        raise PackImportError(422, {"error": "pdf_mismatch", "expected": pack.source.pdf_sha256.lower(),
                                    "got": pdf_sha})

    pack_sha = _sha256(pack_bytes)
    same = _rows(sb.table(TABLE).select(_IMPORT_SELECT).eq("exam_cycle_id", cycle_id)
                 .eq("pack_sha256", pack_sha).in_("status", list(LIVE_STATUSES)).limit(1))
    if same:
        return {**view(same[0]), "existing": True}

    # Resolve every phase and subject before anything is stored.
    _plan_unused, summary = _plan(sb, pack, exam_id, cycle_id)

    # An earlier uncommitted import of the same scope (same PDF, same phases) is
    # replaced; packs for other phases of the same notification are left alone.
    scope = sorted(p.phase_slug for p in pack.phases)
    older = [r for r in _rows(sb.table(TABLE).select("id, status, pack").eq("exam_cycle_id", cycle_id)
                              .eq("pdf_sha256", pdf_sha).in_("status", list(UNCOMMITTED_STATUSES))
                              .limit(200))
             if sorted(p.get("phase_slug") for p in ((r.get("pack") or {}).get("phases") or [])) == scope]
    for row in older:
        sb.table(TABLE).update({"status": "superseded", "updated_at": _now()}).eq("id", row["id"]).execute()

    import_id = str(uuid4())
    document = _find_document(sb, exam_id, cycle_id, pdf_sha)
    if document is None:
        document = register_server_upload(
            sb, admin, exam_id=exam_id, exam_cycle_id=cycle_id,
            document_kind=ASSET_DOCUMENT_KIND, title=pack.source.title,
            filename=pdf_filename or "notification.pdf", data=pdf_bytes,
            source_kind="official_archive",
            extra_metadata={"pattern_pack_import_id": import_id,
                            **({"pattern_note": pack.cycle.pattern_note()}
                               if pack.cycle.pattern_from_year is not None else {})})
        doc_report = {"document_id": str(document["id"]), "reused": False}
    else:
        doc_report = {"document_id": str(document["id"]), "reused": True}
        if document.get("status") == "failed":
            # Staging again is the retry: the failed extraction is queued again
            # and resumes from the first page not yet stored.
            from app.library import text_extract

            text_extract.requeue_text_extract(sb, str(document["id"]))
            doc_report["extraction_requeued"] = True

    row = {
        "id": import_id, "exam_id": exam_id, "exam_cycle_id": cycle_id, "pack_sha256": pack_sha,
        "pdf_sha256": pdf_sha, "document_id": str(document["id"]),
        "status": "awaiting_extraction", "pack": raw, "created_by": admin.get("id"),
        "report": {"lint": lint, "plan": summary, "document": doc_report,
                   "superseded_imports": [str(r["id"]) for r in older],
                   **({"pattern_note": pack.cycle.pattern_note()}
                      if pack.cycle.pattern_from_year is not None else {}),
                   **_secondary_report(pack)},
    }
    inserted = _rows(sb.table(TABLE).insert(row))
    imp = inserted[0] if inserted else row
    _audit(sb, admin, "pattern_pack.stage", str(imp["id"]),
           after={"exam_id": exam_id, "exam_cycle_id": cycle_id, "pack_sha256": pack_sha,
                  "pdf_sha256": pdf_sha, "document_id": str(document["id"]),
                  "phases": [p.phase_slug for p in pack.phases]})
    return {**view(imp), "existing": False}


# ── evidence check ──────────────────────────────────────────────────────────

def _document(sb, document_id: str) -> dict[str, Any] | None:
    rows = _rows(sb.table("document_assets")
                 .select("id, status, scope, title, original_filename, content_hash, page_count")
                 .eq("id", document_id).limit(1))
    return rows[0] if rows else None


def _server_pages(sb, document_id: str) -> dict[int, str]:
    rows = _rows(sb.table("document_pages")
                 .select("page_number, text_content, extraction_status")
                 .eq("document_id", document_id).eq("extraction_status", "extracted").limit(10000))
    return {int(r["page_number"]): r.get("text_content") or "" for r in rows}


def _secondary_report(pack: Pack) -> dict[str, Any]:
    """``{"secondary": {label, entries}}`` when the pack carries secondary_web
    values (shape-linted only, never checked against the PDF), else ``{}``."""
    entries = secondary_entries(pack)
    out = {"secondary": {"label": SECONDARY_LABEL, "entries": entries}} if entries else {}
    official = official_document_entries(pack)
    if official:
        out["official_documents"] = {"label": OFFICIAL_DOCUMENT_LABEL, "entries": official}
    return out


def check_evidence(pack: Pack, pages: dict[int, str]) -> list[dict[str, Any]]:
    """Evidence entries whose quote (with its value) is not on their cited
    page(s) of the server's pages, or whose pages were not extracted.
    secondary_web entries are not on the PDF: they are listed under
    ``SECONDARY (not machine-verified)`` instead and gate the review."""
    failures: list[dict[str, Any]] = []
    for k, ev in enumerate(pack.evidence):
        if ev.is_external:
            continue
        where = {"path": f"evidence.{k}", "field_path": ev.field_path,
                 "page_start": ev.page_start, "page_end": ev.page_end}
        missing = [n for n in range(ev.page_start, ev.page_end + 1) if n not in pages]
        if missing:
            failures.append({**where, "reason": "page_not_extracted", "pages": missing})
            continue
        for issue in quote_issues(ev, pages, None):
            failures.append({**where, "reason": issue["code"], "message": issue["message"]})
    return failures


def whitespace_matches(pack: Pack, pages: dict[int, str]) -> list[dict[str, Any]]:
    """Entries whose quote is on its page(s) only once whitespace is ignored."""
    return [{"path": f"evidence.{k}", "field_path": ev.field_path, "page_start": ev.page_start,
             "page_end": ev.page_end, "match": WHITESPACE_NORMALISED}
            for k, ev in enumerate(pack.evidence)
            if not ev.is_external and evidence_match(ev, pages) == WHITESPACE_NORMALISED]


def _store_plan(sb, imp: dict[str, Any], report: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
    """Build the plan against the live rows and store it, its sha256 and its
    summary on the import (the plan a later commit is bound to)."""
    plan, summary = build_plan(sb, imp)
    report["plan"] = summary
    report["plan_checked_at"] = _now()
    return _save_import(sb, imp, {**patch, "report": report, "plan": plan, "plan_sha256": plan_sha256(plan)})


def _latest_extract_job(sb, document_id: str) -> dict[str, Any] | None:
    rows = _rows(sb.table("document_processing_jobs")
                 .select("id, status, error_code, error_message, created_at")
                 .eq("document_id", document_id).eq("job_type", "text_extract")
                 .order("created_at", desc=True).limit(1))
    return rows[0] if rows else None


def refresh(sb, imp: dict[str, Any]) -> dict[str, Any]:
    """Move ``awaiting_extraction`` on once the server has extracted the PDF:
    every quote found -> ``ready`` with the plan built and stored; any failure
    -> ``failed``. While extraction is pending the import stays. An extraction
    that ended (document ``failed``, ``archived`` or gone) fails the import
    with the job's error; staging the pack again retries it. A ``ready``
    import has its plan rebuilt and re-stored on every check, so the plan a
    commit is bound to is the one last shown."""
    if imp.get("status") == "ready":
        return _store_plan(sb, imp, dict(imp.get("report") or {}), {})
    if imp.get("status") != "awaiting_extraction":
        return imp
    from app.library import text_extract

    document_id = str(imp["document_id"])
    document = _document(sb, document_id)
    if document is not None and document.get("status") == "processing":
        try:
            text_extract.run_text_extract_for_document(
                sb, document_id, user_id=None, admin_scope="admin_exam_intelligence")
        except Exception as exc:  # noqa: BLE001 — extraction stays pending; reported below
            logger.info("pattern pack import %s: extraction not complete: %s", imp["id"], exc)
        document = _document(sb, document_id)
    report = dict(imp.get("report") or {})
    if document is None or document.get("status") != "processed":
        report["extraction"] = {"document_status": (document or {}).get("status"), "checked_at": _now()}
        if document is None or document.get("status") in ("failed", "archived"):
            job = _latest_extract_job(sb, document_id) or {}
            report["extraction"].update({
                "failed": True, "error_code": job.get("error_code"), "error_message": job.get("error_message"),
                "next": "Stage the pack again: a failed extraction is queued again; an archived or missing "
                        "PDF is registered again."})
            return _save_import(sb, imp, {"status": "failed", "report": report})
        return _save_import(sb, imp, {"report": report})

    pack = _pack_of(imp)
    pages = _server_pages(sb, document_id)
    failures = check_evidence(pack, pages)
    report["extraction"] = {"document_status": "processed", "checked_at": _now()}
    report["evidence"] = {"ok": not failures, "checked_at": _now(), "source": "server_extraction",
                          "entries_checked": sum(1 for ev in pack.evidence if not ev.is_external),
                          "failures": failures}
    if matches := whitespace_matches(pack, pages):
        report["evidence"]["matches"] = matches
    report.update(_secondary_report(pack))
    if failures:
        return _save_import(sb, imp, {"status": "failed", "report": report})
    return _store_plan(sb, imp, report, {"status": "ready"})


# ── read ────────────────────────────────────────────────────────────────────

def view(imp: dict[str, Any]) -> dict[str, Any]:
    return {
        "import_id": str(imp.get("id")), "status": imp.get("status"), "report": imp.get("report") or {},
        "exam_id": imp.get("exam_id"), "exam_cycle_id": imp.get("exam_cycle_id"),
        "pack_sha256": imp.get("pack_sha256"), "pdf_sha256": imp.get("pdf_sha256"),
        "plan_sha256": imp.get("plan_sha256"),
        "document_id": imp.get("document_id"), "created_by": imp.get("created_by"),
        "created_at": imp.get("created_at"), "committed_at": imp.get("committed_at"),
        "reviewed_at": imp.get("reviewed_at"),
    }


def list_imports(sb, *, limit: int = 100) -> list[dict[str, Any]]:
    rows = _rows(sb.table(TABLE)
                 .select("id, exam_id, exam_cycle_id, pack_sha256, status, pack, created_at, committed_at")
                 .order("created_at", desc=True).limit(limit))
    out = []
    for row in rows:
        pack = row.get("pack") or {}
        out.append({
            "import_id": str(row["id"]), "status": row.get("status"),
            "exam_id": row.get("exam_id"), "exam_slug": pack.get("exam_slug"),
            "exam_cycle_id": row.get("exam_cycle_id"), "year": (pack.get("cycle") or {}).get("year"),
            "phases": [p.get("phase_slug") for p in pack.get("phases") or []],
            "pack_sha256": row.get("pack_sha256"),
            "created_at": row.get("created_at"), "committed_at": row.get("committed_at"),
        })
    return out


# ── commit ──────────────────────────────────────────────────────────────────

#: RPC refusals that name a state the operator must resolve (409, code as raised).
_RPC_CONFLICTS = ("plan_missing", "plan_drift", "replace_target_missing", "replace_target_ambiguous",
                  "replace_target_taken", "orphan_referenced_blocks_commit")


def _commit_error(exc: Exception) -> PackImportError:
    text = str(exc)
    low = text.lower()
    for code in _RPC_CONFLICTS:
        if code in low:
            return PackImportError(409, {"code": code, "message": text})
    if "import_not_ready" in low:
        return PackImportError(409, {"code": "IMPORT_NOT_READY", "message": text})
    if "phase_not_in_cycle" in low or "subject_not_found" in low:
        return PackImportError(409, {"code": "STALE_PLAN", "message": text})
    if "23505" in low or "duplicate key" in low:
        return PackImportError(409, {"code": "STALE_PLAN",
                                     "message": "Sections changed since the dry run; try again."})
    if "not_found" in low:
        return PackImportError(404, "pack_import_not_found")
    logger.exception("commit_pattern_pack RPC failed; nothing was written")
    return PackImportError(500, "Commit transaction failed; nothing was written.")


def commit(sb, admin: dict, import_id: str) -> dict[str, Any]:
    imp = _load_import(sb, import_id)
    if imp.get("status") != "ready":
        raise PackImportError(409, {"code": "IMPORT_NOT_READY", "status": imp.get("status"),
                                    "message": "Only an import whose evidence check passed can be committed."})
    if not imp.get("plan") or not imp.get("plan_sha256"):
        raise PackImportError(409, {"code": "plan_missing",
                                    "message": "Run the check (GET the import) to build and store the plan."})
    plan, summary = build_plan(sb, imp, with_pool=False)
    if plan_sha256(plan) != imp["plan_sha256"]:
        raise PackImportError(409, {"code": "plan_drift",
                                    "message": "The live sections changed since the check; run the check "
                                               "again and read the new plan before committing."})
    blocked = _blocking(summary)
    if blocked:
        raise PackImportError(409, {"code": "commit_blocked", "blocking": blocked})
    try:
        result = sb.rpc("commit_pattern_pack", {
            "p_import_id": str(imp["id"]),
            "p_reason": f"Pattern pack import {imp['id']}",
            "p_actor_id": admin.get("id"), "p_actor_email": admin.get("email"),
        }).execute()
    except Exception as exc:  # noqa: BLE001
        raise _commit_error(exc) from exc
    after = _load_import(sb, import_id)
    return {**view(after), "commit": (result.data or {}).get("commit")}


# ── review ──────────────────────────────────────────────────────────────────

def review(sb, admin: dict, import_id: str, *, reason: str, confirm_secondary: bool = False) -> dict[str, Any]:
    """Record the operator's check of a committed import against the
    notification (committed -> reviewed). Writes nothing outside the import.

    A pack carrying secondary_web values reaches ``reviewed`` only with
    ``confirm_secondary``: the operator states they checked those values
    (listed under ``SECONDARY (not machine-verified)``) themselves."""
    imp = _load_import(sb, import_id)
    if imp.get("status") == "reviewed":
        return {**view(imp), "review": (imp.get("report") or {}).get("review")}
    if imp.get("status") != "committed":
        raise PackImportError(409, {"code": "IMPORT_NOT_COMMITTED", "status": imp.get("status")})
    pack = _pack_of(imp)
    secondary = secondary_entries(pack) + official_document_entries(pack)
    if secondary and not confirm_secondary:
        raise PackImportError(409, {
            "code": "secondary_unconfirmed", "label": SECONDARY_LABEL, "entries": secondary,
            "message": "This pack has values not on the staged PDF (a secondary source or another official "
                       "document) that were not machine-verified. Check them, then review again with "
                       "confirm_secondary (-ConfirmSecondary)."})
    outcome = {"reviewed_by": admin.get("id"), "reviewed_at": _now(), "reason": reason}
    if secondary:
        outcome["secondary_confirmed"] = [e["field_path"] for e in secondary]
    report = {**(imp.get("report") or {}), "review": outcome}
    updated = (sb.table(TABLE)
               .update({"status": "reviewed", "reviewed_at": outcome["reviewed_at"], "report": report,
                        "updated_at": _now()})
               .eq("id", imp["id"]).eq("status", "committed").execute().data or [])
    if not updated:
        raise PackImportError(409, {"code": "CONCURRENT_MODIFICATION",
                                    "message": "The import changed while it was being reviewed."})
    _audit(sb, admin, "pattern_pack.review", str(imp["id"]), after=outcome)
    return {**view({**imp, **updated[0]}), "review": outcome}
