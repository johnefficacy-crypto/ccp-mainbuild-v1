"""NOTIF-QUIET-1 (T-NT-10): the dispatcher honours quiet hours and digests."""
from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from app.core.config import get_settings
from app.notifications import delivery_window as dw
from app.notifications import dispatcher

IST = dw.IST
UID = "11111111-2222-3333-4444-555555555555"
EMAIL = "learner@example.test"


def ist(y, m, d, h, mi=0):
    return datetime(y, m, d, h, mi, tzinfo=IST).astimezone(timezone.utc)


# 2026-12-23 is a Wednesday.
WED_23_IST = ist(2026, 12, 23, 23)
WED_14_IST = ist(2026, 12, 23, 14)


# ─── delivery_window ────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "start,end,hour,quiet",
    [
        (22, 7, 23, True),   # wraps midnight
        (22, 7, 3, True),
        (22, 7, 7, False),   # end hour is not quiet
        (22, 7, 14, False),
        (13, 15, 14, True),  # same-day window
        (13, 15, 15, False),
        (8, 8, 8, False),    # start == end: no quiet hours
        (None, 7, 3, False),
        (22, None, 23, False),
    ],
)
def test_quiet_hours_are_read_in_india_time(start, end, hour, quiet):
    prefs = {"quiet_hours_start": start, "quiet_hours_end": end}
    assert dw.in_quiet_hours(prefs, ist(2026, 12, 23, hour, 30)) is quiet


def test_quiet_window_ends_at_the_next_end_hour():
    prefs = {"quiet_hours_start": 22, "quiet_hours_end": 7}
    assert dw.quiet_ends_at(prefs, WED_23_IST) == ist(2026, 12, 24, 7)
    assert dw.quiet_ends_at(prefs, ist(2026, 12, 24, 3)) == ist(2026, 12, 24, 7)


def test_digest_times_are_8am_ist_daily_and_monday_weekly():
    assert dw.next_digest_at("daily", WED_14_IST) == ist(2026, 12, 24, 8)
    assert dw.next_digest_at("daily", ist(2026, 12, 23, 7, 59)) == ist(2026, 12, 23, 8)
    assert dw.next_digest_at("weekly", WED_14_IST) == ist(2026, 12, 28, 8)  # Monday
    assert dw.next_digest_at("weekly", ist(2026, 12, 28, 8)) == ist(2027, 1, 4, 8)


def test_digest_mode_reads_only_daily_and_weekly():
    assert dw.digest_mode({"digest_preference": "daily"}) == "daily"
    assert dw.digest_mode({"digest_preference": "weekly"}) == "weekly"
    assert dw.digest_mode({"digest_preference": "off"}) is None
    assert dw.digest_mode(None) is None


NORMAL = {"priority": 3}
URGENT = {"priority": 4}
QUIET = {"quiet_hours_start": 22, "quiet_hours_end": 7}


def test_urgent_alert_ignores_quiet_hours_and_digest():
    prefs = {**QUIET, "digest_preference": "daily"}
    assert dw.decide(URGENT, prefs, WED_23_IST) == ("send", None)


def test_normal_alert_in_quiet_hours_is_held_until_they_end():
    assert dw.decide(NORMAL, QUIET, WED_23_IST) == ("hold", ist(2026, 12, 24, 7))


def test_normal_alert_outside_quiet_hours_is_sent():
    assert dw.decide(NORMAL, QUIET, WED_14_IST) == ("send", None)
    assert dw.decide(NORMAL, {}, WED_23_IST) == ("send", None)


def test_fresh_alert_of_a_digest_learner_waits_for_the_next_digest():
    assert dw.decide(NORMAL, {"digest_preference": "daily"}, WED_14_IST) == ("hold", ist(2026, 12, 24, 8))
    assert dw.decide(NORMAL, {"digest_preference": "weekly"}, WED_14_IST) == ("hold", ist(2026, 12, 28, 8))


def test_released_digest_alert_joins_the_digest():
    alert = {**NORMAL, "email_hold_until": dw.iso_z(ist(2026, 12, 24, 8))}
    assert dw.decide(alert, {"digest_preference": "daily"}, ist(2026, 12, 24, 8, 2)) == ("digest", None)


