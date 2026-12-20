"""Mission Control / engine-trace status for exam intelligence."""
from __future__ import annotations

import copy
import logging
import threading
import time
from typing import Any, Callable

from app.exam_intelligence.competition import (
    competition_series,
    cutoff_series,
    vacancy_series,
)
from app.exam_intelligence.coverage import (
    locked_coverage_row_count,
    locked_topic_coverage_summary,
    verified_pyq_topic_counts,
    verified_pyq_topic_counts_agg,
)
from app.exam_intelligence.lookup import resolve_exam_by_id, resolve_exam_by_slug
from app.exam_intelligence.pattern import exam_pattern
from app.exam_intelligence.pyq_papers import difficulty_heatmap_agg, verified_pyq_papers_agg

logger = logging.getLogger("career_copilot.exam_intelligence.status")


def _safe(call: Callable[[], Any], default: Any = None) -> Any:
    try:
        return call()
    except Exception as exc:  # noqa: BLE001
        logger.warning("exam_intelligence status read failed: %s", exc)
        return default


def _resolve(supabase: Any, exam_id_or_slug: str | None) -> dict[str, Any] | None:
    if not exam_id_or_slug:
        return None
    # Slugs look like "ssc-cgl"; uuids contain hyphens too. Try id first
    # (uuid is 36 chars), then slug as fallback.
    candidate = str(exam_id_or_slug)
    # allow_inactive: this is a diagnostic read that reports what intelligence
    # exists for an exam; operators build up draft exams (is_active=false, see
    # migration 244) and must be able to see their coverage/PYQ counts. It
    # produces no learner plan, so a retired exam is safe to describe here.
    if len(candidate) == 36 and candidate.count("-") == 4:
        exam = resolve_exam_by_id(supabase, candidate, allow_inactive=True)
        if exam:
            return exam
    return resolve_exam_by_slug(supabase, candidate, allow_inactive=True)


def _verified_syllabus_count(supabase: Any, exam_id: str) -> int:
    """Verified syllabus mentions of the exam, by the server's exact count.

    Was ``len()`` of a ``.limit(5000)`` read: every row crossed the wire to be
    counted, and PostgREST's ``db-max-rows`` (1 000) capped the answer anyway.
    """
    resp = _safe(
        lambda: (
            supabase.table("syllabus_topic_mentions")
            .select("id", count="exact")
            .eq("exam_id", exam_id)
            .eq("reviewer_status", "verified")
            .limit(1)
            .execute()
        ),
        default=None,
    )
    if resp is None:
        return 0
    count = getattr(resp, "count", None)
    if isinstance(count, int):
        return count
    return len(getattr(resp, "data", None) or [])


def exam_intelligence_status(
    supabase: Any, exam_id_or_slug: str | None
) -> dict[str, Any]:
    """Return ``{available, exam_id, exam_slug, exam_name, exam_family_id, ...counts}``.

    ``available`` is true ONLY when at least one of:
      - verified topic coverage row,
      - verified PYQ topic tag,
      - verified syllabus mention,
    exists. No verified data → ``available=False``.

    ``exam_family_id`` is exposed so downstream consumers (mission-
    control's ``_load_exam_context``) don't have to re-resolve the
    exam row by slug or id — that read was a duplicate in prod logs.
    """
    exam = _resolve(supabase, exam_id_or_slug)
    if not exam:
        return {
            "available": False,
            "exam_id": None,
            "exam_slug": exam_id_or_slug,
            "exam_name": None,
            "exam_family_id": None,
            "verified_topics": 0,
            "verified_pyq_tags": 0,
            "verified_syllabus_mentions": 0,
        }

    exam_id = exam.get("id")
    coverage = locked_topic_coverage_summary(supabase, exam_id) or []
    pyq_counts = verified_pyq_topic_counts(supabase, exam_id) or {}
    syllabus_verified = _verified_syllabus_count(supabase, exam_id)
    verified_pyq_tags = sum(pyq_counts.values())

    available = bool(coverage) or verified_pyq_tags > 0 or syllabus_verified > 0
    return {
        "available": available,
        "exam_id": exam_id,
        "exam_slug": exam.get("slug"),
        "exam_name": exam.get("name"),
        "exam_family_id": exam.get("exam_family_id"),
        "verified_topics": len(coverage),
        "verified_pyq_tags": verified_pyq_tags,
        "verified_syllabus_mentions": syllabus_verified,
    }


