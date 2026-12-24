"""Study OS — Mocks analysis service.

Production-grade replacement for the in-memory placeholder mock endpoints.
Persists every mock and its analysis surface (subject breakdown, weak
topics, error patterns, review state) in Supabase Postgres.

Tables touched (all owned by migration 017 + 062):
  * mock_tests (extended with review_state, weak_topics, error_patterns)
  * mock_subject_breakdowns
  * mock_correction_tasks

The correction-task generator is rule-based and explainable — no AI is
used to decide which gaps to address.
"""
from __future__ import annotations

import logging
import re
from datetime import datetime, timezone
from typing import Any, Callable, Iterable

from app.study_os.correction_policy import (
    CANONICAL_CATEGORIES,
    CorrectionPolicyInput,
    correction_title,
    select_categories,
)
from app.study_os.mock_trend_mode import MODE_FULL, with_effective_modes
from app.utils.safe import safe_required

logger = logging.getLogger("career_copilot.study_os.mocks")


# ───────────────────────────── helpers ──────────────────────────────────────
def _safe(call: Callable[[], Any], default: Any = None) -> Any:
    # Read-path wrapper: returns default on any failure. For *writes* whose
    # success the caller relies on, use ``safe_required`` instead so the
    # failure surfaces with an op tag rather than being mistaken for an
    # empty result.
    try:
        return call()
    except Exception as exc:  # noqa: BLE001
        logger.warning("study_os.mocks supabase call failed: %s", exc)
        return default


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _round(value: Any, ndigits: int = 1) -> float | None:
    try:
        return round(float(value), ndigits)
    except (TypeError, ValueError):
        return None


def _percentage(scored: Any, total: Any) -> float | None:
    try:
        s = float(scored)
        t = float(total)
        if t <= 0:
            return None
        return round((s / t) * 100, 1)
    except (TypeError, ValueError):
        return None


VALID_REVIEW_STATES = {"scheduled", "unreviewed", "reviewed", "correction_drafted"}
# Canonical correction categories are owned by correction_policy (§7); re-exported
# here under the long-standing name for back-compat.
VALID_CORRECTION_CATEGORIES = set(CANONICAL_CATEGORIES)


class PlatformAttemptCorrectionForbiddenError(ValueError):
    """Raised when a caller attempts to manually draft corrections for a platform_attempt mock.

    MasteryWriter owns the correction pipeline for platform_attempt mocks.
    The manual route (this module) is only valid for manual_log and imported_result.
    """


