"""CR-FIX-1 — every column the ``--live`` path reads exists in the migrated schema.

``scripts/corpus_readiness_report.py --live`` once selected
``pyq_questions.exam_id``. No migration ever created that column: a question's
exam comes from its paper. The bug surfaced only on the operator's run. This
test replays ``app/supabase/migrations`` in order, statically, tracking
CREATE TABLE columns and ALTER TABLE ADD / DROP / RENAME COLUMN. It then checks
every ``select … from public.<table>`` string in ``_run_live`` against the
result, so a missing column fails in CI. No database and no network are used.
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[4]
SCRIPT = _ROOT / "scripts/corpus_readiness_report.py"
MIGRATIONS = _ROOT / "app/supabase/migrations"

_IDENT = r'"?([A-Za-z_][A-Za-z0-9_]*)"?'
_TABLE = rf'(?:{_IDENT}\.)?{_IDENT}'
_NOT_COLUMNS = {"constraint", "primary", "unique", "check", "foreign", "exclude", "like"}


def _strip_comments(sql: str) -> str:
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)
    return re.sub(r"--[^\n]*", " ", sql)


def _split_top_level(body: str) -> list[str]:
    parts, depth, cur = [], 0, []
    for ch in body:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    parts.append("".join(cur))
    return parts


def _create_body(sql: str, start: int) -> str:
    """The parenthesised column list that opens at or after ``start``."""
    i = sql.index("(", start)
    depth = 0
    for j in range(i, len(sql)):
        if sql[j] == "(":
            depth += 1
        elif sql[j] == ")":
            depth -= 1
            if depth == 0:
                return sql[i + 1 : j]
    raise ValueError("unbalanced CREATE TABLE")


def _public(schema: str | None) -> bool:
    return schema is None or schema.lower() == "public"


def migrated_columns() -> dict[str, set[str]]:
    """table -> columns after applying every migration file in order."""
    tables: dict[str, set[str]] = {}
    create = re.compile(rf"create\s+table\s+(?:if\s+not\s+exists\s+)?{_TABLE}\s*\(", re.I)
    alter = re.compile(
        rf"alter\s+table\s+(?:if\s+exists\s+)?(?:only\s+)?{_TABLE}\s+(.*?);", re.I | re.S
    )
    for path in sorted(MIGRATIONS.glob("*.sql")):
        sql = _strip_comments(path.read_text(encoding="utf-8"))
        events: list[tuple[int, str, re.Match]] = [
            (m.start(), "create", m) for m in create.finditer(sql)
        ] + [(m.start(), "alter", m) for m in alter.finditer(sql)]
        for _, kind, m in sorted(events, key=lambda e: e[0]):
            schema, table = m.group(1), m.group(2).lower()
            if not _public(schema):
                continue
            if kind == "create":
                if table in tables:  # CREATE TABLE IF NOT EXISTS on an existing table
                    continue
                cols = set()
                for item in _split_top_level(_create_body(sql, m.end() - 1)):
                    word = re.match(rf"\s*{_IDENT}", item)
                    if word and word.group(1).lower() not in _NOT_COLUMNS:
                        cols.add(word.group(1).lower())
                tables[table] = cols
                continue
            if table not in tables:
                continue
            actions = m.group(3)
            for a in re.finditer(
                rf"add\s+(?:column\s+)?(?:if\s+not\s+exists\s+)?{_IDENT}", actions, re.I
            ):
                if a.group(1).lower() not in _NOT_COLUMNS | {"column"}:
                    tables[table].add(a.group(1).lower())
            for d in re.finditer(
                rf"drop\s+column\s+(?:if\s+exists\s+)?{_IDENT}", actions, re.I
            ):
                tables[table].discard(d.group(1).lower())
            for r in re.finditer(rf"rename\s+column\s+{_IDENT}\s+to\s+{_IDENT}", actions, re.I):
                tables[table].discard(r.group(1).lower())
                tables[table].add(r.group(2).lower())
    return tables


def live_selects() -> list[tuple[str, list[str]]]:
    """(table, columns) for every SQL string literal in ``_run_live``."""
    tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
    fn = next(
        n for n in ast.walk(tree) if isinstance(n, ast.AsyncFunctionDef) and n.name == "_run_live"
    )
    out = []
    pat = re.compile(r"^\s*select\s+(.*?)\s+from\s+public\.([a-z_]+)\b", re.I | re.S)
    for node in ast.walk(fn):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            m = pat.match(node.value)
            if m:
                cols = [c.strip().lower() for c in m.group(1).split(",")]
                out.append((m.group(2).lower(), cols))
    return out


SCHEMA = migrated_columns()
SELECTS = live_selects()


def test_the_live_path_reads_the_eight_relations():
    assert sorted(t for t, _ in SELECTS) == sorted(
        [
            "pyq_papers",
            "subjects",
            "exams",
            "topics",
            "pyq_questions",
            "pyq_question_topic_tags",
            "mock_question_bank",
            "exam_topic_coverage",
        ]
    )


@pytest.mark.parametrize("table,columns", SELECTS, ids=[t for t, _ in SELECTS])
def test_every_live_column_exists_in_the_migrated_schema(table, columns):
    assert table in SCHEMA, f"no migration creates public.{table}"
    missing = [c for c in columns if c not in SCHEMA[table]]
    assert not missing, f"public.{table} has no column(s) {missing} in app/supabase/migrations"


def test_the_parser_would_have_caught_pyq_questions_exam_id():
    # The exact defect this guards: the question's exam lives on its paper.
    assert "exam_id" not in SCHEMA["pyq_questions"]
    assert "exam_id" in SCHEMA["pyq_papers"]
    assert {"id", "pyq_paper_id", "reviewer_status", "question_type", "metadata"} <= SCHEMA[
        "pyq_questions"
    ]


def test_the_parser_follows_add_and_drop_column():
    # 346 (IPL-5) adds text_answer; 136 drops marks / negative_marks that 135
    # created on mock_question_bank. Commented-out rollback SQL is ignored.
    assert "text_answer" in SCHEMA["mock_attempt_responses"]
    assert "marks" not in SCHEMA["mock_question_bank"]
    assert "negative_marks" not in SCHEMA["mock_question_bank"]
    assert "content_hash" in SCHEMA["pyq_questions"]  # 149's drop is a commented rollback
