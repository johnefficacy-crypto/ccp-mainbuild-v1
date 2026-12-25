"""CUT-1: score vs. the last published cutoff, and one "on track?" verdict.

Two read-only, deterministic helpers — no AI, no writes, no new tables:

* ``cutoff_for`` — the most recent **published** phase cutoff for an exam phase
  and the learner's reservation category, falling back to UR/General (labelled)
  when the learner's category has no published cutoff that year. Optionally
  scaled to a mock's maximum marks.
* ``verdict`` — "On track / Close / Behind / Not enough data" from days left to
  the target exam, the last 3 full-mock scores (TREND-1 full mode) and that
  cutoff as a percentage of its maximum.

Cutoff source (the only one a learner surface may read): rows of
``exam_competition_metrics`` with ``metric_kind = 'phase_cutoff'`` and
``is_current_published`` (which the table's ``ecm_current_published_state``
check ties to ``reviewer_status in ('reviewed','locked')``), exam-wide
(``stream_id`` NULL) and on the raw-marks basis. They are read through the
Exam Intelligence loaders in ``app.exam_intelligence.competition``. A cutoff
whose maximum marks are neither on the row nor on the phase is not shown: a
percentage is never computed against a guessed maximum.

Phases are matched by ``phase_slug``, not id: a cutoff hangs off last year's
cycle phase, which is a different ``exam_phases`` row from the one a mock is
generated against.
"""
from __future__ import annotations

import logging
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Callable, Iterable
from zoneinfo import ZoneInfo

from app.eligibility.engine import _canonical_category
from app.exam_intelligence.competition import (
    _coerce_number,
    _cycle_year,
    _load_cycles,
    _load_metrics,
    _load_phases,
)
from app.study_os import learner_target
from app.study_os.mock_trend_mode import MODE_FULL, attempt_mode, effective_mode

logger = logging.getLogger(__name__)

IST = ZoneInfo("Asia/Kolkata")

GENERAL = "general"
GENERAL_LABEL = "UR/General"
_GENERAL_ALIASES = frozenset({"general", "ur", "gen", "unreserved", "open"})
_CATEGORY_LABELS = {"general": GENERAL_LABEL, "ews": "EWS", "obc": "OBC", "sc": "SC", "st": "ST"}

# Verdict thresholds, in percentage points of the paper's maximum marks.
ON_TRACK_MARGIN = 5.0
MOCKS_FOR_VERDICT = 3
MIN_MOCKS_FOR_VERDICT = 2

ON_TRACK = "on_track"
CLOSE = "close"
BEHIND = "behind"
NOT_ENOUGH_DATA = "not_enough_data"
STATUS_LABELS = {
    ON_TRACK: "On track",
    CLOSE: "Close",
    BEHIND: "Behind",
    NOT_ENOUGH_DATA: "Not enough data",
}
HONESTY_NOTE = "Based on last year's cutoff; this year's may differ."

# Section names that are not a subject (one-section practice papers).
_NON_SUBJECT_SECTIONS = frozenset({"", "general", "practice"})


def _safe(call: Callable[[], Any], default: Any = None) -> Any:
    try:
        return call()
    except Exception as exc:  # noqa: BLE001 — a read miss hides the card, never breaks the page
        logger.warning("cutoff_compare read failed: %s", exc)
        return default


def _rows(call: Callable[[], Any]) -> list[dict[str, Any]]:
    res = _safe(call)
    data = getattr(res, "data", res)
    return list(data) if isinstance(data, list) else []


def _num(value: Any) -> float | None:
    if isinstance(value, Decimal):
        return float(value)
    return _coerce_number(value)


def _r(value: float, places: int = 2) -> float:
    return float(round(Decimal(str(value)), places))


# ── learner category ─────────────────────────────────────────────────────────

def canonical_learner_category(raw: Any) -> str | None:
    """A profile category token → a ``reservation_categories`` vertical code."""
    if not isinstance(raw, str) or not raw.strip():
        return None
    token = raw.strip().lower()
    if token in _GENERAL_ALIASES:
        return GENERAL
    return _canonical_category(token)


