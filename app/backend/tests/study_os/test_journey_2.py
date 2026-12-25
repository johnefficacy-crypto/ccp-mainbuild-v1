"""JOURNEY-2 — estimated exam date, the learner's own date and their precedence."""
from __future__ import annotations

import pathlib
from datetime import date, datetime, timedelta, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import study_os as study_os_api
from app.core.auth import get_current_user
from app.study_os import cutoff_compare, exam_target_window, planner
from app.study_os import journey as J
from app.study_os import learner_target as L

TODAY = date(2026, 12, 25)
EXAM = "11111111-1111-1111-1111-111111111111"
OTHER = "22222222-2222-2222-2222-222222222222"


def _dates(*isos: str) -> list[date]:
    return [date.fromisoformat(i) for i in isos]


# ─── estimator ──────────────────────────────────────────────────────────────


@pytest.mark.parametrize("name,starts,expected", [
    # Live verified cycles, 25 Dec 2026.
    ("rbi-grade-b", ("2026-06-13", "2025-10-18", "2024-09-08", "2023-07-09", "2022-05-28"), "2027-07-09"),
    ("pfrda-grade-a", ("2026-10-15", "2025-09-06", "2022-11-05", "2021-10-17", "2020-11-08"), "2027-10-17"),
    ("ssc-cgl", ("2026-09-30", "2025-09-12", "2024-09-09", "2023-07-14", "2022-12-01"), "2027-09-12"),
    ("upsc-cse", ("2026-05-24", "2025-05-25", "2024-06-16", "2023-05-28", "2022-06-05"), "2027-05-28"),
])
def test_yearly_exams(name, starts, expected):
    assert L.estimate_exam_date(_dates(*starts), TODAY) == date.fromisoformat(expected)


def test_only_the_last_five_cycles_count():
    recent = _dates("2026-06-13", "2025-10-18", "2024-09-08", "2023-07-09", "2022-05-28")
    assert L.estimate_exam_date(recent + _dates("2017-01-02", "2016-01-02"), TODAY) == date(2027, 7, 9)


def test_an_irregular_gap_uses_the_most_recent_gap():
    # Held in 2021, then 2023, then 2025: next in 2027, not 2026.
    starts = _dates("2025-08-10", "2023-08-20", "2021-08-15")
    assert L.estimate_exam_date(starts, date(2025, 12, 1)) == date(2027, 8, 15)
    # That one was missed too: on by the same gap.
    assert L.estimate_exam_date(starts, date(2027, 9, 1)) == date(2029, 8, 15)


def test_a_single_cycle_is_taken_as_yearly():
    assert L.estimate_exam_date(_dates("2026-06-07"), TODAY) == date(2027, 6, 7)


def test_no_cycles_no_estimate():
    assert L.estimate_exam_date([], TODAY) is None
    assert L.estimate_exam_date([TODAY + timedelta(days=30)], TODAY) is None  # not a past cycle


def test_a_month_already_passed_this_year_rolls_to_the_next():
    starts = _dates("2025-03-10", "2024-03-12", "2023-03-14")
    assert L.estimate_exam_date(starts, date(2026, 2, 1)) == date(2026, 3, 12)
    assert L.estimate_exam_date(starts, date(2026, 3, 12)) == date(2027, 3, 12)


def test_the_estimate_is_never_the_sitting_just_held():
    # The typical day (9 Jul) is still ahead this year, but 2026 has been held.
    starts = _dates("2026-06-13", "2025-10-18", "2024-09-08", "2023-07-09", "2022-05-28")
    assert L.estimate_exam_date(starts, date(2026, 6, 20)) == date(2027, 7, 9)


def test_february_29_is_safe():
    assert L.estimate_exam_date(_dates("2024-02-29"), date(2024, 3, 1)) == date(2025, 2, 28)
    assert L.estimate_exam_date(_dates("2024-02-29"), date(2027, 6, 1)) == date(2028, 2, 28)
    assert L.add_years(date(2024, 2, 29), 3) == date(2027, 2, 28)


