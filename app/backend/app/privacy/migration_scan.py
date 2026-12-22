"""PRIV-1 — read table definitions out of the SQL migrations.

Used by the registry guard test (and by nothing at request time): it answers
"which tables, as the migrations leave them, carry a column that points at a
user?" so a new user table cannot land without a line in
``user_data_registry``.

Deliberately small: ``create table`` (balanced parentheses, one-line or
multi-line), ``alter table … add column``, ``drop table`` and ``alter table …
rename to``. Not a SQL parser — anything it cannot read it skips.
"""
from __future__ import annotations

import re
from pathlib import Path

_CREATE = re.compile(
    r'create\s+table\s+(?:if\s+not\s+exists\s+)?(?:"?public"?\.)?"?(\w+)"?\s*\(', re.I
)
_ALTER = re.compile(
    r'alter\s+table\s+(?:if\s+exists\s+)?(?:only\s+)?(?:"?public"?\.)?"?(\w+)"?\s+(.*?);',
    re.I | re.S,
)
_ADD_COLUMN = re.compile(r'add\s+column\s+(?:if\s+not\s+exists\s+)?"?(\w+)"?\s+\w+', re.I)
_DROP_COLUMN = re.compile(r'drop\s+column\s+(?:if\s+exists\s+)?"?(\w+)"?', re.I)
_RENAME_TO = re.compile(r'^rename\s+to\s+"?(\w+)"?', re.I)
_DROP = re.compile(r'drop\s+table\s+(?:if\s+exists\s+)?(?:"?public"?\.)?"?(\w+)"?', re.I)
_NOT_A_COLUMN = {
    "constraint", "primary", "unique", "foreign", "check", "exclude", "like",
}


def _strip_comments(sql: str) -> str:
    return re.sub(r"--[^\n]*", "", sql)


def _body(sql: str, open_at: int) -> str | None:
    depth = 0
    for i in range(open_at, len(sql)):
        ch = sql[i]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return sql[open_at + 1 : i]
    return None


def _split_top_level(body: str) -> list[str]:
    parts, depth, start = [], 0, 0
    for i, ch in enumerate(body):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == "," and depth == 0:
            parts.append(body[start:i])
            start = i + 1
    parts.append(body[start:])
    return parts


def _columns(body: str) -> list[str]:
    out = []
    for part in _split_top_level(body):
        m = re.match(r'\s*"?(\w+)"?\s+\S', part)
        if m and m.group(1).lower() not in _NOT_A_COLUMN:
            out.append(m.group(1).lower())
    return out


def scan_migrations(directory: Path) -> dict[str, dict[str, str]]:
    """``{table: {column: "file.sql:line"}}`` as the migrations leave it."""
    tables: dict[str, dict[str, str]] = {}
    for path in sorted(Path(directory).glob("*.sql")):
        sql = _strip_comments(path.read_text(encoding="utf-8"))
        events: list[tuple[int, str, tuple]] = []
        for m in _CREATE.finditer(sql):
            body = _body(sql, m.end() - 1)
            if body is not None:
                events.append((m.start(), "create", (m.group(1).lower(), _columns(body))))
        for m in _ALTER.finditer(sql):
            events.append((m.start(), "alter", (m.group(1).lower(), m.group(2))))
        for m in _DROP.finditer(sql):
            events.append((m.start(), "drop", (m.group(1).lower(),)))
        for pos, kind, args in sorted(events, key=lambda e: e[0]):
            where = f"{path.name}:{sql.count(chr(10), 0, pos) + 1}"
            if kind == "create":
                table, cols = args
                existing = tables.setdefault(table, {})
                for col in cols:
                    existing.setdefault(col, where)
            elif kind == "drop":
                tables.pop(args[0], None)
            else:
                table, rest = args
                renamed = _RENAME_TO.match(rest.strip())
                if renamed and table in tables:
                    tables[renamed.group(1).lower()] = tables.pop(table)
                    continue
                for col in _ADD_COLUMN.finditer(rest):
                    tables.setdefault(table, {}).setdefault(col.group(1).lower(), where)
                for col in _DROP_COLUMN.finditer(rest):
                    tables.get(table, {}).pop(col.group(1).lower(), None)
    return tables
