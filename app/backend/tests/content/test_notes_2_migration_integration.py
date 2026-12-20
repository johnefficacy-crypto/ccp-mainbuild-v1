"""NOTES-2 — behavioural integration test for migration 341 on real Postgres.

Seeds a throwaway database with stand-ins for the tables migrations 291/292
depend on, applies the REAL 291, 292, 340 and then 341 twice (idempotency), and
proves:

  * guard trigger: a section_key must be a section of a topic_note card; a null
    key is a no-op (strategy links unaffected); the N1 format CHECK holds
  * integrity trigger: a body update that orphans a non-rejected link's key is
    refused; a rejected link does not block; cms_rekey_topic_note's replaces[]
    path passes and rewrites links; a failed rekey rolls back completely
  * cms_review_content_card_link: the transition matrix (allowed and refused),
    status CAS, reason required for -> rejected, missing actor, section_key
    re-validation on -> verified, reviewed_by/reviewed_at stamping, the
    admin_audit_logs row, and EXECUTE for service_role only (anon and
    authenticated are refused: the grant pin)

Runs in CI (the backend job provides Postgres + EWP_PG_DSN); locally set
EWP_PG_DSN to a disposable superuser DB. Skips when no DB is configured.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import urllib.parse as _urlparse
import uuid
from pathlib import Path

import pytest

_DSN = os.environ.get("EWP_PG_DSN")
_PSQL = shutil.which("psql")
_MIG = Path(__file__).resolve().parents[2].parent / "supabase" / "migrations"

pytestmark = [pytest.mark.shared_postgres, pytest.mark.skipif(
    not (_DSN and _PSQL),
    reason="set EWP_PG_DSN to a disposable Postgres superuser DB (and have psql) to run",
)]

_OWN_DB = "notes_2_it_" + re.sub(r"\W", "", os.environ.get("PYTEST_XDIST_WORKER", "main"))
_ACTOR = "00000000-0000-0000-0000-0000000000a1"
_TOPIC = "00000000-0000-0000-0000-000000000010"

# Stand-ins for what 291/292 read or reference. The legacy source tables are
# empty, so 291/292's count-agnostic data moves carry zero rows.
_BOOTSTRAP = f"""
DO $$ BEGIN CREATE ROLE authenticated; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
DO $$ BEGIN CREATE ROLE service_role BYPASSRLS; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
DO $$ BEGIN CREATE ROLE anon; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
GRANT USAGE ON SCHEMA public TO authenticated, service_role, anon;
CREATE SCHEMA IF NOT EXISTS auth;
CREATE TABLE auth.users (id uuid PRIMARY KEY);
CREATE TABLE public.admin_audit_logs (id uuid primary key default gen_random_uuid(), actor_id uuid,
  actor_email text, action text not null, entity_type text not null, entity_id text, old_value jsonb,
  new_value jsonb, notes text, created_at timestamptz not null default now(), admin_user_id uuid,
  before_payload jsonb, after_payload jsonb, metadata jsonb);
CREATE TABLE public.topics (id uuid primary key default gen_random_uuid(), name text);
CREATE TABLE public.mock_question_bank (id uuid primary key default gen_random_uuid(), topic_id uuid, microtopic_id uuid);
CREATE TABLE public.pyq_stimuli (id uuid primary key default gen_random_uuid());
CREATE OR REPLACE FUNCTION public.tg_set_updated_at() RETURNS trigger LANGUAGE plpgsql AS $f$
  BEGIN NEW.updated_at := now(); RETURN NEW; END $f$;
CREATE TABLE public.quant_heuristics (id uuid primary key, topic_id uuid, microtopic_id uuid,
  heuristic_code text, name text, heuristic_type text, formula_latex text, standard_method text,
  shortcut_method text, worked_example text, common_traps text, reviewer_status text,
  reviewer_notes text, reviewed_by uuid, reviewed_at timestamptz, is_active boolean,
  created_by uuid, created_at timestamptz, updated_at timestamptz);
