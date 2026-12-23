"""NOTIF-FIX-1 — settings, expiry and delivery state in the email dispatcher.

Added to NOTIF-QUIET-1 (quiet hours and digests) in the same PR:
  D1  no settings row means email on; the column default now says so too;
  D2  ``email_types_disabled`` and ``event_types_muted`` both stop an email,
      urgent or not;
  D5  an alert whose deadline has passed, or that is over 72 hours old, is
      expired, not sent;
  D7  ``email_status`` records the outcome, and a skipped or expired alert is
      never picked up again.

The rule tests are pure. The dispatcher tests run on a real Postgres with
migration 360 applied (CI's backend job sets EWP_PG_DSN; skipped otherwise),
through a small stand-in for the Supabase client that turns the dispatcher's
calls into SQL, so the ``email_status`` filter is the real one. Only the HTTP
send is faked.
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import shutil
import subprocess
from datetime import datetime, timedelta
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

from app.core.config import get_settings
from app.notifications import delivery_window as dw
from app.notifications import dispatcher
from tests._shared_postgres import require_shared_postgres

pytestmark = pytest.mark.shared_postgres

_PATH = (
    pathlib.Path(__file__).resolve().parents[2]
    / "supabase" / "migrations" / "360_notif_quiet_1_email_hold_until.sql"
)
SQL = _PATH.read_text(encoding="utf-8")
BODY = re.sub(r"\s+", " ", "\n".join(line.split("--", 1)[0] for line in SQL.lower().splitlines())).strip()

IST = ZoneInfo("Asia/Kolkata")
NOW = datetime(2026, 12, 23, 15, 0, tzinfo=IST)  # Wednesday afternoon, India time


def _a(**over):
    base = {"id": "a1", "user_id": "u1", "alert_type": "weekly_review_ready", "priority": 2,
            "sent_at": (NOW - timedelta(minutes=5)).isoformat()}
    base.update(over)
    return base


def _match(apply_end, **over):
    return _a(alert_type="new_match", recruitment_id="r1",
              recruitment={"name": "CGL", "apply_end_date": apply_end}, **over)


# ─── rules (pure) ───────────────────────────────────────────────────────────


def test_no_settings_row_means_email_is_on():
    assert dw.email_skip_reason(None, _a()) is None
    assert dw.email_skip_reason({}, _a()) is None
    assert dw.email_skip_reason({"email_enabled": False}, _a()) == dw.SKIP_EMAIL_OFF


def test_a_type_in_either_list_is_not_emailed():
    assert dw.email_skip_reason({"email_types_disabled": ["weekly_review_ready"]}, _a()) == dw.SKIP_EMAIL_TYPE_OFF
    assert dw.email_skip_reason({"event_types_muted": ["weekly_review_ready"]}, _a()) == dw.SKIP_EVENT_MUTED
    other = {"email_types_disabled": ["new_match"], "event_types_muted": ["complete_profile"]}
    assert dw.email_skip_reason(other, _a()) is None
    # The in-app list is a different channel.
    assert dw.email_skip_reason({"in_app_types_disabled": ["weekly_review_ready"]}, _a()) is None


def test_urgent_alerts_still_respect_both_lists():
    urgent = _a(alert_type="deadline_1day", priority=4)
    assert dw.is_urgent(urgent)
    assert dw.email_skip_reason({"email_types_disabled": ["deadline_1day"]}, urgent) == dw.SKIP_EMAIL_TYPE_OFF
    assert dw.email_skip_reason({"event_types_muted": ["deadline_1day"]}, urgent) == dw.SKIP_EVENT_MUTED
    assert dw.email_skip_reason({"email_enabled": False}, urgent) == dw.SKIP_EMAIL_OFF


def test_email_priority_floor_is_unchanged():
    assert dw.email_skip_reason({}, _a(priority=1)) == dw.SKIP_BELOW_MIN_PRIORITY
    assert dw.email_skip_reason({"min_priority_email": "low"}, _a(priority=1)) is None


def test_allowed_for_user_uses_the_same_email_rule():
    prefs = {"email_types_disabled": ["weekly_review_ready"]}
    assert dispatcher._allowed_for_user(prefs, "email", _a()) is False
    assert dispatcher._allowed_for_user(prefs, "in_app", _a()) is True
    assert dispatcher._allowed_for_user(None, "email", _a()) is True


def test_passed_deadline_expires():
    assert dw.expiry_reason(_match("2026-12-22"), NOW) == dw.EXPIRE_DEADLINE_PASSED
    # Closing today is live until the end of the India day.
    assert dw.expiry_reason(_match("2026-12-23"), NOW) is None
    assert dw.expiry_reason(_match("2026-12-23"), datetime(2026, 12, 24, 0, 0, tzinfo=IST)) == dw.EXPIRE_DEADLINE_PASSED


def test_only_apply_window_alerts_take_the_apply_end_date_as_deadline():
    declared = _a(alert_type="result_declared", recruitment={"apply_end_date": "2026-01-01"})
    assert dw.expiry_reason(declared, NOW) is None
    explicit = _a(metadata={"deadline_at": (NOW - timedelta(minutes=1)).isoformat()})
    assert dw.expiry_reason(explicit, NOW) == dw.EXPIRE_DEADLINE_PASSED


def test_expires_after_72_hours():
    assert dw.expiry_reason(_a(sent_at=(NOW - timedelta(hours=72)).isoformat()), NOW) is None
    assert dw.expiry_reason(_a(sent_at=(NOW - timedelta(hours=73)).isoformat()), NOW) == dw.EXPIRE_STALE


def test_an_alert_held_for_the_weekly_digest_is_not_expired_at_its_release():
    # Created Tuesday, held for Monday 08:00: six days old when released.
    monday = datetime(2026, 12, 28, 8, 0, tzinfo=IST)
    held = _a(sent_at=datetime(2026, 12, 22, 9, 0, tzinfo=IST).isoformat(), email_hold_until=dw.iso_z(monday))
    assert dw.expiry_reason(held, monday + timedelta(minutes=2)) is None
    assert dw.expiry_reason(held, monday + timedelta(hours=73)) == dw.EXPIRE_STALE


def test_hold_status_tells_digest_from_quiet_hours():
    quiet = {"quiet_hours_start": 13, "quiet_hours_end": 16}
    assert dw.hold_status(_a(), quiet, NOW) == "held"
    assert dw.hold_status(_a(), {"digest_preference": "daily"}, NOW) == "digest"
    released = _a(email_hold_until=dw.iso_z(NOW - timedelta(minutes=1)))
    assert dw.hold_status(released, {"digest_preference": "daily", **quiet}, NOW) == "held"


# ─── migration text ─────────────────────────────────────────────────────────


def test_migration_sets_the_default_and_adds_email_status():
    assert "alter table public.notification_preferences alter column email_enabled set default true;" in BODY
    assert "add column if not exists email_status text not null default 'pending'" in BODY
    assert "check (email_status in ('pending', 'sent', 'held', 'digest', 'skipped', 'expired'))" in BODY
    assert "add column if not exists email_hold_until timestamptz" in BODY


def test_migration_backfills_sent_rows_only_and_changes_no_settings_row():
    assert "update public.notification_alerts set email_status = 'sent' where email_sent = true" in BODY
    assert "update public.notification_preferences" not in BODY
    assert "create table" not in BODY and "drop " not in BODY


# ─── dispatcher on a real Postgres ──────────────────────────────────────────

_DSN = os.environ.get("EWP_PG_DSN")
_DB = "notif_fix_1_it"

U_PLAIN = "00000000-0000-0000-0000-0000000000a1"   # no settings row
U_OFF = "00000000-0000-0000-0000-0000000000a2"     # email off
U_QUIET = "00000000-0000-0000-0000-0000000000a3"   # quiet 13–16 (quiet at NOW)
U_TYPE = "00000000-0000-0000-0000-0000000000a5"    # one email type off
U_MUTE = "00000000-0000-0000-0000-0000000000a6"    # one event type muted
R_OPEN = "00000000-0000-0000-0000-0000000000b1"    # apply window closes 2026-12-30
R_TODAY = "00000000-0000-0000-0000-0000000000b2"   # closes today
R_PAST = "00000000-0000-0000-0000-0000000000b3"    # closed yesterday

_PRE_360 = """
CREATE TABLE public.organizations (id uuid primary key default gen_random_uuid(), name text);
CREATE TABLE public.recruitments (
  id uuid primary key, name text, apply_start_date date, apply_end_date date,
  organization_id uuid references public.organizations(id));
