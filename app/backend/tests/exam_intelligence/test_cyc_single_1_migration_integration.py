"""Behavioural integration test for migration 325 (CYC-SINGLE-1).

Applies 261 (exam_cycles trust gate) and then 325 (single-operator cycle
verification) to a real Postgres over a hand-bootstrapped minimal schema, and
proves the review_exam_cycle() contract:

  - single_operator: the cycle's own author may promote reviewed -> verified
    when the call comes from the service role, the cycle has an https
    source_url, and the reason is at least 20 characters. The audit row records
    review_mode, the basis and the source_url.
  - refused without the service-role claim, without an https source_url, with a
    short reason, and for a cycle with no author.
  - a committed eligibility pack import still qualifies (318 path) even
    without a source_url.
  - two_person is unchanged: the author is refused (reviewer_is_creator), a
    second admin succeeds, and the audit row records review_mode two_person.
  - EXECUTE stays service-role only.

Runs in CI (backend job: Postgres + EWP_PG_DSN); locally set EWP_PG_DSN to a
disposable superuser DB. Skips when no DB is configured.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import urllib.parse as _urlparse
from pathlib import Path

import pytest

_DSN = os.environ.get("EWP_PG_DSN")
_PSQL = shutil.which("psql")
_MIG = Path(__file__).parents[3] / "supabase/migrations"

pytestmark = [pytest.mark.shared_postgres, pytest.mark.skipif(
    not (_DSN and _PSQL),
    reason="set EWP_PG_DSN to a disposable Postgres superuser DB (and have psql) to run",
)]

_OWN_DB = "cyc_single_1_it_" + re.sub(
    r"\W", "", os.environ.get("PYTEST_XDIST_WORKER", "main")
)

_EXAM = "00000000-0000-0000-0000-0000000000e1"
_AUTHOR = "00000000-0000-0000-0000-00000000a001"
_REVIEWER = "00000000-0000-0000-0000-00000000a002"
_ADMIN_PROFILE = "00000000-0000-0000-0000-00000000ad01"
_USER_PROFILE = "00000000-0000-0000-0000-00000000ab01"

_OFFICIAL_URL = "https://upsc.gov.in/examinations/active-exams"
_SO_REASON = "single operator verify; dates match the official UPSC notice"
_SERVICE = "SELECT set_config('request.jwt.claims', '{\"role\":\"service_role\"}', false);"

_BOOTSTRAP = f"""
DO $$ BEGIN CREATE ROLE authenticated LOGIN; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
DO $$ BEGIN CREATE ROLE service_role LOGIN BYPASSRLS; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
DO $$ BEGIN CREATE ROLE anon LOGIN; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
GRANT USAGE ON SCHEMA public TO authenticated, service_role, anon;

CREATE SCHEMA IF NOT EXISTS auth;
CREATE TABLE IF NOT EXISTS auth.users (
  id uuid PRIMARY KEY,
  raw_app_meta_data jsonb NOT NULL DEFAULT '{{}}'::jsonb
);
CREATE OR REPLACE FUNCTION auth.uid() RETURNS uuid LANGUAGE sql STABLE AS $fn$
  SELECT NULLIF(current_setting('ewp.uid', true), '')::uuid $fn$;
CREATE OR REPLACE FUNCTION public.is_admin(uid uuid) RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public, auth AS $fn$
  SELECT EXISTS (
    SELECT 1 FROM auth.users
    WHERE id = uid
      AND raw_app_meta_data->>'role' IN ('admin', 'super_admin')
  )
$fn$;

CREATE TABLE IF NOT EXISTS public.profiles (
  id uuid PRIMARY KEY,
  is_admin boolean NOT NULL DEFAULT false
);
CREATE TABLE IF NOT EXISTS public.exams (id uuid PRIMARY KEY DEFAULT gen_random_uuid());