def learner_category(sb: Any, user_id: str) -> str | None:
    """``profiles.category``, else ``aspirant_reservations.category``."""
    for table, key in (("profiles", "id"), ("aspirant_reservations", "user_id")):
        rows = _rows(lambda t=table, k=key: sb.table(t).select("category").eq(k, user_id).limit(1).execute())
        cat = canonical_learner_category((rows[0] if rows else {}).get("category"))
        if cat:
            return cat
    return None


# ── cutoff source ────────────────────────────────────────────────────────────

def _published_phase_cutoffs(sb: Any, exam_id: str) -> list[dict[str, Any]]:
    """Current published, exam-wide, raw-basis phase cutoffs for one exam,
    newest cycle year first. Each carries its ``year`` and phase identity."""
    metrics = [
        r for r in (_load_metrics(sb, exam_id) or [])
        if r.get("metric_kind") == "phase_cutoff"
        and r.get("is_current_published") is True
        and r.get("reviewer_status") in ("reviewed", "locked")
        and not r.get("stream_id")
        and (r.get("score_basis") or "raw") == "raw"
        and isinstance(r.get("cutoff_by_category"), dict)
        and r.get("cutoff_by_category")
    ]
    if not metrics:
        return []
    cycles = _load_cycles(sb, exam_id)
    phases = _load_phases(sb, exam_id)
    out = []
    for r in metrics:
        year = _cycle_year(cycles.get(r.get("exam_cycle_id") or ""))
        phase = phases.get(r.get("exam_phase_id") or "") or {}
        if year is None or not phase.get("phase_slug"):
            continue
        out.append({**r, "year": year, "phase_slug": phase["phase_slug"],
                    "phase_name": phase.get("phase_name")})
    out.sort(key=lambda r: r["year"], reverse=True)
    return out


def _phase_total_marks(sb: Any, phase_id: Any) -> float | None:
    if not phase_id:
        return None
    rows = _rows(lambda: sb.table("exam_phases").select("id, total_marks").eq("id", phase_id).limit(1).execute())
    value = _num((rows[0] if rows else {}).get("total_marks"))
    return value if value and value > 0 else None


def cutoff_for(
    sb: Any,
    exam_id: str | None,
    phase_slug: str | None,
    category: str | None,
    *,
    mock_max_marks: float | None = None,
    _rows_cache: list[dict[str, Any]] | None = None,
) -> dict[str, Any] | None:
    """The latest published cutoff for ``(exam, phase_slug)`` in ``category``.

    Returns ``{year, marks, max_marks, category_used, category_label,
    category_fallback, fallback_reason, scaled, original_marks,
    original_max_marks, phase_slug, phase_name}`` or None. ``category_used`` is
    the learner's own category when that year publishes it, else ``general``
    with ``category_fallback`` True. When ``mock_max_marks`` differs from the
    cutoff's maximum the marks are scaled proportionally (``scaled`` True).
    """
    if not exam_id or not phase_slug:
        return None
    rows = _rows_cache if _rows_cache is not None else _published_phase_cutoffs(sb, exam_id)
    for row in rows:
        if row.get("phase_slug") != phase_slug:
            continue
        by_cat = {str(k).lower(): v for k, v in (row.get("cutoff_by_category") or {}).items()}
        picked = None
        for code in ([category] if category else []) + [GENERAL]:
            val = by_cat.get(code)
            if isinstance(val, dict) and _num(val.get("marks")) is not None:
                picked = (code, val)
                break
        if picked is None:
            # This year has no usable cutoff for the learner or UR/General:
            # an older year is not "the last cutoff", so stop here.
            return None
        code, val = picked
        marks = _num(val.get("marks"))
        max_marks = _num(val.get("max_marks")) or _phase_total_marks(sb, row.get("exam_phase_id"))
        if not max_marks or max_marks <= 0 or marks is None or marks < 0:
            return None
        fallback = code != category
        out = {
            "year": row["year"],
            "marks": _r(marks),
            "max_marks": _r(max_marks),
            "category_used": code,
            "category_label": _CATEGORY_LABELS.get(code, code.upper()),
            "category_fallback": fallback,
            "fallback_reason": (
                None if not fallback else ("no_category" if not category else "category_not_published")
            ),
            "scaled": False,
            "original_marks": _r(marks),
            "original_max_marks": _r(max_marks),
            "phase_slug": row["phase_slug"],
            "phase_name": row.get("phase_name"),
        }
        if mock_max_marks and mock_max_marks > 0 and abs(mock_max_marks - max_marks) > 1e-9:
            out["marks"] = _r(marks * mock_max_marks / max_marks)
            out["max_marks"] = _r(mock_max_marks)
            out["scaled"] = True
        return out
    return None


