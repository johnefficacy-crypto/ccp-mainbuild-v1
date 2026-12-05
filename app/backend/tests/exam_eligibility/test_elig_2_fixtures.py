"""ELIG-2 §5 fixture catalogue — latest-notification fallback (ELIG-D12 A').

One test per ELIG-2 fixture in
docs/architecture/eligibility-notification-semantics.md §5, named after it and
using exactly its values (RBI Grade B 2026, §4). Fixtures are test data only;
nothing here is seeded into a database.
"""
from __future__ import annotations

import copy

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import exam_intelligence as ei_api
from app.core.auth import get_current_user
from app.exam_eligibility.cycle_selection import (
    compare_rules,
    previous_cycle,
    select_governing_cycle,
)
from app.exam_eligibility.cycle_semantics import evaluate_age, evaluate_cycle_stream
from app.exam_eligibility.evaluator import (
    invalidate_eligibility_rules_cache,
    summarize_user_eligibility,
)
from tests.persona_questions._stub import SBStub

_EXAM = "e-rbi"
_C2025, _C2026 = "c-rbi-2025", "c-rbi-2026"
_GEN, _DEPR, _DSIM = "s-general", "s-depr", "s-dsim"
_WINDOW = {"born_on_or_after": "1996-04-02", "born_on_or_before": "2005-04-01",
           "age_as_on": "2026-04-01"}
_CYCLE_2026 = {"id": _C2026, "exam_id": _EXAM, "cycle_name": "RBI Grade B 2026", "year": 2026,
               "notification_date": "2026-04-29", "source_url": None, "reviewed_at": None,
               "reviewer_status": "verified", "status": "completed"}


def _row(cycle_id, stream_id, rule_type, value_json, **extra):
    return {"id": f"{cycle_id}:{stream_id}:{rule_type}:{len(str(value_json))}",
            "exam_cycle_id": cycle_id, "stream_id": stream_id, "scope": "all",
            "rule_type": rule_type, "value_num": None, "value_text": None,
            "value_json": value_json, "cutoff_date_basis": None, "cutoff_date": None,
            "is_knockout": True, "reviewer_status": "verified", "source_url": None,
            "verified_at": None, **extra}


def _relaxation(category, years, *, kind="category", reserved=True):
    return {"kind": kind, "years": years, "category": category,
            "requires_reserved_posts": reserved, "cumulative_with_category": False,
            "max_years": None, "ceiling_age": None, "experience_types": None,
            "qualification": None, "label": None, "method": "standard"}


def _posts(ur, ews, obc, sc, st, pwbd=0):
    return {"ur": ur, "ews": ews, "obc": obc, "sc": sc, "st": st, "pwbd": pwbd}


def _rbi_2026_rules(cycle_id=_C2026):
    """§4, RBI Grade B 2026: age as on 01 Apr 2026; SC/ST +5 and OBC +3 only
    where posts are reserved; vacancies General 16/4/9/7/4, DEPR 4/1/1/3/1,
    DSIM 4/1/4/1/0 (UR/EWS/OBC/SC/ST)."""
    return [
        _row(cycle_id, None, "dob_window", dict(_WINDOW)),
        _row(cycle_id, None, "age_relaxation", _relaxation("sc", 5)),
        _row(cycle_id, None, "age_relaxation", _relaxation("st", 5)),
        _row(cycle_id, None, "age_relaxation", _relaxation("obc", 3)),
        _row(cycle_id, _GEN, "reserved_posts", _posts(16, 4, 9, 7, 4)),
        _row(cycle_id, _DEPR, "reserved_posts", _posts(4, 1, 1, 3, 1)),
        _row(cycle_id, _DSIM, "reserved_posts", _posts(4, 1, 4, 1, 0)),
        # Cycle-wide graduation requirement (simplified): every stream has a
        # qualification rule after the stream_id NULL fallback (ELIG-FIX-2).
        {**_row(cycle_id, None, "education_min_level", None), "value_text": "graduation"},
    ]


