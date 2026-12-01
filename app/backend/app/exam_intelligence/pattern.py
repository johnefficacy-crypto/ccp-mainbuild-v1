"""Aspirant-facing exam pattern (EI-UI-1).

Reads the pattern the CMS already stores on ``exam_phases`` (duration, total
questions, total marks, negative marking) and ``exam_phase_sections``
(per-section question count, marks, timing, negative marking) and shapes it
for the exam-intelligence summary payload.

Rules (locked):
  * One source per response, never mixed: the exam's current cycle's phases
    when they carry any pattern data, else the exam's template phases
    (``exam_cycle_id IS NULL``).
  * The current cycle is chosen with the repo's deterministic selector
    (``select_current_cycle``, design-lock 8.3) over VERIFIED cycles only —
    a draft/reviewed cycle is not aspirant-readable (migration 261).
  * Only what exists is returned: NULL fields are omitted, a section with no
    data is omitted, a phase with no pattern field and no section with data
    is omitted, and the whole block is ``None`` when nothing remains.
  * ``negative_marking`` is free text in the schema; it is passed through
    verbatim (trimmed), never interpreted.
"""
from __future__ import annotations

import logging
from typing import Any, Callable

from app.exam_intelligence.work_queue import select_current_cycle

logger = logging.getLogger("career_copilot.exam_intelligence.pattern")

_PHASE_FIELDS = ("duration_mins", "total_questions", "total_marks", "negative_marking")
_SECTION_FIELDS = ("question_count", "marks", "duration_mins", "negative_marking")


def _safe(call: Callable[[], Any], default: Any = None) -> Any:
    try:
        return call()
    except Exception as exc:  # noqa: BLE001
        logger.warning("exam pattern read failed: %s", exc)
        return default


def _clean(field: str, value: Any) -> Any:
    """Normalise one stored value; ``None`` means "omit this field"."""
    if value is None or isinstance(value, bool):
        return None
    if field == "negative_marking":
        text = str(value).strip()
        return text or None
    if isinstance(value, str):
        value = value.strip()
        if not value:
            return None
        try:
            value = float(value)
        except ValueError:
            return None
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value if isinstance(value, (int, float)) else None


def _present(row: dict[str, Any], fields: tuple[str, ...]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for field in fields:
        value = _clean(field, row.get(field))
        if value is not None:
            out[field] = value
    return out


def _load_verified_cycles(supabase: Any, exam_id: str) -> list[dict[str, Any]]:
    return _safe(
        lambda: (
            supabase.table("exam_cycles")
            .select("id, exam_id, cycle_name, status, year, reviewer_status")
            .eq("exam_id", exam_id)
            .eq("reviewer_status", "verified")  # trust gate (migration 261)
            .limit(200)
            .execute()
            .data
        ),
        default=[],
    ) or []


def _load_phases(supabase: Any, exam_id: str) -> list[dict[str, Any]]:
    return _safe(
        lambda: (
            supabase.table("exam_phases")
            .select(
                "id, exam_id, exam_cycle_id, phase_name, phase_slug, phase_order, "
                "duration_mins, total_questions, total_marks, negative_marking, status"
            )
            .eq("exam_id", exam_id)
            .limit(500)
            .execute()
            .data
        ),
        default=[],
    ) or []


def _load_sections(supabase: Any, phase_ids: list[str]) -> list[dict[str, Any]]:
    if not phase_ids:
        return []
    return _safe(
        lambda: (
            supabase.table("exam_phase_sections")
            .select(
                "id, exam_phase_id, section_label, question_count, marks, "
                "duration_mins, negative_marking, sort_order"
            )
            .in_("exam_phase_id", phase_ids)
            .limit(2000)
            .execute()
            .data
        ),
        default=[],
    ) or []


def _shape_phases(
    phases: list[dict[str, Any]], sections_by_phase: dict[Any, list[dict[str, Any]]]
) -> list[dict[str, Any]]:
    shaped: list[dict[str, Any]] = []
    ordered = sorted(
        phases,
        key=lambda p: (p.get("phase_order") or 0, str(p.get("phase_name") or ""), str(p.get("id") or "")),
    )
    for phase in ordered:
        sections: list[dict[str, Any]] = []
        raw_sections = sorted(
            sections_by_phase.get(phase.get("id"), []),
            key=lambda s: (s.get("sort_order") or 0, str(s.get("section_label") or "")),
        )
        for section in raw_sections:
            data = _present(section, _SECTION_FIELDS)
            if data:
                sections.append({"name": section.get("section_label"), **data})
        totals = _present(phase, _PHASE_FIELDS)
        if not totals and not sections:
            continue
        shaped.append(
            {
                "phase_slug": phase.get("phase_slug"),
                "phase_name": phase.get("phase_name"),
                "phase_order": phase.get("phase_order"),
                **totals,
                "sections": sections,
            }
        )
    return shaped


def exam_pattern(supabase: Any, exam_id: str | None) -> dict[str, Any] | None:
    """Return ``{source, cycle_name, phases}`` for the exam, or ``None``."""
    if not exam_id:
        return None
    phases = [p for p in _load_phases(supabase, exam_id) if p.get("status") != "cancelled"]
    if not phases:
        return None
    sections_by_phase: dict[Any, list[dict[str, Any]]] = {}
    for section in _load_sections(supabase, [p["id"] for p in phases if p.get("id")]):
        sections_by_phase.setdefault(section.get("exam_phase_id"), []).append(section)

    current = select_current_cycle(_load_verified_cycles(supabase, exam_id))
    if current:
        cycle_phases = _shape_phases(
            [p for p in phases if p.get("exam_cycle_id") == current.get("id")],
            sections_by_phase,
        )
        if cycle_phases:
            return {
                "source": "cycle",
                "cycle_name": current.get("cycle_name"),
                "phases": cycle_phases,
            }

    template_phases = _shape_phases(
        [p for p in phases if p.get("exam_cycle_id") is None], sections_by_phase
    )
    if template_phases:
        return {"source": "template", "cycle_name": None, "phases": template_phases}
    return None
