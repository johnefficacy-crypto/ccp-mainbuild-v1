"""ENG-HUB-1 (E4): the English Daily mix — ten questions on the shared
practice engine, in a fixed recipe, the same for a learner all day.

Recipe, in order (a unit — a row, or a whole passage / case set — is never
split; one that would cross its budget is skipped):

  rc      ONE reading set (a passage with all its questions) from the exam's
          practicable Reading topics, when there is one that fits. Its
          questions count toward the ten.
  weak    up to 6 questions from the learner's 3 weakest practicable English
          topics — PRACTICE-1's "Suggested" signal (``weakest_first``).
  retry   (not served) English questions answered wrong more than 24 h ago.
          REV-LOOP-1 writes ``mistake_entries`` but exposes no read the
          selection can use, so this slice is skipped; its budget goes to fill.
  fill    any shortfall, from the other practicable English topics, weakest
          first.

Deterministic: the order inside every topic and the choice of reading set
are shuffled with a seed from the user id and the learner's date
(Asia/Kolkata), so a learner gets the same mix all day and a new one
tomorrow. Readiness is PRACTICE-1's: only topics the availability read calls
practicable are drawn from, and each from the same capped slice a topic
launch would serve. One pool read for all topics.

READING_TOPIC_IDS mirrors the "reading" group of the frontend mapping
(features/study/practice-hub/englishTopicGroups.js); a test keeps them equal.
"""
from __future__ import annotations

import hashlib
import random
from datetime import date, datetime
from typing import Any, Callable
from zoneinfo import ZoneInfo

DAILY_MIX_SIZE = 10
WEAK_TOPICS = 3
WEAK_BUDGET = 6
LEARNER_TZ = ZoneInfo("Asia/Kolkata")

READING_TOPIC_IDS: tuple[str, ...] = (
    "342ec4bb-5625-4398-9b44-2963d65062a4",  # Explicit detail
    "420312ba-2e38-4e16-a836-7e6764a05535",  # Inference
    "baf763bb-6d36-4a25-b1ba-6419e3b26852",  # Main idea
    "ebdd3a2a-f038-4775-9684-647b6cbbdcbb",  # Tone & purpose
    "abf57bec-5615-4320-a666-ff980779a0c2",  # Argument
    "dbed7599-7bab-45e3-ab53-cb8cbb8a1c55",  # Vocabulary in context
    "bf06f202-6d47-497c-a4e2-5f7f377d0fbb",  # Passage synonyms & antonyms
    "70b4fc2f-cf07-d8ef-fb7e-3025342ba94d",  # Comprehension (general)
)
_READING = frozenset(READING_TOPIC_IDS)


def learner_day(now: datetime | None = None) -> date:
    """The learner's calendar day (IST), which keys the Daily mix seed."""
    return (now or datetime.now(LEARNER_TZ)).astimezone(LEARNER_TZ).date()


def daily_seed(user_id: str, day: date) -> int:
    digest = hashlib.sha256(f"eng-daily-mix:{user_id}:{day.isoformat()}".encode()).digest()
    return int.from_bytes(digest[:8], "big")


def _row_id(r: dict) -> str:
    return str(r.get("id"))


def build_daily_mix(
    *,
    order: list[str],
    load_units: Callable[[list[str]], dict[str, list[list[dict]]]],
    seed: int,
    size: int = DAILY_MIX_SIZE,
) -> dict[str, Any]:
    """Assemble the mix.

    ``order``: every practicable English topic, weakest first (PRACTICE-1's
    ``subject_practice_availability(...)["order"]``). ``load_units``: one call
    over all of ``order`` returning, per topic, its servable units
    (``pyq_practice.topic_unit_queues``). Returns ``{"rows": [...],
    "slices": {"rc": n, "weak": n, "retry": 0, "fill": n}}``; the slice counts
    are for tests and logs, never sent to the client."""
    rng = random.Random(seed)
    order = [str(t) for t in dict.fromkeys(order) if t]
    units = load_units(order) if order else {}
    queues = {tid: list(us) for tid, us in units.items() if us}
    for tid in sorted(queues):
        rng.shuffle(queues[tid])

    out: list[dict] = []
    used: set[str] = set()
    slices = {"rc": 0, "weak": 0, "retry": 0, "fill": 0}

    def fresh(unit: list[dict]) -> bool:
        return not any(_row_id(r) in used for r in unit)

    def take(unit: list[dict], slice_name: str) -> None:
        out.extend(unit)
        used.update(_row_id(r) for r in unit)
        slices[slice_name] += len(unit)

    # rc: one passage set. Sets that leave room for the weak slice first, then
    # any set that fits the mix at all.
    reading = sorted(t for t in queues if t in _READING)
    rng.shuffle(reading)
    candidates = [(tid, u) for tid in reading for u in queues[tid] if len(u) > 1]
    rc = next((c for c in candidates if len(c[1]) <= size - WEAK_BUDGET), None) or next(
        (c for c in candidates if len(c[1]) <= size), None
    )
    if rc is not None:
        queues[rc[0]].remove(rc[1])
        take(rc[1], "rc")

    def round_robin(topics: list[str], budget: int, slice_name: str) -> None:
        live = [t for t in topics if queues.get(t)]
        start = slices[slice_name]
        while live and slices[slice_name] - start < budget and len(out) < size:
            nxt = []
            for tid in live:
                q = queues[tid]
                while q and not fresh(q[0]):
                    q.pop(0)
                if not q:
                    continue
                unit = q.pop(0)
                room = min(budget - (slices[slice_name] - start), size - len(out))
                if len(unit) <= room:
                    take(unit, slice_name)
                if q:
                    nxt.append(tid)
                if slices[slice_name] - start >= budget or len(out) >= size:
                    break
            live = nxt

    weak = order[:WEAK_TOPICS]
    round_robin(weak, min(WEAK_BUDGET, size - len(out)), "weak")
    rest = [t for t in order if t not in weak]
    round_robin(rest, size - len(out), "fill")
    if len(out) < size:
        # Shortfall: the weak topics may still hold rows past their slice.
        round_robin(weak, size - len(out), "fill")
    return {"rows": out, "slices": slices}
