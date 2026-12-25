"""JOURNEY-2 — the date a learner is preparing for, for reading only.

Used by "My preparation" (``journey``) and the on-track verdict
(``cutoff_compare``). The planner, the plan timeline and Today keep
``exam_target_window.resolve_exam_target_window``: its result also picks the
planner's phase and pacing, so nothing here feeds back into it.

PRECEDENCE (locked, D1)
    1. ``official``  an announced date: the target window's date, else the
                     earliest upcoming ``exam_start`` of a verified cycle.
    2. ``learner``   the learner's own date (``user_exam_target_dates``),
                     while it is still ahead.
    3. ``estimate``  worked out from past verified cycles.

ESTIMATE (locked, D2; deterministic, never AI)
    From the last ≤5 past verified cycles with an ``exam_start``:
      * typical day = the median month and day, on a circular 365-day year so
        that December and January sit next to each other;
      * gap = the most recent gap in whole years, at least 1; one cycle has no
        gap and is taken as yearly;
      * estimate = the typical day nearest to (last exam + gap), moved on by
        the gap until it is after today.
    An exam held more than once a year (its last three cycles fall within
    ``MULTI_SESSION_SPAN_DAYS``) has no single typical day: the estimate is the
    next anniversary of its last two sessions.
    No past verified cycle, no estimate. Shown as a month, never as a day.
"""
from __future__ import annotations

import logging
from datetime import date, timedelta
from statistics import median
from typing import Any, Iterable

from app.study_os import exam_target_window

logger = logging.getLogger("career_copilot.study_os.learner_target")

TABLE = "user_exam_target_dates"

OFFICIAL = "official"
LEARNER = "learner"
ESTIMATE = "estimate"

MAX_CYCLES = 5
MAX_TARGET_YEARS = 3
MULTI_SESSION_SPAN_DAYS = 425
_YEAR = 365
_REFERENCE_YEAR = 2001  # not a leap year


class InvalidTargetDate(ValueError):
    """The learner's date is not in the future, or is too far away."""


# ─── pure helpers ───────────────────────────────────────────────────────────


def _to_date(value: Any) -> date | None:
    try:
        return date.fromisoformat(str(value)[:10]) if value else None
    except ValueError:
        return None


def add_years(day: date, years: int) -> date:
    """``day`` moved by whole years; 29 February becomes 28 February."""
    try:
        return day.replace(year=day.year + years)
    except ValueError:
        return day.replace(year=day.year + years, day=28)


def _day_of_year(day: date) -> int:
    """1–365, with 29 February read as 28 February."""
    if (day.month, day.day) == (2, 29):
        day = day.replace(day=28)
    return day.replace(year=_REFERENCE_YEAR).timetuple().tm_yday


def _typical_day_of_year(starts: Iterable[date]) -> int:
    """Median day of the year, the year being cut open at its widest empty gap."""
    days = sorted(_day_of_year(d) for d in starts)
    gaps = [
        (days[(i + 1) % len(days)] + (_YEAR if i + 1 == len(days) else 0)) - d
        for i, d in enumerate(days)
    ]
    cut = max(range(len(days)), key=lambda i: (gaps[i], i)) + 1
    opened = days[cut:] + [d + _YEAR for d in days[:cut]]
    return (int(median(opened)) - 1) % _YEAR + 1


def _on_day_of_year(year: int, day_of_year: int) -> date:
    ref = date(_REFERENCE_YEAR, 1, 1) + timedelta(days=day_of_year - 1)
    return ref.replace(year=year)


