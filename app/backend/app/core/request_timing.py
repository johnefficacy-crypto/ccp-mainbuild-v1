"""PERF-1: ``Server-Timing`` for the learner reads, counted at the database client.

``ServerTimingMiddleware`` opens a :class:`DbStats` for a request on a timed
path; the httpx hooks on the shared Supabase client (``db/supabase_client.py``)
record every call made while it is open. The header is::

    Server-Timing: db;dur=212.4;desc="9 queries", total;dur=238.0

``db`` is wall time with at least one database call in flight, so overlapping
reads are not counted twice and ``total - db`` is time spent in Python.

Always on: it carries no user data. ``SERVER_TIMING=0`` turns it off.

The stats object travels in a context variable. Starlette copies the context
into the worker thread of a sync route; a thread pool does not, so pools that
read the database use :class:`ContextThreadPoolExecutor`.
"""
from __future__ import annotations

import contextvars
import os
import re
import threading
import time
from concurrent.futures import Future, ThreadPoolExecutor
from typing import Any, Callable

from starlette.datastructures import MutableHeaders

_TIMED_PATHS = re.compile(
    r"^/api/(?:"
    r"study/(?:progress/roadmap|journey|subjects(?:/[^/]+/(?:topics|practice/topics|practice/start))?"
    r"|topics/[^/]+/note)"
    r"|notifications/me/unread-count"
    r")/?$"
)


class DbStats:
    """Database calls made for one request. Thread-safe."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._in_flight = 0
        self._busy_since = 0.0
        self._busy = 0.0
        self.count = 0

    def begin(self) -> None:
        with self._lock:
            self.count += 1
            if self._in_flight == 0:
                self._busy_since = time.perf_counter()
            self._in_flight += 1

    def end(self) -> None:
        with self._lock:
            if self._in_flight == 0:
                return
            self._in_flight -= 1
            if self._in_flight == 0:
                self._busy += time.perf_counter() - self._busy_since

    @property
    def busy_ms(self) -> float:
        with self._lock:
            open_for = time.perf_counter() - self._busy_since if self._in_flight else 0.0
            return (self._busy + open_for) * 1000


_stats: contextvars.ContextVar[DbStats | None] = contextvars.ContextVar("ccp_db_stats", default=None)


def current_stats() -> DbStats | None:
    return _stats.get()


class TimedCall:
    """``with TimedCall():`` around one database call."""

    def __enter__(self) -> "TimedCall":
        self._target = _stats.get()
        if self._target is not None:
            self._target.begin()
        return self

    def __exit__(self, *_exc: Any) -> None:
        if self._target is not None:
            self._target.end()


class ContextThreadPoolExecutor(ThreadPoolExecutor):
    """A thread pool whose tasks see the submitting request's context."""

    def submit(self, fn: Callable[..., Any], /, *args: Any, **kwargs: Any) -> Future:
        return super().submit(contextvars.copy_context().run, fn, *args, **kwargs)


def _enabled() -> bool:
    return os.environ.get("SERVER_TIMING", "1").strip().lower() not in {"0", "false", "no", "off"}


class ServerTimingMiddleware:
    """Pure ASGI, so streamed bodies pass through unbuffered."""

    def __init__(self, app: Any) -> None:
        self.app = app

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        if scope["type"] != "http" or not _TIMED_PATHS.match(scope.get("path", "")) or not _enabled():
            await self.app(scope, receive, send)
            return
        stats = DbStats()
        started = time.perf_counter()

        async def send_with_timing(message: Any) -> None:
            if message["type"] == "http.response.start":
                total = (time.perf_counter() - started) * 1000
                MutableHeaders(scope=message)["Server-Timing"] = (
                    f'db;dur={stats.busy_ms:.1f};desc="{stats.count} queries", total;dur={total:.1f}'
                )
            await send(message)

        token = _stats.set(stats)
        try:
            await self.app(scope, receive, send_with_timing)
        finally:
            _stats.reset(token)
