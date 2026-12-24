"""SOCIAL-FIX-1 — real partner matching, founder names, and the migration.

* Wizard answers are saved per learner; opting out removes the learner from
  every candidate list.
* GET /api/community/partner/candidates filters by exam (then exam family),
  leaves out the learner, active pairs, blocks, guests and accounts waiting
  for erasure, ranks, and returns only the allowed fields.
* Incoming invites are listed on /api/community/partner.
* Groups carry the founder's display name.
* The routes are rate-limited.
* Migration 367 applies twice on real Postgres without duplicates, and the
  new table refuses client writes (EWP_PG_DSN; skipped otherwise).
"""
from __future__ import annotations

import os
import pathlib
import re
import shutil
import subprocess

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import community_runtime
from app.core import rate_limit
from app.privacy.user_data_registry import DELETE, REGISTRY
from tests._shared_postgres import require_shared_postgres
from tests.persona_questions._stub import SBStub

pytestmark = pytest.mark.shared_postgres

ME = {"id": "10000000-0000-4000-8000-000000000001", "email": "me@example.com", "role": "user"}
GUEST = {"id": "10000000-0000-4000-8000-0000000000ff", "role": "user", "is_anonymous": True}
U = {n: f"10000000-0000-4000-8000-00000000000{n}" for n in range(2, 10)}

UPSC = "e0000000-0000-4000-8000-000000000001"
UPSC_FAMILY_STATE = "e0000000-0000-4000-8000-000000000002"  # same family as UPSC
SSC = "e0000000-0000-4000-8000-000000000003"
FAMILY = "f0000000-0000-4000-8000-000000000001"

ALLOWED_FIELDS = {"id", "name", "exam", "stage", "checkin", "language", "invited"}


def _pref(uid, exam=UPSC, opted_in=True, **over):
    row = {"user_id": uid, "exam_id": exam, "stage": "Revision", "checkin": "Evening", "style": None,
           "availability": None, "language": "English", "opted_in": opted_in, "updated_at": "2026-12-20T00:00:00Z"}
    row.update(over)
    return row


def _profile(uid, name, **over):
    row = {"id": uid, "display_name": name, "full_name": f"Full {name}", "email": f"{name}@example.com",
           "phone": "+910000000000", "city": "Pune", "exam_focus": "UPSC", "is_anonymous": False,
           "deletion_scheduled_at": None}
    row.update(over)
    return row


def _db() -> SBStub:
    return SBStub({
        "exams": [
            {"id": UPSC, "slug": "upsc-cse", "name": "UPSC CSE", "exam_family_id": FAMILY, "is_active": True},
            {"id": UPSC_FAMILY_STATE, "slug": "mpsc", "name": "MPSC", "exam_family_id": FAMILY, "is_active": True},
            {"id": SSC, "slug": "ssc-cgl", "name": "SSC CGL", "exam_family_id": None, "is_active": True},
        ],
        "profiles": [
            _profile(ME["id"], "me"),
            _profile(U[2], "same-exam-all-match"),
            _profile(U[3], "same-exam-other-language", ),
            _profile(U[4], "family-exam"),
            _profile(U[5], "other-exam"),
            _profile(U[6], "paired"),
            _profile(U[7], "blocked"),
            _profile(U[8], "opted-out"),
            _profile(U[9], "guest", is_anonymous=True),
        ],
        "partner_match_preferences": [
            _pref(ME["id"]),
            _pref(U[2]),
            _pref(U[3], language="Hindi", checkin="Morning", stage="Just starting"),
            _pref(U[4], exam=UPSC_FAMILY_STATE),
            _pref(U[5], exam=SSC),
            _pref(U[6]),
            _pref(U[7]),
            _pref(U[8], opted_in=False),
            _pref(U[9]),
        ],
        "accountability_pairs": [
            {"id": "p1", "user_a": U[6], "user_b": "10000000-0000-4000-8000-0000000000aa", "status": "active"},
            {"id": "p2", "user_a": U[2], "user_b": "10000000-0000-4000-8000-0000000000bb", "status": "ended"},
        ],
        "partner_rematch_blocks": [{"id": "b1", "user_a": ME["id"], "user_b": U[7], "reason": "asked not to"}],
        "accountability_partner_requests": [],
        "user_events": [],
        "notification_alerts": [],
        "admin_audit_logs": [],
        "study_groups": [],
        "study_group_members": [],
    })


@pytest.fixture
def sb(monkeypatch) -> SBStub:
    stub = _db()
    monkeypatch.setattr(community_runtime, "get_supabase_admin", lambda: stub)
    return stub


