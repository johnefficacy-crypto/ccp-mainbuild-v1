"""PERF-1: the process-local caches behind the slow learner reads.

Same shape as JOURNEY-1's cache (a ``TTLCache`` behind a lock), plus what the
Study pages need when they open several endpoints at once:

* **single flight** — concurrent misses on one key run one load, the rest wait;
* **no stale store** — a load that an invalidation overtook is returned to its
  caller but not kept, so a write can never be hidden by a read it raced.

Two caches, both keyed on the client object they were read through:

``exam``   syllabus structure of one exam (locked coverage, its phases, sections
           and topics). The same for every learner; no user data. Dropped by the
           admin coverage writes; at most ``EXAM_TTL_SECONDS`` old.
``user``   one learner's study evidence (mastery, audit, completed tasks,
           self-marks, answered questions). Dropped by every write to it that
           goes through this process: see the callers of :func:`invalidate_user`.
           A write made elsewhere shows within ``TTL_SECONDS``.

Cached values are shared between requests: treat them as read-only.
"""
from __future__ import annotations

import threading
from concurrent.futures import Future
from typing import Any, Callable, Hashable

from cachetools import TTLCache

from app.core.request_timing import ContextThreadPoolExecutor

TTL_SECONDS = 60

#: Exam structure changes only by admin edits, which clear it; the same 300 s
#: as the practice-readiness cache covers a direct SQL edit.
EXAM_TTL_SECONDS = 300

#: Concurrent reads per request; the Supabase client's pool holds 40.
READ_WORKERS = 8


class _Cache:
    def __init__(self, maxsize: int, ttl: int) -> None:
        self._lock = threading.Lock()
        self._entries: TTLCache = TTLCache(maxsize=maxsize, ttl=ttl)
        self._flights: dict[Hashable, Future] = {}
        self._epoch = 0
        self._group_epoch: TTLCache = TTLCache(maxsize=65536, ttl=600)

    def _version(self, group: str) -> tuple[int, int]:
        return self._epoch, self._group_epoch.get(group, 0)

    def get(self, group: str, name: Hashable, client: Any, load: Callable[[], tuple[Any, bool]]) -> Any:
        """The cached value, or ``load()``'s. ``load`` returns ``(value, keep)``;
        a value reached through a failed read passes ``keep=False``. Callers that
        wait on a running load share its outcome, an exception included."""
        key = (group, name)
        with self._lock:
            hit = self._entries.get(key)
            if hit is not None and hit[0] is client:
                return hit[1]
            # The version is part of the flight: a caller arriving after an
            # invalidation never joins a load that began before it.
            version = self._version(group)
            flight_key = (key, version, id(client))
            flight = self._flights.get(flight_key)
            leading = flight is None
            if leading:
                flight = self._flights[flight_key] = Future()
        if not leading:
            return flight.result()
        try:
            value, keep = load()
        except BaseException as exc:
            with self._lock:
                self._flights.pop(flight_key, None)
            flight.set_exception(exc)
            raise
        with self._lock:
            self._flights.pop(flight_key, None)
            if keep and version == self._version(group):
                self._entries[key] = (client, value)
        flight.set_result(value)
        return value

    def invalidate(self, group: str) -> None:
        with self._lock:
            self._group_epoch[group] = self._group_epoch.get(group, 0) + 1
            for key in [k for k in self._entries if k[0] == group]:
                self._entries.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._epoch += 1
            self._entries.clear()


_exam = _Cache(maxsize=256, ttl=EXAM_TTL_SECONDS)
_user = _Cache(maxsize=256, ttl=TTL_SECONDS)


def exam_value(exam_id: str, name: Hashable, client: Any, load: Callable[[], tuple[Any, bool]]) -> Any:
    return _exam.get(str(exam_id), name, client, load)


def user_value(user_id: str, name: Hashable, client: Any, load: Callable[[], tuple[Any, bool]]) -> Any:
    return _user.get(str(user_id), name, client, load)


def invalidate_user(user_id: Any) -> None:
    """Call after any write to a learner's mastery, self-marks, tasks or answers."""
    if user_id:
        _user.invalidate(str(user_id))


def invalidate_exams() -> None:
    """Call after a write to locked coverage."""
    _exam.clear()


def clear() -> None:
    _exam.clear()
    _user.clear()


def run_reads(*reads: Callable[[], Any]) -> list[Any]:
    """Run independent reads concurrently; results in order. Every read finishes
    before this returns; the first failure (in argument order) is raised."""
    if len(reads) < 2:
        return [r() for r in reads]
    with ContextThreadPoolExecutor(
        max_workers=min(READ_WORKERS, len(reads)), thread_name_prefix="learner-read"
    ) as pool:
        futures = [pool.submit(r) for r in reads]
    return [f.result() for f in futures]
