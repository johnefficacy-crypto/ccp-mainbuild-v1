"""ANALYTICS-1 — the numbers behind the admin "Product metrics" page.

Each function calls one SQL function from migration 359 on the service role
and keeps the answer for ten minutes, so opening the page (or several admins
opening it) costs the database at most one run of each query per ten minutes.
"""
from __future__ import annotations

import threading
import time
from datetime import UTC, datetime
from typing import Any, Callable

CACHE_TTL_S = 600.0

_lock = threading.Lock()
_cache: dict[tuple, tuple[float, dict[str, Any]]] = {}


def clear_cache() -> None:
    with _lock:
        _cache.clear()


def _cached(key: tuple, load: Callable[[], list[dict[str, Any]]]) -> dict[str, Any]:
    now = time.time()
    with _lock:
        hit = _cache.get(key)
        if hit and now - hit[0] < CACHE_TTL_S:
            return hit[1]
    value = {"rows": load(), "computed_at": datetime.now(UTC).isoformat()}
    with _lock:
        _cache[key] = (now, value)
    return value


def _rpc(sb: Any, name: str, params: dict[str, Any]) -> list[dict[str, Any]]:
    return list(sb.rpc(name, params).execute().data or [])


def _share(part: Any, whole: Any) -> float | None:
    part, whole = int(part or 0), int(whole or 0)
    return round(part / whole, 4) if whole > 0 else None


def funnel(sb: Any, days: int) -> dict[str, Any]:
    def load() -> list[dict[str, Any]]:
        rows = sorted(_rpc(sb, "product_metrics_funnel", {"p_days": days}), key=lambda r: r["step_order"])
        signed_up = next((int(r["total"] or 0) for r in rows if r["step"] == "signed_up"), 0)
        return [
            {
                "step": r["step"],
                "total": int(r["total"] or 0),
                # Step 1 counts sign-up starts, not people, so it has no share.
                "share_of_signups": None if r["step"] == "signup_started" else _share(r["total"], signed_up),
            }
            for r in rows
        ]

    return {"days": days, **_cached(("funnel", days), load)}


def daily(sb: Any, days: int) -> dict[str, Any]:
    def load() -> list[dict[str, Any]]:
        rows = _rpc(sb, "product_metrics_daily", {"p_days": days})
        return [{k: (v if k == "day" else int(v or 0)) for k, v in r.items()} for r in rows]

    return {"days": days, **_cached(("daily", days), load)}


def retention(sb: Any, weeks: int) -> dict[str, Any]:
    def load() -> list[dict[str, Any]]:
        out = []
        for r in _rpc(sb, "product_metrics_retention", {"p_weeks": weeks}):
            row: dict[str, Any] = {"cohort_week": r["cohort_week"], "signups": int(r["signups"] or 0)}
            for n in ("d1", "d7", "d30"):
                row[f"{n}_due"] = int(r[f"{n}_due"] or 0)
                row[f"{n}_active"] = int(r[f"{n}_active"] or 0)
                row[f"{n}_share"] = _share(r[f"{n}_active"], r[f"{n}_due"])
            out.append(row)
        return out

    return {"weeks": weeks, **_cached(("retention", weeks), load)}