def _client(user: dict = ME) -> TestClient:
    app = FastAPI()
    app.include_router(community_runtime.router, prefix="/api")
    app.dependency_overrides[community_runtime.get_current_user] = lambda: user
    app.dependency_overrides[community_runtime.get_optional_user] = lambda: user
    return TestClient(app)


def _candidates(user: dict = ME) -> dict:
    resp = _client(user).get("/api/community/partner/candidates")
    assert resp.status_code == 200, resp.text
    return resp.json()


# ── Candidates ──────────────────────────────────────────────────────────────


def test_candidates_same_exam_first_then_family_and_nobody_else(sb):
    body = _candidates()
    names = [c["name"] for c in body["items"]]
    # Same exam (all four ranks match, then only same exam), then the family exam.
    assert names == ["same-exam-all-match", "same-exam-other-language", "family-exam"]
    assert body["optedIn"] is True and body["exam"] == "upsc-cse" and body["examName"] == "UPSC CSE"
    ids = {c["id"] for c in body["items"]}
    assert ME["id"] not in ids          # never the learner
    assert U[5] not in ids              # other exam, other family
    assert U[6] not in ids              # has an active partner
    assert U[7] not in ids              # blocked from pairing with me
    assert U[8] not in ids              # opted out
    assert U[9] not in ids              # guest session


def test_candidates_return_only_the_allowed_fields(sb):
    items = _candidates()["items"]
    assert items
    for item in items:
        assert set(item) == ALLOWED_FIELDS
    flat = repr(items)
    for leaked in ("example.com", "+91", "Pune", "Full "):
        assert leaked not in flat
    first = items[0]
    assert first == {"id": U[2], "name": "same-exam-all-match", "exam": "UPSC CSE", "stage": "Revision",
                     "checkin": "Evening", "language": "English", "invited": False}


def test_ranking_language_then_checkin_then_stage(sb):
    sb.db["partner_match_preferences"] = [
        _pref(ME["id"]),
        _pref(U[2], stage="Just starting"),                      # language + check-in
        _pref(U[3], language="Hindi"),                           # check-in + stage
        _pref(U[4], checkin="Morning"),                          # language + stage
        _pref(U[5], language="Bilingual", checkin="Morning", stage="Just starting"),  # language only
    ]
    sb.db["accountability_pairs"] = []
    sb.db["partner_rematch_blocks"] = []
    names = [c["name"] for c in _candidates()["items"]]
    assert names == ["same-exam-all-match", "family-exam", "other-exam", "same-exam-other-language"]


def test_block_recorded_the_other_way_round_also_hides(sb):
    sb.db["partner_rematch_blocks"] = [{"id": "b2", "user_a": U[2], "user_b": ME["id"], "reason": "asked not to"}]
    assert U[2] not in {c["id"] for c in _candidates()["items"]}


def test_learner_with_an_erasure_pending_is_not_offered(sb):
    sb.db["profiles"][1]["deletion_scheduled_at"] = "2026-12-30T00:00:00Z"
    assert U[2] not in {c["id"] for c in _candidates()["items"]}


def test_not_opted_in_or_no_preferences_gives_no_candidates(sb):
    sb.db["partner_match_preferences"][0]["opted_in"] = False
    body = _candidates()
    assert body["items"] == [] and body["optedIn"] is False
    sb.db["partner_match_preferences"] = [p for p in sb.db["partner_match_preferences"] if p["user_id"] != ME["id"]]
    assert _candidates()["items"] == []


def test_at_most_ten_candidates(sb):
    extra = [f"20000000-0000-4000-8000-0000000000{n:02d}" for n in range(15)]
    sb.db["profiles"] += [_profile(uid, f"extra-{i}") for i, uid in enumerate(extra)]
    sb.db["partner_match_preferences"] += [_pref(uid) for uid in extra]
    assert len(_candidates()["items"]) == 10


def test_an_invited_candidate_is_marked(sb):
    resp = _client().post("/api/community/partner/invite", json={"candidate_id": U[2]})
    assert resp.status_code == 200, resp.text
    invited = {c["id"]: c["invited"] for c in _candidates()["items"]}
    assert invited[U[2]] is True and invited[U[3]] is False
    # The existing alert type covers the invite notification.
    assert sb.db["notification_alerts"][-1]["alert_type"] == "partner_invite"