# ──────────────────────────── serialisers ───────────────────────────────────
def _serialise_mock(row: dict[str, Any], breakdowns: Iterable[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Public Mock shape returned to the frontend."""
    scored = row.get("scored_marks") or 0
    total = row.get("total_marks") or 0
    correct = row.get("correct_answers") or 0
    wrong = row.get("wrong_answers") or 0
    attempted = row.get("questions_attempted")
    if attempted is None:
        attempted = (correct or 0) + (wrong or 0)
    return {
        "id": row.get("id"),
        "name": row.get("test_name") or row.get("title") or "Mock",
        "exam_slug": row.get("exam_name") or "",
        # MOCKS-UX-1: resolved by list_mocks (_with_exam_refs); never the slug.
        "exam_id": row.get("resolved_exam_id") or row.get("exam_id"),
        "exam_name": row.get("resolved_exam_name"),
        "score": scored,
        "max_score": total,
        "percentage": _percentage(scored, total) or 0,
        "duration_min": row.get("duration_mins") or 0,
        "correct": correct,
        "wrong": wrong,
        "attempted": attempted,
        "weak_topics": list(row.get("weak_topics") or []),
        "error_patterns": dict(row.get("error_patterns") or {}),
        "review_state": row.get("review_state") or "unreviewed",
        "attempted_at": row.get("attempted_at"),
        "source_type": row.get("source_type") or "manual_log",
        "trust_level": row.get("trust_level") or "self_reported",
        # TREND-1: resolved by list_mocks (mock_trend_mode.effective_mode);
        # otherwise the stored column, NULL on rows before migration 335.
        "mode": row.get("effective_mode") or row.get("mode"),
        "subject_breakdown": [
            _serialise_breakdown(b) for b in (breakdowns or [])
        ],
    }


def _serialise_breakdown(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "subject": row.get("subject"),
        "total_questions": row.get("total_questions"),
        "correct_answers": row.get("correct_answers"),
        "wrong_answers": row.get("wrong_answers"),
        "marks": row.get("marks"),
        "accuracy": row.get("accuracy"),
    }


def _serialise_correction(row: dict[str, Any]) -> dict[str, Any]:
    topic = row.get("topic")
    return {
        "id": row.get("id"),
        "mock_id": row.get("mock_test_id"),
        "category": row.get("category"),
        "title": row.get("title"),
        "topic": topic,
        # MOCKS-UX-1: a manual mock's topic is the label the learner typed and is
        # already a name; a platform attempt's is a topic id, which the analysis
        # bundle resolves (_with_topic_names). An id is never a name.
        "topic_name": None if (_looks_like_uuid(topic) or not topic) else str(topic),
        # The learner's own words, not a topic of ours: the page says so.
        "topic_is_own_label": bool(topic) and not _looks_like_uuid(topic),
        "source_questions": list(row.get("source_questions") or []),
        "state": row.get("state") or "drafted",
        "study_task_id": row.get("study_task_id"),
        "created_at": row.get("created_at"),
        "applied_at": row.get("applied_at"),
    }


# ─────────────────────────── read operations ────────────────────────────────
def list_mocks(supabase: Any, user_id: str, limit: int = 50) -> list[dict[str, Any]]:
    """Return mocks for a user, newest first, with subject breakdowns inlined."""
    rows = (
        _safe(
            lambda: (
                supabase.table("mock_tests")
                .select("*")
                .eq("user_id", user_id)
                .order("attempted_at", desc=True)
                .limit(limit)
                .execute()
            ),
            default=None,
        )
    )
    items = getattr(rows, "data", None) or []
    if not items:
        return []

    mock_ids = [r["id"] for r in items if r.get("id")]
    breakdown_map: dict[str, list[dict[str, Any]]] = {}
    if mock_ids:
        breakdowns = _safe(
            lambda: (
                supabase.table("mock_subject_breakdowns")
                .select("*")
                .in_("mock_test_id", mock_ids)
                .execute()
            ),
            default=None,
        )
        for b in (getattr(breakdowns, "data", None) or []):
            breakdown_map.setdefault(b["mock_test_id"], []).append(b)

    items = _with_exam_refs(supabase, with_effective_modes(supabase, items))
    return [_serialise_mock(r, breakdown_map.get(r["id"], [])) for r in items]


def _data(call: Callable[[], Any]) -> list[dict[str, Any]]:
    return getattr(_safe(call, default=None), "data", None) or []


def _with_exam_refs(supabase: Any, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """``rows`` (``mock_tests``) with ``resolved_exam_id`` / ``resolved_exam_name``.

    MOCKS-UX-1. A mock's exam, in order: the row's own ``exam_id``; the linked
    attempt's ``template_snapshot.exam_id`` (platform attempts); the logged slug
    as an exam-master slug; the logged slug as a recruitment slug, through
    ``recruitments.exam_id`` (migration 049). The name is the exam's, else the
    recruitment's; a slug is never a name. Batched: at most four reads for the
    whole list, each failing soft to "unknown".
    """
    if not rows:
        return rows
    attempt_ids = sorted({str(r["mock_attempt_id"]) for r in rows if r.get("mock_attempt_id") and not r.get("exam_id")})
    snap_exam: dict[str, Any] = {}
    if attempt_ids:
        for a in _data(lambda: supabase.table("mock_attempts").select("id, template_snapshot").in_("id", attempt_ids).execute()):
            snap = a.get("template_snapshot")
            if isinstance(snap, dict) and snap.get("exam_id"):
                snap_exam[str(a.get("id"))] = snap["exam_id"]

    exam_of: dict[str, Any] = {}
    for r in rows:
        exam_of[r["id"]] = r.get("exam_id") or snap_exam.get(str(r.get("mock_attempt_id")))

    slugs = sorted({str(r["exam_name"]) for r in rows if not exam_of.get(r["id"]) and r.get("exam_name")})
    exam_names: dict[str, str] = {}
    slug_exam: dict[str, Any] = {}
    slug_label: dict[str, str] = {}
    if slugs:
        for e in _data(lambda: supabase.table("exams").select("id, slug, name").in_("slug", slugs).execute()):
            slug_exam[str(e.get("slug"))] = e.get("id")
            if e.get("name"):
                exam_names[str(e.get("id"))] = e["name"]
        left = [s for s in slugs if s not in slug_exam]
        if left:
            for rec in _data(lambda: supabase.table("recruitments").select("slug, name, exam_id").in_("slug", left).execute()):
                slug = str(rec.get("slug"))
                if rec.get("exam_id"):
                    slug_exam[slug] = rec["exam_id"]
                if rec.get("name"):
                    slug_label[slug] = rec["name"]
        for r in rows:
            if not exam_of.get(r["id"]):
                exam_of[r["id"]] = slug_exam.get(str(r.get("exam_name")))

    missing = sorted({str(v) for v in exam_of.values() if v and str(v) not in exam_names})
    if missing:
        for e in _data(lambda: supabase.table("exams").select("id, name").in_("id", missing).execute()):
            if e.get("name"):
                exam_names[str(e.get("id"))] = e["name"]

    out = []
    for r in rows:
        exam_id = exam_of.get(r["id"])
        name = exam_names.get(str(exam_id)) if exam_id else None
        out.append({
            **r,
            "resolved_exam_id": exam_id,
            "resolved_exam_name": name or slug_label.get(str(r.get("exam_name"))) or None,
        })
    return out


def get_mock(supabase: Any, user_id: str, mock_id: str) -> dict[str, Any] | None:
    rows = _safe(
        lambda: (
            supabase.table("mock_tests")
            .select("*")
            .eq("id", mock_id)
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        ),
        default=None,
    )
    items = getattr(rows, "data", None) or []
    if not items:
        return None
    row = items[0]
    breakdowns = _safe(
        lambda: (
            supabase.table("mock_subject_breakdowns")
            .select("*")
            .eq("mock_test_id", mock_id)
            .execute()
        ),
        default=None,
    )
    return _serialise_mock(row, getattr(breakdowns, "data", None) or [])


def _evidence_entry(row: dict[str, Any], mock_id: str) -> dict[str, Any] | None:
    """This mock's entry in ``metadata.evidence`` (CORR-1, migration 334), if any."""
    for entry in ((row.get("metadata") or {}).get("evidence") or []):
        if isinstance(entry, dict) and str(entry.get("mock_test_id")) == str(mock_id):
            return entry
    return None


def list_correction_tasks(supabase: Any, user_id: str, mock_id: str) -> list[dict[str, Any]]:
    """Corrections this mock created, plus open drafts it added evidence to.

    CORR-1: one open correction per user × topic × category, so a mock whose
    correction merged into an older open draft finds it through that draft's
    ``metadata.evidence`` rather than its own ``mock_test_id``.
    """
    rows = _safe(
        lambda: (
            supabase.table("mock_correction_tasks")
            .select("*")
            .eq("user_id", user_id)
            .eq("mock_test_id", mock_id)
            .order("created_at", desc=True)
            .execute()
        ),
        default=None,
    )
    merged = _safe(
        lambda: (
            supabase.table("mock_correction_tasks")
            .select("*")
            .eq("user_id", user_id)
            .eq("state", "drafted")
            .contains("metadata", {"evidence": [{"mock_test_id": mock_id}]})
            .execute()
        ),
        default=None,
    )
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for r in (getattr(rows, "data", None) or []) + (getattr(merged, "data", None) or []):
        if r.get("state") == "superseded" or r.get("id") in seen:
            continue
        seen.add(r.get("id"))
        out.append(_serialise_correction(r))
    return out


_UUID_LEN = 36


def _looks_like_uuid(value: Any) -> bool:
    text = str(value or "")
    return len(text) == _UUID_LEN and text.count("-") == 4


def list_attempt_correction_drafts(
    supabase: Any,
    user_id: str,
    attempt_id: str,
) -> list[dict[str, Any]]:
    """The open correction drafts a platform attempt created or added evidence to.

    Raises ``LookupError`` when the attempt is not the caller's. Returns ``[]``
    while the attempt's mock_tests compat row is not written yet (corrections
    are keyed on it). Reads: attempt ownership, the compat row, the caller's
    open drafts (one batched read, filtered here), and topic names.
    """
    attempts = _safe(
        lambda: (
            supabase.table("mock_attempts")
            .select("id")
            .eq("id", attempt_id)
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        ),
        default=None,
    )
    if not (getattr(attempts, "data", None) or []):
        raise LookupError("attempt not found")

    compat = _safe(
        lambda: (
            supabase.table("mock_tests")
            .select("id")
            .eq("mock_attempt_id", attempt_id)
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        ),
        default=None,
    )
    compat_rows = getattr(compat, "data", None) or []
    if not compat_rows:
        return []
    mock_id = str(compat_rows[0].get("id"))

    drafts = _safe(
        lambda: (
            supabase.table("mock_correction_tasks")
            .select("*")
            .eq("user_id", user_id)
            .eq("state", "drafted")
            .order("created_at")
            .execute()
        ),
        default=None,
    )
    touched: list[tuple[dict[str, Any], dict[str, Any] | None]] = []
    for row in getattr(drafts, "data", None) or []:
        entry = _evidence_entry(row, mock_id)
        if str(row.get("mock_test_id")) == mock_id or entry is not None:
            touched.append((row, entry))
    if not touched:
        return []

    topic_ids = sorted({str(r.get("topic")) for r, _ in touched if _looks_like_uuid(r.get("topic"))})
    names: dict[str, str] = {}
    if topic_ids:
        name_rows = _safe(
            lambda: supabase.table("topics").select("id, name").in_("id", topic_ids).execute(),
            default=None,
        )
        names = {str(r.get("id")): r.get("name") for r in (getattr(name_rows, "data", None) or [])}

    out: list[dict[str, Any]] = []
    for row, entry in touched:
        topic = row.get("topic")
        # A topic id resolves to its name; a manual label is already a name; an
        # unresolved id is never shown to the learner.
        topic_name = names.get(str(topic)) if _looks_like_uuid(topic) else topic
        questions = (entry or {}).get("source_questions") if entry else row.get("source_questions")
        out.append({
            "id": row.get("id"),
            "category": row.get("category"),
            "title": row.get("title"),
            "topic_name": topic_name or None,
            "question_count": len(list(questions or [])),
            "state": row.get("state") or "drafted",
            "created_by_attempt": str(row.get("mock_test_id")) == mock_id,
        })
    return out


ALL_EXAMS: Any = object()
# "Change since first" is a direction, and two points do not make one.
CHANGE_MIN_MOCKS = 3


def mock_trend(
    mocks: list[dict[str, Any]],
    mode: str = MODE_FULL,
    exam_id: Any = ALL_EXAMS,
) -> list[dict[str, Any]]:
    """Reverse-chronological list → ordered trend points of one ``mode``.

    TREND-1: a trend compares like with like, so only mocks whose effective
    mode (set by ``list_mocks``) is ``mode`` — ``full`` by default — are points.
    A mock with no resolved mode counts as ``full``.

    MOCKS-UX-1: pass ``exam_id`` (the learner's target exam) to keep only that
    exam's mocks, platform and self-logged alike. ``None`` — no target exam —
    is no points; the default is every exam, for callers with no exam in hand.
    """
    ordered = list(reversed(mocks or []))
    if exam_id is not ALL_EXAMS:
        ordered = [m for m in ordered if exam_id and str(m.get("exam_id")) == str(exam_id)]
    return [
        {
            "id": m.get("id"),
            "name": m.get("name"),
            "percentage": m.get("percentage"),
            "mode": m.get("mode") or MODE_FULL,
        }
        for m in ordered
        if (m.get("mode") or MODE_FULL) == mode
    ]


def stat_row(mocks: list[dict[str, Any]], exam_id: Any, exam_name: str | None) -> dict[str, Any] | None:
    """The stat row for the target exam (MOCKS-UX-1), from ``list_mocks`` items.

    ``kind="full"``: score % over the full mocks — the points of the default
    trend. Only when there are none, ``kind="practice"``: accuracy % (correct of
    attempted) over the exam's short, topic and other part-paper tests, whose
    scores are not comparable with a full paper's. The two are never mixed.
    A test with nothing attempted has no accuracy and is not counted.

    ``None`` when there is neither. ``change_since_first`` is ``None`` below
    ``CHANGE_MIN_MOCKS`` tests.
    """
    if not exam_id:
        return None
    kind = "full"
    scores = [
        float(p["percentage"])
        for p in mock_trend(mocks, MODE_FULL, exam_id=exam_id)
        if p.get("percentage") is not None
    ]
    if not scores:
        kind = "practice"
        scores = [
            100 * float(m.get("correct") or 0) / float(m["attempted"])
            for m in reversed(mocks or [])
            if str(m.get("exam_id")) == str(exam_id)
            and (m.get("mode") or MODE_FULL) != MODE_FULL
            and m.get("attempted")
        ]
    if not scores:
        return None
    return {
        "kind": kind,
        "exam_name": exam_name or None,
        "count": len(scores),
        "average": round(sum(scores) / len(scores)),
        "best": round(max(scores)),
        "change_since_first": (
            round(scores[-1] - scores[0]) if len(scores) >= CHANGE_MIN_MOCKS else None
        ),
    }


# ─────────────────────────── write operations ───────────────────────────────
# MOCK-LOG-1: mock_tests.total_marks / duration_mins / correct_answers /
# wrong_answers / questions_attempted are ``integer`` columns (migrations
# 017, 063); scored_marks is ``numeric``. PostgREST rejects a JSON 200.0 for
# an integer column (22P02), so integer columns are coerced at the boundary.
WEAK_TOPIC_MAX_LEN = 80
WEAK_TOPIC_MAX_ITEMS = 20

# Postgres SQLSTATEs that mean "this row's data was refused", not "the
# database is broken": invalid text representation, numeric out of range,
# string too long, not-null, foreign key, check, invalid datetime.
_DATA_REJECTED_CODES = frozenset({
    "22P02", "22003", "22001", "22007", "22008", "23502", "23503", "23514",
})


class MockValidationError(ValueError):
    """A manual mock log carries a value the mock_tests row cannot hold."""

    def __init__(self, field: str | None, message: str) -> None:
        super().__init__(message)
        self.field = field
        self.message = message


def as_int_column(value: Any, field: str) -> int | None:
    """Return ``value`` as an int for an ``integer`` column.

    Accepts ints and integral floats (200.0 → 200). Refuses fractional,
    non-finite, boolean and non-numeric values — never rounds.
    """
    if value is None:
        return None
    if isinstance(value, bool):
        raise MockValidationError(field, f"{field} must be a whole number.")
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")) or not value.is_integer():
            raise MockValidationError(field, f"{field} must be a whole number.")
        return int(value)
    raise MockValidationError(field, f"{field} must be a whole number.")


def _as_numeric_column(value: Any, field: str) -> float | int | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise MockValidationError(field, f"{field} must be a number.")
    if isinstance(value, float) and (value != value or value in (float("inf"), float("-inf"))):
        raise MockValidationError(field, f"{field} must be a finite number.")
    return value


def clean_weak_topics(value: Any) -> list[str]:
    """Free-text weak topics → a bounded list of plain strings.

    Accepts a list or one comma-separated string. Trims, strips control
    characters (a NUL breaks jsonb), drops empties and duplicates, caps each
    item at WEAK_TOPIC_MAX_LEN chars and the list at WEAK_TOPIC_MAX_ITEMS.
    Does not resolve to topic ids.
    """
    if value is None:
        return []
    if isinstance(value, str):
        raw = value.split(",")
    elif isinstance(value, (list, tuple)):
        raw = list(value)
    else:
        raw = [value]
    out: list[str] = []
    seen: set[str] = set()
    for item in raw:
        if item is None or isinstance(item, (dict, list, tuple)):
            continue
        text = "".join(ch for ch in str(item) if ch.isprintable() or ch == " ")
        text = " ".join(text.split())[:WEAK_TOPIC_MAX_LEN].strip()
        if not text or text.casefold() in seen:
            continue
        seen.add(text.casefold())
        out.append(text)
        if len(out) >= WEAK_TOPIC_MAX_ITEMS:
            break
    return out


def _clean_error_patterns(value: Any) -> dict[str, int]:
    out: dict[str, int] = {}
    for key, count in dict(value or {}).items():
        n = as_int_column(count, f"error_patterns.{key}")
        if n is not None and n < 0:
            raise MockValidationError(
                f"error_patterns.{key}", f"error_patterns.{key} must be 0 or higher."
            )
        if n:
            out[str(key)] = n
    return out


def _rejected_field(exc: Exception, row: dict[str, Any]) -> str | None:
    """Best-effort: name the mock_tests column a PostgREST error refers to."""
    text = " ".join(
        str(getattr(exc, attr, "") or "") for attr in ("message", "details", "hint")
    ) or str(exc)
    m = re.search(r'column "([A-Za-z_][A-Za-z0-9_]*)"', text)
    if m:
        return m.group(1)
    m = re.search(r':\s*"([^"]*)"', text)
    if m:
        bad = m.group(1)
        for key, val in row.items():
            if val is not None and not isinstance(val, (dict, list)) and str(val) == bad:
                return key
    return None


def _insert_mock_row(supabase: Any, row: dict[str, Any]) -> dict[str, Any]:
    """Insert one mock_tests row. Data refusals → MockValidationError (422);
    anything else → RuntimeError (500), with the PostgREST message logged."""
    try:
        res = supabase.table("mock_tests").insert(row).execute()
    except Exception as exc:  # noqa: BLE001 - classified below, never swallowed
        code = str(getattr(exc, "code", "") or "")
        logger.warning(
            "db_op_failed op=mock_tests.insert code=%s err=%r", code or "-", exc
        )
        if code in _DATA_REJECTED_CODES:
            field = _rejected_field(exc, row)
            raise MockValidationError(
                field,
                f"The mock could not be saved: {field or 'a value'} is not valid.",
            ) from exc
        raise RuntimeError("mock_tests insert failed") from exc
    items = getattr(res, "data", None)
    if not items:
        logger.warning("db_op_empty op=mock_tests.insert reason=empty_result")
        raise RuntimeError("mock_tests insert returned no row")
    return items[0]


def _breakdown_int(b: dict[str, Any], key: str) -> int | None:
    return as_int_column(b.get(key), f"subject_breakdown.{key}")


def create_mock(
    supabase: Any,
    user_id: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    """Persist a new mock log + its subject breakdowns.

    The frontend speaks the legacy {name, exam_slug, score, max_score,
    duration_min, attempted, correct, weak_topics, error_patterns,
    subject_breakdown} shape — we map it onto the production columns.

    Raises MockValidationError (→ 422) for a value the row cannot hold and
    RuntimeError (→ 500) for an unexpected write failure.
    """
    score = _as_numeric_column(payload.get("score"), "score")
    max_score = as_int_column(payload.get("max_score"), "max_score")
    duration = as_int_column(payload.get("duration_min"), "duration_min")
    attempted = as_int_column(payload.get("attempted"), "attempted")
    correct = as_int_column(payload.get("correct"), "correct")
    for field, value in (("score", score), ("max_score", max_score),
                         ("duration_min", duration), ("attempted", attempted),
                         ("correct", correct)):
        if value is not None and value < 0:
            raise MockValidationError(field, f"{field} must be 0 or higher.")
    if score is not None and max_score is not None and score > max_score:
        raise MockValidationError("score", "score can't exceed max_score.")
    if correct is not None and attempted is not None and correct > attempted:
        raise MockValidationError("correct", "correct can't exceed attempted.")
    wrong = None
    if correct is not None and attempted is not None:
        wrong = attempted - correct

    row = {
        "user_id": user_id,
        "test_name": payload.get("name") or "Mock",
        "title": payload.get("name") or "Mock",
        "exam_name": payload.get("exam_slug") or None,
        "scored_marks": score,
        "total_marks": max_score,
        "duration_mins": duration,
        "correct_answers": correct,
        "wrong_answers": wrong,
        "questions_attempted": attempted,
        "weak_topics": clean_weak_topics(payload.get("weak_topics")),
        "error_patterns": _clean_error_patterns(payload.get("error_patterns")),
        "review_state": payload.get("review_state") or "unreviewed",
        "attempted_at": payload.get("attempted_at") or _now_iso(),
        "notes": payload.get("notes"),
        "source_type": "manual_log",
        "trust_level": "self_reported",
        "mock_attempt_id": None,
    }

    # Validate breakdowns before the parent insert so a bad breakdown can't
    # leave a half-written mock behind.
    breakdowns_payload = []
    for b in payload.get("subject_breakdown") or []:
        if not b or not b.get("subject"):
            continue
        breakdowns_payload.append({
            "subject": b.get("subject"),
            "total_questions": _breakdown_int(b, "total_questions"),
            "correct_answers": _breakdown_int(b, "correct_answers"),
            "wrong_answers": _breakdown_int(b, "wrong_answers"),
            "marks": b.get("marks"),
            "accuracy": b.get("accuracy"),
        })

    mock = _insert_mock_row(supabase, row)
    mock_id = mock["id"]
    for b in breakdowns_payload:
        b["mock_test_id"] = mock_id
    breakdown_rows: list[dict[str, Any]] = []
    if breakdowns_payload:
        bins = _safe(
            lambda: supabase.table("mock_subject_breakdowns")
            .insert(breakdowns_payload)
            .execute(),
            default=None,
        )
        breakdown_rows = getattr(bins, "data", None) or []

    return _serialise_mock(mock, breakdown_rows)


def set_review_state(
    supabase: Any,
    user_id: str,
    mock_id: str,
    state: str,
) -> dict[str, Any]:
    if state not in VALID_REVIEW_STATES:
        raise ValueError(f"invalid review state: {state}")
    items = safe_required(
        lambda: (
            supabase.table("mock_tests")
            .update({"review_state": state, "updated_at": _now_iso()})
            .eq("id", mock_id)
            .eq("user_id", user_id)
            .execute()
        ),
        op="mock_tests.update_review_state",
        log=logger,
    )
    if not items:
        raise LookupError("mock not found")
    return _serialise_mock(items[0])


# ─────────────────────── correction-task generation ─────────────────────────


def _draft_corrections_from_mock(mock: dict[str, Any]) -> list[dict[str, Any]]:
    """Manual/logged-mock correction adapter — thin wrapper over the shared policy.

    Aggregates the ENTIRE ``error_patterns`` dict through correction_policy
    (alias collisions collapse to one canonical count), then emits one correction
    per canonical category the policy returns, in the policy's deterministic
    order, with category-only titles. The persisted ``topic`` for error-backed
    corrections is ``weak_topics[0]`` (a display label). The shared policy owns
    the weak-topic concept_gap fallback; because the policy returns one category
    set per normalized evidence input, manual mocks emit one weak-topic fallback
    correction for ``weak_topics[0]`` when no recognized error evidence is
    present. No independent per-key categorization here.
    """
    errors = mock.get("error_patterns") or {}
    weak = list(mock.get("weak_topics") or [])
    topic = weak[0] if weak else None

    categories = select_categories(
        CorrectionPolicyInput(
            topic=topic,
            error_counts=dict(errors),
            weak_topic=bool(weak),
            evidence_mode="summary",
        )
    )
    out: list[dict[str, Any]] = [
        {
            "category": cat,
            "title": correction_title(cat),
            "topic": topic,
            "source_questions": [],
        }
        for cat in categories
    ]

    return out


def draft_correction_tasks(
    supabase: Any,
    user_id: str,
    mock_id: str,
) -> list[dict[str, Any]]:
    """Generate + persist correction-task suggestions for a manual mock.

    Atomically replaces any prior drafted (not-yet-applied) corrections for the
    mock and flips review_state to ``correction_drafted``.  A single call to the
    replace_manual_mock_correction_drafts RPC performs the full
    upsert → delete-obsolete → review_state update in one DB transaction, so
    there is no window where prior drafts are lost on insert failure.

    Passing an empty draft set (no error patterns, no weak topics) is an
    explicitly supported case: the RPC deletes all existing drafted rows and sets
    review_state to 'reviewed' (not 'correction_drafted').

    DB failure propagates to the caller — the FastAPI route returns 500.

    Raises:
        LookupError: mock_id not found or not owned by user_id.
        PlatformAttemptCorrectionForbiddenError: mock has source_type=platform_attempt;
            MasteryWriter owns that pipeline — manual drafting is forbidden.
    """
    mock = get_mock(supabase, user_id, mock_id)
    if not mock:
        raise LookupError("mock not found")

    if (mock.get("source_type") or "manual_log") == "platform_attempt":
        raise PlatformAttemptCorrectionForbiddenError(
            f"PLATFORM_ATTEMPT_MANUAL_CORRECTION_FORBIDDEN mock_id={mock_id}"
        )

    drafts = _draft_corrections_from_mock(mock)

    # Single atomic RPC: upsert desired rows, delete obsolete drafted rows,
    # update review_state — all in one transaction.  No _safe wrapper: DB
    # failure propagates so the caller (study_os.py route) returns 500.
    result = supabase.rpc(
        "replace_manual_mock_correction_drafts",
        {
            "p_mock_test_id": mock_id,
            "p_user_id": user_id,
            "p_drafts": drafts,
        },
    ).execute()
    rows = getattr(result, "data", None) or []
    return [_serialise_correction(r) for r in rows]


def apply_correction_task(
    supabase: Any,
    user_id: str,
    correction_id: str,
) -> dict[str, Any]:
    """Push a drafted correction task into the user's study_tasks.

    Creates a study_tasks row tagged as a correction task and links it
    back via mock_correction_tasks.study_task_id + state='applied'.
    """
    rows = _safe(
        lambda: (
            supabase.table("mock_correction_tasks")
            .select("*")
            .eq("id", correction_id)
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        ),
        default=None,
    )
    items = getattr(rows, "data", None) or []
    if not items:
        raise LookupError("correction task not found")
    correction = items[0]
    if correction.get("state") == "applied":
        return _serialise_correction(correction)

    # Find the user's active plan to attach the task to. plan_id may
    # be null if no active plan — the task still persists.
    plan_id = None
    plans = _safe(
        lambda: (
            supabase.table("study_plans")
            .select("id")
            .eq("user_id", user_id)
            .eq("status", "active")
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        ),
        default=None,
    )
    plan_items = getattr(plans, "data", None) or []
    if plan_items:
        plan_id = plan_items[0].get("id")

    task_payload = build_correction_task_payload(supabase, user_id, correction, plan_id)
    task_items = safe_required(
        lambda: supabase.table("study_tasks").insert(task_payload).execute(),
        op="study_tasks.insert_correction",
        log=logger,
    )
    if not task_items:
        raise RuntimeError("could not create study task")
    task = task_items[0]

    # Only a correction that is still not applied may be linked: two taps at
    # once must not both win.
    applied_at = _now_iso()
    updated = _safe(
        lambda: (
            supabase.table("mock_correction_tasks")
            .update({
                "state": "applied",
                "study_task_id": task["id"],
                "applied_at": applied_at,
            })
            .eq("id", correction_id)
            .eq("user_id", user_id)
            .neq("state", "applied")
            .execute()
        ),
        default=None,
    )
    updated_items = getattr(updated, "data", None) or []
    if updated_items:
        return _serialise_correction(updated_items[0])

    # CORR-FIX-1: the correction was not linked, so the task just created
    # would be an orphan on the learner's plan. Remove it.
    removed = _safe(
        lambda: (
            supabase.table("study_tasks")
            .delete()
            .eq("id", task["id"])
            .eq("user_id", user_id)
            .execute()
        ),
        default=None,
    )
    if removed is None:
        logger.error(
            "CORR-FIX-1 orphan study task: correction %s was not marked applied and "
            "study_tasks %s could not be deleted",
            correction_id, task.get("id"),
        )
    current = _safe(
        lambda: (
            supabase.table("mock_correction_tasks")
            .select("*")
            .eq("id", correction_id)
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        ),
        default=None,
    )
    current_items = getattr(current, "data", None) or []
    if current_items and current_items[0].get("state") == "applied":
        # A concurrent apply won; return what it wrote.
        return _serialise_correction(current_items[0])
    raise RuntimeError("could not mark correction task applied")


def _correction_topic(supabase: Any, topic_ref: Any) -> dict[str, Any]:
    """Columns for the correction's topic.

    A platform attempt stores a topic id; a manual mock stores the label the
    learner typed. Only an id that exists in ``topics`` becomes ``topic_id``.
    """
    if not topic_ref:
        return {}
    if not _looks_like_uuid(topic_ref):
        return {"topic": str(topic_ref)}
    rows = _safe(
        lambda: (
            supabase.table("topics")
            .select("id, name, subject_id")
            .eq("id", str(topic_ref))
            .limit(1)
            .execute()
        ),
        default=None,
    )
    items = getattr(rows, "data", None) or []
    if not items:
        return {}
    topic = items[0]
    out: dict[str, Any] = {"topic_id": str(topic["id"]), "topic": topic.get("name")}
    subject_id = topic.get("subject_id")
    if subject_id:
        out["subject_id"] = str(subject_id)
        subjects = _safe(
            lambda: (
                supabase.table("subjects").select("id, name").eq("id", str(subject_id)).limit(1).execute()
            ),
            default=None,
        )
        subject_items = getattr(subjects, "data", None) or []
        if subject_items:
            out["subject"] = subject_items[0].get("name")
    return out


def build_correction_task_payload(
    supabase: Any,
    user_id: str,
    correction: dict[str, Any],
    plan_id: str | None,
) -> dict[str, Any]:
    """The ``study_tasks`` row for an applied correction.

    CORR-FIX-1: every key is a real ``study_tasks`` column (migrations 002,
    017, 034, 205, 289); tests/study_os/test_corr_fix_1_schema_contract.py
    inserts this exact payload into that schema. The task is dated today so it
    shows on Today, and is ``source='user'`` so the nightly regeneration keeps
    it (migration 289).
    """
    # Imported here: planner_board imports the planner, which is heavy and is
    # not needed by the read paths of this module.
    from app.study_os.plan_preferences import get_plan_preferences
    from app.study_os.planner import _DEFAULT_SIZE, _SIZE_MINUTES, _resolve_target_exam, _today_iso
    from app.study_os.planner_board import day_label_for

    mock_test_id = correction.get("mock_test_id")
    context = {
        "source": "mock_correction",
        "mock_test_id": mock_test_id,
        "category": correction.get("category"),
        "source_questions": list(correction.get("source_questions") or []),
    }
    today = _today_iso()
    prefs = _safe(lambda: get_plan_preferences(supabase, user_id), default=None) or {}
    size = prefs.get("preferred_task_size") or _DEFAULT_SIZE
    payload: dict[str, Any] = {
        "user_id": user_id,
        "plan_id": plan_id,
        "title": correction.get("title") or "Mock correction",
        "task_type": "mock_correction",
        "status": "planned",
        "source": "user",
        "scheduled_date": today,
        "day_label": day_label_for(today),
        "planned_minutes": _SIZE_MINUTES.get(size, _SIZE_MINUTES[_DEFAULT_SIZE]),
        "launch_type": "mock_correction",
        "launch_context": context,
        "why_this_task": dict(context),
    }
    if _looks_like_uuid(mock_test_id):
        payload["launch_entity_id"] = str(mock_test_id)
    payload.update(_correction_topic(supabase, correction.get("topic")))
    exam = _safe(lambda: _resolve_target_exam(supabase, user_id), default=None)
    if (exam or {}).get("id"):
        payload["exam_id"] = exam["id"]
    return payload


def dismiss_correction_task(
    supabase: Any,
    user_id: str,
    correction_id: str,
) -> dict[str, Any]:
    updated = _safe(
        lambda: (
            supabase.table("mock_correction_tasks")
            .update({"state": "dismissed"})
            .eq("id", correction_id)
            .eq("user_id", user_id)
            .execute()
        ),
        default=None,
    )
    items = getattr(updated, "data", None) or []
    if not items:
        raise LookupError("correction task not found")
    return _serialise_correction(items[0])


# ──────────────────────────── analysis bundle ───────────────────────────────
def get_mock_analysis(
    supabase: Any,
    user_id: str,
    mock_id: str,
) -> dict[str, Any] | None:
    """Single-shot bundle the analysis screen needs for one mock."""
    mock = get_mock(supabase, user_id, mock_id)
    if not mock:
        return None
    corrections = _with_topic_names(supabase, list_correction_tasks(supabase, user_id, mock_id))
    return {
        "mock": mock,
        "subject_breakdown": mock.get("subject_breakdown") or [],
        "weak_topics": mock.get("weak_topics") or [],
        "error_patterns": mock.get("error_patterns") or {},
        "review_state": mock.get("review_state") or "unreviewed",
        "correction_tasks": corrections,
    }


def _with_topic_names(supabase: Any, corrections: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Fill ``topic_name`` for corrections whose ``topic`` is a topic id.

    One batched read for the whole list. An id that does not resolve leaves
    ``topic_name`` None, so the learner never sees it.
    """
    ids = sorted({str(c["topic"]) for c in corrections if _looks_like_uuid(c.get("topic"))})
    if not ids:
        return corrections
    names = {
        str(r.get("id")): r.get("name")
        for r in _data(lambda: supabase.table("topics").select("id, name").in_("id", ids).execute())
    }
    return [
        {**c, "topic_name": names.get(str(c["topic"])) or None} if _looks_like_uuid(c.get("topic")) else c
        for c in corrections
    ]


# ─── Subject-breakdown recompute service ─────────────────────────────────


def recompute_subject_breakdowns(supabase: Any, mock_id: str) -> dict[str, Any]:
    """Rebuild ``mock_subject_breakdowns`` for one mock by aggregating
    per-topic data from ``mock_topic_breakdowns``.

    Use case: a mock was logged with subject totals but per-topic
    breakdowns came in later via the review flow, or the original
    subject totals were entered by hand and have drifted from the
    topic-level truth. Recompute deletes existing subject rows for
    the mock and re-inserts them from a topics→subject group-by.

    Returns ``{outcome: ok|no_change|error, breakdowns_before, breakdowns_after}``.
    Never raises — caller decides what to do with ``outcome``.
    """
    try:
        topic_rows = _safe(
            lambda: supabase.table("mock_topic_breakdowns")
            .select("topic_id, subject_id, total_questions, correct_answers, wrong_answers, marks, accuracy")
            .eq("mock_test_id", mock_id)
            .execute()
            .data,
            default=[],
        ) or []

        before = _safe(
            lambda: supabase.table("mock_subject_breakdowns")
            .select("id", count="exact")
            .eq("mock_test_id", mock_id)
            .execute(),
            default=None,
        )
        before_count = int(getattr(before, "count", 0) or 0)

        if not topic_rows:
            return {"outcome": "no_change", "breakdowns_before": before_count, "breakdowns_after": before_count, "reason": "no_topic_data"}

        # Resolve missing subject_ids by joining with topics. Topic rows
        # written via the review flow already carry subject_id, so this
        # is just a safety net for rows that were inserted before that.
        missing_subject = {t.get("topic_id") for t in topic_rows if not t.get("subject_id") and t.get("topic_id")}
        topic_to_subject: dict[str, str | None] = {}
        if missing_subject:
            joined = _safe(
                lambda: supabase.table("topics")
                .select("id, subject_id")
                .in_("id", list(missing_subject))
                .execute()
                .data,
                default=[],
            ) or []
            topic_to_subject = {r.get("id"): r.get("subject_id") for r in joined}

        agg: dict[str, dict[str, Any]] = {}
        for t in topic_rows:
            sid = t.get("subject_id") or topic_to_subject.get(t.get("topic_id"))
            if not sid:
                continue  # orphaned topic — can't roll up
            slot = agg.setdefault(sid, {
                "subject_id": sid,
                "total_questions": 0,
                "correct_answers": 0,
                "wrong_answers": 0,
                "marks": 0.0,
            })
            for k in ("total_questions", "correct_answers", "wrong_answers"):
                v = t.get(k)
                if isinstance(v, (int, float)):
                    slot[k] += int(v)
            m = t.get("marks")
            if isinstance(m, (int, float)):
                slot["marks"] += float(m)

        rows = []
        for sid, slot in agg.items():
            total = slot["total_questions"] or 0
            correct = slot["correct_answers"] or 0
            wrong = slot["wrong_answers"] or 0
            answered = correct + wrong
            accuracy = round(correct / answered * 100, 2) if answered > 0 else None
            rows.append({
                "mock_test_id": mock_id,
                "subject_id": sid,
                "total_questions": total,
                "correct_answers": correct,
                "wrong_answers": wrong,
                "marks": slot["marks"] or None,
                "accuracy": accuracy,
            })

        if not rows:
            return {"outcome": "no_change", "breakdowns_before": before_count, "breakdowns_after": before_count, "reason": "no_resolvable_subjects"}

        # Replace existing rows. Best-effort delete (some tables forbid
        # bulk delete on a non-PK column; if it fails we still insert
        # and the caller can clean up).
        _safe(
            lambda: supabase.table("mock_subject_breakdowns")
            .delete()
            .eq("mock_test_id", mock_id)
            .execute()
        )
        inserted = _safe(
            lambda: supabase.table("mock_subject_breakdowns").insert(rows).execute(),
            default=None,
        )
        after_data = getattr(inserted, "data", None) or []
        return {
            "outcome": "ok",
            "breakdowns_before": before_count,
            "breakdowns_after": len(after_data) or len(rows),
            "rows": after_data or rows,
        }
    except Exception as exc:  # noqa: BLE001
        return {"outcome": "error", "error": str(exc)[:300], "breakdowns_before": None, "breakdowns_after": None}
