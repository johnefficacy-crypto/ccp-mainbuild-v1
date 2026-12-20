"""PRIV-1 — "Download my data".

Builds one ZIP of JSON files, one per data area, from the caller's rows in
every table of ``user_data_registry.REGISTRY``. Nothing is written to disk or
storage: the archive is assembled in a spooled temporary file and streamed
back, then discarded.

Only the caller's rows are read: every top-level query is ``<user column> =
<caller id>``; a child table is read only through the ids of the caller's own
parent rows.
"""
from __future__ import annotations

import json
import tempfile
import zipfile
from datetime import datetime, timedelta, timezone
from typing import Any

from app.privacy import store
from app.privacy.user_data_registry import AREAS, NOT_PERSONAL, REGISTRY, Child, Entry

EXPORT_INTERVAL = timedelta(hours=24)

README = """Career Copilot — your data

This archive holds everything you entered and everything the app worked out
about you, as JSON files, one per area:

{areas}

account.json is your sign-in identity and consent record. manifest.json lists
how many rows each table contributed.

Columns that only identify platform staff are left out. No card or bank
details are stored by Career Copilot, so none appear here.

Generated {generated_at} (UTC). Nothing was stored on our side to make it.
"""


class ExportTooSoon(Exception):
    def __init__(self, retry_after_seconds: int, next_allowed_at: datetime):
        super().__init__("export_rate_limited")
        self.retry_after_seconds = retry_after_seconds
        self.next_allowed_at = next_allowed_at


def _parse_ts(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def check_rate_limit(sb: Any, user_id: str, now: datetime) -> None:
    """Raise ``ExportTooSoon`` if the caller exported in the last 24 hours."""
    rows = sb.table("profiles").select("data_exported_at").eq("id", user_id).limit(1).execute().data or []
    last = _parse_ts((rows[0] if rows else {}).get("data_exported_at"))
    if last is None:
        return
    next_at = last + EXPORT_INTERVAL
    if now < next_at:
        raise ExportTooSoon(max(1, int((next_at - now).total_seconds())), next_at)


def mark_exported(sb: Any, user_id: str, now: datetime) -> None:
    sb.table("profiles").update({"data_exported_at": now.isoformat()}).eq("id", user_id).execute()


def _strip(rows: list[dict[str, Any]], drop: tuple[str, ...]) -> list[dict[str, Any]]:
    if not drop:
        return rows
    return [{k: v for k, v in row.items() if k not in drop} for row in rows]


def _collect_children(
    sb: Any, children: tuple[Child, ...], parent_ids: list[Any], out: dict[str, list[dict[str, Any]]]
) -> None:
    for child in children:
        if not parent_ids:
            continue
        rows = store.fetch_in(sb, child.table, child.fk, parent_ids)
        if rows is None:
            continue
        if child.export:
            out[child.table] = rows
        if child.children:
            _collect_children(sb, child.children, [r.get("id") for r in rows if r.get("id")], out)


def collect_entry(sb: Any, entry: Entry, user_id: str) -> dict[str, list[dict[str, Any]]]:
    """``{table: rows}`` for one registry entry and its children."""
    out: dict[str, list[dict[str, Any]]] = {}
    seen: set[str] = set()
    rows: list[dict[str, Any]] = []
    present = False
    for column in entry.columns:
        found = store.fetch_eq(sb, entry.table, column, user_id)
        if found is None:
            continue
        present = True
        for row in found:
            marker = json.dumps(row, sort_keys=True, default=str)
            if marker not in seen:
                seen.add(marker)
                rows.append(row)
    if not present:
        return out
    out[entry.table] = _strip(rows, entry.export_drop)
    _collect_children(sb, entry.children, [r.get("id") for r in rows if r.get("id")], out)
    return out


def collect(sb: Any, user: dict[str, Any]) -> dict[str, dict[str, list[dict[str, Any]]]]:
    """``{area: {table: rows}}`` for the caller."""
    areas: dict[str, dict[str, list[dict[str, Any]]]] = {area: {} for area in AREAS}
    for entry in REGISTRY:
        if entry.policy == NOT_PERSONAL:
            continue
        areas[entry.area].update(collect_entry(sb, entry, user["id"]))
    return areas


def _account(user: dict[str, Any], profile: dict[str, Any] | None) -> dict[str, Any]:
    profile = profile or {}
    return {
        "user_id": user.get("id"),
        "email": user.get("email"),
        "phone": user.get("phone"),
        "name": user.get("name"),
        "account_created_at": user.get("created_at"),
        "consent": {
            "consented_at": profile.get("consented_at"),
            "consent_version": profile.get("consent_version"),
        },
    }


def _dump(payload: Any) -> str:
    return json.dumps(payload, indent=2, sort_keys=True, default=str, ensure_ascii=False)


def build_archive(sb: Any, user: dict[str, Any], now: datetime):
    """A file object positioned at 0 holding the ZIP. Caller closes it."""
    areas = collect(sb, user)
    profile_rows = areas.get("profile", {}).get("profiles") or []
    manifest = {
        "generated_at": now.isoformat(),
        "user_id": user.get("id"),
        "files": {
            f"{area}.json": {table: len(rows) for table, rows in sorted(tables.items())}
            for area, tables in areas.items()
        },
    }
    spool = tempfile.SpooledTemporaryFile(max_size=8 * 1024 * 1024)
    with zipfile.ZipFile(spool, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(
            "README.txt",
            README.format(
                areas="\n".join(f"  {area}.json — {label}" for area, label in AREAS.items()),
                generated_at=now.strftime("%Y-%m-%d %H:%M"),
            ),
        )
        archive.writestr("account.json", _dump(_account(user, profile_rows[0] if profile_rows else None)))
        for area, tables in areas.items():
            archive.writestr(f"{area}.json", _dump(tables))
        archive.writestr("manifest.json", _dump(manifest))
    spool.seek(0)
    return spool


def stream(spool, chunk_size: int = 64 * 1024):
    try:
        while True:
            chunk = spool.read(chunk_size)
            if not chunk:
                return
            yield chunk
    finally:
        spool.close()
