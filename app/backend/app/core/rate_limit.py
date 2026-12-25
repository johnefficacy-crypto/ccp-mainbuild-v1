"""In-process token-bucket rate limiter, per user or per client IP.

In-memory only — state is process-local and is lost on restart. Production
runs one backend instance (OPS-SCHED-1), so that is enough; a future PR can
swap this for Redis. The contract (``enforce(user_id, route)`` /
``enforce_ip(request, route)`` -> raise 429 or return) is stable across the
swap.

Every 429 raised here has one shape (RATE-1):
``{"code": "rate_limited", "retry_after_s": N}`` plus a ``Retry-After`` header.
"""
from __future__ import annotations

import math
import threading
import time
from dataclasses import dataclass
from typing import Any

from fastapi import Depends, HTTPException, Request, status

from app.core.auth import get_current_user, get_optional_user

# Per-route configuration: route key -> (capacity, refill_per_minute).
# Capacity is the burst size; refill happens linearly over a 60s window.
# A key names a limit group: every route that passes the same key shares one
# bucket per user (or per IP).
_ROUTE_CONFIG: dict[str, tuple[int, int]] = {
    "policy_updates.read": (60, 60),
    "reminders.write": (30, 30),
    # Idea Canvas drags/creates stickies in bursts; 60/min per aspirant.
    "essay_blocks.write": (60, 60),
    # ── RATE-1 (locked 2026-12-23) ──────────────────────────────────────────
    "community.post": (10, 10),      # threads and replies
    "community.vote": (10, 10),
    "community.report": (10, 10),
    "mock.start": (10, 10),          # mock / practice attempt start
    "mock.answer": (120, 120),       # answer saves, autosave
    "mock.submit": (10, 10),
    "ai.chat": (10, 10),             # on top of the daily quota
    "study.write": (60, 60),         # notes, flashcards, mistakes, revision
    "upload": (10, 10),
    "profile.write": (30, 30),
    "eligibility.recompute": (10, 10),
    "onboarding.guest": (20, 20),    # per IP
    "public.read.catalog": (60, 60),      # per IP when signed out
    "public.read.community": (60, 60),
    "public.read.marketplace": (60, 60),
    "public.read.onboarding": (60, 60),
    "public.read.health": (60, 60),
    # ── RATE-1, by analogy (not in the locked list; see the PR's route table) ─
    "community.member": (10, 10),    # join, RSVP, check-in, partner, bookings
    "community.partner_match": (30, 30),  # SOCIAL-FIX-1: partner candidate list reads
    "compute": (10, 10),             # plan generation, report and review compute
    "payments.write": (10, 10),
    "account.write": (10, 10),
    "learner.write": (60, 60),       # every other learner write
    "public.write": (20, 20),        # unauthenticated POSTs, per IP
}

# Buckets idle for longer than this are dropped on a lazy sweep.
IDLE_EVICT_S = 600.0
_SWEEP_EVERY_S = 60.0


@dataclass
class _Bucket:
    tokens: float
    updated_at: float


_state: dict[tuple[str, str], _Bucket] = {}
_lock = threading.Lock()
_last_sweep = 0.0


def configure(route: str, *, per_minute: int, burst: int | None = None) -> None:
    """Register or override the limit for ``route``. Tests use this."""
    cap = burst if burst is not None else per_minute
    _ROUTE_CONFIG[route] = (cap, per_minute)


def _sweep(now: float) -> None:
    """Drop idle buckets. Caller holds the lock."""
    global _last_sweep
    if now - _last_sweep < _SWEEP_EVERY_S:
        return
    _last_sweep = now
    for key in [k for k, b in _state.items() if now - b.updated_at > IDLE_EVICT_S]:
        del _state[key]


def _take(key_id: str, route: str, now: float) -> int:
    """Consume one token. Returns 0 when allowed, else the whole seconds to
    wait until one token is back (at least 1)."""
    cap, refill_per_min = _ROUTE_CONFIG.get(route, (0, 0))
    if cap <= 0:
        return 0
    per_second = refill_per_min / 60.0
    key = (key_id, route)
    with _lock:
        _sweep(now)
        bucket = _state.get(key)
        if bucket is None:
            bucket = _state[key] = _Bucket(tokens=float(cap), updated_at=now)
        else:
            elapsed = max(0.0, now - bucket.updated_at)
            bucket.tokens = min(float(cap), bucket.tokens + elapsed * per_second)
            bucket.updated_at = now
        if bucket.tokens >= 1.0:
            bucket.tokens -= 1.0
            return 0
        if per_second <= 0:
            return 60
        return max(1, math.ceil((1.0 - bucket.tokens) / per_second))


def _consume(user_id: str, route: str, now: float) -> bool:
    return _take(user_id, route, now) == 0


def _limited(retry_after_s: int) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail={"code": "rate_limited", "retry_after_s": retry_after_s},
        headers={"Retry-After": str(retry_after_s)},
    )


def enforce(user_id: str, route: str) -> None:
    """Consume one token; raise 429 if the bucket is empty."""
    if not user_id or not route:
        return
    wait = _take(f"u:{user_id}", route, time.time())
    if wait:
        raise _limited(wait)


def client_ip(request: Request) -> str:
    """The caller's IP, for every per-IP limit.

    Production is Cloudflare -> Render -> uvicorn. Cloudflare sets
    ``True-Client-IP`` (and ``CF-Connecting-IP``) from the real connection,
    overwriting anything the caller sent; the socket peer is the fallback for
    local runs. ``X-Forwarded-For`` is deliberately ignored: Render only
    appends to it, so its first entry can be faked by the caller and its last
    is a Cloudflare edge shared by many callers.
    """
    for header in ("true-client-ip", "cf-connecting-ip"):
        value = (request.headers.get(header) or "").strip()
        if value:
            return value[:64]
    return (request.client.host if request.client else "") or ""


def enforce_ip(request: Request, route: str) -> None:
    """Like :func:`enforce`, keyed by client IP, for signed-out callers."""
    ip = client_ip(request)
    if not ip or not route:
        return
    wait = _take(f"ip:{ip}", route, time.time())
    if wait:
        raise _limited(wait)


# ── route dependencies ───────────────────────────────────────────────────────
# Use as ``dependencies=[Depends(limit_user("notes.write"))]`` on a route.

def limit_user(route: str):
    """Per-user limit for a route that requires a signed-in caller."""
    def _dep(user: dict = Depends(get_current_user)) -> None:
        enforce(str(user.get("id") or ""), route)
    _dep.rate_limit = ("user", route)  # read by the route-inventory test
    return _dep


def limit_ip(route: str):
    """Per-IP limit, whoever the caller is."""
    def _dep(request: Request) -> None:
        enforce_ip(request, route)
    _dep.rate_limit = ("ip", route)  # read by the route-inventory test
    return _dep


def limit_user_or_ip(route: str):
    """Per-user limit when a token is sent, per-IP otherwise."""
    def _dep(request: Request, user: Any = Depends(get_optional_user)) -> None:
        if user and user.get("id"):
            enforce(str(user["id"]), route)
        else:
            enforce_ip(request, route)
    _dep.rate_limit = ("user_or_ip", route)  # read by the route-inventory test
    return _dep


def bucket_count() -> int:
    """How many buckets are held. Tests and diagnostics."""
    with _lock:
        return len(_state)


def reset() -> None:
    """Drop all in-memory state. Tests only."""
    global _last_sweep
    with _lock:
        _state.clear()
        _last_sweep = 0.0
