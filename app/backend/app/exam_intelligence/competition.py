"""Competition Intelligence read helpers (Phase 12).

Reads ``exam_competition_metrics`` rows that have cleared review
(``reviewer_status in ('reviewed', 'locked')``) and shapes them into the
time series the aspirant-facing Exam Intelligence page consumes:

* ``competition_series``  - one row per (cycle, phase, stream) with
  vacancy, applicant count, selection ratio and the raw cutoff /
  difficulty payloads. ``stream_id`` NULL = exam-wide (EI-VC-2 VC-D2).
* ``cutoff_series``       - flattened {category -> [{year, marks, phase}]}
  built from the ``cutoff_trend`` jsonb. Convention for the jsonb shape::

      {
        "<category>": <number>,            -- single cutoff for the cycle
        "<category>": [<n1>, <n2>, ...]    -- multi-stage cutoffs ordered
      }

  Anything else is ignored. The function is forgiving so admin-entered
  rows that don't match the convention silently degrade rather than
  poison the response.
* ``vacancy_series``      - {category -> [{year, count}]} built from
  ``vacancy_by_category`` jsonb + ``vacancy_total``.

EI-VC-5 (VC-D29, VC-D30), read from a cycle_summary row's ``metadata``:

* ``vacancy_basis`` on every series entry and vacancy point: ``final`` |
  ``advertised``; an absent key on a row with ``vacancy_total`` reads as
  ``final``; None when the row has no vacancy figure.
* ``cutoffs_status`` on every series entry: None, or
  ``{status: "not_published", note, phases: [{phase_slug, phase_name}],
  conducting_body}`` — ``phases`` empty when the whole cycle is unpublished.
  It rides on ``competition_series`` (one per cycle and stream), never inside
  ``cutoff_series``, whose keys are categories.

No AI. No inference. Empty inputs → empty payloads.
"""
from __future__ import annotations

import logging
from typing import Any, Callable

from app.exam_intelligence.candidate_counts import derive_rates, ratio_denominator

logger = logging.getLogger("career_copilot.exam_intelligence.competition")

_READY_STATUSES = ("reviewed", "locked")


def _safe(call: Callable[[], Any], default: Any = None) -> Any:
    try:
        return call()
    except Exception as exc:  # noqa: BLE001
        logger.warning("competition read failed: %s", exc)
        return default


def _cycle_year(cycle: dict[str, Any] | None) -> int | None:
    if not cycle:
        return None
    raw = cycle.get("year")
    try:
        return int(raw) if raw is not None else None
    except (TypeError, ValueError):
        return None