def test_released_digest_alert_inside_quiet_hours_waits_for_them_to_end():
    prefs = {"digest_preference": "daily", "quiet_hours_start": 22, "quiet_hours_end": 9}
    alert = {**NORMAL, "email_hold_until": dw.iso_z(ist(2026, 12, 24, 8))}
    assert dw.decide(alert, prefs, ist(2026, 12, 24, 8, 2)) == ("hold", ist(2026, 12, 24, 9))


def test_released_alert_of_a_learner_who_left_digest_is_sent_alone():
    alert = {**NORMAL, "email_hold_until": dw.iso_z(ist(2026, 12, 24, 8))}
    assert dw.decide(alert, {"digest_preference": "off"}, ist(2026, 12, 24, 8, 2)) == ("send", None)


def test_iso_z_has_no_plus_sign():
    assert dw.iso_z(ist(2026, 12, 24, 7)) == "2026-12-24T01:30:00Z"


# ─── dispatcher ─────────────────────────────────────────────────────────────


class _Resp:
    def raise_for_status(self):
        return None

    def json(self):
        return {"id": "re_1"}


class _Table:
    def __init__(self, db, name):
        self.db, self.name, self.selected, self.filters = db, name, "", []
        self._update = None

    def select(self, cols, *a, **k):
        self.selected = cols
        return self

    def or_(self, expr):
        self.db.or_filters.append(expr)
        return self

    def update(self, payload):
        self._update = payload
        return self

    def eq(self, col, val):
        self.filters.append((col, val))
        return self

    def __getattr__(self, attr):  # in_, order, limit, ...
        return lambda *a, **k: self

    def execute(self):
        if self._update is not None:
            row_id = dict(self.filters).get("id")
            self.db.updates.append((row_id, self._update))
            return SimpleNamespace(data=[])
        if self.name == "admin_settings":
            return SimpleNamespace(data=[])
        if self.name == "notification_preferences":
            return SimpleNamespace(data=[{"user_id": UID, "email_enabled": True, **self.db.prefs}])
        if self.name == "notification_alerts":
            if self.db.hold_missing and "email_hold_until" in self.selected:
                raise RuntimeError("column notification_alerts.email_hold_until does not exist (42703)")
            return SimpleNamespace(data=self.db.alerts)
        return SimpleNamespace(data=[])


class _Sb:
    def __init__(self, alerts, prefs=None, hold_missing=False):
        self.alerts, self.prefs, self.hold_missing = alerts, prefs or {}, hold_missing
        self.updates, self.or_filters = [], []
        self.auth = SimpleNamespace(
            admin=SimpleNamespace(
                get_user_by_id=lambda uid: SimpleNamespace(user=SimpleNamespace(email=EMAIL))
            )
        )

    def table(self, name):
        return _Table(self, name)


def _sent_ids(sb):
    """Alerts marked as emailed: email_sent with its timestamp (and, once
    migration 361 is applied, email_status = sent)."""
    return [row_id for row_id, u in sb.updates if u.get("email_sent") is True and u.get("email_sent_at")]


def _alert(aid, *, priority=3, hold=None, name="CGL 2026"):
    return {
        "id": aid,
        "user_id": UID,
        "recruitment_id": f"rid-{aid}",
        "alert_type": "new_match",
        "priority": priority,
        "email_sent": False,
        "email_hold_until": hold,
        "recruitment": {"name": name, "organization": {"name": "SSC"}},
    }


@pytest.fixture
def sent(monkeypatch):
    monkeypatch.setenv("EMAIL_UNSUB_SECRET", "x" * 48)
    monkeypatch.setenv("PUBLIC_API_URL", "https://api.example.test")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://app.example.test")
    monkeypatch.setenv("RESEND_API_KEY", "re_test")
    monkeypatch.setattr(get_settings(), "LEGAL_EMAIL", "hello@example.test", raising=False)
    out = []
    monkeypatch.setattr(dispatcher.httpx, "post", lambda url, **kw: out.append(kw["json"]) or _Resp())
    return out


def _at(monkeypatch, when):
    class _Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return when.astimezone(tz) if tz else when

    monkeypatch.setattr(dispatcher, "datetime", _Frozen)


def test_query_skips_alerts_held_past_now(monkeypatch, sent):
    _at(monkeypatch, WED_14_IST)
    sb = _Sb([])
    dispatcher.dispatch_pending_alerts(sb)
    assert sb.or_filters == ["email_hold_until.is.null,email_hold_until.lte.2026-12-23T08:30:00Z"]