CREATE TABLE IF NOT EXISTS public.exam_cycles (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  exam_id uuid NOT NULL REFERENCES public.exams(id) ON DELETE CASCADE,
  year integer,
  cycle_name text NOT NULL,
  status text NOT NULL DEFAULT 'expected'
    CHECK (status IN ('expected','open','active','closed','completed','cancelled')),
  notification_date date,
  application_start date,
  application_end date,
  exam_start date,
  exam_end date,
  source_url text,
  planner_activation_enabled boolean NOT NULL DEFAULT false,
  metadata jsonb NOT NULL DEFAULT '{{}}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(exam_id, year, cycle_name)
);
ALTER TABLE public.exam_cycles ENABLE ROW LEVEL SECURITY;
GRANT SELECT ON public.exam_cycles TO authenticated;
-- The permissive 035 policy that migration 261 must drop + replace.
CREATE POLICY exam_cycles_read_authenticated ON public.exam_cycles
  FOR SELECT TO authenticated USING (true);

CREATE TABLE IF NOT EXISTS public.admin_audit_logs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  actor_id uuid,
  actor_email text,
  action text,
  entity_type text,
  entity_id text,
  new_value jsonb,
  notes text,
  created_at timestamptz NOT NULL DEFAULT now()
);

INSERT INTO auth.users(id, raw_app_meta_data) VALUES
  ('{_AUTHOR}', '{{}}'), ('{_REVIEWER}', '{{}}'),
  ('{_ADMIN_PROFILE}', '{{"role":"admin"}}'), ('{_USER_PROFILE}', '{{}}')
ON CONFLICT (id) DO UPDATE SET raw_app_meta_data = excluded.raw_app_meta_data;
INSERT INTO public.profiles(id, is_admin) VALUES
  ('{_ADMIN_PROFILE}', true), ('{_USER_PROFILE}', false) ON CONFLICT DO NOTHING;
INSERT INTO public.exams(id) VALUES ('{_EXAM}') ON CONFLICT DO NOTHING;