def test_incoming_invites_are_listed_with_the_requester_display_name_only(sb):
    _client({**ME, "id": U[2]}).post("/api/community/partner/invite", json={"candidate_id": ME["id"]})
    state = _client().get("/api/community/partner").json()
    assert len(state["incoming"]) == 1
    incoming = state["incoming"][0]
    assert incoming["from"] == {"id": U[2], "name": "same-exam-all-match", "exam": "UPSC"}
    assert "example.com" not in repr(state) and "Full " not in repr(state)
    assert state["you"]["name"] == "me"
    # The learner can accept it through the existing respond route.
    resp = _client().post(f"/api/community/partner/requests/{incoming['id']}/respond", json={"action": "accept"})
    assert resp.status_code == 200 and resp.json()["status"] == "accepted"


# ── Wizard save and opt-out ─────────────────────────────────────────────────


def test_wizard_save_creates_then_updates_one_row(sb):
    sb.db["partner_match_preferences"] = []
    client = _client()
    assert client.get("/api/community/partner/preferences").json() == {"preferences": None}
    resp = client.put("/api/community/partner/preferences", json={
        "exam": "ssc-cgl", "stage": "Mid preparation", "checkin": "Morning", "style": "Data-driven",
        "availability": "Weekends", "language": "Hindi", "opted_in": True,
    })
    assert resp.status_code == 200, resp.text
    prefs = resp.json()["preferences"]
    assert prefs["exam"] == "ssc-cgl" and prefs["examName"] == "SSC CGL" and prefs["optedIn"] is True
    rows = sb.db["partner_match_preferences"]
    assert len(rows) == 1 and rows[0]["exam_id"] == SSC and rows[0]["user_id"] == ME["id"]
    client.put("/api/community/partner/preferences", json={"exam": "upsc-cse", "opted_in": True})
    assert len(sb.db["partner_match_preferences"]) == 1
    assert client.get("/api/community/partner/preferences").json()["preferences"]["exam"] == "upsc-cse"


def test_opting_out_removes_the_learner_from_other_lists(sb):
    them = {**ME, "id": U[2]}
    assert ME["id"] in {c["id"] for c in _candidates(them)["items"]}
    resp = _client().put("/api/community/partner/preferences", json={"exam": "upsc-cse", "opted_in": False})
    assert resp.status_code == 200 and resp.json()["preferences"]["optedIn"] is False
    assert ME["id"] not in {c["id"] for c in _candidates(them)["items"]}


@pytest.mark.parametrize("body, code", [
    ({"exam": "no-such-exam", "opted_in": True}, "unknown_exam"),
    ({"opted_in": True}, "exam_required"),
    ({"exam": "upsc-cse", "stage": "Whenever"}, "invalid_stage"),
    ({"exam": "upsc-cse", "checkin": "Midnight"}, "invalid_checkin"),
    ({"exam": "upsc-cse", "language": "French"}, "invalid_language"),
])
def test_wizard_rejects_bad_answers(sb, body, code):
    resp = _client().put("/api/community/partner/preferences", json=body)
    assert resp.status_code == 422 and resp.json()["detail"]["code"] == code


def test_a_guest_cannot_opt_in(sb):
    resp = _client(GUEST).put("/api/community/partner/preferences", json={"exam": "upsc-cse", "opted_in": True})
    assert resp.status_code == 403 and resp.json()["detail"]["code"] == "anonymous_not_allowed"


def test_preferences_are_exported_and_erased_with_the_account():
    entry = [e for e in REGISTRY if e.table == "partner_match_preferences"]
    assert len(entry) == 1 and entry[0].policy == DELETE and entry[0].columns == ("user_id",)


# ── Groups: founder display name ────────────────────────────────────────────


def test_groups_carry_the_founders_display_name_not_an_id(sb):
    sb.db["study_groups"] = [
        {"id": "g1", "name": "Polity", "status": "active", "visibility": "public", "created_by": U[2]},
        {"id": "g2", "name": "Gone", "status": "active", "visibility": "public", "created_by": "10000000-0000-4000-8000-0000000000cc"},
    ]
    items = {g["id"]: g for g in _client().get("/api/community/groups").json()["items"]}
    assert items["g1"]["founderName"] == "same-exam-all-match"
    assert items["g2"]["founderName"] == "Deleted user"
    detail = _client().get("/api/community/groups/g1").json()["group"]
    assert detail["founderName"] == "same-exam-all-match"


# ── Rate limits ─────────────────────────────────────────────────────────────


def _limit(path: str, method: str):
    for route in community_runtime.router.routes:
        if route.path == path and method in route.methods:
            for dep in route.dependant.dependencies:
                if hasattr(dep.call, "rate_limit"):
                    return dep.call.rate_limit
    return None