CREATE TABLE public.admin_settings (key text primary key, value text);
CREATE TABLE public.notification_preferences (
  id uuid primary key default gen_random_uuid(), user_id uuid unique not null,
  in_app_enabled boolean not null default true, email_enabled boolean not null default false,
  digest_frequency text default 'instant', updated_at timestamptz default now(),
  in_app_types_disabled text[] not null default '{}', email_types_disabled text[] not null default '{}',
  event_types_muted text[] not null default '{}', digest_preference text not null default 'off',
  quiet_hours_start integer, quiet_hours_end integer,
  min_priority_in_app text not null default 'low', min_priority_email text not null default 'normal');
CREATE TABLE public.notification_alerts (
  id uuid primary key default gen_random_uuid(), user_id uuid not null, recruitment_id uuid,
  alert_type text not null, priority smallint default 2, is_read boolean not null default false,
  sent_at timestamptz not null default now(), email_sent boolean not null default false,
  email_sent_at timestamptz, delivery_error text, title text, body text,
  metadata jsonb not null default '{}'::jsonb);
CREATE INDEX idx_notification_alerts_email_pending
  ON public.notification_alerts(email_sent, priority desc, sent_at) WHERE email_sent = false;
INSERT INTO public.notification_alerts (user_id, alert_type, email_sent) VALUES
  ('00000000-0000-0000-0000-0000000000f1', 'legacy_sent', true),
  ('00000000-0000-0000-0000-0000000000f1', 'legacy_open', false);
