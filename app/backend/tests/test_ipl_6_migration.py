"""Migration 347 — IPL-6: hint_ladder content cards.

  * static: the only ``347_*`` file; one transaction then a schema reload; a
    self-check refusing when a hint_ladder row exists; 340's topic_note branch
    and 291/340's subtype branches kept verbatim; nothing but the two checks
    and a column comment change;
  * behaviour (real Postgres; skipped without EWP_PG_DSN): on a content_cards
    table carrying 340's two checks and rows of every existing type, 347
    applies, every row still passes, a valid ladder inserts, malformed ladders
    and a ladder body on another type are refused, a re-run is a no-op, and a
    database already holding a hint_ladder row is refused.
"""
from __future__ import annotations

import pathlib
import re

import pytest

from tests.test_ipl_2_migration import _apply
from tests.test_sec_fix_1d_migration import _DSN, _PSQL, _db_dsn, _psql

pytestmark = pytest.mark.shared_postgres

_MIG_DIR = pathlib.Path(__file__).resolve().parents[2] / "supabase" / "migrations"
_PATH = _MIG_DIR / "347_ipl_6_hint_ladder_card.sql"
_PATH_340 = _MIG_DIR / "340_notes_1_topic_note_body.sql"


def _body(path: pathlib.Path) -> str:
    sql = path.read_text(encoding="utf-8").lower()
    return re.sub(r"\s+", " ", "\n".join(line.split("--", 1)[0] for line in sql.splitlines())).strip()


BODY = _body(_PATH)
BODY_340 = _body(_PATH_340)


def _constraint(body: str, name: str) -> str:
    m = re.search(rf"add constraint {name} check \((.*?)\);", body)
    assert m, name
    return m.group(1)


# ── static ───────────────────────────────────────────────────────────────────

def test_number_347_is_unique():
    assert [p.name for p in _MIG_DIR.glob("347_*.sql")] == [_PATH.name]


def test_single_transaction_then_schema_reload():
    assert BODY.startswith("begin;")
    assert BODY.endswith("commit; select pg_notify('pgrst', 'reload schema');")


def test_self_check_refuses_existing_hint_ladder_rows():
    assert "where content_type = 'hint_ladder'" in BODY
    assert "raise exception" in BODY
    assert BODY.index("raise exception") < BODY.index("drop constraint")


def test_envelope_keeps_topic_note_branch_verbatim_and_adds_hint_ladder():
    old = _constraint(BODY_340, "content_cards_body_envelope_chk")
    new = _constraint(BODY, "content_cards_body_envelope_chk")
    topic_note = old.split(" or ")[0]
    assert new.startswith(topic_note + " or ")
    assert (
        "(content_type = 'hint_ladder' and body_schema = 'ccp.hint_ladder/v1' "
        "and body is not null and jsonb_typeof(body) = 'object')"
    ) in new
    assert "(content_type not in ('topic_note', 'hint_ladder') and body is null and body_schema is null)" in new


def test_subtype_keeps_every_branch_and_adds_ladder():
    old = _constraint(BODY_340, "content_cards_subtype_valid")
    new = _constraint(BODY, "content_cards_subtype_valid")
    assert new == old.replace(
        "when 'topic_note' then card_subtype = 'note'",
        "when 'topic_note' then card_subtype = 'note' when 'hint_ladder' then card_subtype = 'ladder'",
    )


def test_changes_only_the_two_checks_and_a_comment():
    assert BODY.count("drop constraint if exists") == 2
    assert BODY.count("add constraint") == 2
    assert BODY.count("comment on column public.content_cards.body_schema") == 1
    for forbidden in ("add column", "drop column", "grant ", "revoke ", "policy", "update ",
                      "delete from", "insert into", "truncate", "alter column", "rename",
                      "create function", "trigger", "index", "default"):
        assert forbidden not in BODY, forbidden


# ── behaviour (real Postgres) ────────────────────────────────────────────────

_DB = "ipl_6_347"

_TABLE = """
CREATE TABLE public.content_cards (
  id serial PRIMARY KEY,
  content_type text NOT NULL,
  card_subtype text NOT NULL,
  body jsonb,
  body_schema text
);
"""