@pytest.mark.parametrize("method, path, expected", [
    ("GET", "/community/partner/candidates", ("user", "community.partner_match")),
    ("PUT", "/community/partner/preferences", ("user", "community.member")),
    ("POST", "/community/partner/invite", ("user", "community.member")),
    ("POST", "/community/partner/requests/{request_id}/respond", ("user", "community.member")),
])
def test_partner_routes_are_rate_limited(method, path, expected):
    assert _limit(path, method) == expected
    assert expected[1] in rate_limit._ROUTE_CONFIG


# ── Migration 367 ───────────────────────────────────────────────────────────

_MIG = pathlib.Path(__file__).resolve().parents[2] / "supabase" / "migrations" / "367_social_fix_1_spaces_and_partner_matching.sql"
SQL = _MIG.read_text(encoding="utf-8")
BODY = re.sub(r"\s+", " ", "\n".join(line.split("--", 1)[0] for line in SQL.lower().splitlines())).strip()

SPACES = ["upsc-state-psc", "ssc", "banking-insurance", "railways", "regulatory", "teaching", "general"]


def test_migration_number_is_unique():
    assert [p.name for p in _MIG.parent.glob("367_*.sql")] == [_MIG.name]


def test_migration_seeds_spaces_only_no_people_or_posts():
    for slug in SPACES:
        assert f"'{slug}'" in SQL
    for forbidden in ("community_threads", "community_replies", "insert into public.profiles", "auth.users"):
        assert forbidden not in BODY
    assert BODY.count("on conflict") == 2
    assert "created_by" not in BODY.split("create table if not exists public.partner_match_preferences")[0]


def test_new_table_is_rls_on_owner_select_only():
    assert "alter table public.partner_match_preferences enable row level security;" in BODY
    assert BODY.count("create policy") == 1
    assert "for select to authenticated using (auth.uid() = user_id)" in BODY
    assert "references public.profiles(id) on delete cascade" in BODY


_DSN = os.environ.get("EWP_PG_DSN")
_PSQL = shutil.which("psql")
_DB = "social_fix_1_367"

_SETUP = r"""
DO $$ BEGIN CREATE ROLE authenticated NOLOGIN; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
DO $$ BEGIN CREATE ROLE anon NOLOGIN; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
DO $$ BEGIN CREATE ROLE service_role NOLOGIN BYPASSRLS; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
CREATE SCHEMA IF NOT EXISTS auth;
CREATE OR REPLACE FUNCTION auth.uid() RETURNS uuid LANGUAGE sql STABLE AS $f$
  SELECT NULLIF(current_setting('request.jwt.claim.sub', true), '')::uuid $f$;
GRANT USAGE ON SCHEMA public, auth TO authenticated, anon, service_role;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA auth TO authenticated, anon, service_role;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO anon, authenticated, service_role;
CREATE TABLE public.profiles (id uuid PRIMARY KEY, display_name text);
CREATE TABLE public.exams (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), slug text UNIQUE, name text);
-- As migrations 018 and 354 leave them.
CREATE TABLE public.community_spaces (
  id uuid primary key default gen_random_uuid(), name text not null, slug text not null unique,
  description text, is_active boolean not null default true,
  created_at timestamptz default now(), updated_at timestamptz default now());
CREATE TABLE public.community_channels (
  id uuid primary key default gen_random_uuid(),
  space_id uuid not null references public.community_spaces(id) on delete cascade,
  name text not null, slug text not null, channel_type text not null default 'discussion',
  is_active boolean not null default true, created_at timestamptz default now(),
  updated_at timestamptz default now(),
  created_by uuid references public.profiles(id) on delete set null,
  description text check (description is null or char_length(description) <= 300),
  status text not null default 'active' check (status in ('active', 'archived', 'hidden')),
  unique (space_id, slug));
CREATE UNIQUE INDEX community_channels_space_name_ci_uidx
  ON public.community_channels (space_id, lower(btrim(name))) WHERE status <> 'archived';
INSERT INTO public.profiles VALUES ('10000000-0000-4000-8000-000000000001', 'me');
INSERT INTO public.exams (slug, name) VALUES ('upsc-cse', 'UPSC CSE');
"""


def _psql(dsn: str, sql: str) -> str:
    require_shared_postgres("tests.test_social_fix_1._psql")
    out = subprocess.run([_PSQL, dsn, "-v", "ON_ERROR_STOP=1", "-X", "-q", "-At", "-c", sql],
                         capture_output=True, text=True)
    if out.returncode:
        raise RuntimeError(out.stderr)
    return out.stdout.strip()


def _db_dsn(dsn: str, name: str) -> str:
    scheme, rest = dsn.split("://", 1)
    head, _, tail = rest.partition("/")
    qs = tail.split("?", 1)
    return f"{scheme}://{head}/{name}" + (f"?{qs[1]}" if len(qs) > 1 else "")