def estimate_exam_date(exam_starts: Iterable[date], today: date) -> date | None:
    """The next expected exam date from past ones (rules in the module text)."""
    starts = sorted({d for d in exam_starts if d and d <= today}, reverse=True)[:MAX_CYCLES]
    if not starts:
        return None
    last = starts[0]

    if len(starts) >= 3 and (last - starts[2]).days <= MULTI_SESSION_SPAN_DAYS:
        years = 1
        while True:
            ahead = [d for d in (add_years(s, years) for s in starts[:2]) if d > today]
            if ahead:
                return min(ahead)
            years += 1

    gap = max(1, round((last - starts[1]).days / 365.25)) if len(starts) > 1 else 1
    typical = _typical_day_of_year(starts)
    expected = add_years(last, gap)
    estimate = min(
        (_on_day_of_year(expected.year + n, typical) for n in (-1, 0, 1)),
        key=lambda d: abs((d - expected).days),
    )
    while estimate <= today:
        estimate = add_years(estimate, gap)
    return estimate


def validate_target_date(day: date, today: date) -> None:
    if day <= today:
        raise InvalidTargetDate("Choose a date in the future.")
    if day > add_years(today, MAX_TARGET_YEARS):
        raise InvalidTargetDate(f"Choose a date within the next {MAX_TARGET_YEARS} years.")


# ─── reads ──────────────────────────────────────────────────────────────────


def _cycle_starts(sb: Any, exam_id: str) -> list[tuple[date, str]]:
    """``(exam_start, status)`` of the verified cycles that have one."""
    try:
        rows = (sb.table("exam_cycles").select("exam_start, status")
                .eq("exam_id", exam_id).eq("reviewer_status", "verified").execute().data or [])
    except Exception:  # noqa: BLE001 — no estimate beats no page.
        logger.exception("learner target: cycle read failed for exam %s", exam_id)
        return []
    out = [(_to_date(r.get("exam_start")), str(r.get("status") or "")) for r in rows]
    return [(d, status) for d, status in out if d and status != "cancelled"]


def learner_date(sb: Any, user_id: str, exam_id: str) -> date | None:
    """The learner's saved date for the exam, past or future."""
    try:
        rows = (sb.table(TABLE).select("target_date")
                .eq("user_id", user_id).eq("exam_id", exam_id).limit(1).execute().data or [])
    except Exception:  # noqa: BLE001
        logger.exception("learner target: saved date read failed for exam %s", exam_id)
        return None
    return _to_date(rows[0].get("target_date")) if rows else None


def resolve(sb: Any, user_id: str, exam_id: str, *, today: date) -> dict[str, Any]:
    """``{date, date_source, days_left, target_phase_slug, learner_date}``.

    ``learner_date`` is the learner's saved date while it is still ahead, also
    when an official date has replaced it, so the page can say so.
    """
    window = exam_target_window.resolve_exam_target_window(sb, exam_id=exam_id, today=today) or {}
    saved = learner_date(sb, user_id, exam_id)
    if saved is not None and saved <= today:
        saved = None

    def out(day: date | None, source: str | None) -> dict[str, Any]:
        return {
            "date": day,
            "date_source": source,
            "days_left": (day - today).days if day else None,
            "target_phase_slug": window.get("target_phase_slug"),
            "learner_date": saved,
        }

    days = window.get("days_remaining")
    if isinstance(days, int) and days >= 0:
        return out(today + timedelta(days=days), OFFICIAL)
    starts = _cycle_starts(sb, exam_id)
    # The window follows one cycle; another verified one may already be dated.
    announced = [d for d, status in starts if d >= today and status != "completed"]
    if announced:
        return out(min(announced), OFFICIAL)
    if saved is not None:
        return out(saved, LEARNER)
    estimate = estimate_exam_date([d for d, _ in starts], today)
    return out(estimate, ESTIMATE if estimate else None)


# ─── writes (service role, from FastAPI only) ───────────────────────────────


def set_learner_date(sb: Any, user_id: str, exam_id: str, day: date, *, today: date, now_iso: str) -> None:
    validate_target_date(day, today)
    sb.table(TABLE).upsert(
        {"user_id": user_id, "exam_id": exam_id, "target_date": day.isoformat(), "updated_at": now_iso},
        on_conflict="user_id,exam_id",
    ).execute()


def clear_learner_date(sb: Any, user_id: str, exam_id: str) -> None:
    sb.table(TABLE).delete().eq("user_id", user_id).eq("exam_id", exam_id).execute()