# ── mock identity ────────────────────────────────────────────────────────────

def _is_comparable_full_mock(snapshot: Any) -> bool:
    """A full, scored mock tied to one exam phase. Practice papers (no negative
    marking, untimed) and short / topic / adaptive mocks never compare."""
    if not isinstance(snapshot, dict):
        return False
    return (
        attempt_mode(snapshot) == MODE_FULL
        and not snapshot.get("practice")
        and bool(snapshot.get("exam_id"))
        and bool(snapshot.get("exam_phase_id"))
    )


def _phase_slugs(sb: Any, phase_ids: Iterable[Any]) -> dict[str, dict[str, Any]]:
    ids = sorted({str(p) for p in phase_ids if p})
    if not ids:
        return {}
    rows = _rows(lambda: sb.table("exam_phases").select("id, phase_slug, phase_name").in_("id", ids).execute())
    return {str(r["id"]): r for r in rows if r.get("id")}


def _attempt_max_marks(sb: Any, attempt_id: str) -> float | None:
    """Sum of frozen per-question marks — the same maximum submit() scores against."""
    rows = _rows(lambda: sb.table("mock_attempt_responses").select("question_snapshot").eq("attempt_id", attempt_id).execute())
    if not rows:
        return None
    total = sum(
        (Decimal(str((r.get("question_snapshot") or {}).get("marks") or 1)) for r in rows),
        Decimal("0"),
    )
    return float(total) if total > 0 else None


def compare_for_attempt(sb: Any, user_id: str, attempt: dict[str, Any], score_raw: Any) -> dict[str, Any] | None:
    """The ``cutoff_compare`` object for one submitted attempt, or None.

    None whenever the attempt is not a comparable full mock, no published
    cutoff matches its exam and phase, or any number is missing.
    """
    snap = attempt.get("template_snapshot") or {}
    if attempt.get("status") != "submitted" or not _is_comparable_full_mock(snap):
        return None
    score = _num(score_raw)
    if score is None:
        return None
    phase = _phase_slugs(sb, [snap["exam_phase_id"]]).get(str(snap["exam_phase_id"])) or {}
    if not phase.get("phase_slug"):
        return None
    max_marks = _attempt_max_marks(sb, attempt["id"])
    if not max_marks:
        return None
    cutoff = cutoff_for(sb, snap["exam_id"], phase["phase_slug"], learner_category(sb, user_id),
                        mock_max_marks=max_marks)
    if cutoff is None:
        return None
    gap = _r(score - cutoff["marks"])
    return {
        "score": _r(score),
        "max_marks": _r(max_marks),
        "cutoff": cutoff,
        "gap_marks": gap,
        "direction": "above" if gap > 0 else ("below" if gap < 0 else "at"),
        "note": HONESTY_NOTE,
    }


# ── verdict ──────────────────────────────────────────────────────────────────

def classify(avg_pct: float, cutoff_pct: float) -> tuple[str, float]:
    """``(status, gap_points)``. On track at ≥ +5; Close within ±5 (inclusive);
    Behind below −5. The gap is rounded to 2 dp before comparing so float
    noise never moves a boundary."""
    gap = _r(avg_pct - cutoff_pct)
    if gap >= ON_TRACK_MARGIN:
        return ON_TRACK, gap
    if gap >= -ON_TRACK_MARGIN:
        return CLOSE, gap
    return BEHIND, gap