def test_december_and_january_are_neighbours():
    # A plain median of month and day would land in the middle of the year.
    out = L.estimate_exam_date(_dates("2026-01-04", "2024-12-28"), date(2026, 2, 1))
    assert out in {date(2026, 12, 31), date(2027, 1, 1)}


def test_an_exam_held_twice_a_year_estimates_its_next_session():
    cds = _dates("2026-09-13", "2026-04-12", "2025-09-14", "2025-04-13", "2024-09-01")
    assert L.estimate_exam_date(cds, TODAY) == date(2027, 4, 12)
    assert L.estimate_exam_date(cds, date(2027, 5, 1)) == date(2027, 9, 13)


# ─── precedence ─────────────────────────────────────────────────────────────


class _Query:
    def __init__(self, sb, table):
        self.sb, self.table, self.filters, self.op, self.row = sb, table, [], "select", None

    def select(self, *_a, **_k):
        return self

    def eq(self, col, val):
        self.filters.append((col, val))
        return self

    def limit(self, _n):
        return self

    def upsert(self, row, on_conflict=None):
        assert on_conflict == "user_id,exam_id"
        self.op, self.row = "upsert", row
        return self

    def delete(self):
        self.op = "delete"
        return self

    def execute(self):
        if self.table in self.sb.broken:
            raise RuntimeError("read failed")
        rows = self.sb.db.setdefault(self.table, [])
        hit = [r for r in rows if all(r.get(c) == v for c, v in self.filters)]
        if self.op == "upsert":
            key = (self.row["user_id"], self.row["exam_id"])
            rows[:] = [r for r in rows if (r["user_id"], r["exam_id"]) != key] + [dict(self.row)]
        elif self.op == "delete":
            rows[:] = [r for r in rows if r not in hit]
        return type("R", (), {"data": hit})()


class _SB:
    def __init__(self, **db):
        self.db, self.broken = db, set()

    def table(self, name):
        return _Query(self, name)


def _cycle(start, status="completed", reviewer="verified", exam=EXAM):
    return {"id": f"c-{start}", "exam_id": exam, "cycle_name": start, "status": status,
            "reviewer_status": reviewer, "exam_start": start}


PAST = [_cycle(s) for s in ("2026-06-13", "2025-10-18", "2024-09-08")]


def _own(day, user="u-1", exam=EXAM):
    return {"user_id": user, "exam_id": exam, "target_date": day}


def _resolve(sb, user="u-1", today=TODAY):
    return L.resolve(sb, user, EXAM, today=today)


def test_estimate_only_when_nothing_else_is_known():
    out = _resolve(_SB(exam_cycles=list(PAST)))
    assert out["date_source"] == "estimate" and out["date"] == date(2027, 9, 8)
    assert out["days_left"] == (date(2027, 9, 8) - TODAY).days and out["learner_date"] is None


def test_learner_beats_estimate():
    out = _resolve(_SB(exam_cycles=list(PAST), user_exam_target_dates=[_own("2027-08-01")]))
    assert (out["date_source"], out["date"]) == ("learner", date(2027, 8, 1))


def test_official_beats_learner_when_announced_after_they_set_one():
    sb = _SB(exam_cycles=list(PAST), user_exam_target_dates=[_own("2027-08-01")])
    assert _resolve(sb)["date_source"] == "learner"
    sb.db["exam_cycles"].append(_cycle("2027-10-12", status="expected"))
    out = _resolve(sb)
    assert (out["date_source"], out["date"]) == ("official", date(2027, 10, 12))
    assert out["learner_date"] == date(2027, 8, 1)  # kept, so the page can say it was replaced


def test_an_upcoming_cycle_counts_even_when_the_window_follows_another():
    # SSC CGL shape: the active cycle has no date ahead, the next one is dated.
    sb = _SB(exam_cycles=[_cycle("2026-09-30", status="active"), _cycle("2027-09-05", status="expected")])
    assert exam_target_window.resolve_exam_target_window(sb, exam_id=EXAM, today=TODAY)["status"] == "not_connected"
    assert (_resolve(sb)["date_source"], _resolve(sb)["date"]) == ("official", date(2027, 9, 5))


