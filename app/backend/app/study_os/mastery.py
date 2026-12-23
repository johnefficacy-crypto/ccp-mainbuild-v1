"""Phase 6 — deterministic user-topic error-pattern derivation.

Reads a user's ``mock_topic_breakdowns`` (joined through ``mock_tests``)
and recomputes ``user_topic_error_patterns``.

SPINE-2: this module no longer writes ``user_topic_mastery``. MasteryWriter
(``app/study_os/mastery_writer.py``) is the only writer of mastery; a mock
review's per-topic totals reach it through ``MasteryWriter.process_review``.

Pure aggregation — no AI, no silent estimation. Fully idempotent: the
same evidence always produces the same rows, because every recompute
aggregates *all* of a user's breakdowns rather than mutating running
state. Every read/write is wrapped so a failure here never breaks the
caller (mock submission).
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Callable

from app.common.pagination import in_chunks
from app.utils.safe import safe_required

logger = logging.getLogger("career_copilot.study_os.mastery")

# error_type values permitted by the migration-033 check constraint.
_VALID_ERROR_TYPES = {
    "concept_gap",
    "memory_gap",
    "careless",
    "speed_issue",
    "misread_question",
    "option_trap",
    "formula_confusion",
    "time_management",
    "unknown",
}


def _safe(call: Callable[[], Any], default: Any = None) -> Any:
    try:
        return call()
    except Exception as exc:  # noqa: BLE001
        logger.warning("mastery read/write failed: %s", exc)
        return default


def _num(value: Any) -> float:
    try:
        return float(value) if value is not None else 0.0
    except (TypeError, ValueError):
        return 0.0


def _existing_row(
    supabase: Any, table: str, match: dict[str, Any]
) -> dict[str, Any] | None:
    """Find one row matching every key in ``match`` (``None`` matched as IS NULL)."""

    def _q():
        q = supabase.table(table).select("id")
        for key, val in match.items():
            q = q.is_(key, None) if val is None else q.eq(key, val)
        return q.limit(1).execute().data

    rows = _safe(_q, default=[]) or []
    return rows[0] if rows else None


def _upsert(supabase: Any, table: str, match: dict[str, Any], payload: dict[str, Any]) -> bool:
    """Update-or-insert one row. Returns True only when the write landed.

    Uses ``safe_required`` so a failed write surfaces (op-tagged)
    instead of being silently counted as success by the caller.
    """
    existing = _existing_row(supabase, table, match)
    if existing:
        written = safe_required(
            lambda: supabase.table(table)
            .update(payload)
            .eq("id", existing["id"])
            .execute(),
            op=f"{table}.update",
            log=logger,
        )
    else:
        written = safe_required(
            lambda: supabase.table(table).insert({**match, **payload}).execute(),
            op=f"{table}.insert",
            log=logger,
        )
    return written is not None


def _load_user_mock_breakdowns(
    supabase: Any, user_id: str
) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    """Return ``(breakdown_rows, mock_meta_by_id)`` for one user.

    ``mock_meta_by_id`` maps ``mock_test_id`` to the mock's exam scoping
    and ``attempted_at`` so breakdowns can be grouped per exam/phase.
    """
    mocks = _safe(
        lambda: (
            supabase.table("mock_tests")
            .select("id, exam_id, exam_phase_id, attempted_at")
            .eq("user_id", user_id)
            .limit(2000)
            .execute()
            .data
        ),
        default=[],
    ) or []
    mock_meta = {m["id"]: m for m in mocks if m.get("id")}
    if not mock_meta:
        return [], {}

    breakdowns = _safe(
        lambda: (
            in_chunks(mock_meta.keys(), lambda batch: (
                supabase.table("mock_topic_breakdowns")
                .select(
                    "mock_test_id, subject_id, topic_id, total_questions, "
                    "correct_answers, wrong_answers, avg_time_sec, error_types"
                )
                .in_("mock_test_id", batch)
                .limit(20000)
                .execute()
                .data
            ))
        ),
        default=[],
    ) or []
    return breakdowns, mock_meta


def recompute_topic_error_patterns(supabase: Any, user_id: str) -> dict[str, Any]:
    """Recompute ``user_topic_error_patterns`` from every breakdown the user has.

    Aggregates every ``mock_topic_breakdowns`` row, grouped by
    ``(topic_id, exam_id, exam_phase_id)``. Returns ``{"error_pattern_rows": n}``.
    Writes never touch ``user_topic_mastery`` (SPINE-2).
    """
    if not user_id:
        return {"error_pattern_rows": 0}

    breakdowns, mock_meta = _load_user_mock_breakdowns(supabase, user_id)
    if not breakdowns:
        return {"error_pattern_rows": 0}

    # group key: (topic_id, exam_id, exam_phase_id)
    groups: dict[tuple, dict[str, Any]] = {}
    for b in breakdowns:
        topic_id = b.get("topic_id")
        if not topic_id:
            continue
        meta = mock_meta.get(b.get("mock_test_id")) or {}
        key = (topic_id, meta.get("exam_id"), meta.get("exam_phase_id"))
        g = groups.setdefault(key, {"errors": {}})
        attempted_at = meta.get("attempted_at")
        for raw_type, count in (b.get("error_types") or {}).items():
            etype = raw_type if raw_type in _VALID_ERROR_TYPES else "unknown"
            g["errors"][etype] = g["errors"].get(etype, 0) + int(_num(count))
            g["errors"].setdefault(f"_seen::{etype}", attempted_at)

    error_pattern_rows = 0
    for (topic_id, exam_id, exam_phase_id), g in groups.items():
        for etype in _VALID_ERROR_TYPES:
            freq = g["errors"].get(etype, 0)
            if freq <= 0:
                continue
            if _upsert(
                supabase,
                "user_topic_error_patterns",
                {
                    "user_id": user_id,
                    "topic_id": topic_id,
                    "exam_id": exam_id,
                    "exam_phase_id": exam_phase_id,
                    "error_type": etype,
                },
                {
                    "frequency_count": freq,
                    "last_seen_at": g["errors"].get(f"_seen::{etype}")
                    or datetime.now(timezone.utc).isoformat(),
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                },
            ):
                error_pattern_rows += 1

    return {"error_pattern_rows": error_pattern_rows}