def weakest_subject(sb: Any, attempt_ids: list[str]) -> str | None:
    """Lowest mean section accuracy across ``attempt_ids`` (existing per-attempt
    section analytics). None unless at least two real subjects are present."""
    if not attempt_ids:
        return None
    rows = _rows(lambda: sb.table("mock_attempt_section_breakdown")
                 .select("attempt_id, section_name, accuracy_pct")
                 .in_("attempt_id", attempt_ids).execute())
    acc: dict[str, list[float]] = {}
    for r in rows:
        name = (r.get("section_name") or "").strip()
        value = _num(r.get("accuracy_pct"))
        if name.lower() in _NON_SUBJECT_SECTIONS or value is None:
            continue
        acc.setdefault(name, []).append(value)
    if len(acc) < 2:
        return None
    means = {name: sum(v) / len(v) for name, v in acc.items()}
    low = min(means.values())
    return sorted(n for n, m in means.items() if m == low)[0]


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def _fmt(points: float) -> str:
    value = round(abs(points))
    return f"{value} point" if value == 1 else f"{value} points"


def time_left(days_left: int | None, date_source: str | None) -> str | None:
    """Days left; for an estimated date (JOURNEY-2) months only, marked so."""
    if days_left is None:
        return None
    if date_source != learner_target.ESTIMATE:
        return _plural(days_left, "day")
    months = round(days_left / 30.44)
    return f"about {_plural(months, 'month')} (estimated)" if months else "under a month (estimated)"


def next_step(status: str, gap: float | None, days_left: int | None, weak: str | None,
              reasons: list[str], mocks_found: int, date_source: str | None = None) -> str:
    focus = f"your weakest subject ({weak})" if weak else "your weakest subject"
    days = time_left(days_left, date_source)
    # "about 6 months left (estimated)", with the mark after the time.
    left = days.replace(" (estimated)", " left (estimated)") if days and " (est" in days else f"{days} left"
    if status == ON_TRACK:
        tail = f" and keep {weak} sharp" if weak else ""
        return (f"On track: about {_fmt(gap)} above the last cutoff with {left} — "
                f"keep one full mock a week{tail}.")
    if status == CLOSE:
        where = "above" if gap > 0 else "below"
        lead = "right at the last cutoff" if round(abs(gap)) == 0 else f"about {_fmt(gap)} {where} the last cutoff"
        return f"Close: {lead} with {left} — take 2 sectional mocks this week in {focus}."
    if status == BEHIND:
        return (f"Behind: about {_fmt(gap)} below the last cutoff with {left} — "
                f"take 2 sectional mocks this week in {focus}.")
    if "no_target_exam" in reasons:
        return "Not enough data: pick a target exam in your profile to get a verdict."
    if "no_target_date" in reasons:
        return "Not enough data: your target exam has no upcoming date yet, so days left can't be counted."
    if "fewer_than_2_full_mocks" in reasons:
        need = MIN_MOCKS_FOR_VERDICT - mocks_found
        return f"Not enough data: take {_plural(need, 'more full mock')} for this exam to get a verdict."
    return "Not enough data: no published cutoff for this exam yet — keep tracking your full-mock scores."


def _target(sb: Any, user_id: str, exam_id: str, today: date | None) -> dict[str, Any]:
    """The learner's target date for the exam: official, their own or estimated."""
    day = today or datetime.now(IST).date()
    return _safe(lambda: learner_target.resolve(sb, user_id, exam_id, today=day), default=None) or {}


def _full_mocks_for_exam(sb: Any, user_id: str, exam_id: str) -> list[dict[str, Any]]:
    """The learner's submitted full mocks for ``exam_id``, newest first — the
    TREND-1 full-mode rows (``effective_mode``) that also carry the exam."""
    rows = _rows(lambda: sb.table("mock_attempts")
                 .select("id, submitted_at, score_percentage, template_snapshot")
                 .eq("user_id", user_id).eq("status", "submitted")
                 .order("submitted_at", desc=True).limit(100).execute())
    out = []
    for r in rows:
        snap = r.get("template_snapshot") or {}
        if effective_mode(r) != MODE_FULL or not _is_comparable_full_mock(snap):
            continue
        if str(snap.get("exam_id")) != str(exam_id) or _num(r.get("score_percentage")) is None:
            continue
        out.append(r)
    out.sort(key=lambda r: str(r.get("submitted_at") or ""), reverse=True)
    return out