def _rbi_world(*, dob="1999-03-15", category="general", status="completed"):
    return {
        "exams": [{"id": _EXAM, "slug": "rbi-grade-b", "name": "RBI Grade B", "is_active": True,
                   "exam_family_id": None}],
        "exam_streams": [
            {"id": _GEN, "exam_id": _EXAM, "stream_key": "general", "name": "General",
             "is_active": True, "metadata": {}},
            {"id": _DEPR, "exam_id": _EXAM, "stream_key": "depr", "name": "DEPR",
             "is_active": True, "metadata": {}},
            {"id": _DSIM, "exam_id": _EXAM, "stream_key": "dsim", "name": "DSIM",
             "is_active": True, "metadata": {}},
        ],
        "exam_cycles": [{**_CYCLE_2026, "status": status}],
        "exam_eligibility_rules": [],
        "exam_cycle_stream_eligibility": _rbi_2026_rules(),
        "profiles": [{"id": "u1", "date_of_birth": dob, "category": category}],
        "aspirant_education": [{"user_id": "u1", "level": "graduation", "degree": "B.Com",
                                "result_status": "declared", "result_declared_date": "2020-06-30",
                                "is_completed": True}],
        "document_assets": [],
    }


def _summary(world, reads=None):
    sb = SBStub(world)
    if reads is not None:
        real = sb.table

        def counted(name):
            reads.append(name)
            return real(name)

        sb.table = counted  # type: ignore[assignment]
    invalidate_eligibility_rules_cache()
    try:
        return summarize_user_eligibility(sb, "u1")
    finally:
        invalidate_eligibility_rules_cache()


def _item(out, slug="rbi-grade-b"):
    found = [(bucket, i) for bucket in ("eligible", "conditional", "not_eligible", "unknown")
             for i in out[bucket] if i["slug"] == slug]
    assert len(found) == 1, found
    return found[0]


def _streams(item):
    return {s["stream_key"]: s for s in item["cycle"]["cycles"][0]["streams"]}


def _public(world, slug="rbi-grade-b"):
    app = FastAPI()
    app.include_router(ei_api.router, prefix="/api")
    ei_api.get_supabase_admin = lambda: SBStub(world)  # type: ignore[assignment]
    app.dependency_overrides[get_current_user] = lambda: {"id": "u1", "role": "user"}
    r = TestClient(app).get(f"/api/exam-intelligence/exams/{slug}/eligibility-rules")
    assert r.status_code == 200
    return r.json()


def _age(profile, *, basis="current_notification", extra=(), window=None):
    rules = [_row(_C2026, None, "dob_window", window or dict(_WINDOW)), *extra]
    return evaluate_age(rules, profile, basis=basis, cycle=_CYCLE_2026, stream_name="General")


# ── L1: selection ───────────────────────────────────────────────────────────

def test_select_governing_cycle_prefers_current_then_latest_completed():
    def c(cid, status, notified, reviewer="verified"):
        return {"id": cid, "status": status, "notification_date": notified,
                "reviewer_status": reviewer}

    cycles = [c("a", "completed", "2024-05-01"), c("b", "completed", "2025-05-01"),
              c("c", "open", "2023-01-01"), c("d", "expected", "2023-06-01")]
    assert select_governing_cycle(cycles) == (cycles[3], "current_notification")
    # No current cycle: the latest completed one, by notification date.
    assert select_governing_cycle(cycles[:2]) == (cycles[1], "latest_notification")
    # Ties break on id, as before.
    tie = [c("a", "completed", "2025-05-01"), c("b", "completed", "2025-05-01")]
    assert select_governing_cycle(tie)[0]["id"] == "b"
    # Cancelled / closed never govern; neither does an unverified cycle.
    assert select_governing_cycle([c("x", "cancelled", "2026-01-01"),
                                   c("y", "closed", "2026-01-01"),
                                   c("z", "completed", "2026-01-01", "pending")]) == (None, None)
    assert select_governing_cycle([]) == (None, None)
    assert previous_cycle(cycles, cycles[3])["id"] == "c"
    assert previous_cycle(cycles[:2], cycles[1])["id"] == "a"
    assert previous_cycle(cycles[:1], cycles[0]) is None