_EMPTY_HEATMAP = {"buckets": ["easy", "medium", "hard", "unknown"], "rows": [], "verified_question_count": 0}

# ── Summary cache (EI-PERF-1) ────────────────────────────────────────────────
# The summary is built only from verified / locked / published data, read with
# the service role, and takes no input from the caller but the exam: it is the
# same for every user, so one in-process copy per exam is safe to share.
SUMMARY_TTL_S = 300.0
_summary_lock = threading.Lock()
_summary_by_exam: dict[str, tuple[float, dict[str, Any]]] = {}  # exam id -> (expires, payload)
_exam_by_key: dict[str, tuple[float, str]] = {}  # requested slug/id -> (expires, exam id)


def invalidate_summary_cache(target: str | None = None) -> None:
    """Drop cached summaries: all of them, or the one ``target`` (slug or id) names."""
    with _summary_lock:
        if target is None:
            _summary_by_exam.clear()
            _exam_by_key.clear()
            return
        exam_id = (_exam_by_key.get(target) or (0.0, target))[1]
        _summary_by_exam.pop(exam_id, None)
        for key in [k for k, (_, eid) in _exam_by_key.items() if eid == exam_id or k == target]:
            _exam_by_key.pop(key, None)


def _cached_summary(key: str, now: float) -> dict[str, Any] | None:
    with _summary_lock:
        alias = _exam_by_key.get(key)
        if not alias or alias[0] <= now:
            return None
        entry = _summary_by_exam.get(alias[1])
        if not entry or entry[0] <= now:
            return None
        return entry[1]


def _store_summary(keys: list[str], exam_id: str, payload: dict[str, Any], now: float) -> None:
    expires = now + SUMMARY_TTL_S
    with _summary_lock:
        _summary_by_exam[exam_id] = (expires, payload)
        for key in keys:
            if key:
                _exam_by_key[key] = (expires, exam_id)


def server_timing_header(timings: dict[str, Any]) -> str:
    """``Server-Timing`` value: ``name;dur=ms`` per section, ``cache;desc=hit|miss``."""
    parts = [f"{name};dur={ms:.1f}" for name, ms in timings.items() if isinstance(ms, (int, float))]
    if timings.get("cache"):
        parts.append(f'cache;desc="{timings["cache"]}"')
    return ", ".join(parts)


def _empty_summary() -> dict[str, Any]:
    return {
        "exam": None,
        "available": False,
        "verified_syllabus_mentions": 0,
        "competition_series": [],
        "cutoff_series": {},
        "vacancy_series": {"total": [], "by_category": {}},
        "category_labels": {},
        "pyq_papers": [],
        "difficulty_heatmap": copy.deepcopy(_EMPTY_HEATMAP),
        "pattern": None,
        "verified_only": True,
    }


def category_labels(supabase: Any, codes: set[str]) -> dict[str, dict[str, Any]] | None:
    """CAT-STATE-1 (CS-e): ``{code: {label, axis}}`` from
    ``reservation_categories`` for the category codes the series carry. None
    when the read fails (the section then counts as failed, so the summary is
    not cached and the page falls back to its local labels)."""
    if not codes:
        return {}
    try:
        rows = (
            supabase.table("reservation_categories")
            .select("code, label, category_axis")
            .in_("code", sorted(codes))
            .execute()
            .data
        ) or []
    except Exception:  # noqa: BLE001
        logger.exception("reservation_categories label read failed")
        return None
    return {
        r["code"]: {"label": r.get("label"), "axis": r.get("category_axis")}
        for r in rows
        if r.get("code") in codes and r.get("label")
    }