CREATE TABLE public.reasoning_strategies (id uuid primary key, topic_id uuid, microtopic_id uuid,
  strategy_code text, name text, strategy_type text, formula_latex text, standard_method text,
  faster_method text, key_observation text, worked_example text, common_traps text,
  reviewer_status text, reviewer_notes text, reviewed_by uuid, reviewed_at timestamptz,
  is_active boolean, created_by uuid, created_at timestamptz, updated_at timestamptz);
CREATE TABLE public.quant_question_heuristics (id uuid primary key, heuristic_id uuid, question_id uuid,
  relevance text, reviewer_status text, reviewed_by uuid, reviewed_at timestamptz, created_at timestamptz);
CREATE TABLE public.reasoning_question_strategies (id uuid primary key, strategy_id uuid, question_id uuid,
  relevance text, reviewer_status text, reviewed_by uuid, reviewed_at timestamptz, created_at timestamptz);
CREATE TABLE public.reasoning_stimulus_strategies (id uuid primary key, strategy_id uuid, stimulus_id uuid,
  relevance text, reviewer_status text, reviewed_by uuid, reviewed_at timestamptz, created_at timestamptz);
INSERT INTO auth.users VALUES ('{_ACTOR}');
INSERT INTO public.topics(id, name) VALUES ('{_TOPIC}', 'Financial Concepts');
"""


def _swap_dbname(dsn: str, dbname: str) -> str:
    parts = _urlparse.urlsplit(dsn)
    if parts.scheme:
        return _urlparse.urlunsplit((parts.scheme, parts.netloc, "/" + dbname, parts.query, parts.fragment))
    if re.search(r"\bdbname=", dsn):
        return re.sub(r"\bdbname=\S+", "dbname=" + dbname, dsn)
    return dsn.rstrip() + " dbname=" + dbname


def _run(args: list[str], dsn: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([_PSQL, dsn or _DSN, "-v", "ON_ERROR_STOP=1", "-X", "-q", *args],
                          capture_output=True, text=True, timeout=180)


def _ok(sql: str) -> None:
    proc = _run(["-c", sql])
    assert proc.returncode == 0, f"unexpected failure:\n{proc.stderr}"


def _fails(sql: str, token: str) -> None:
    proc = _run(["-c", sql])
    assert proc.returncode != 0, f"expected failure ({token}) but succeeded"
    assert token in proc.stderr.lower(), proc.stderr


def _scalar(sql: str) -> str:
    proc = _run(["-t", "-A", "-c", sql])
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip()


@pytest.fixture(scope="module", autouse=True)
def _apply():
    global _DSN
    admin = _swap_dbname(_DSN, "postgres")
    assert _run(["-c", f"DROP DATABASE IF EXISTS {_OWN_DB} WITH (FORCE)"], admin).returncode == 0
    created = _run(["-c", f"CREATE DATABASE {_OWN_DB}"], admin)
    assert created.returncode == 0, created.stderr
    _DSN = _swap_dbname(_DSN, _OWN_DB)
    try:
        _ok(_BOOTSTRAP)
        for name in ("291_content_cards_generalisation", "292_content_card_links_generalisation",
                     "340_notes_1_topic_note_body", "341_notes_2_card_link_section_key",
                     "341_notes_2_card_link_section_key"):  # 341 twice: idempotent
            proc = _run(["-f", str(_MIG / f"{name}.sql")])
            assert proc.returncode == 0, f"failed applying {name}:\n{proc.stderr}"
        yield
    finally:
        _run(["-c", f"DROP DATABASE IF EXISTS {_OWN_DB} WITH (FORCE)"], admin)


# ── fixtures ────────────────────────────────────────────────────────────────

def _note(keys=("ordinary-annuity", "rates"), *, status="pending", active=False) -> str:
    cid = str(uuid.uuid4())
    body = json.dumps({"sections": [{"key": k, "title": k.title()} for k in keys]})
    _ok("INSERT INTO content_cards(id, content_type, topic_id, card_code, name, card_subtype, body, "
        f"body_schema, reviewer_status, is_active) VALUES ('{cid}', 'topic_note', '{_TOPIC}', "
        f"'note-{cid[:8]}', 'Note', 'note', '{body}'::jsonb, 'ccp.topic_note/v1', '{status}', {active})")
    return cid


def _strategy() -> str:
    cid = str(uuid.uuid4())
    _ok("INSERT INTO content_cards(id, content_type, topic_id, card_code, name, card_subtype) VALUES "
        f"('{cid}', 'reasoning_strategy', '{_TOPIC}', 'rs-{cid[:8]}', 'RS', 'approach')")
    return cid


def _question() -> str:
    return _scalar(f"INSERT INTO mock_question_bank(topic_id) VALUES ('{_TOPIC}') RETURNING id")


def _link(card: str, key: str | None, status: str = "pending") -> str:
    k = f"'{key}'" if key else "NULL"
    return _scalar("INSERT INTO content_card_links(card_id, question_id, section_key, reviewer_status) "
                   f"VALUES ('{card}', '{_question()}', {k}, '{status}') RETURNING id")


def _review_sql(link: str, expected: str, new: str, reason: str | None = None,
                actor: str | None = _ACTOR) -> str:
    r = f"'{reason}'" if reason is not None else "NULL"
    a = f"'{actor}'" if actor else "NULL"
    return f"SELECT cms_review_content_card_link('{link}', '{expected}', '{new}', {a}, {r})"


def _status(link: str) -> str:
    return _scalar(f"SELECT reviewer_status FROM content_card_links WHERE id = '{link}'")


def _rekey_sql(card: str, keys: list[dict], renames: dict) -> str:
    body = json.dumps({"sections": keys})
    return (f"SELECT cms_rekey_topic_note('{card}', 'Note', '{_TOPIC}', NULL, "
            f"'{body}'::jsonb, '{json.dumps(renames)}'::jsonb)")


# ── column, guard trigger, format check ─────────────────────────────────────

def test_existing_links_unaffected_and_column_nullable():
    strategy = _strategy()
    link = _link(strategy, None)
    assert _scalar(f"SELECT section_key IS NULL FROM content_card_links WHERE id = '{link}'") == "t"


def test_guard_accepts_a_live_section_key():
    card = _note()
    link = _link(card, "rates")
    assert _scalar(f"SELECT section_key FROM content_card_links WHERE id = '{link}'") == "rates"


def test_guard_rejects_a_key_not_in_the_body():
    card = _note()
    _fails(f"INSERT INTO content_card_links(card_id, question_id, section_key) VALUES "
           f"('{card}', '{_question()}', 'ghost')", "section_key_missing")


def test_guard_rejects_a_key_on_a_non_topic_note_card():
    _fails(f"INSERT INTO content_card_links(card_id, question_id, section_key) VALUES "
           f"('{_strategy()}', '{_question()}', 'rates')", "section_key_invalid")


def test_guard_rejects_moving_a_keyed_link_to_another_card():
    a, b = _note(("rates",)), _note(("other",))
    link = _link(a, "rates")
    _fails(f"UPDATE content_card_links SET card_id = '{b}' WHERE id = '{link}'", "section_key_missing")


def test_format_check_rejects_a_bad_key_even_when_the_body_has_it():
    card = _note(("Bad_Key",))  # the body is not schema-checked in SQL; the link column is
    _fails(f"INSERT INTO content_card_links(card_id, question_id, section_key) VALUES "
           f"('{card}', '{_question()}', 'Bad_Key')", "content_card_links_section_key_format_chk")


def test_service_role_can_write_a_keyed_link_through_the_guard():
    card = _note()
    q = _question()
    _ok(f"SET ROLE service_role; INSERT INTO content_card_links(card_id, question_id, section_key) "
        f"VALUES ('{card}', '{q}', 'rates'); RESET ROLE")


# ── integrity trigger and the rekey RPC ─────────────────────────────────────

def test_integrity_rejects_a_body_update_that_orphans_a_link():
    card = _note()
    _link(card, "rates")
    _fails(f"UPDATE content_cards SET body = '{{\"sections\":[{{\"key\":\"ordinary-annuity\"}}]}}' "
           f"WHERE id = '{card}'", "section_key_orphaned")


def test_integrity_ignores_rejected_links():
    card = _note()
    _link(card, "rates", status="rejected")
    _ok(f"UPDATE content_cards SET body = '{{\"sections\":[{{\"key\":\"ordinary-annuity\"}}]}}' "
        f"WHERE id = '{card}'")


def test_rekey_replaces_path_rewrites_links_and_body():
    card = _note()
    pending, verified, other = _link(card, "rates"), _link(card, "rates", "verified"), _link(card, "ordinary-annuity")
    out = json.loads(_scalar(_rekey_sql(
        card, [{"key": "ordinary-annuity"}, {"key": "nominal-vs-effective", "replaces": ["rates"]}],
        {"rates": "nominal-vs-effective"})))
    assert out == {"ok": True, "card_id": card, "links_rekeyed": 2}
    keys = dict(l.split("|") for l in _scalar(
        f"SELECT id || '|' || section_key FROM content_card_links WHERE card_id = '{card}'").splitlines())
    assert keys == {pending: "nominal-vs-effective", verified: "nominal-vs-effective", other: "ordinary-annuity"}
    assert _status(verified) == "verified"  # review state untouched
    assert _scalar(f"SELECT body->'sections'->1->>'key' FROM content_cards WHERE id = '{card}'") == "nominal-vs-effective"


def test_rekey_to_a_key_missing_from_the_new_body_rolls_back():
    card = _note()
    link = _link(card, "rates")
    _fails(_rekey_sql(card, [{"key": "ordinary-annuity"}, {"key": "rates"}], {"rates": "ghost"}),
           "section_key_missing")
    assert _scalar(f"SELECT section_key FROM content_card_links WHERE id = '{link}'") == "rates"
    assert _scalar(f"SELECT body->'sections'->1->>'key' FROM content_cards WHERE id = '{card}'") == "rates"


def test_rekey_refuses_an_active_or_verified_card():
    for card in (_note(active=True, status="verified"), _note(status="verified")):
        _fails(_rekey_sql(card, [{"key": "rates"}], {}), "concurrent_modification")


def test_rekey_rejects_a_malformed_renames_map():
    card = _note()
    _fails(_rekey_sql(card, [{"key": "rates"}], {"rates": "Bad Key"}), "invalid_renames")


# ── review RPC ──────────────────────────────────────────────────────────────

def test_review_pending_to_verified_stamps_and_audits():
    card = _note()
    link = _link(card, "rates")
    out = json.loads(_scalar(_review_sql(link, "pending", "verified")))
    assert out["ok"] is True and out["new_status"] == "verified" and out["prev_status"] == "pending"
    assert _scalar(f"SELECT reviewer_status || '|' || reviewed_by || '|' || (reviewed_at IS NOT NULL) "
                   f"FROM content_card_links WHERE id = '{link}'") == f"verified|{_ACTOR}|true"
    audit = _scalar("SELECT action || '|' || entity_type || '|' || (old_value->>'status') || '|' || "
                    "(new_value->>'status') || '|' || (new_value->>'section_key') FROM admin_audit_logs "
                    f"WHERE entity_id = '{link}'")
    assert audit == "content_card_link_status_transition|content_card_link|pending|verified|rates"


@pytest.mark.parametrize("start,new,reason", [
    ("pending", "rejected", "not the section this question tests"),
    ("verified", "rejected", "verified in error, wrong section"),
])
def test_review_allowed_rejections(start, new, reason):
    link = _link(_note(), "rates", status=start)
    _ok(_review_sql(link, start, new, reason))
    assert _status(link) == "rejected"
    assert _scalar(f"SELECT notes FROM admin_audit_logs WHERE entity_id = '{link}'") == reason


@pytest.mark.parametrize("start,new,token", [
    ("verified", "verified", "transition_not_allowed"),
    ("rejected", "verified", "transition_not_allowed"),
    ("rejected", "rejected", "transition_not_allowed"),
    ("verified", "pending", "invalid_target_status"),
    ("pending", "needs_correction", "invalid_target_status"),
])
def test_review_refused_transitions(start, new, token):
    link = _link(_note(), "rates", status=start)
    _fails(_review_sql(link, start, new, "a sufficiently long reason"), token)
    assert _status(link) == start
    assert _scalar(f"SELECT count(*) FROM admin_audit_logs WHERE entity_id = '{link}'") == "0"


def test_review_cas_mismatch():
    link = _link(_note(), "rates", status="verified")
    _fails(_review_sql(link, "pending", "rejected", "stale read rejection"), "concurrent_modification")
    assert _status(link) == "verified"


@pytest.mark.parametrize("reason", [None, "   ", "short"])
def test_review_reject_requires_a_real_reason(reason):
    link = _link(_note(), "rates")
    _fails(_review_sql(link, "pending", "rejected", reason), "invalid_reason")
    assert _status(link) == "pending"


def test_review_requires_an_actor():
    link = _link(_note(), "rates")
    _fails(_review_sql(link, "pending", "verified", actor=None), "missing_actor_id")


def test_review_unknown_link_is_not_found():
    _fails(_review_sql(str(uuid.uuid4()), "pending", "verified"), "not_found")


def test_review_revalidates_section_key_before_verify():
    card = _note()
    link = _link(card, "rates")
    # Force the key out of the body behind the integrity trigger's back, as a
    # superuser, to prove the RPC checks it independently.
    _ok("ALTER TABLE content_cards DISABLE TRIGGER content_cards_section_key_integrity; "
        f"UPDATE content_cards SET body = '{{\"sections\":[{{\"key\":\"ordinary-annuity\"}}]}}' WHERE id = '{card}'; "
        "ALTER TABLE content_cards ENABLE TRIGGER content_cards_section_key_integrity")
    _fails(_review_sql(link, "pending", "verified"), "section_key_missing")
    assert _status(link) == "pending"
    # Rejecting it is still allowed.
    _ok(_review_sql(link, "pending", "rejected", "section no longer exists"))


def test_review_of_a_card_level_link_needs_no_section():
    link = _link(_strategy(), None)
    _ok(_review_sql(link, "pending", "verified"))
    assert _status(link) == "verified"


# ── grants: service_role only ───────────────────────────────────────────────

@pytest.mark.parametrize("role", ["anon", "authenticated"])
def test_non_service_roles_cannot_execute_the_rpcs(role):
    link = _link(_note(), "rates")
    _fails(f"SET ROLE {role}; {_review_sql(link, 'pending', 'verified')}", "permission denied")
    _fails(f"SET ROLE {role}; {_rekey_sql(_note(), [{'key': 'rates'}], {})}", "permission denied")
    _fails(f"SET ROLE {role}; SELECT content_card_has_section_key('{uuid.uuid4()}', 'rates')",
           "permission denied")
    assert _status(link) == "pending"


def test_service_role_can_execute_the_review_rpc():
    link = _link(_note(), "rates")
    _ok(f"SET ROLE service_role; {_review_sql(link, 'pending', 'verified')}; RESET ROLE")
    assert _status(link) == "verified"


def test_execute_acl_is_exactly_owner_and_service_role():
    rows = _scalar(
        "SELECT p.proname || ':' || p.prosecdef || ':' || "
        "array_to_string(array(SELECT a.grantee::regrole::text FROM aclexplode(p.proacl) a "
        "WHERE a.privilege_type = 'EXECUTE' ORDER BY 1), ',') FROM pg_proc p "
        "WHERE p.proname IN ('cms_review_content_card_link', 'cms_rekey_topic_note', "
        "'content_card_has_section_key') ORDER BY p.proname").splitlines()
    owner = _scalar("SELECT current_user")
    assert rows == [
        f"cms_rekey_topic_note:true:{','.join(sorted([owner, 'service_role']))}",
        f"cms_review_content_card_link:true:{','.join(sorted([owner, 'service_role']))}",
        f"content_card_has_section_key:false:{','.join(sorted([owner, 'service_role']))}",
    ]