def verdict(
    sb: Any, user_id: str, *, today: date | None = None, exam: dict[str, Any] | None = None,
    target: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """The learner's one "on track?" verdict. Deterministic; never AI.

    ``exam`` (an ``exams`` row with ``id`` and ``name``) asks for the same
    verdict on another tracked exam (JOURNEY-1); omitted, it is the target exam.
    ``target`` is that exam's ``learner_target.resolve`` result when the caller
    already has it.
    """
    from app.study_os.planner import _resolve_target_exam

    reasons: list[str] = []
    if exam is None:
        exam = _safe(lambda: _resolve_target_exam(sb, user_id), default=None) or {}
    exam_id = exam.get("id")
    days_left = date_source = target_phase_slug = None
    mocks: list[dict[str, Any]] = []
    cutoff = None
    if not exam_id:
        reasons.append("no_target_exam")
    else:
        target = target if target is not None else _target(sb, user_id, exam_id, today)
        days_left, date_source = target.get("days_left"), target.get("date_source")
        target_phase_slug = target.get("target_phase_slug")
        if days_left is None:
            reasons.append("no_target_date")
        all_mocks = _full_mocks_for_exam(sb, user_id, exam_id)
        slugs = _phase_slugs(sb, [(m.get("template_snapshot") or {}).get("exam_phase_id") for m in all_mocks])
        for m in all_mocks:
            m["_phase_slug"] = (slugs.get(str((m.get("template_snapshot") or {}).get("exam_phase_id"))) or {}).get("phase_slug")
        category = learner_category(sb, user_id)
        cutoff_rows = _published_phase_cutoffs(sb, exam_id)
        # The phase compared: the target phase when it has a published cutoff,
        # else the phase of the newest full mock that has one.
        candidates = [target_phase_slug] + [m["_phase_slug"] for m in all_mocks]
        for slug in candidates:
            if not slug:
                continue
            cutoff = cutoff_for(sb, exam_id, slug, category, _rows_cache=cutoff_rows)
            if cutoff is not None:
                break
        if cutoff is None:
            reasons.append("no_cutoff")
            mocks = all_mocks[:MOCKS_FOR_VERDICT]
        else:
            mocks = [m for m in all_mocks if m["_phase_slug"] == cutoff["phase_slug"]][:MOCKS_FOR_VERDICT]
        if len(mocks) < MIN_MOCKS_FOR_VERDICT:
            reasons.append("fewer_than_2_full_mocks")

    avg_pct = _r(sum(_num(m["score_percentage"]) for m in mocks) / len(mocks)) if mocks else None
    cutoff_pct = _r(cutoff["original_marks"] / cutoff["original_max_marks"] * 100) if cutoff else None
    weak = weakest_subject(sb, [m["id"] for m in mocks]) if mocks else None

    if reasons:
        status, gap = NOT_ENOUGH_DATA, None
    else:
        status, gap = classify(avg_pct, cutoff_pct)
    return {
        "status": status,
        "label": STATUS_LABELS[status],
        "avg_pct": avg_pct,
        "cutoff_pct": cutoff_pct,
        "gap_points": gap,
        "days_left": days_left,
        "date_source": date_source,
        "time_left": time_left(days_left, date_source),
        "next_step": next_step(status, gap, days_left, weak, reasons, len(mocks), date_source),
        "reasons": reasons,
        "mocks_used": len(mocks),
        "weakest_subject": weak,
        "exam_name": exam.get("name") or exam.get("short_name"),
        "cutoff": (
            {k: cutoff[k] for k in ("year", "category_used", "category_label", "category_fallback",
                                    "fallback_reason", "phase_slug", "phase_name")}
            if cutoff else None
        ),
        "note": HONESTY_NOTE,
    }