def exam_intelligence_summary(
    supabase: Any,
    exam_id_or_slug: str | None,
    *,
    timings: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return the full read-summary contract used by /api/exam-intelligence/exams/{slug}.

    Served from a per-exam in-process cache for ``SUMMARY_TTL_S``; a summary
    with a failed section is never cached. ``timings`` (if given) receives
    milliseconds per section plus ``cache`` = ``hit`` / ``miss``.

    The payload carries what the exam page reads. ``topics`` (every locked
    coverage row) and ``verified_pyq_counts`` (a count per topic) are no longer
    sent: no consumer read them, and for upsc-cse they were most of a ~0.9 MB
    response. ``available`` is still computed from the same coverage and PYQ
    evidence.
    """
    timings = timings if timings is not None else {}
    started = time.perf_counter()
    key = str(exam_id_or_slug or "")

    def _done(payload: dict[str, Any]) -> dict[str, Any]:
        timings["total"] = (time.perf_counter() - started) * 1000.0
        logger.info(
            "exam_intelligence summary %s cache=%s %s",
            key, timings.get("cache"),
            " ".join(f"{k}={v:.1f}ms" for k, v in timings.items() if isinstance(v, (int, float))),
        )
        return payload

    cached = _cached_summary(key, time.monotonic()) if key else None
    if cached is not None:
        timings["cache"] = "hit"
        return _done(copy.deepcopy(cached))
    timings["cache"] = "miss"

    def _timed(name: str, call: Callable[[], Any]) -> Any:
        t0 = time.perf_counter()
        try:
            return call()
        finally:
            timings[name] = (time.perf_counter() - t0) * 1000.0

    exam = _timed("resolve", lambda: _resolve(supabase, exam_id_or_slug))
    if not exam:
        return _done(_empty_summary())

    exam_id = exam.get("id")
    coverage_rows = _timed("coverage", lambda: locked_coverage_row_count(supabase, exam_id))
    pyq_counts = _timed("pyq_counts", lambda: verified_pyq_topic_counts_agg(supabase, exam_id))
    syllabus_verified = _timed("syllabus", lambda: _verified_syllabus_count(supabase, exam_id))
    competition = _timed("competition", lambda: competition_series(supabase, exam_id))
    cutoffs = cutoff_series(competition)
    vacancies = vacancy_series(competition)
    series_codes = {*cutoffs, *((vacancies or {}).get("by_category") or {})}
    # Counted inside the competition section: the labels belong to its series.
    t_labels = time.perf_counter()
    labels = category_labels(supabase, series_codes)
    timings["competition"] = timings.get("competition", 0.0) + (time.perf_counter() - t_labels) * 1000.0
    pyq_papers = _timed("papers", lambda: verified_pyq_papers_agg(supabase, exam_id))
    heatmap = _timed("heatmap", lambda: difficulty_heatmap_agg(supabase, exam_id))
    # Exam pattern (EI-UI-1). Deliberately NOT part of `available`: that flag
    # means "verified PYQ / coverage / competition intelligence exists".
    pattern = _timed("pattern", lambda: exam_pattern(supabase, exam_id))

    failed = (
        coverage_rows is None or pyq_counts is None or pyq_papers is None or heatmap is None
        or labels is None
    )
    available = (
        bool(coverage_rows)
        or any((pyq_counts or {}).values())
        or syllabus_verified > 0
        or bool(competition)
        or bool(pyq_papers)
    )
    payload = {
        "exam": {
            "id": exam_id,
            "slug": exam.get("slug"),
            "name": exam.get("name"),
            "exam_type": exam.get("exam_type"),
        },
        "available": available,
        "verified_syllabus_mentions": syllabus_verified,
        "competition_series": competition,
        "cutoff_series": cutoffs,
        "vacancy_series": vacancies,
        "category_labels": labels or {},
        "pyq_papers": pyq_papers or [],
        "difficulty_heatmap": heatmap if heatmap is not None else copy.deepcopy(_EMPTY_HEATMAP),
        "pattern": pattern,
        "verified_only": True,
    }
    if failed:
        logger.warning("exam_intelligence summary for %s had a failed section; not cached", key)
    elif exam_id:
        _store_summary([key, str(exam_id), str(exam.get("slug") or "")], str(exam_id),
                       copy.deepcopy(payload), time.monotonic())
    return _done(payload)