def test_rbi2026_fallback_completed_cycle():
    reads: list[str] = []
    bucket, item = _item(_summary(_rbi_world(), reads))
    basis_cycle = {"id": _C2026, "cycle_name": "RBI Grade B 2026", "year": 2026,
                   "notification_date": "2026-04-29"}
    assert bucket == "eligible"
    assert (item["basis"], item["basis_cycle"]) == ("latest_notification", basis_cycle)
    assert item["cycle"]["cycles"][0]["basis"] == "latest_notification"
    assert item["cycle"]["cycles"][0]["cycle_status"] == "completed"
    for st in _streams(item).values():
        assert st["status"] == "eligible"
        assert (st["basis"], st["basis_cycle"]) == ("latest_notification", basis_cycle)
    assert (item["eligible_stream_count"], item["total_stream_count"]) == (3, 3)
    # Still one cycle-rule read; exam_cycles is read once, only for the
    # pending-newer-cycle check (ELIG-UI-2).
    assert reads.count("exam_cycle_stream_eligibility") == 1
    assert reads.count("exam_cycles") == 1

    body = _public(_rbi_world())
    assert (body["basis"], body["basis_cycle"]) == ("latest_notification", basis_cycle)
    assert body["cycle"]["id"] == _C2026 and body["cycle"]["status"] == "completed"
    assert len(body["cycle_rules"]) == 8  # incl. the cycle-wide graduation row
    assert all(r["changed_since_previous"] is None for r in body["cycle_rules"])
    assert body["previous_cycle"] is None and body["removed_since_previous"] == []


def test_current_notification_basis_and_behaviour_unchanged():
    bucket, item = _item(_summary(_rbi_world(status="open")))
    assert (bucket, item["basis"]) == ("eligible", "current_notification")
    assert all(s["basis"] == "current_notification" for s in _streams(item).values())
    assert _public(_rbi_world(status="open"))["basis"] == "current_notification"


def test_current_cycle_governs_over_a_newer_completed_cycle():
    world = _rbi_world(status="open")
    world["exam_cycles"].append({**_CYCLE_2026, "id": "c-later", "cycle_name": "Later",
                                 "notification_date": "2027-01-01", "status": "completed"})
    world["exam_cycle_stream_eligibility"] += _rbi_2026_rules("c-later")
    _, item = _item(_summary(world))
    assert item["basis"] == "current_notification"
    assert [c["cycle_id"] for c in item["cycle"]["cycles"]] == [_C2026]
    assert _public(world)["cycle"]["id"] == _C2026


def test_cancelled_and_closed_cycles_never_govern():
    for status in ("cancelled", "closed"):
        out = _summary(_rbi_world(status=status))
        assert out["coverage"] == {"verified_exam_count": 0}, status
        body = _public(_rbi_world(status=status))
        assert body["cycle"] is None and body["basis"] is None and body["cycle_rules"] == []


def test_exam_without_any_cycle_has_null_basis():
    world = _rbi_world()
    world["exam_cycles"], world["exam_cycle_stream_eligibility"] = [], []
    world["exam_eligibility_rules"] = [
        {"exam_id": _EXAM, "stream_id": None, "scope": "all", "rule_type": "nationality",
         "value_num": None, "value_text": "indian", "value_json": None, "is_knockout": True,
         "reviewer_status": "verified", "source_url": None}]
    _, item = _item(_summary(world))
    assert item["basis"] is None and item["basis_cycle"] is None and item["cycle"] is None
    assert all(s["basis"] is None for s in item["streams"])