def test_unverified_and_cancelled_cycles_never_count():
    sb = _SB(exam_cycles=[_cycle("2027-10-12", status="expected", reviewer="draft"), _cycle("2026-05-01", status="cancelled")])
    assert _resolve(sb) == {"date": None, "date_source": None, "days_left": None,
                            "target_phase_slug": None, "learner_date": None}


def test_a_learner_date_that_has_passed_is_ignored():
    out = _resolve(_SB(exam_cycles=list(PAST), user_exam_target_dates=[_own(TODAY.isoformat())]))
    assert out["date_source"] == "estimate" and out["learner_date"] is None


def test_another_learners_or_exams_date_is_not_used():
    sb = _SB(exam_cycles=list(PAST), user_exam_target_dates=[_own("2027-08-01", user="u-2"), _own("2027-08-01", exam=OTHER)])
    assert _resolve(sb)["date_source"] == "estimate"


def test_a_failed_saved_date_read_still_gives_the_estimate():
    sb = _SB(exam_cycles=list(PAST))
    sb.broken.add("user_exam_target_dates")  # e.g. the migration is not applied yet
    assert _resolve(sb)["date_source"] == "estimate"


# ─── the learner's date: rules and endpoints ────────────────────────────────


def test_date_must_be_ahead_and_within_three_years():
    L.validate_target_date(TODAY + timedelta(days=1), TODAY)
    L.validate_target_date(date(2029, 12, 25), TODAY)
    for bad in (TODAY, TODAY - timedelta(days=1), date(2029, 12, 26)):
        with pytest.raises(L.InvalidTargetDate):
            L.validate_target_date(bad, TODAY)


