"""PRIV-1 — the few read/write primitives the export and the erasure share."""
from __future__ import annotations

from typing import Any, Iterable

from app.common.pagination import paginate

PAGE = 1000
CHUNK = 100

_ABSENT_MARKERS = (
    "pgrst205",
    "pgrst204",
    "42p01",
    "42703",
    "could not find the table",
    "could not find the",
    "does not exist",
)


def is_absent(exc: Exception) -> bool:
    """True when PostgREST says the table (or its column) is not in this
    database. The registry is built from the migrations; a deployment that has
    not applied one of them simply has nothing to export or erase there."""
    text = str(exc).lower()
    return any(marker in text for marker in _ABSENT_MARKERS)


def chunks(values: Iterable[Any], size: int = CHUNK) -> Iterable[list[Any]]:
    batch: list[Any] = []
    for value in values:
        batch.append(value)
        if len(batch) >= size:
            yield batch
            batch = []
    if batch:
        yield batch


def _pages(build) -> list[dict[str, Any]]:
    """Every row of one filtered read, through the shared range walk (which
    ends on content, not on a short page). Ordered by ``id`` where the table
    has one; the few keyed otherwise hold a handful of rows per learner."""
    def walk(ordered: bool) -> list[dict[str, Any]]:
        def fetch(from_n: int, to_n: int):
            query = build()
            if ordered:
                query = query.order("id")
            return query.range(from_n, to_n).execute()

        return paginate(fetch, page_size=PAGE).rows

    try:
        return walk(True)
    except Exception:  # noqa: BLE001 — no id column, or the table is absent
        return walk(False)


def fetch_eq(sb: Any, table: str, column: str, value: Any) -> list[dict[str, Any]] | None:
    """Every row of ``table`` where ``column = value``; ``None`` if the table
    is not in this database."""
    try:
        return _pages(lambda: sb.table(table).select("*").eq(column, value))
    except Exception as exc:  # noqa: BLE001
        if is_absent(exc):
            return None
        raise


def fetch_in(sb: Any, table: str, column: str, values: list[Any]) -> list[dict[str, Any]] | None:
    rows: list[dict[str, Any]] = []
    try:
        for batch in chunks(values):
            rows.extend(_pages(lambda b=batch: sb.table(table).select("*").in_(column, b)))
    except Exception as exc:  # noqa: BLE001
        if is_absent(exc):
            return None
        raise
    return rows