def test_rbi2026_st_dsim_zero_posts():
    # ST, born 01 Jun 1992: outside the General window, inside it with ST +5.
    # DSIM reserved no ST post in 2026 — under the fallback that is last
    # cycle's fact, not a verdict input.
    bucket, item = _item(_summary(_rbi_world(dob="1992-06-01", category="st")))
    streams = _streams(item)
    dsim = streams["dsim"]
    assert dsim["status"] == "conditional"
    assert dsim["reasons"] == ["Depends on the next notification's reserved posts. "
                               "In RBI Grade B 2026, DSIM had 0 ST posts."]
    assert dsim["eligible_until"] == "2027-05-31"
    # Eligible only because of a reserved-posts relaxation is conditional too.
    assert streams["general"]["status"] == "conditional"
    assert streams["general"]["reasons"] == ["Depends on the next notification's reserved posts. "
                                             "In RBI Grade B 2026, General had 4 ST posts."]
    assert "In RBI Grade B 2026, DEPR had 1 ST post." in streams["depr"]["reasons"][0]
    assert bucket == "conditional"

    # Under a CURRENT notification the vacancy table decides, exactly as before.
    _, live = _item(_summary(_rbi_world(dob="1992-06-01", category="st", status="open")))
    live_streams = _streams(live)
    assert live_streams["dsim"]["status"] == "not_eligible"
    assert any("no posts are reserved for ST" in r for r in live_streams["dsim"]["reasons"])
    assert live_streams["general"]["status"] == "eligible"


def test_fallback_without_a_reserved_posts_relaxation_stays_not_eligible():
    # Too old even with ST +5: no reserved-posts question can rescue it.
    _, item = _item(_summary(_rbi_world(dob="1990-01-01", category="st")))
    assert all(s["status"] == "not_eligible" for s in _streams(item).values())
    # General category: no relaxation at all.
    _, item = _item(_summary(_rbi_world(dob="1995-01-01", category="general")))
    assert all(s["status"] == "not_eligible" for s in _streams(item).values())


# ── L2: eligible-until / eligible-from ──────────────────────────────────────

def test_eligible_until_obc():
    obc = _row(_C2026, None, "age_relaxation", _relaxation("obc", 3, reserved=False))
    out = _age({"date_of_birth": "1999-03-15", "category": "obc"}, extra=[obc])
    assert out["status"] == "eligible"
    assert (out["eligible_until"], out["eligible_from"]) == ("2032-03-14", None)
    assert out["explanations"][-1] == (
        "Under the RBI Grade B 2026 rules (upper limit 30, +3 years relaxation), you stay "
        "within the age limit for any notification whose age cut-off is on or before "
        "14 Mar 2032. The next notification's cut-off date is not known.")


def test_eligible_until_general():
    out = _age({"date_of_birth": "1999-03-15", "category": "general"})
    assert (out["eligible_until"], out["eligible_from"]) == ("2029-03-14", None)
    assert any("(upper limit 30)" in e and "14 Mar 2029" in e for e in out["explanations"])
    # The verdict object carries the dates through.
    verdict = evaluate_cycle_stream([_row(_C2026, None, "dob_window", dict(_WINDOW))],
                                    {"date_of_birth": "1999-03-15", "category": "general"},
                                    cycle=_CYCLE_2026)
    assert (verdict["eligible_until"], verdict["eligible_from"]) == ("2029-03-14", None)


def test_eligible_from_young():
    out = _age({"date_of_birth": "2006-01-10", "category": "general"})
    assert out["status"] == "not_eligible"
    assert out["eligible_from"] == "2027-01-10"
    assert out["eligible_until"] == "2036-01-09"
    assert any("(lower limit 21)" in e and "on or after 10 Jan 2027" in e
               and "not known" in e for e in out["explanations"])


def test_leap_day_dob():
    # Born 29 Feb 2000. The anniversary falls on 28 Feb in a non-leap year, so
    # the last day before turning 30 is 27 Feb 2030.
    out = _age({"date_of_birth": "2000-02-29", "category": "general"})
    assert out["eligible_until"] == "2030-02-27"
    # A leap target year keeps 29 Feb: OBC +3 gives upper limit 33, 2033 is not
    # a leap year (27 Feb); +2 gives 32, and 2032 is (28 Feb).
    plus2 = _row(_C2026, None, "age_relaxation", _relaxation("obc", 2, reserved=False))
    out = _age({"date_of_birth": "2000-02-29", "category": "obc"}, extra=[plus2])
    assert out["eligible_until"] == "2032-02-28"
    # Too young, born 29 Feb 2008: reaches 21 on 28 Feb 2029.
    out = _age({"date_of_birth": "2008-02-29", "category": "general"})
    assert out["eligible_from"] == "2029-02-28"


