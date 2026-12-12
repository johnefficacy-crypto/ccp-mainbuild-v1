"""COV-RESECT-1 — read model for placing coverage rows on their paper.

One read-only view of an exam's paper structure, as the coverage-placement
operator script needs it: the exam's cycles and the current one
(``work_queue.select_current_cycle``), every phase, and each phase's sections
with their answer mode, whether that mode is descriptive
(``marking.is_descriptive``, never the label), sort order and the subjects the
section draws from (``exam_phase_section_subjects``, primary first).

Nothing here writes. A failed read raises (``DatabaseError``) so the script
never plans against a partial structure.
"""
from __future__ import annotations

from typing import Any

from app.db.utils import execute_or_raise
from app.exam_intelligence.diagnostics import (
    _fetch_all,
    section_structure_completeness,
    section_subject_ids,
)
from app.exam_intelligence.work_queue import select_current_cycle
from app.study_os.marking import is_descriptive


def _order(value: Any) -> int:
    return value if isinstance(value, int) else 0


def load_placement_structure(sb, exam_id: str) -> dict[str, Any]:
    cycles = execute_or_raise(
        "exam_cycles.select_for_placement",
        lambda: _fetch_all(
            lambda: sb.table("exam_cycles").select("id, exam_id, status, year").eq("exam_id", exam_id)
        ),
    )
    current = select_current_cycle(cycles)
    phases = execute_or_raise(
        "exam_phases.select_for_placement",
        lambda: _fetch_all(
            lambda: sb.table("exam_phases")
            .select("id, exam_id, exam_cycle_id, phase_name, phase_slug, phase_order")
            .eq("exam_id", exam_id)
        ),
    )
    structure = execute_or_raise(
        "section_structure_completeness",
        lambda: section_structure_completeness(sb, exam_id),
    )
    sections = list(structure.get("sections") or [])
    phase_ids = [p["id"] for p in phases]
    sort_rows: list[dict] = []
    if phase_ids:
        sort_rows = execute_or_raise(
            "exam_phase_sections.select_sort_order_for_placement",
            lambda: _fetch_all(
                lambda: sb.table("exam_phase_sections").select("id, sort_order").in_("exam_phase_id", phase_ids)
            ),
        )
    sort_order = {r.get("id"): r.get("sort_order") for r in sort_rows}
    subjects = section_subject_ids(sb, sections) if sections else {}

    by_phase: dict[str, list[dict]] = {}
    for s in sections:
        sid = s.get("section_id")
        by_phase.setdefault(s.get("exam_phase_id"), []).append({
            "section_id": sid,
            "section_label": s.get("section_label"),
            "sort_order": sort_order.get(sid),
            "answer_mode": s.get("answer_mode"),
            "is_descriptive": is_descriptive(s.get("answer_mode")),
            "primary_subject_id": s.get("subject_id"),
            "subject_ids": list(subjects.get(sid) or [s.get("subject_id")]),
        })

    out_phases = []
    for p in sorted(phases, key=lambda p: (_order(p.get("phase_order")), str(p.get("id")))):
        secs = sorted(by_phase.get(p["id"], []),
                      key=lambda s: (_order(s.get("sort_order")), str(s.get("section_id"))))
        out_phases.append({
            "id": p["id"],
            "exam_cycle_id": p.get("exam_cycle_id"),
            "phase_name": p.get("phase_name"),
            "phase_slug": p.get("phase_slug"),
            "phase_order": p.get("phase_order"),
            "sections": secs,
        })
    return {
        "exam_id": exam_id,
        "cycles": [
            {"id": c.get("id"), "status": c.get("status"), "year": c.get("year")}
            for c in sorted(cycles, key=lambda c: str(c.get("id")))
        ],
        "current_cycle": (
            {"id": current.get("id"), "status": current.get("status"), "year": current.get("year")}
            if current else None
        ),
        "phases": out_phases,
    }
