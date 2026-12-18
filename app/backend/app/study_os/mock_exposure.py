"""EXPO-1 — exposure cooldown + seeded question order for generated mocks.

Stdlib + one read path. Three pieces:

* Constants: how long an answered question stays out of new generated mocks.
* ``load_seen_set``: once per start, the user's answered history across EVERY
  attempt store, as ``{question_id: SeenEntry}``. Generated mocks, template
  mocks and PYQ practice all write ``mock_attempts`` + ``mock_attempt_responses``
  (PYQ practice goes through ``start_attempt_from_blueprint`` with projected
  ``mock_question_bank`` rows), and ``mock_attempt_responses.question_id`` is a
  FK to ``mock_question_bank.id`` — the selector's id domain. So one store
  covers all three and no mapping step is needed.
* ``seeded_order``: a deterministic shuffle keyed on a stable hash of
  ``(seed, question id)``. The same seed always gives the same order, whatever
  order the rows came in.

The cooldown never changes how many questions a mock gets: rows still cooling
down are held back only while fresh rows can fill the slot, then refilled
oldest-first (``refill_order``). Readiness does not read any of this.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from app.study_os.response_shape import ANSWER_COLUMNS, response_answered

COOLDOWN_CORRECT_DAYS = 30
COOLDOWN_WRONG_DAYS = 7

# Attempt ids per ``in_`` filter on the responses read (URL-length bound).
_ATTEMPT_ID_CHUNK = 200
_PAGE_SIZE = 1000

# ANS-SHAPE-1 (AS-b): DB prefilter on any answer column; the Python
# ``response_answered`` check below is authoritative (blank text, empty list).
_ANSWERED_OR = (
    "selected_option_id.not.is.null,numeric_answer.not.is.null,"
    "text_answer.not.is.null,autosave_snapshot->response_meta->arrangement.not.is.null"
)


@dataclass(frozen=True)
class SeenEntry:
    last_answered_at: datetime
    last_correct: bool


def _parse_ts(value) -> datetime | None:
    if isinstance(value, datetime):
        ts = value
    elif isinstance(value, str) and value:
        try:
            ts = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    else:
        return None
    return ts if ts.tzinfo else ts.replace(tzinfo=timezone.utc)


def _paged(make_query) -> list[dict]:
    rows: list[dict] = []
    start = 0
    while True:
        page = make_query().range(start, start + _PAGE_SIZE - 1).execute().data or []
        rows.extend(page)
        if len(page) < _PAGE_SIZE:
            return rows
        start += _PAGE_SIZE


def load_seen_set(sb, user_id: str) -> dict[str, SeenEntry]:
    """``{question_id: SeenEntry}`` for every question the user has answered in a
    submitted attempt (generated mock, template mock or PYQ practice).

    Two reads, each batched (no per-attempt or per-question query):
    ``mock_attempts`` by ``user_id`` + ``status='submitted'``
    (idx_mock_attempts_user_id), then ``mock_attempt_responses`` by
    ``attempt_id`` (idx_mock_attempt_responses_attempt_id) with an answer
    (``response_shape.response_answered``: option, integer, text or authored
    arrangement — ANS-SHAPE-1). The answer time is the attempt's
    ``submitted_at``; the latest answer per question wins.
    """
    if not user_id:
        return {}
    attempts = _paged(
        lambda: sb.table("mock_attempts")
        .select("id, submitted_at")
        .eq("user_id", user_id)
        .eq("status", "submitted")
    )
    submitted_at = {
        a["id"]: ts for a in attempts if a.get("id") and (ts := _parse_ts(a.get("submitted_at")))
    }
    if not submitted_at:
        return {}

    ids = list(submitted_at)
    responses: list[dict] = []
    for i in range(0, len(ids), _ATTEMPT_ID_CHUNK):
        chunk = ids[i : i + _ATTEMPT_ID_CHUNK]
        responses.extend(
            _paged(
                lambda c=chunk: sb.table("mock_attempt_responses")
                .select(f"attempt_id, question_id, is_correct, {ANSWER_COLUMNS}")
                .in_("attempt_id", c)
                .or_(_ANSWERED_OR)
            )
        )

    seen: dict[str, SeenEntry] = {}
    for r in responses:
        qid = r.get("question_id")
        ts = submitted_at.get(r.get("attempt_id"))
        if not qid or ts is None or not response_answered(r):
            continue
        prev = seen.get(str(qid))
        if prev is None or ts > prev.last_answered_at:
            seen[str(qid)] = SeenEntry(ts, r.get("is_correct") is True)
    return seen


def is_cooling(entry: SeenEntry | None, now: datetime) -> bool:
    """True while an answered question is still inside its cooldown window."""
    if entry is None:
        return False
    days = COOLDOWN_CORRECT_DAYS if entry.last_correct else COOLDOWN_WRONG_DAYS
    return now - entry.last_answered_at <= timedelta(days=days)


def refill_key(entry: SeenEntry, qid: str):
    """Refill order for cooled-down rows: oldest answer first, a wrong answer
    before a correct one on a tie, then id (total order)."""
    return (entry.last_answered_at, entry.last_correct, qid)


def _rank(seed: str, qid: str) -> str:
    return hashlib.sha256(f"{seed}:{qid}".encode()).hexdigest()


def seeded_order(rows: list[dict], seed: str) -> list[dict]:
    """``rows`` in a deterministic order keyed on ``seed`` (replay-safe)."""
    return sorted(rows, key=lambda r: (_rank(seed, str(r.get("id"))), str(r.get("id"))))