@pytest.fixture
def api(monkeypatch):
    sb = _SB()
    monkeypatch.setattr(study_os_api, "get_supabase_admin", lambda: sb)
    monkeypatch.setattr(J, "tracked_exams", lambda _sb, uid: [{"id": EXAM, "slug": "x", "name": "X"}])
    app = FastAPI()
    app.include_router(study_os_api.router, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: {"id": "u-1"}
    J.clear_cache()
    yield TestClient(app), sb
    J.clear_cache()


def _url(exam=EXAM):
    return f"/api/study/journey/{exam}/target-date"


def test_set_replace_and_clear(api):
    client, sb = api
    today = datetime.now(timezone.utc).astimezone(J.IST).date()
    first, second = (today + timedelta(days=n) for n in (100, 200))
    J._cache[("u-1", "", False)] = {"stale": True}
    J._cache[("u-2", "", False)] = {"kept": True}
    assert client.put(_url(), json={"target_date": first.isoformat()}).status_code == 200
    assert list(J._cache) == [("u-2", "", False)]  # only this learner's page is dropped
    assert client.put(_url(), json={"target_date": second.isoformat()}).json()["learner_date"] == second.isoformat()
    rows = sb.db["user_exam_target_dates"]
    assert [(r["user_id"], r["target_date"]) for r in rows] == [("u-1", second.isoformat())]
    assert client.delete(_url()).json() == {"exam_id": EXAM, "learner_date": None}
    assert sb.db["user_exam_target_dates"] == []
    assert client.delete(_url()).status_code == 200  # idempotent


def test_bad_dates_and_untracked_exams_are_refused(api):
    client, sb = api
    today = datetime.now(timezone.utc).astimezone(J.IST).date()
    for bad in (today, L.add_years(today, 3) + timedelta(days=1)):
        res = client.put(_url(), json={"target_date": bad.isoformat()})
        assert res.status_code == 422 and res.json()["detail"]["reason"] == "invalid_target_date"
    assert client.put(_url(), json={"target_date": "soon"}).status_code == 422
    res = client.put(_url(OTHER), json={"target_date": (today + timedelta(days=9)).isoformat()})
    assert res.status_code == 404
    assert not sb.db.get("user_exam_target_dates")


def test_a_failed_save_is_503(api):
    client, sb = api
    sb.broken.add("user_exam_target_dates")
    day = (datetime.now(timezone.utc).date() + timedelta(days=30)).isoformat()
    assert client.put(_url(), json={"target_date": day}).status_code == 503
    assert client.delete(_url()).status_code == 503


# ─── what the readers do with it ────────────────────────────────────────────


@pytest.mark.parametrize("days,source,expected", [
    (64, "official", "64 days"),
    (1, "learner", "1 day"),
    (196, "estimate", "about 6 months (estimated)"),
    (31, "estimate", "about 1 month (estimated)"),
    (9, "estimate", "under a month (estimated)"),
    (None, None, None),
])
def test_time_left_never_counts_days_to_an_estimate(days, source, expected):
    assert cutoff_compare.time_left(days, source) == expected


def test_the_next_step_reads_naturally_for_both_kinds_of_date():
    def step(source):
        return cutoff_compare.next_step("close", 0.2, 196, "Finance", [], 3, source)

    assert "with about 6 months left (estimated) — take" in step("estimate")
    assert "with 196 days left — take" in step("official")


def test_the_verdict_uses_the_learners_target(monkeypatch):
    monkeypatch.setattr(cutoff_compare, "_full_mocks_for_exam", lambda sb, uid, eid: [])
    monkeypatch.setattr(cutoff_compare, "_phase_slugs", lambda sb, ids: {})
    monkeypatch.setattr(cutoff_compare, "learner_category", lambda sb, uid: None)
    monkeypatch.setattr(cutoff_compare, "_published_phase_cutoffs", lambda sb, eid: [])
    exam = {"id": EXAM, "name": "RBI Grade B"}
    sb = _SB(exam_cycles=list(PAST))
    out = cutoff_compare.verdict(sb, "u-1", today=TODAY, exam=exam)
    assert out["date_source"] == "estimate" and "no_target_date" not in out["reasons"]
    sb.db["user_exam_target_dates"] = [_own("2027-08-01")]
    out = cutoff_compare.verdict(sb, "u-1", today=TODAY, exam=exam)
    assert out["date_source"] == "learner" and out["days_left"] == (date(2027, 8, 1) - TODAY).days


def test_an_estimate_never_makes_a_clash():
    def card(name, source):
        return {"name": name, "slug": name.lower(), "exam_date": "2027-07-09", "date_source": source}

    assert J.clashes([card("A", "official"), card("B", "estimate")]) == []
    assert len(J.clashes([card("A", "official"), card("B", "learner")])) == 1


def test_a_neglected_subject_says_whether_it_was_ever_started():
    def subject(rnd, days):
        return {"name": "S", "group_key": "g", "neglected": True, "days_since_touched": days, "round": rnd}

    def action(s):
        return J.next_actions(due_revisions=0, subjects=[s], weak_topics=[], next_task=None, days_since_mock=1)[0]

    assert (action(subject(None, None))["days"], action(subject(None, None))["started"]) == (None, False)
    assert (action(subject(1, 30))["days"], action(subject(1, 30))["started"]) == (30, True)


def test_the_planner_does_not_read_the_learners_target():
    source = pathlib.Path(planner.__file__).read_text()
    assert "learner_target" not in source and "user_exam_target_dates" not in source


# ─── migration 368 ──────────────────────────────────────────────────────────


def test_migration_is_owner_select_and_service_role_writes_only():
    sql = (pathlib.Path(__file__).resolve().parents[3] / "supabase" / "migrations"
           / "368_journey_2_user_exam_target_dates.sql").read_text()
    assert sql.count("CREATE POLICY") == 1 and "FOR SELECT TO authenticated" in sql
    assert "USING (auth.uid() = user_id)" in sql
    assert "ENABLE ROW LEVEL SECURITY" in sql
    assert "REVOKE ALL ON public.user_exam_target_dates FROM PUBLIC, anon, authenticated;" in sql