def test_eligible_until_day_offset_fallback_when_window_is_not_whole_years():
    # Window edges that are not "cut-off minus N years plus a day": shift by days.
    window = {"born_on_or_after": "1996-01-01", "born_on_or_before": "2005-06-30",
              "age_as_on": "2026-04-01"}
    out = _age({"date_of_birth": "1996-01-11", "category": "general"}, window=window)
    assert out["eligible_until"] == "2026-04-11"  # 10 days inside the bound
    out = _age({"date_of_birth": "2005-07-10", "category": "general"}, window=window)
    assert out["eligible_from"] == "2026-04-11"   # 10 days outside it
    assert all("upper limit" not in e and "lower limit" not in e for e in out["explanations"])


def test_eligible_until_is_clamped_to_the_ceiling_age():
    phd = _row(_C2026, None, "age_relaxation", {
        **_relaxation(None, 6, kind="qualification", reserved=False),
        "qualification": "phd", "ceiling_age": 34})
    profile = {"date_of_birth": "1999-03-15", "category": "general",
               "education_records": [{"level": "phd", "disciplines": []}]}
    out = _age(profile, extra=[phd])
    # 30 + 6 would be 36, but the ceiling is 34: the day before turning 34.
    assert out["eligible_until"] == "2033-03-14"


def test_no_dates_without_date_of_birth_or_age_cutoff():
    out = _age({"category": "general"})
    assert (out["status"], out["eligible_until"], out["eligible_from"]) == ("conditional", None, None)
    window = {"born_on_or_after": "1996-04-02", "born_on_or_before": "2005-04-01"}
    out = _age({"date_of_birth": "1999-03-15", "category": "general"}, window=window)
    assert (out["eligible_until"], out["eligible_from"]) == (None, None)
    assert not any("stay within" in e for e in out["explanations"])
    # Too old: no upper-bound date is offered.
    out = _age({"date_of_birth": "1990-01-01", "category": "general"})
    assert (out["status"], out["eligible_until"], out["eligible_from"]) == ("not_eligible", None, None)


def test_eligible_until_under_fallback_counts_the_reserved_posts_relaxation_and_says_so():
    obc = _row(_C2026, None, "age_relaxation", _relaxation("obc", 3))
    posts = _row(_C2026, None, "reserved_posts", _posts(16, 4, 9, 7, 4))
    out = _age({"date_of_birth": "1999-03-15", "category": "obc"},
               basis="latest_notification", extra=[obc, posts])
    assert (out["status"], out["eligible_until"]) == ("eligible", "2032-03-14")
    assert any("applies only if posts are reserved" in e for e in out["explanations"])


# ── L3: changed-rule flags ──────────────────────────────────────────────────

def _two_cycle_world():
    """2025 (completed) then 2026 (open): the window moved, OBC went 3 → 5,
    the SC relaxation is new and the 2025 EWS relaxation is gone."""
    world = _rbi_world(status="open")
    world["exam_cycles"].append({**_CYCLE_2026, "id": _C2025, "cycle_name": "RBI Grade B 2025",
                                 "year": 2025, "notification_date": "2025-09-10",
                                 "status": "completed"})
    old = copy.deepcopy(_rbi_2026_rules(_C2025))
    old[0]["value_json"] = {"born_on_or_after": "1995-09-02", "born_on_or_before": "2004-09-01",
                            "age_as_on": "2025-09-01"}
    old = [r for r in old if not (r["rule_type"] == "age_relaxation"
                                  and r["value_json"]["category"] == "sc")]
    old.append(_row(_C2025, None, "age_relaxation", _relaxation("ews", 1)))
    for r in world["exam_cycle_stream_eligibility"]:
        if r["rule_type"] == "age_relaxation" and r["value_json"]["category"] == "obc":
            r["value_json"]["years"] = 5
    world["exam_cycle_stream_eligibility"] += old
    return world


