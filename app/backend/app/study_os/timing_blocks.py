"""Timing-block RUNTIME for locked generated mocks (MOCK-FIX-3, D4 / MF3-a..d).

Pure, stdlib-only. The block PLAN is built by ``mock_modes.timing_blocks`` and
frozen into ``template_snapshot.timing_blocks`` at start; this module reads it
together with the attempt row's runtime columns (migration 342):

* ``mock_attempts.current_block_index`` — the open block; one past the last
  block once every block is closed. The compare-and-set key for every write.
* ``mock_attempts.block_state`` — ``{"blocks": [{block_index, entered_at,
  closed_at, close_reason}]}``; ``NULL`` = block 0 entered at ``started_at``.

Rules:

* MF3-a: when a block's time runs out (``entered_at + duration_sec``) it closes
  as ``expired`` AT its deadline and the next block opens at that same instant,
  so an expiry computed late (lazily, on the next read or save) lands on exactly
  the state an on-time expiry would have — two racing readers write identical
  state. After the last block expires the attempt auto-submits.
* MF3-b: an early move closes the block as ``advanced`` now; its unused time is
  lost and the next block starts its own full clock.
* A save for a question of a block that closed as ``expired`` is still accepted
  for ``GRACE_SEC`` after its deadline (an in-flight save at the buzzer).

DB writes live in ``mock_engine``; nothing here touches the database.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

GRACE_SEC = 5
CLOSE_EXPIRED = "expired"
CLOSE_ADVANCED = "advanced"
CLOSE_SUBMITTED = "submitted"
CLOSE_REASONS = (CLOSE_EXPIRED, CLOSE_ADVANCED, CLOSE_SUBMITTED)

# CORR-1: share of a block's time that must be used for it to count as time pressure.
BLOCK_PRESSURE_SHARE = 0.95


def parse_ts(value) -> datetime | None:
    if not value:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    try:
        ts = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return ts if ts.tzinfo else ts.replace(tzinfo=timezone.utc)


def _iso(ts: datetime | None) -> str | None:
    return ts.isoformat() if ts else None


def plan_of(snapshot: dict | None) -> dict | None:
    plan = (snapshot or {}).get("timing_blocks")
    return plan if isinstance(plan, dict) and plan.get("blocks") else None


def is_locked(snapshot: dict | None) -> bool:
    plan = plan_of(snapshot)
    return bool(plan and plan.get("locked") and len(plan["blocks"]) > 1)


def block_of_section(plan: dict, section_index) -> int | None:
    if section_index is None:
        return None
    for b in plan.get("blocks") or []:
        if int(section_index) in [int(i) for i in b.get("section_indexes") or []]:
            return int(b["block_index"])
    return None


class BlockState:
    """The runtime of one locked attempt, as a mutable value."""

    def __init__(self, plan: dict, attempt: dict):
        self.plan = plan
        self.n = len(plan["blocks"])
        self.durations = [int(b.get("duration_sec") or 0) for b in plan["blocks"]]
        stored = (attempt.get("block_state") or {}).get("blocks") if isinstance(attempt.get("block_state"), dict) else None
        self.current = int(attempt.get("current_block_index") or 0)
        self.stored_current = self.current
        by_index = {int(r.get("block_index")): r for r in stored or [] if r.get("block_index") is not None}
        self.runtime = []
        for i in range(self.n):
            r = by_index.get(i) or {}
            self.runtime.append({
                "block_index": i,
                "entered_at": parse_ts(r.get("entered_at")),
                "closed_at": parse_ts(r.get("closed_at")),
                "close_reason": r.get("close_reason"),
            })
        if not stored and self.current == 0:
            self.runtime[0]["entered_at"] = parse_ts(attempt.get("started_at"))

    # ── reads ──
    @property
    def finished(self) -> bool:
        return self.current >= self.n

    def deadline(self, i: int) -> datetime | None:
        entered = self.runtime[i]["entered_at"]
        return entered + timedelta(seconds=self.durations[i]) if entered else None

    def remaining_sec(self, now: datetime) -> int:
        if self.finished:
            return 0
        dl = self.deadline(self.current)
        return max(0, int((dl - now).total_seconds())) if dl else 0

    def final_deadline(self) -> datetime | None:
        """The latest the attempt can end now: the open block's deadline plus the
        full time of every block after it; the last close once all are closed."""
        if self.finished:
            return self.runtime[-1]["closed_at"]
        dl = self.deadline(self.current)
        if dl is None:
            return None
        return dl + timedelta(seconds=sum(self.durations[self.current + 1:]))

    # ── transitions ──
    def _close(self, i: int, at: datetime, reason: str) -> None:
        self.runtime[i]["closed_at"] = at
        self.runtime[i]["close_reason"] = reason
        self.current = i + 1
        if self.current < self.n:
            self.runtime[self.current]["entered_at"] = at

    def roll(self, now: datetime) -> bool:
        """Close every block whose deadline is at or before ``now`` (MF3-a).
        True when anything changed."""
        changed = False
        while not self.finished:
            dl = self.deadline(self.current)
            if dl is None or now < dl:
                break
            self._close(self.current, dl, CLOSE_EXPIRED)
            changed = True
        return changed

    def advance(self, now: datetime) -> None:
        """Close the open block early (MF3-b); the last one closes as submitted."""
        reason = CLOSE_SUBMITTED if self.current == self.n - 1 else CLOSE_ADVANCED
        self._close(self.current, now, reason)

    def close_for_submit(self, now: datetime) -> None:
        if not self.finished:
            # Nothing opens after a submit: later blocks stay never-entered.
            self.runtime[self.current]["closed_at"] = now
            self.runtime[self.current]["close_reason"] = CLOSE_SUBMITTED
            self.current = self.n

    def accepts_save(self, block_index: int | None, now: datetime) -> bool:
        if block_index is None:
            return True
        if not self.finished and block_index == self.current:
            return True
        r = self.runtime[block_index] if 0 <= block_index < self.n else None
        if r and r["close_reason"] == CLOSE_EXPIRED and r["closed_at"] is not None:
            return now <= r["closed_at"] + timedelta(seconds=GRACE_SEC)
        return False

    # ── serialisation ──
    def to_column(self) -> dict:
        return {
            "blocks": [
                {
                    "block_index": r["block_index"],
                    "entered_at": _iso(r["entered_at"]),
                    "closed_at": _iso(r["closed_at"]),
                    "close_reason": r["close_reason"],
                }
                for r in self.runtime
            ]
        }

    def public(self, now: datetime) -> dict:
        """The aspirant-facing block view for the attempt-state payload."""
        blocks = []
        for b, r in zip(self.plan["blocks"], self.runtime):
            i = int(b["block_index"])
            if r["close_reason"]:
                status = "closed"
            elif i == self.current:
                status = "current"
            else:
                status = "upcoming"
            blocks.append({
                "block_index": i,
                "kind": b.get("kind"),
                "label": b.get("label"),
                "section_indexes": list(b.get("section_indexes") or []),
                "duration_sec": int(b.get("duration_sec") or 0),
                "status": status,
                "entered_at": _iso(r["entered_at"]),
                "closed_at": _iso(r["closed_at"]),
                "close_reason": r["close_reason"],
            })
        return {
            "blocks_locked": True,
            "blocks": blocks,
            "current_block_index": None if self.finished else self.current,
            "current_block_remaining_sec": self.remaining_sec(now),
        }


def unlocked_view(snapshot: dict | None) -> dict:
    """Attempt-state block fields for an unlocked (or plan-less) attempt."""
    plan = plan_of(snapshot)
    blocks = [
        {
            "block_index": int(b.get("block_index") or 0),
            "kind": b.get("kind"),
            "label": b.get("label"),
            "section_indexes": list(b.get("section_indexes") or []),
            "duration_sec": int(b.get("duration_sec") or 0),
            "status": "current",
            "entered_at": None,
            "closed_at": None,
            "close_reason": None,
        }
        for b in (plan or {}).get("blocks") or []
    ]
    return {
        "blocks_locked": False,
        "blocks": blocks,
        "current_block_index": 0 if blocks else None,
        "current_block_remaining_sec": None,
    }


def time_pressured_sections(attempt: dict) -> dict[int, bool] | None:
    """CORR-1 block level: ``{section_index: ran_out_of_time}`` for a LOCKED
    attempt, else ``None`` (the attempt-level rule applies unchanged).

    A block counts as time pressure when it closed as ``expired`` or when at
    least 95% of its time was used when it closed. The runtime is first rolled
    to the submit time, so an attempt auto-submitted by the sweeper (whose
    stored block state may lag) reads the same as one closed block by block;
    a block still open at submit closes at ``submitted_at``. A block never
    entered is not time pressure.
    """
    snapshot = attempt.get("template_snapshot") or {}
    if not is_locked(snapshot):
        return None
    plan = plan_of(snapshot)
    state = BlockState(plan, attempt)
    submitted = parse_ts(attempt.get("submitted_at"))
    if submitted is not None:
        state.roll(submitted)
        state.close_for_submit(submitted)
    out: dict[int, bool] = {}
    for b, r in zip(plan["blocks"], state.runtime):
        duration = int(b.get("duration_sec") or 0)
        pressured = False
        if r["close_reason"] == CLOSE_EXPIRED:
            pressured = True
        elif r["entered_at"] and r["closed_at"] and duration > 0:
            used = (r["closed_at"] - r["entered_at"]).total_seconds()
            pressured = used >= BLOCK_PRESSURE_SHARE * duration
        for idx in b.get("section_indexes") or []:
            out[int(idx)] = pressured
    return out
