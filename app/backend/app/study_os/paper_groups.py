"""SYL-GROUP-1 — the exam paper (section) a covered topic is shown under.

Shared by the Syllabus Roadmap and the Subject Hub list so both surfaces show
the same headings.

RULES (C1, 2026-12-11)
    Heading   A coverage row with ``section_id`` is shown under its section's
              ``exam_phase_sections.section_label`` (migration 030:77-93). A row
              without one keeps today's behaviour: its subject's name.
    Prefix    When the shown coverage spans more than one phase of the exam
              (distinct ``exam_phases.phase_name``), every section heading is
              prefixed "<phase_name> · <section_label>"; otherwise the plain label.
    Identity  The group key is the heading text, so same-labelled sections of
              two phases that share a phase name (a cycle-less template beside
              its cycle-attached twin) read as the one paper they are.
    Canonical Coverage is COV-PHASE-01's one-row-per-topic set, so a topic sits
              under exactly one paper; nothing here duplicates a topic.

Shared QRE topics stay shared: the topic's coverage row — the exam's paper —
decides the heading, never the topic's subject.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Iterable

GROUP_SECTION = "section"
GROUP_SUBJECT = "subject"
PHASE_SEPARATOR = " · "

_IN_CHUNK = 100


@dataclass(frozen=True)
class Group:
    key: str
    type: str
    label: str
    order: tuple  # sort key: section groups first, by phase order then section order


@dataclass(frozen=True)
class SectionInfo:
    label: str
    phase_name: str | None
    phase_order: int
    sort_order: int


def _chunks(ids: list[str]) -> Iterable[list[str]]:
    for i in range(0, len(ids), _IN_CHUNK):
        yield ids[i : i + _IN_CHUNK]


def load_section_info(
    read_all: Callable[..., list[dict[str, Any]]], supabase: Any, section_ids: Iterable[Any]
) -> dict[str, SectionInfo]:
    """``{section_id: SectionInfo}`` for the given sections. Raises via ``read_all``.

    ``read_all(fetch, op=...)`` is the caller's paginating reader, so a failed
    read surfaces the way that caller already fails (503 on the roadmap).
    """
    ids = sorted({str(s) for s in section_ids if s})
    if not ids:
        return {}
    sections: list[dict[str, Any]] = []
    for chunk in _chunks(ids):
        sections += read_all(
            lambda a, b, c=chunk: (
                supabase.table("exam_phase_sections")
                .select("id, exam_phase_id, section_label, sort_order", count="exact")
                .in_("id", c)
                .order("id")
                .range(a, b)
                .execute()
            ),
            op="paper_groups.exam_phase_sections",
        )
    phase_ids = sorted({str(s["exam_phase_id"]) for s in sections if s.get("exam_phase_id")})
    phases: dict[str, dict[str, Any]] = {}
    for chunk in _chunks(phase_ids):
        for p in read_all(
            lambda a, b, c=chunk: (
                supabase.table("exam_phases")
                .select("id, phase_name, phase_order", count="exact")
                .in_("id", c)
                .order("id")
                .range(a, b)
                .execute()
            ),
            op="paper_groups.exam_phases",
        ):
            if p.get("id"):
                phases[str(p["id"])] = p
    out: dict[str, SectionInfo] = {}
    for s in sections:
        label = (s.get("section_label") or "").strip()
        if not s.get("id") or not label:
            continue
        phase = phases.get(str(s.get("exam_phase_id"))) or {}
        out[str(s["id"])] = SectionInfo(
            label=label,
            phase_name=(phase.get("phase_name") or "").strip() or None,
            phase_order=int(phase.get("phase_order") or 0),
            sort_order=int(s.get("sort_order") or 0),
        )
    return out


def spans_phases(rows: Iterable[dict[str, Any]], sections: dict[str, SectionInfo]) -> bool:
    """True when the shown rows' sections belong to more than one named phase."""
    names = {
        sections[str(r["section_id"])].phase_name.casefold()
        for r in rows
        if r.get("section_id")
        and str(r["section_id"]) in sections
        and sections[str(r["section_id"])].phase_name
    }
    return len(names) > 1


def group_for(
    row: dict[str, Any] | None,
    *,
    subject_id: str | None,
    subject_name: str,
    sections: dict[str, SectionInfo],
    prefix_phase: bool,
) -> Group:
    """The heading for one covered topic (its canonical coverage row)."""
    info = sections.get(str(row.get("section_id"))) if row and row.get("section_id") else None
    if info is not None:
        label = info.label
        if prefix_phase and info.phase_name:
            label = f"{info.phase_name}{PHASE_SEPARATOR}{info.label}"
        return Group(
            key=f"{GROUP_SECTION}:{label.casefold()}",
            type=GROUP_SECTION,
            label=label,
            order=(0, info.phase_order, info.sort_order, label.casefold()),
        )
    name = subject_name or ""
    return Group(
        key=f"{GROUP_SUBJECT}:{subject_id or ''}",
        type=GROUP_SUBJECT,
        label=name,
        order=(1, 0, 0, name.casefold()),
    )