def test_changed_rule_flag():
    reads: list[str] = []
    _, item = _item(_summary(_two_cycle_world(), reads))
    assert item["basis"] == "current_notification"
    assert [c["cycle_id"] for c in item["cycle"]["cycles"]] == [_C2026]  # 2025 is not shown
    line = ("Changed since RBI Grade B 2025: age relaxation (EWS) (removed), "
            "age relaxation (OBC), age relaxation (SC), age window")
    for st in _streams(item).values():
        assert st["explanations"][-1] == line
    # The comparison rides on the one batched read.
    assert reads.count("exam_cycle_stream_eligibility") == 1
    assert reads.count("exam_cycles") == 1

    body = _public(_two_cycle_world())
    assert body["cycle"]["id"] == _C2026
    assert body["previous_cycle"] == {"id": _C2025, "cycle_name": "RBI Grade B 2025",
                                      "year": 2025, "notification_date": "2025-09-10"}
    flags = {(r["rule_type"], (r["value_json"] or {}).get("category"), r["stream_id"]):
             r for r in body["cycle_rules"]}
    window = flags[("dob_window", None, None)]
    assert window["changed_since_previous"] is True
    assert window["previous_value"]["value_json"]["age_as_on"] == "2025-09-01"
    obc = flags[("age_relaxation", "obc", None)]
    assert obc["changed_since_previous"] is True
    assert obc["previous_value"]["value_json"]["years"] == 3
    sc = flags[("age_relaxation", "sc", None)]
    assert sc["changed_since_previous"] is True and sc["previous_value"] is None
    st = flags[("age_relaxation", "st", None)]
    assert st["changed_since_previous"] is False and "previous_value" not in st
    assert flags[("reserved_posts", None, _DSIM)]["changed_since_previous"] is False
    assert [(r["rule_type"], r["previous_value"]["value_json"]["category"])
            for r in body["removed_since_previous"]] == [("age_relaxation", "ews")]


def test_no_changed_line_when_the_two_cycles_agree():
    world = _rbi_world(status="open")
    world["exam_cycles"].append({**_CYCLE_2026, "id": _C2025, "cycle_name": "RBI Grade B 2025",
                                 "notification_date": "2025-09-10", "status": "completed"})
    world["exam_cycle_stream_eligibility"] += _rbi_2026_rules(_C2025)
    _, item = _item(_summary(world))
    assert not any(e.startswith("Changed since")
                   for st in _streams(item).values() for e in st["explanations"])
    assert all(r["changed_since_previous"] is False for r in _public(world)["cycle_rules"])


def test_compare_rules_ignores_key_order_and_numeric_type():
    a = [{"stream_id": None, "scope": "all", "rule_type": "age_max", "value_num": 30,
          "value_text": None, "value_json": {"a": 1, "b": 2}}]
    b = [{"stream_id": None, "scope": "all", "rule_type": "age_max", "value_num": 30.0,
          "value_text": "", "value_json": {"b": 2, "a": 1}}]
    assert compare_rules(a, b) == {"changed": {}, "removed": []}


# ── ELIG-3 L3f: a missing reviewer_status is not "verified" ─────────────────

def test_a_cycle_without_reviewer_status_never_governs():
    from app.exam_eligibility.cycle_selection import previous_cycle, select_governing_cycle

    bare = {"id": "c-bare", "status": "open", "notification_date": "2026-11-01"}
    assert select_governing_cycle([bare]) == (None, None)
    assert select_governing_cycle([{**bare, "reviewer_status": None}]) == (None, None)

    verified = {"id": "c-ok", "status": "completed", "reviewer_status": "verified",
                "notification_date": "2026-04-29"}
    cycle, basis = select_governing_cycle([bare, verified])
    assert cycle["id"] == "c-ok" and basis == "latest_notification"

    older_bare = {"id": "c-old", "status": "completed", "notification_date": "2025-09-10"}
    assert previous_cycle([older_bare, verified], verified) is None
    assert previous_cycle([{**older_bare, "reviewer_status": "verified"}, verified], verified)["id"] == "c-old"