_EXISTING = """
INSERT INTO public.content_cards(content_type, card_subtype, body, body_schema) VALUES
  ('quant_heuristic', 'shortcut', NULL, NULL),
  ('reasoning_strategy', 'pattern', NULL, NULL),
  ('topic_note', 'note', '{"sections": []}', 'ccp.topic_note/v1'),
  ('future_type', 'anything', NULL, NULL);
"""

_LADDER = '{"hints": [{"text": "a", "cost": 1}]}'


def _checks_from_340() -> str:
    text = _PATH_340.read_text(encoding="utf-8")
    stmts = re.findall(
        r"(alter table public\.content_cards\s+drop constraint if exists content_cards_\w+;"
        r"\s*alter table public\.content_cards\s+add constraint content_cards_\w+ check \(.*?\n  \);)",
        text, flags=re.S,
    )
    assert len(stmts) == 2
    return "\n".join(stmts)


def _fresh(name: str) -> str:
    _psql(_DSN, f"DROP DATABASE IF EXISTS {name}")
    _psql(_DSN, f"CREATE DATABASE {name}")
    dsn = _db_dsn(_DSN, name)
    _psql(dsn, _TABLE)
    _psql(dsn, _checks_from_340())
    _psql(dsn, _EXISTING)
    return dsn


@pytest.fixture(scope="module")
def pg():
    if not (_DSN and _PSQL and _DSN.startswith(("postgresql://", "postgres://"))):
        pytest.skip("set EWP_PG_DSN (postgresql:// URI) and have psql to run")
    yield
    _psql(_DSN, f"DROP DATABASE IF EXISTS {_DB}")


def _insert(dsn, ctype, subtype, body, schema):
    body_sql = "NULL" if body is None else f"'{body}'"
    schema_sql = "NULL" if schema is None else f"'{schema}'"
    _psql(dsn, f"INSERT INTO public.content_cards(content_type, card_subtype, body, body_schema) "
               f"VALUES ('{ctype}', '{subtype}', {body_sql}, {schema_sql})")


def test_behaviour_of_347(pg):
    dsn = _fresh(_DB)
    # Before 347: a ladder body is refused (the gap 347 closes).
    with pytest.raises(RuntimeError, match="content_cards_body_envelope_chk"):
        _insert(dsn, "hint_ladder", "ladder", _LADDER, "ccp.hint_ladder/v1")

    before = _psql(dsn, "SELECT string_agg(row_to_json(c)::text, ';' ORDER BY id) FROM public.content_cards c")
    _apply(dsn, _PATH)
    assert _psql(dsn, "SELECT string_agg(row_to_json(c)::text, ';' ORDER BY id) FROM public.content_cards c") == before
    assert _psql(dsn, "SELECT count(*) FROM pg_constraint WHERE conname IN "
                      "('content_cards_body_envelope_chk', 'content_cards_subtype_valid') "
                      "AND convalidated") == "2"

    _insert(dsn, "hint_ladder", "ladder", _LADDER, "ccp.hint_ladder/v1")
    for args, constraint in [
        (("hint_ladder", "note", _LADDER, "ccp.hint_ladder/v1"), "content_cards_subtype_valid"),
        (("hint_ladder", "ladder", None, None), "content_cards_body_envelope_chk"),
        (("hint_ladder", "ladder", _LADDER, "ccp.topic_note/v1"), "content_cards_body_envelope_chk"),
        (("hint_ladder", "ladder", "[1]", "ccp.hint_ladder/v1"), "content_cards_body_envelope_chk"),
        (("topic_note", "note", _LADDER, "ccp.hint_ladder/v1"), "content_cards_body_envelope_chk"),
        (("quant_heuristic", "shortcut", _LADDER, "ccp.hint_ladder/v1"), "content_cards_body_envelope_chk"),
    ]:
        with pytest.raises(RuntimeError, match=constraint):
            _insert(dsn, *args)

    # Re-run: the self-check now sees the ladder row and refuses; nothing changes.
    with pytest.raises(AssertionError, match="ipl-6 self-check"):
        _apply(dsn, _PATH)
    assert _psql(dsn, "SELECT count(*) FROM public.content_cards WHERE content_type = 'hint_ladder'") == "1"