-- Minimal stand-in for 318's eligibility_pack_imports (only what 325 reads).
CREATE TABLE IF NOT EXISTS public.eligibility_pack_imports (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  exam_cycle_id uuid NOT NULL REFERENCES public.exam_cycles(id) ON DELETE CASCADE,
  status text NOT NULL
);
"""

def _swap_dbname(dsn: str, dbname: str) -> str:
    parts = _urlparse.urlsplit(dsn)
    if parts.scheme:
        return _urlparse.urlunsplit(
            (parts.scheme, parts.netloc, "/" + dbname, parts.query, parts.fragment)
        )
    if re.search(r"\bdbname=", dsn):
        return re.sub(r"\bdbname=\S+", "dbname=" + dbname, dsn)
    return dsn.rstrip() + " dbname=" + dbname


def _psql(sql: str) -> None:
    proc = subprocess.run([_PSQL, _DSN, "-v", "ON_ERROR_STOP=1", "-X", "-q", "-c", sql],
                          capture_output=True, text=True, timeout=180)
    assert proc.returncode == 0, f"unexpected failure:\n{proc.stderr}"


def _psql_file(path: Path) -> None:
    proc = subprocess.run([_PSQL, _DSN, "-v", "ON_ERROR_STOP=1", "-X", "-q", "-f", str(path)],
                          capture_output=True, text=True, timeout=180)
    assert proc.returncode == 0, f"failed applying {path.name}:\n{proc.stderr}"


def _psql_try(sql: str) -> subprocess.CompletedProcess:
    return subprocess.run([_PSQL, _DSN, "-v", "ON_ERROR_STOP=1", "-X", "-q", "-c", sql],
                          capture_output=True, text=True, timeout=180)


def _scalar(sql: str) -> str:
    proc = subprocess.run([_PSQL, _DSN, "-t", "-A", "-X", "-q", "-c", sql],
                          capture_output=True, text=True, timeout=180)
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip()


def _admin_psql(sql: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [_PSQL, _swap_dbname(_DSN, "postgres"), "-v", "ON_ERROR_STOP=1", "-X", "-q", "-c", sql],
        capture_output=True, text=True, timeout=180,
    )



def _review(cycle_id: str, expected: str, target: str, actor: str, *,
            mode: str | None = None, reason: str = _SO_REASON,
            service: bool = True) -> subprocess.CompletedProcess:
    mode_arg = f", '{mode}'" if mode is not None else ""
    prefix = _SERVICE if service else ""
    return _psql_try(
        f"{prefix} SELECT public.review_exam_cycle("
        f"'{cycle_id}', '{expected}', '{target}', '{reason}', "
        f"'{actor}', 'actor@example.com'{mode_arg})"
    )


def _reviewed_cycle(name: str, *, source_url: str | None = _OFFICIAL_URL,
                    created_by: str | None = _AUTHOR) -> str:
    """Insert a cycle and take it draft -> reviewed as its author."""
    url = f"'{source_url}'" if source_url else "NULL"
    cb = f"'{created_by}'" if created_by else "NULL"
    cid = _scalar(
        "INSERT INTO public.exam_cycles(exam_id, year, cycle_name, status, exam_start, "
        "source_url, created_by) "
        f"VALUES ('{_EXAM}', 2027, '{name}', 'expected', '2027-05-24', {url}, {cb}) RETURNING id"
    )
    done = _review(cid, "draft", "reviewed", _AUTHOR, reason="author review of the 2027 dates")
    assert done.returncode == 0, done.stderr
    return cid


def _status(cid: str) -> str:
    return _scalar(f"SELECT reviewer_status FROM public.exam_cycles WHERE id='{cid}'")


def _last_audit(cid: str) -> dict:
    raw = _scalar(
        "SELECT new_value FROM public.admin_audit_logs "
        f"WHERE entity_id='{cid}' ORDER BY created_at DESC, id DESC LIMIT 1"
    )
    return json.loads(raw)


@pytest.fixture(scope="module", autouse=True)
def _apply():
    global _DSN
    pre = _admin_psql(f"DROP DATABASE IF EXISTS {_OWN_DB} WITH (FORCE)")
    assert pre.returncode == 0, f"pre-drop failed:\n{pre.stderr}"
    created = _admin_psql(f"CREATE DATABASE {_OWN_DB}")
    assert created.returncode == 0, f"create failed:\n{created.stderr}"

    _DSN = _swap_dbname(_DSN, _OWN_DB)
    try:
        _psql(_BOOTSTRAP)
        _psql_file(_MIG / "261_exam_cycles_trust_gate.sql")
        _psql_file(_MIG / "325_cyc_single_1_cycle_single_operator.sql")
        yield
    finally:
        _admin_psql(f"DROP DATABASE IF EXISTS {_OWN_DB} WITH (FORCE)")


# ── single_operator allowed ──────────────────────────────────────────────────


def test_single_operator_author_verifies_with_official_url():
    cid = _reviewed_cycle("SO allowed")
    done = _review(cid, "reviewed", "verified", _AUTHOR, mode="single_operator")
    assert done.returncode == 0, done.stderr
    assert _status(cid) == "verified"
    assert _scalar(f"SELECT reviewed_by FROM public.exam_cycles WHERE id='{cid}'") == _AUTHOR
    audit = _last_audit(cid)
    assert audit["review_mode"] == "single_operator"
    assert audit["single_operator_basis"] == "official_source_url"
    assert audit["source_url"] == _OFFICIAL_URL
    assert audit["to_status"] == "verified"


def test_committed_pack_import_still_qualifies_without_url():
    cid = _reviewed_cycle("SO pack", source_url=None)
    _psql(f"INSERT INTO public.eligibility_pack_imports(exam_cycle_id, status) "
          f"VALUES ('{cid}', 'committed')")
    done = _review(cid, "reviewed", "verified", _AUTHOR, mode="single_operator")
    assert done.returncode == 0, done.stderr
    assert _last_audit(cid)["single_operator_basis"] == "pack_import"


# ── single_operator refused ──────────────────────────────────────────────────


def test_single_operator_refused_without_service_role():
    cid = _reviewed_cycle("SO no service")
    done = _review(cid, "reviewed", "verified", _AUTHOR, mode="single_operator", service=False)
    assert done.returncode != 0
    assert "only from the service role" in done.stderr
    assert _status(cid) == "reviewed"


def test_single_operator_refused_with_other_jwt_role():
    cid = _reviewed_cycle("SO auth role")
    done = _psql_try(
        "SELECT set_config('request.jwt.claims', '{\"role\":\"authenticated\"}', false); "
        f"SELECT public.review_exam_cycle('{cid}', 'reviewed', 'verified', '{_SO_REASON}', "
        f"'{_AUTHOR}', 'actor@example.com', 'single_operator')"
    )
    assert done.returncode != 0
    assert "single_operator_not_allowed" in done.stderr


@pytest.mark.parametrize("url", [None, "http://upsc.gov.in/notice.pdf", "ftp://upsc.gov.in/x",
                                 "https://", "upsc.gov.in/notice"])
def test_single_operator_refused_without_https_source(url):
    cid = _reviewed_cycle(f"SO url {url}", source_url=url)
    done = _review(cid, "reviewed", "verified", _AUTHOR, mode="single_operator")
    assert done.returncode != 0
    assert "no https source_url" in done.stderr
    assert _status(cid) == "reviewed"


def test_single_operator_refused_with_short_reason():
    cid = _reviewed_cycle("SO short reason")
    done = _review(cid, "reviewed", "verified", _AUTHOR, mode="single_operator",
                   reason="dates checked")  # 13 chars: fine for two_person, not here
    assert done.returncode != 0
    assert "at least 20 characters" in done.stderr
    assert _status(cid) == "reviewed"


def test_single_operator_refused_without_author():
    cid = _scalar(
        "INSERT INTO public.exam_cycles(exam_id, year, cycle_name, status, source_url, "
        "reviewer_status) "
        f"VALUES ('{_EXAM}', 2027, 'SO no author', 'expected', '{_OFFICIAL_URL}', 'reviewed') "
        "RETURNING id"
    )
    done = _review(cid, "reviewed", "verified", _AUTHOR, mode="single_operator")
    assert done.returncode != 0
    assert "creator_missing" in done.stderr


def test_unknown_review_mode_refused():
    cid = _reviewed_cycle("SO bad mode")
    done = _review(cid, "reviewed", "verified", _REVIEWER, mode="solo")
    assert done.returncode != 0
    assert "invalid_review_mode" in done.stderr


# ── two_person unchanged ─────────────────────────────────────────────────────


def test_two_person_author_still_refused():
    cid = _reviewed_cycle("TP author")
    done = _review(cid, "reviewed", "verified", _AUTHOR)  # default mode
    assert done.returncode != 0
    assert "reviewer_is_creator" in done.stderr
    explicit = _review(cid, "reviewed", "verified", _AUTHOR, mode="two_person")
    assert explicit.returncode != 0
    assert "reviewer_is_creator" in explicit.stderr
    assert _status(cid) == "reviewed"


def test_two_person_second_admin_verifies_without_service_claim():
    cid = _reviewed_cycle("TP second admin", source_url=None)
    done = _review(cid, "reviewed", "verified", _REVIEWER, service=False,
                   reason="second admin checked")
    assert done.returncode == 0, done.stderr
    assert _status(cid) == "verified"
    audit = _last_audit(cid)
    assert audit["review_mode"] == "two_person"
    assert "single_operator_basis" not in audit


def test_reviewed_transition_unaffected_by_mode():
    cid = _scalar(
        "INSERT INTO public.exam_cycles(exam_id, year, cycle_name, status, created_by) "
        f"VALUES ('{_EXAM}', 2027, 'TP draft', 'expected', '{_AUTHOR}') RETURNING id"
    )
    done = _review(cid, "draft", "reviewed", _AUTHOR, service=False, reason="author review")
    assert done.returncode == 0, done.stderr
    assert _status(cid) == "reviewed"


# ── grants ───────────────────────────────────────────────────────────────────


def test_execute_is_service_role_only():
    for role in ("authenticated", "anon"):
        assert _scalar(
            "SELECT has_function_privilege("
            f"'{role}', 'public.review_exam_cycle(text,text,text,text,text,text,text)', 'EXECUTE')"
        ) == "f"
    assert _scalar(
        "SELECT has_function_privilege("
        "'service_role', 'public.review_exam_cycle(text,text,text,text,text,text,text)', 'EXECUTE')"
    ) == "t"