def _coerce_number(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _load_cycles(supabase: Any, exam_id: str) -> dict[str, dict[str, Any]]:
    rows = _safe(
        lambda: (
            supabase.table("exam_cycles")
            .select("id, exam_id, year, cycle_name, status, application_start, application_end, exam_start, exam_end")
            .eq("exam_id", exam_id)
            .limit(200)
            .execute()
            .data
        ),
        default=[],
    ) or []
    return {r["id"]: r for r in rows if r.get("id")}


def _load_phases(supabase: Any, exam_id: str) -> dict[str, dict[str, Any]]:
    rows = _safe(
        lambda: (
            supabase.table("exam_phases")
            .select("id, exam_id, exam_cycle_id, phase_name, phase_slug, phase_order")
            .eq("exam_id", exam_id)
            .limit(200)
            .execute()
            .data
        ),
        default=[],
    ) or []
    return {r["id"]: r for r in rows if r.get("id")}


def _load_streams(supabase: Any, exam_id: str) -> dict[str, dict[str, Any]]:
    rows = _safe(
        lambda: (
            supabase.table("exam_streams")
            .select("id, exam_id, stream_key, name")
            .eq("exam_id", exam_id)
            .limit(200)
            .execute()
            .data
        ),
        default=[],
    ) or []
    return {r["id"]: r for r in rows if r.get("id")}


def _load_metrics(supabase: Any, exam_id: str) -> list[dict[str, Any]]:
    rows = _safe(
        lambda: (
            supabase.table("exam_competition_metrics")
            .select(
                "id, exam_id, exam_cycle_id, exam_phase_id, stream_id, score_basis, "
                "vacancy_total, vacancy_by_category, applicant_count, "
                "selection_ratio, cutoff_trend, difficulty_trend, "
                "cutoff_by_category, difficulty_assessment, metric_kind, "
                "is_current_published, "
                "competition_pressure_score, source_basis, confidence_score, "
                "reviewer_status, metadata, created_at"
            )
            .eq("exam_id", exam_id)
            .in_("reviewer_status", list(_READY_STATUSES))
            .limit(500)
            .execute()
            .data
        ),
        default=[],
    ) or []
    return list(rows)


def _metadata(row: dict[str, Any]) -> dict[str, Any]:
    meta = row.get("metadata")
    return meta if isinstance(meta, dict) else {}


def _vacancy_basis(row: dict[str, Any]) -> str | None:
    """VC-D29: the row's ``metadata.vacancy_basis``; absent on a row with a
    vacancy_total -> ``final``; None when there is nothing to qualify."""
    basis = _metadata(row).get("vacancy_basis")
    if basis in ("final", "advertised"):
        return basis
    return "final" if row.get("vacancy_total") is not None else None


def _cutoffs_status(
    row: dict[str, Any], phases: dict[str, dict[str, Any]],
) -> dict[str, Any] | None:
    """VC-D30: ``{status, note, phases}`` when the row says the cycle's cutoffs
    were not published (``phases`` empty = the whole cycle), else None. Phase
    names come from the cycle's own phases; an unknown slug keeps a null name."""
    meta = _metadata(row)
    if meta.get("cutoffs_status") != "not_published":
        return None
    cycle_id = row.get("exam_cycle_id")
    names: dict[str, Any] = {}
    for p in phases.values():
        slug = p.get("phase_slug")
        if slug and p.get("exam_cycle_id") in (cycle_id, None) and names.get(slug) is None:
            names[slug] = p.get("phase_name")
    listed = meta.get("cutoffs_not_published_phases")
    return {
        "status": "not_published",
        "note": meta.get("cutoffs_status_note"),
        "phases": [{"phase_slug": s, "phase_name": names.get(s)}
                   for s in (listed if isinstance(listed, list) else []) if isinstance(s, str)],
    }


def _conducting_body(supabase: Any, exam_id: str) -> str | None:
    """The exam's conducting organisation, by short name when it has one
    (``IBPS``), for "Not published by <body>". None when unknown."""
    exams = _safe(
        lambda: supabase.table("exams").select("id, conducting_organization_id")
        .eq("id", exam_id).limit(1).execute().data,
        default=[],
    ) or []
    org_id = exams[0].get("conducting_organization_id") if exams else None
    if not org_id:
        return None
    orgs = _safe(
        lambda: supabase.table("organizations").select("id, name, short_name")
        .eq("id", org_id).limit(1).execute().data,
        default=[],
    ) or []
    if not orgs:
        return None
    return (orgs[0].get("short_name") or "").strip() or (orgs[0].get("name") or "").strip() or None


def _select_current(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The shared current-row selector (OD-10): rows disposed with a
    metric_kind use ``is_current_published`` as the single source of truth —
    no per-reader "pick best" heuristic. Legacy rows with metric_kind IS NULL
    (pre-migration-216 or awaiting operator triage) fall back to being
    included as-is so existing verified data does not vanish.
    """
    out: list[dict[str, Any]] = []
    for r in rows:
        if r.get("metric_kind") is not None:
            if r.get("is_current_published"):
                out.append(r)
        else:
            out.append(r)
    return out


def competition_series(supabase: Any, exam_id: str) -> list[dict[str, Any]]:
    """Return verified competition metrics, newest cycle last.

    A (cycle, phase) scope may now be represented by up to two disposed rows
    — a ``cycle_summary`` (vacancy/pressure) and a ``phase_cutoff``
    (cutoff/difficulty) — which are merged into one series entry per
    (cycle, phase) so existing consumers see one row as before.
    """
    if not exam_id:
        return []
    metrics = _select_current(_load_metrics(supabase, exam_id))
    if not metrics:
        return []
    cycles = _load_cycles(supabase, exam_id)
    phases = _load_phases(supabase, exam_id)
    streams = _load_streams(supabase, exam_id)

    # Merge key (cycle, phase, stream): two streams of one phase are two
    # entries, never one (EI-VC-2). stream None = exam-wide.
    merged: dict[tuple[Any, Any, Any], dict[str, Any]] = {}

    def _entry(cycle_id: Any, phase_id: Any, stream_id: Any = None) -> dict[str, Any]:
        key = (cycle_id, phase_id, stream_id)
        if key not in merged:
            cycle = cycles.get(cycle_id or "")
            phase = phases.get(phase_id or "")
            stream = streams.get(stream_id or "")
            merged[key] = {
                "id": None,
                "cycle_id": cycle_id,
                "cycle_year": _cycle_year(cycle),
                "cycle_name": (cycle or {}).get("cycle_name"),
                "cycle_status": (cycle or {}).get("status"),
                "phase_id": phase_id,
                "phase_name": (phase or {}).get("phase_name"),
                "phase_slug": (phase or {}).get("phase_slug"),
                "phase_order": (phase or {}).get("phase_order"),
                "stream_id": stream_id,
                "stream_key": (stream or {}).get("stream_key"),
                "stream_name": (stream or {}).get("name"),
                "score_basis": None,
                "vacancy_total": None,
                "vacancy_by_category": {},
                "applicant_count": None,
                "selection_ratio": None,
                "cutoff_trend": {},
                "difficulty_trend": {},
                "cutoff_by_category": {},
                "difficulty_assessment": {},
                "competition_pressure_score": None,
                "source_basis": None,
                "confidence_score": None,
                "reviewer_status": None,
                # Ratio contract, PR-2 half (resolutions §1.2 atomic switch):
                # derived below from reviewed/locked exam_candidate_counts
                # (prefer appeared -> applied -> null). Never derived from
                # the ambiguous legacy applicant_count.
                "selection_rate": None,
                "candidates_per_vacancy": None,
                "ratio_denominator": None,
                # EI-VC-5: final | advertised | None (VC-D29); not-published
                # cutoffs for this cycle and stream (VC-D30).
                "vacancy_basis": None,
                "cutoffs_status": None,
            }
        return merged[key]

    for row in metrics:
        kind = row.get("metric_kind")
        cycle_id = row.get("exam_cycle_id")
        stream_id = row.get("stream_id")
        if kind == "cycle_summary":
            e = _entry(cycle_id, None, stream_id)
            e["id"] = row.get("id")
            e["vacancy_total"] = row.get("vacancy_total")
            e["vacancy_by_category"] = row.get("vacancy_by_category") or {}
            e["vacancy_basis"] = _vacancy_basis(row)
            e["cutoffs_status"] = _cutoffs_status(row, phases)
            e["applicant_count"] = row.get("applicant_count")
            e["selection_ratio"] = row.get("selection_ratio")
            e["competition_pressure_score"] = row.get("competition_pressure_score")
            e["source_basis"] = row.get("source_basis")
            e["confidence_score"] = row.get("confidence_score")
            e["reviewer_status"] = row.get("reviewer_status")
            # Also project onto every phase entry already seen for this
            # (cycle, stream) so phase rows keep vacancy visibility (vacancy
            # is cycle-level, per stream).
            for (c_id, p_id, s_id), other in merged.items():
                if c_id == cycle_id and p_id is not None and s_id == stream_id:
                    other["vacancy_total"] = e["vacancy_total"]
                    other["vacancy_by_category"] = e["vacancy_by_category"]
                    other["vacancy_basis"] = e["vacancy_basis"]
                    other["applicant_count"] = e["applicant_count"]
                    other["selection_ratio"] = e["selection_ratio"]
                    other["competition_pressure_score"] = e["competition_pressure_score"]
        elif kind == "phase_cutoff":
            e = _entry(cycle_id, row.get("exam_phase_id"), stream_id)
            e["score_basis"] = row.get("score_basis")
            e["cutoff_trend"] = row.get("cutoff_trend") or {}
            e["difficulty_trend"] = row.get("difficulty_trend") or {}
            e["cutoff_by_category"] = row.get("cutoff_by_category") or {}
            e["difficulty_assessment"] = row.get("difficulty_assessment") or {}
            if e["id"] is None:
                e["id"] = row.get("id")
                e["source_basis"] = row.get("source_basis")
                e["confidence_score"] = row.get("confidence_score")
                e["reviewer_status"] = row.get("reviewer_status")
            # Inherit vacancy from an already-merged cycle_summary sibling of
            # the same stream.
            sibling = merged.get((cycle_id, None, stream_id))
            if sibling:
                e["vacancy_total"] = sibling["vacancy_total"]
                e["vacancy_by_category"] = sibling["vacancy_by_category"]
                e["vacancy_basis"] = sibling["vacancy_basis"]
                e["applicant_count"] = sibling["applicant_count"]
                e["selection_ratio"] = sibling["selection_ratio"]
                e["competition_pressure_score"] = sibling["competition_pressure_score"]
        else:
            # Legacy undisposed row (metric_kind IS NULL): surface as-is,
            # exactly as before migration 216.
            e = _entry(cycle_id, row.get("exam_phase_id"))
            e["id"] = row.get("id")
            e["vacancy_total"] = row.get("vacancy_total")
            e["vacancy_by_category"] = row.get("vacancy_by_category") or {}
            e["vacancy_basis"] = _vacancy_basis(row)
            e["applicant_count"] = row.get("applicant_count")
            e["selection_ratio"] = row.get("selection_ratio")
            e["cutoff_trend"] = row.get("cutoff_trend") or {}
            e["difficulty_trend"] = row.get("difficulty_trend") or {}
            e["competition_pressure_score"] = row.get("competition_pressure_score")
            e["source_basis"] = row.get("source_basis")
            e["confidence_score"] = row.get("confidence_score")
            e["reviewer_status"] = row.get("reviewer_status")

    out = list(merged.values())
    if any(e["cutoffs_status"] for e in out):
        body = _conducting_body(supabase, exam_id)
        for e in out:
            if e["cutoffs_status"]:
                e["cutoffs_status"]["conducting_body"] = body
    for e in out:
        # selection_ratio is the deprecated-in-place key (still served
        # verbatim for external-client compatibility); selection_ratio_legacy
        # is the same value under its explicit legacy name (resolutions §1.2).
        e["selection_ratio_legacy"] = e.get("selection_ratio")
        # Ratio contract, PR-2 half (resolutions §1.2 atomic switch): the
        # denominator now comes from reviewed/locked exam_candidate_counts
        # (prefer appeared -> applied -> null) — never the legacy
        # applicant_count. Every entry in this series is looked up
        # individually so a cycle with no candidate-count data yet simply
        # keeps the null contract rather than falling back silently.
        #
        # Granularity is explicit (no cross-phase heuristic — PD-2): a cycle-
        # level entry (phase_id None) uses ONLY a cycle aggregate; a phase
        # entry uses that phase's appeared count (then the cycle applied
        # aggregate), so a Mains row never borrows a Prelims denominator.
        denom_value, denom_label, _src = ratio_denominator(
            supabase, exam_id, e.get("cycle_id"), target_phase_id=e.get("phase_id")
        )
        e["ratio_denominator"] = denom_label
        e["selection_rate"], e["candidates_per_vacancy"] = derive_rates(e.get("vacancy_total"), denom_value)

    def _sort_key(r: dict[str, Any]) -> tuple[int, str, str]:
        year = r.get("cycle_year")
        return (int(year) if isinstance(year, int) else -1, r.get("phase_slug") or "", r.get("stream_key") or "")

    out.sort(key=_sort_key)
    return out


def cutoff_series(series: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Flatten cutoff data across cycles into per-category points.

    Prefers the locked ``cutoff_by_category`` shape
    (``{category: {marks, max_marks?}}``, resolutions §1.5); falls back to
    the legacy ``cutoff_trend`` convention (bare number / list-of-numbers)
    for rows not yet disposed to the new shape. Result shape::

        {
          "general":  [{"year": 2024, "marks": 105.34, "max_marks": 200, "phase_slug": "prelims",
                        "phase_name": "Prelims", "phase_order": 1}, ...],
          "obc":      [...],
          ...
        }

    Every point carries its phase identity (``phase_slug`` / ``phase_name`` /
    ``phase_order``; all None for a cycle-level row) so a consumer can key by
    (year, phase) — two phases of one year are two points, never one.
    """
    out: dict[str, list[dict[str, Any]]] = {}
    for row in series:
        year = row.get("cycle_year")
        if year is None:
            continue
        phase_slug = row.get("phase_slug")
        phase = {
            "phase_slug": phase_slug,
            "phase_name": row.get("phase_name"),
            "phase_order": row.get("phase_order"),
            "stream_id": row.get("stream_id"),
            "stream_key": row.get("stream_key"),
            "stream_name": row.get("stream_name"),
            "score_basis": row.get("score_basis"),
        }
        by_cat = row.get("cutoff_by_category") or {}
        if isinstance(by_cat, dict) and by_cat:
            for category, val in by_cat.items():
                if not isinstance(val, dict):
                    continue
                marks = _coerce_number(val.get("marks"))
                if marks is None:
                    continue
                point: dict[str, Any] = {"year": year, "marks": marks, **phase}
                max_marks = _coerce_number(val.get("max_marks"))
                if max_marks is not None:
                    point["max_marks"] = max_marks
                sections = val.get("sections")
                if isinstance(sections, dict):
                    clean = {
                        str(label): n
                        for label, n in ((k, _coerce_number(v)) for k, v in sections.items())
                        if n is not None
                    }
                    if clean:
                        point["sections"] = clean
                point["qualifying_only"] = val.get("qualifying_only") is True
                out.setdefault(str(category).lower(), []).append(point)
            continue
        trend = row.get("cutoff_trend") or {}
        if not isinstance(trend, dict):
            continue
        for category, raw in trend.items():
            if isinstance(raw, list):
                # Multi-stage: take the last meaningful number.
                values = [_coerce_number(v) for v in raw]
                marks = next((v for v in reversed(values) if v is not None), None)
            else:
                marks = _coerce_number(raw)
            if marks is None:
                continue
            out.setdefault(str(category).lower(), []).append(
                {"year": year, "marks": marks, **phase}
            )
    for points in out.values():
        points.sort(key=lambda p: (p.get("year") or 0, p.get("phase_slug") or "", p.get("stream_key") or ""))
    return out


def cutoff_direction(points: list[dict[str, Any]]) -> str | None:
    """Derive a qualitative direction ("rising"/"flat"/"falling") at READ TIME
    ONLY (resolutions OD-3) — never stored. Requires >= 2 points that share
    the same phase and a non-null max_marks (comparable cycles); otherwise
    returns None rather than guessing.
    """
    comparable = [p for p in points if p.get("max_marks") is not None]
    by_phase: dict[Any, list[dict[str, Any]]] = {}
    for p in comparable:
        by_phase.setdefault(p.get("phase_slug"), []).append(p)
    best: list[dict[str, Any]] | None = None
    for pts in by_phase.values():
        if len(pts) >= 2 and (best is None or len(pts) > len(best)):
            best = pts
    if not best or len(best) < 2:
        return None
    ordered = sorted(best, key=lambda p: p.get("year") or 0)
    first, last = ordered[0], ordered[-1]
    if first.get("max_marks") != last.get("max_marks"):
        return None
    delta = last["marks"] - first["marks"]
    if abs(delta) < 1e-9:
        return "flat"
    return "rising" if delta > 0 else "falling"


def vacancy_series(series: list[dict[str, Any]]) -> dict[str, Any]:
    """Build vacancy-by-year series.

    Returns::

        {
          "total":      [{"year": 2023, "count": 1105}, ...],
          "by_category": {
            "general": [{"year": 2023, "count": 442}, ...],
            ...
          }
        }

    When multiple phases exist for the same cycle we collapse on the
    earliest phase row (vacancy is a cycle-level figure, not a phase-level
    one — duplicates would double-count). Streams are kept apart: one point
    per (cycle, stream), each carrying ``stream_id``/``stream_key``/
    ``stream_name`` (None = exam-wide). A cycle with no figure has no point —
    never a 0.
    """
    seen_cycles: set[Any] = set()
    total_points: list[dict[str, Any]] = []
    by_cat: dict[str, list[dict[str, Any]]] = {}

    for row in series:
        cycle_key = (row.get("cycle_id"), row.get("stream_id"))
        year = row.get("cycle_year")
        if year is None or cycle_key in seen_cycles:
            continue
        seen_cycles.add(cycle_key)
        stream = {
            "stream_id": row.get("stream_id"),
            "stream_key": row.get("stream_key"),
            "stream_name": row.get("stream_name"),
            # A by-category-only figure with no basis key is unqualified (None).
            "vacancy_basis": row.get("vacancy_basis"),
        }
        if row.get("vacancy_total") is not None:
            total_points.append({"year": year, "count": int(row["vacancy_total"]), **stream})
        cat_map = row.get("vacancy_by_category") or {}
        if isinstance(cat_map, dict):
            for category, raw in cat_map.items():
                count = _coerce_number(raw)
                if count is None:
                    continue
                by_cat.setdefault(str(category).lower(), []).append(
                    {"year": year, "count": int(count), **stream}
                )

    total_points.sort(key=lambda p: (p.get("year") or 0, p.get("stream_key") or ""))
    for points in by_cat.values():
        points.sort(key=lambda p: (p.get("year") or 0, p.get("stream_key") or ""))
    return {"total": total_points, "by_category": by_cat}
