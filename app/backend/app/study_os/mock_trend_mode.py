"""TREND-1: the one place that decides a mock's MODE for score-history readers.

A short mock or a topic mock is not comparable with a full mock: its score
says nothing about the aspirant's full-paper trajectory. Score-trend readers
(the planner's mock-drift trigger, the weekly review trend, the trend
endpoints) therefore read full mocks only by default, and every one of them
classifies a row through ``effective_mode`` below — never inline.

Resolution order for one row (a ``mock_tests`` row or a ``mock_attempts`` row):

1. ``row["mode"]`` — the stored column (``mock_tests.mode``, migration 335,
   written by the compat-row builder in ``mock_engine``).
2. The attempt's ``template_snapshot``: its ``mode`` (MOCK-FIX-2 records the
   generated mode there) else its blueprint ``source`` (``mode_for_source``).
3. ``row["source"]`` when the caller passes a blueprint source directly.
4. Nothing known (manual / imported logs, template mocks, legacy rows with no
   linked attempt) → ``full``.

Source → mode:
    exam_realistic        → full
    pyq_practice_paper    → full
    pyq_practice_section  → topic   (one section of a paper, not the paper)
    pyq_practice_topic    → topic
    anything else / None  → full    (manual or template mock, unknown)

Pure, stdlib-only, except ``resolve_attempt_snapshots`` which batch-reads the
linked attempts for ``mock_tests`` rows that predate the column.
"""
from __future__ import annotations

import logging
from typing import Any, Iterable

from app.common.pagination import in_chunks

logger = logging.getLogger(__name__)

MODE_FULL = "full"
MODE_SHORT = "short"
MODE_TOPIC = "topic"
MODE_ADAPTIVE = "adaptive"
# The values the mock_tests.mode CHECK constraint admits (migration 335).
MODES = (MODE_FULL, MODE_SHORT, MODE_TOPIC, MODE_ADAPTIVE)
DEFAULT_TREND_MODE = MODE_FULL

_SOURCE_MODE = {
    "exam_realistic": MODE_FULL,
    "pyq_practice_paper": MODE_FULL,
    "pyq_practice_section": MODE_TOPIC,
    "pyq_practice_topic": MODE_TOPIC,
}


def mode_for_source(source: Any) -> str:
    """Blueprint ``source`` → mode. Unknown or missing → ``full``."""
    return _SOURCE_MODE.get(source, MODE_FULL) if isinstance(source, str) else MODE_FULL


def attempt_mode(template_snapshot: Any) -> str:
    """The mode of one ``mock_attempts`` row from its ``template_snapshot``."""
    if not isinstance(template_snapshot, dict):
        return MODE_FULL
    mode = template_snapshot.get("mode")
    if mode in MODES:
        return mode
    return mode_for_source(template_snapshot.get("source"))


def effective_mode(row: dict[str, Any] | None, attempt_snapshot: Any = None) -> str:
    """The mode a score-history reader must use for ``row``.

    ``attempt_snapshot`` is the linked attempt's ``template_snapshot`` for a
    ``mock_tests`` row (see ``resolve_attempt_snapshots``); for a
    ``mock_attempts`` row it is read from the row itself.
    """
    row = row or {}
    mode = row.get("mode")
    if mode in MODES:
        return mode
    snap = attempt_snapshot if attempt_snapshot is not None else row.get("template_snapshot")
    if isinstance(snap, dict):
        return attempt_mode(snap)
    return mode_for_source(row.get("source"))


def parse_trend_mode(value: Any) -> str:
    """A trend request's ``mode`` param → a valid mode (default ``full``).

    Raises ``ValueError`` for a value outside ``MODES``.
    """
    if value is None or value == "":
        return DEFAULT_TREND_MODE
    if value not in MODES:
        raise ValueError(f"mode must be one of {', '.join(MODES)}")
    return value


def resolve_attempt_snapshots(supabase: Any, rows: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """``{mock_attempt_id: template_snapshot}`` for ``mock_tests`` rows whose
    ``mode`` is NULL and that link an attempt. One batched read; a read
    failure is logged and yields ``{}`` (those rows then resolve to ``full``,
    the pre-TREND-1 behaviour)."""
    ids = sorted({
        str(r.get("mock_attempt_id"))
        for r in rows or []
        if r.get("mode") not in MODES and r.get("mock_attempt_id")
    })
    if not ids:
        return {}
    try:
        data = (
            in_chunks(ids, lambda batch: (
                supabase.table("mock_attempts")
                .select("id, template_snapshot")
                .in_("id", batch)
                .execute()
                .data
            ))
            or []
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("mock_trend_mode: attempt snapshot read failed: %s", exc)
        return {}
    return {str(a.get("id")): a.get("template_snapshot") for a in data if a.get("id")}


def with_effective_modes(supabase: Any, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """``rows`` (``mock_tests``) with ``effective_mode`` set on each, order kept."""
    snaps = resolve_attempt_snapshots(supabase, rows)
    return [
        {**r, "effective_mode": effective_mode(r, snaps.get(str(r.get("mock_attempt_id"))))}
        for r in rows or []
    ]


def only_mode(supabase: Any, rows: list[dict[str, Any]], mode: str = MODE_FULL) -> list[dict[str, Any]]:
    """The ``mock_tests`` rows whose effective mode is ``mode``, order kept."""
    return [r for r in with_effective_modes(supabase, rows) if r["effective_mode"] == mode]


def trend_items(rows: Iterable[dict[str, Any]], mode: str) -> list[dict[str, Any]]:
    """The score-trend points for submitted ``mock_attempts`` rows of one mode,
    in the order given. Shared by the trend endpoint and JOURNEY-1."""
    items: list[dict[str, Any]] = []
    for r in rows:
        if effective_mode(r) != mode:
            continue
        correct = r.get("total_correct") or 0
        answered = correct + (r.get("total_wrong") or 0)
        items.append({
            "attempt_id": r.get("id"),
            "submitted_at": r.get("submitted_at"),
            "score_pct": float(r.get("score_percentage") or 0),
            "accuracy_pct": round(correct / answered * 100, 2) if answered > 0 else 0.0,
            "time_used_sec": 0,
            "mode": mode,
        })
    return items