@pytest.fixture(scope="module")
def pg():
    if not (_DSN and _PSQL and _DSN.startswith(("postgresql://", "postgres://"))):
        pytest.skip("set EWP_PG_DSN (postgresql:// URI) and have psql to run")
    _psql(_DSN, f"DROP DATABASE IF EXISTS {_DB}")
    _psql(_DSN, f"CREATE DATABASE {_DB}")
    dsn = _db_dsn(_DSN, _DB)
    _psql(dsn, _SETUP)
    yield dsn
    _psql(_DSN, f"DROP DATABASE IF EXISTS {_DB}")


def _apply(dsn: str) -> subprocess.CompletedProcess:
    require_shared_postgres("tests.test_social_fix_1._apply")
    return subprocess.run([_PSQL, dsn, "-v", "ON_ERROR_STOP=1", "-X", "-f", str(_MIG)], capture_output=True, text=True)


def test_migration_applies_twice_without_duplicates_and_refuses_client_writes(pg):
    first = _apply(pg)
    assert first.returncode == 0, first.stderr
    assert "social-fix-1 self-check: passed (7 spaces, 26 channels)" in first.stderr
    again = _apply(pg)
    assert again.returncode == 0, again.stderr
    assert _psql(pg, "SELECT count(*) FROM public.community_spaces") == "7"
    assert _psql(pg, "SELECT count(*) FROM public.community_channels") == "26"
    assert _psql(pg, "SELECT count(*) FROM public.community_spaces WHERE NOT is_active") == "0"
    assert _psql(pg, "SELECT count(*) FROM public.community_channels WHERE created_by IS NOT NULL") == "0"
    # Spaces in the listed order; Teaching and General have no Current affairs.
    assert _psql(pg, "SELECT string_agg(slug, ',' ORDER BY created_at) FROM public.community_spaces") == ",".join(SPACES)
    assert _psql(pg, """
        SELECT string_agg(s.slug, ',' ORDER BY s.created_at) FROM public.community_spaces s
         WHERE NOT EXISTS (SELECT 1 FROM public.community_channels c
                            WHERE c.space_id = s.id AND c.slug = 'current-affairs')
    """) == "teaching,general"
    assert _psql(pg, """
        SELECT string_agg(c.name, '|' ORDER BY c.created_at) FROM public.community_channels c
          JOIN public.community_spaces s ON s.id = c.space_id WHERE s.slug = 'ssc'
    """) == "General|Strategy & doubts|Mock reviews|Current affairs"

    # partner_match_preferences: RLS on; a client cannot write; the owner reads
    # their own row; the service role writes.
    me = "10000000-0000-4000-8000-000000000001"
    assert _psql(pg, "SELECT relrowsecurity FROM pg_class WHERE oid = 'public.partner_match_preferences'::regclass") == "t"
    client = (f"BEGIN; SET LOCAL ROLE authenticated; SELECT set_config('request.jwt.claim.sub', '{me}', true); "
              f"INSERT INTO public.partner_match_preferences (user_id, opted_in) VALUES ('{me}', true); COMMIT;")
    with pytest.raises(RuntimeError, match="row-level security"):
        _psql(pg, client)
    _psql(pg, f"BEGIN; SET LOCAL ROLE service_role; INSERT INTO public.partner_match_preferences (user_id, opted_in, language) "
              f"VALUES ('{me}', true, 'Hindi'); COMMIT;")
    own = (f"BEGIN; SET LOCAL ROLE authenticated; SELECT set_config('request.jwt.claim.sub', '{me}', true); "
           f"SELECT count(*) FROM public.partner_match_preferences; COMMIT;")
    assert _psql(pg, own).splitlines()[-1] == "1"
    other = own.replace(me, "10000000-0000-4000-8000-000000000002")
    assert _psql(pg, other).splitlines()[-1] == "0"
    update = (f"BEGIN; SET LOCAL ROLE authenticated; SELECT set_config('request.jwt.claim.sub', '{me}', true); "
              f"WITH u AS (UPDATE public.partner_match_preferences SET opted_in = false RETURNING 1) SELECT count(*) FROM u; COMMIT;")
    assert _psql(pg, update).splitlines()[-1] == "0"
    with pytest.raises(RuntimeError, match="violates check constraint"):
        _psql(pg, f"BEGIN; SET LOCAL ROLE service_role; UPDATE public.partner_match_preferences SET language = 'French'; COMMIT;")
    # Deleting the profile deletes the row.
    _psql(pg, f"DELETE FROM public.profiles WHERE id = '{me}'")
    assert _psql(pg, "SELECT count(*) FROM public.partner_match_preferences") == "0"