def test_normal_alert_in_quiet_hours_is_held_not_sent(monkeypatch, sent):
    _at(monkeypatch, WED_23_IST)
    sb = _Sb([_alert("a1")], prefs=QUIET)
    out = dispatcher.dispatch_pending_alerts(sb)
    assert sent == []
    assert out["held"] == 1 and out["emailed"] == 0
    assert sb.updates == [("a1", {"email_status": "held", "email_hold_until": "2026-12-24T01:30:00Z"})]


def test_urgent_alert_goes_out_during_quiet_hours(monkeypatch, sent):
    _at(monkeypatch, WED_23_IST)
    sb = _Sb([_alert("a1", priority=4)], prefs=QUIET)
    out = dispatcher.dispatch_pending_alerts(sb)
    assert out["emailed"] == 1 and len(sent) == 1
    assert _sent_ids(sb) == ["a1"]


def test_digest_learner_gets_one_email_for_released_alerts(monkeypatch, sent):
    now = ist(2026, 12, 24, 8, 2)
    _at(monkeypatch, now)
    released = dw.iso_z(ist(2026, 12, 24, 8))
    sb = _Sb(
        [_alert("a1", hold=released, name="CGL 2026"), _alert("a2", hold=released, name="CHSL 2026")],
        prefs={"digest_preference": "daily"},
    )
    out = dispatcher.dispatch_pending_alerts(sb)
    assert out["emailed"] == 2
    (payload,) = sent
    assert payload["subject"] == "Career Copilot — 2 updates from the last day"
    assert "CGL 2026" in payload["text"] and "CHSL 2026" in payload["text"]
    assert "Unsubscribe from all emails:" in payload["text"]
    assert payload["headers"]["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"
    assert _sent_ids(sb) == ["a1", "a2"]


def test_fresh_alert_of_a_digest_learner_is_held_to_the_digest(monkeypatch, sent):
    _at(monkeypatch, WED_14_IST)
    sb = _Sb([_alert("a1")], prefs={"digest_preference": "weekly"})
    out = dispatcher.dispatch_pending_alerts(sb)
    assert sent == [] and out["held"] == 1
    assert sb.updates == [("a1", {"email_status": "digest", "email_hold_until": dw.iso_z(ist(2026, 12, 28, 8))})]


def test_digest_is_not_sent_without_an_unsubscribe_link(monkeypatch, sent):
    monkeypatch.delenv("EMAIL_UNSUB_SECRET")
    now = ist(2026, 12, 24, 8, 2)
    _at(monkeypatch, now)
    released = dw.iso_z(ist(2026, 12, 24, 8))
    sb = _Sb([_alert("a1", hold=released)], prefs={"digest_preference": "daily"})
    out = dispatcher.dispatch_pending_alerts(sb)
    assert sent == [] and out["emailed"] == 0
    assert _sent_ids(sb) == []


def test_missing_hold_column_falls_back_to_sending_at_once(monkeypatch, sent, caplog):
    _at(monkeypatch, WED_23_IST)
    sb = _Sb([_alert("a1")], prefs=QUIET, hold_missing=True)
    out = dispatcher.dispatch_pending_alerts(sb)
    assert out["emailed"] == 1 and out["held"] == 0
    assert any("email_hold_until / email_status is missing" in r.getMessage() for r in caplog.records)


def test_instant_learner_outside_quiet_hours_is_unchanged(monkeypatch, sent):
    _at(monkeypatch, WED_14_IST)
    sb = _Sb([_alert("a1")], prefs={})
    out = dispatcher.dispatch_pending_alerts(sb)
    assert out["emailed"] == 1 and out["held"] == 0 and len(sent) == 1
    assert sent[0]["subject"].startswith("🎯 New recruitment matches your profile")


def test_held_alert_is_not_held_twice_once_released(monkeypatch, sent):
    # Released quiet-hours hold, now outside quiet hours, learner not on digest.
    now = ist(2026, 12, 24, 7, 1)
    _at(monkeypatch, now)
    sb = _Sb([_alert("a1", hold=dw.iso_z(ist(2026, 12, 24, 7)))], prefs=QUIET)
    out = dispatcher.dispatch_pending_alerts(sb)
    assert out["emailed"] == 1 and out["held"] == 0