INSERT INTO public.notification_preferences (user_id) VALUES ('00000000-0000-0000-0000-0000000000f1');
"""


def _psql(dsn: str, sql: str) -> str:
    require_shared_postgres("tests.test_notif_fix_1._psql")
    proc = subprocess.run(
        ["psql", dsn, "-v", "ON_ERROR_STOP=1", "-X", "-q", "-A", "-t", "-c", sql],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        raise AssertionError(proc.stderr)
    return proc.stdout.strip()


def _lit(value) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, (dict, list)):
        return "'" + json.dumps(value).replace("'", "''") + "'::jsonb"
    return "'" + str(value).replace("'", "''") + "'"


class _Query:
    """The part of the Supabase query builder the dispatcher uses, as SQL."""

    def __init__(self, dsn: str, table: str) -> None:
        self.dsn, self.table = dsn, table
        self.where: list[str] = []
        self.orders: list[str] = []
        self.patch: dict | None = None
        self.max: int | None = None

    def select(self, *_a, **_k):
        return self

    def update(self, patch):
        self.patch = patch
        return self

    def eq(self, col, value):
        self.where.append(f"{col} = {_lit(value)}")
        return self

    def in_(self, col, values):
        self.where.append(f"{col} IN ({', '.join(_lit(v) for v in values)})")
        return self

    def or_(self, expr):
        parts = []
        for term in expr.split(","):
            col, op, value = term.split(".", 2)
            if (op, value) == ("is", "null"):
                parts.append(f"{col} IS NULL")
            elif op == "lte":
                parts.append(f"{col} <= {_lit(value)}")
            else:
                raise AssertionError(f"unsupported or_ term: {term}")
        self.where.append("(" + " OR ".join(parts) + ")")
        return self

    def order(self, col, desc=False, nullsfirst=None):
        self.orders.append(f"{col} {'DESC' if desc else 'ASC'}")
        return self

    def limit(self, n):
        self.max = n
        return self

    def execute(self):
        where = (" WHERE " + " AND ".join(self.where)) if self.where else ""
        if self.patch is not None:
            sets = ", ".join(f"{k} = {_lit(v)}" for k, v in self.patch.items())
            _psql(self.dsn, f"UPDATE public.{self.table} SET {sets}{where}")
            return SimpleNamespace(data=[])
        inner = f"SELECT t.* FROM public.{self.table} t{where}"
        if self.table == "notification_alerts":
            inner = (
                "SELECT t.*, (SELECT json_build_object('name', r.name, 'apply_start_date', r.apply_start_date, "
                "'apply_end_date', r.apply_end_date, 'organization', "
                "(SELECT json_build_object('name', o.name) FROM public.organizations o WHERE o.id = r.organization_id)) "
                f"FROM public.recruitments r WHERE r.id = t.recruitment_id) AS recruitment FROM public.{self.table} t{where}"
            )
        if self.orders:
            inner += " ORDER BY " + ", ".join(self.orders)
        if self.max:
            inner += f" LIMIT {self.max}"
        out = _psql(self.dsn, f"SELECT coalesce(json_agg(q), '[]'::json) FROM ({inner}) q")
        return SimpleNamespace(data=json.loads(out))


class _Sb:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn
        self.auth = SimpleNamespace(admin=SimpleNamespace(
            get_user_by_id=lambda uid: SimpleNamespace(user=SimpleNamespace(email=f"{uid[-2:]}@example.test"))
        ))

    def table(self, name):
        return _Query(self.dsn, name)


@pytest.fixture(scope="module")
def db():
    if not _DSN or not shutil.which("psql"):
        pytest.skip("set EWP_PG_DSN (postgresql:// URI) and have psql to run")
    _psql(_DSN, f"DROP DATABASE IF EXISTS {_DB}")
    _psql(_DSN, f"CREATE DATABASE {_DB}")
    dsn = _DSN.rsplit("/", 1)[0] + f"/{_DB}"
    _psql(dsn, _PRE_360)
    _psql(dsn, SQL)
    _psql(dsn, SQL)  # idempotent
    yield dsn
    _psql(_DSN, f"DROP DATABASE IF EXISTS {_DB}")


@pytest.fixture
def sent(monkeypatch):
    out: list[dict] = []
    monkeypatch.setenv("RESEND_API_KEY", "re_test")
    monkeypatch.setenv("EMAIL_UNSUB_SECRET", "s" * 48)
    monkeypatch.setenv("PUBLIC_API_URL", "https://api.example.test")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://app.example.test")
    monkeypatch.setattr(get_settings(), "LEGAL_EMAIL", "hello@example.test", raising=False)
    resp = SimpleNamespace(raise_for_status=lambda: None, json=lambda: {"id": "re_1"})
    monkeypatch.setattr(dispatcher.httpx, "post", lambda url, **kw: out.append(kw["json"]) or resp)
    return out


@pytest.fixture
def seeded(db):
    _psql(db, f"""
      TRUNCATE public.notification_alerts, public.notification_preferences, public.recruitments CASCADE;
      INSERT INTO public.recruitments (id, name, apply_end_date) VALUES
        ('{R_OPEN}', 'CGL 2026', '2026-12-30'), ('{R_TODAY}', 'CHSL 2026', '2026-12-23'),
        ('{R_PAST}', 'MTS 2026', '2026-12-22');
      INSERT INTO public.notification_preferences (user_id, email_enabled) VALUES ('{U_OFF}', false);
      INSERT INTO public.notification_preferences (user_id, quiet_hours_start, quiet_hours_end)
        VALUES ('{U_QUIET}', 13, 16);
      INSERT INTO public.notification_preferences (user_id, email_types_disabled)
        VALUES ('{U_TYPE}', ARRAY['new_match']);
      INSERT INTO public.notification_preferences (user_id, event_types_muted)
        VALUES ('{U_MUTE}', ARRAY['new_match']);
    """)
    return db


def _add(db, user, alert_type="new_match", *, age=timedelta(minutes=5), priority=3, recruitment=R_OPEN):
    created = (NOW - age).isoformat()
    return _psql(db, f"""
      INSERT INTO public.notification_alerts (user_id, alert_type, priority, recruitment_id, sent_at)
      VALUES ('{user}', '{alert_type}', {priority}, {_lit(recruitment)}, '{created}') RETURNING id""")


def _row(db, alert_id):
    return json.loads(_psql(db, f"SELECT row_to_json(t) FROM public.notification_alerts t WHERE id = '{alert_id}'"))


def _run(db, monkeypatch, when=NOW):
    class _Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return when.astimezone(tz) if tz else when

    monkeypatch.setattr(dispatcher, "datetime", _Frozen)
    return dispatcher.dispatch_pending_alerts(_Sb(db))


def test_backfill_and_default(db):
    assert _psql(db, """SELECT column_default FROM information_schema.columns
        WHERE table_name = 'notification_preferences' AND column_name = 'email_enabled'""") == "true"
    # The settings row that existed before keeps what it had.
    assert _psql(db, """SELECT email_enabled FROM public.notification_preferences
        WHERE user_id = '00000000-0000-0000-0000-0000000000f1'""") == "f"
    assert _psql(db, "SELECT email_status FROM public.notification_alerts WHERE alert_type = 'legacy_sent'") == "sent"
    assert _psql(db, "SELECT email_status FROM public.notification_alerts WHERE alert_type = 'legacy_open'") == "pending"
    assert _psql(db, "SELECT count(*) FROM public.notification_alerts WHERE email_hold_until IS NOT NULL") == "0"
    with pytest.raises(AssertionError, match="notification_alerts_email_status_check"):
        _psql(db, "UPDATE public.notification_alerts SET email_status = 'nope'")
    _psql(db, "INSERT INTO public.notification_preferences (user_id) VALUES ('00000000-0000-0000-0000-0000000000f2')")
    assert _psql(db, """SELECT email_enabled FROM public.notification_preferences
        WHERE user_id = '00000000-0000-0000-0000-0000000000f2'""") == "t"
    assert _psql(db, "SELECT count(*) FROM pg_indexes WHERE indexname = 'idx_notification_alerts_email_open'") == "1"


def test_no_settings_row_is_sent(seeded, sent, monkeypatch):
    alert_id = _add(seeded, U_PLAIN)
    out = _run(seeded, monkeypatch)
    row = _row(seeded, alert_id)
    assert out["emailed"] == 1 and len(sent) == 1
    assert (row["email_status"], row["email_sent"]) == ("sent", True) and row["email_sent_at"]


@pytest.mark.parametrize("user, reason", [
    (U_TYPE, "email_type_off"), (U_MUTE, "event_muted"), (U_OFF, "email_off"),
])
def test_settings_skip_the_email_and_record_why(seeded, sent, monkeypatch, user, reason):
    alert_id = _add(seeded, user)
    _run(seeded, monkeypatch)
    row = _row(seeded, alert_id)
    assert sent == []
    assert (row["email_status"], row["email_sent"], row["email_sent_at"]) == ("skipped", False, None)
    assert row["metadata"]["email"]["reason"] == reason


def test_urgent_alert_of_a_muted_type_is_still_skipped(seeded, sent, monkeypatch):
    _psql(seeded, f"UPDATE public.notification_preferences SET email_types_disabled = ARRAY['deadline_1day'] "
                  f"WHERE user_id = '{U_TYPE}'")
    alert_id = _add(seeded, U_TYPE, "deadline_1day", priority=4, recruitment=R_TODAY)
    _run(seeded, monkeypatch)
    assert sent == [] and _row(seeded, alert_id)["email_status"] == "skipped"


def test_passed_deadline_is_expired_not_sent(seeded, sent, monkeypatch):
    alert_id = _add(seeded, U_PLAIN, recruitment=R_PAST)
    out = _run(seeded, monkeypatch)
    row = _row(seeded, alert_id)
    assert sent == [] and out["expired"] == 1
    assert (row["email_status"], row["email_sent"]) == ("expired", False)
    assert row["metadata"]["email"]["reason"] == "deadline_passed"


def test_73_hours_old_is_expired_not_sent(seeded, sent, monkeypatch):
    alert_id = _add(seeded, U_PLAIN, age=timedelta(hours=73))
    out = _run(seeded, monkeypatch)
    row = _row(seeded, alert_id)
    assert sent == [] and out["expired"] == 1
    assert (row["email_status"], row["email_sent"]) == ("expired", False)
    assert row["metadata"]["email"]["reason"] == "older_than_72h"


def test_urgent_alert_inside_quiet_hours_is_sent_now(seeded, sent, monkeypatch):
    urgent = _add(seeded, U_QUIET, "deadline_1day", priority=4, recruitment=R_TODAY)
    normal = _add(seeded, U_QUIET)
    out = _run(seeded, monkeypatch)
    assert (out["emailed"], out["held"]) == (1, 1) and len(sent) == 1
    assert _row(seeded, urgent)["email_status"] == "sent"
    row = _row(seeded, normal)
    assert (row["email_status"], row["email_sent"]) == ("held", False)
    assert datetime.fromisoformat(row["email_hold_until"]) == datetime(2026, 12, 23, 16, tzinfo=IST)


def test_a_run_never_re_picks_expired_or_skipped_alerts(seeded, sent, monkeypatch):
    skipped = _add(seeded, U_TYPE)
    expired = _add(seeded, U_PLAIN, recruitment=R_PAST)
    first = _run(seeded, monkeypatch)
    assert first["checked"] == 2
    marks = {a: _row(seeded, a)["metadata"]["email"]["at"] for a in (skipped, expired)}
    # Later runs, even after the learner turns the type back on, read nothing.
    _psql(seeded, "UPDATE public.notification_preferences SET email_types_disabled = '{}'")
    for later in (NOW + timedelta(minutes=2), NOW + timedelta(days=1), NOW + timedelta(days=30)):
        assert _run(seeded, monkeypatch, later)["checked"] == 0
    assert sent == []
    assert _row(seeded, skipped)["email_status"] == "skipped" and _row(seeded, expired)["email_status"] == "expired"
    assert {a: _row(seeded, a)["metadata"]["email"]["at"] for a in (skipped, expired)} == marks


def test_held_alert_goes_out_when_quiet_hours_end(seeded, sent, monkeypatch):
    held = _add(seeded, U_QUIET)
    assert _run(seeded, monkeypatch)["held"] == 1 and sent == []
    assert _run(seeded, monkeypatch, datetime(2026, 12, 23, 15, 58, tzinfo=IST))["checked"] == 0
    out = _run(seeded, monkeypatch, datetime(2026, 12, 23, 16, 0, tzinfo=IST))
    assert out["emailed"] == 1 and _row(seeded, held)["email_status"] == "sent"


def test_digest_alerts_wait_as_digest_and_leave_as_one_email(seeded, sent, monkeypatch):
    _psql(seeded, f"INSERT INTO public.notification_preferences (user_id, digest_preference) "
                  f"VALUES ('{U_PLAIN}', 'daily')")
    first, second = _add(seeded, U_PLAIN), _add(seeded, U_PLAIN, "deadline_3day")
    assert _run(seeded, monkeypatch)["held"] == 2 and sent == []
    assert {_row(seeded, a)["email_status"] for a in (first, second)} == {"digest"}
    out = _run(seeded, monkeypatch, datetime(2026, 12, 24, 8, 0, tzinfo=IST))
    assert out["emailed"] == 2 and len(sent) == 1
    assert "List-Unsubscribe" in sent[0]["headers"]
    for alert_id in (first, second):
        row = _row(seeded, alert_id)
        assert (row["email_status"], row["email_sent"]) == ("sent", True)


def test_no_provider_key_marks_nothing_sent(seeded, sent, monkeypatch):
    alert_id = _add(seeded, U_PLAIN)
    monkeypatch.delenv("RESEND_API_KEY")
    out = _run(seeded, monkeypatch)
    row = _row(seeded, alert_id)
    assert out["emailed"] == 0 and (row["email_status"], row["email_sent"]) == ("pending", False)
