"""ELIG-FIX-4 — the requirements page applies the cycle's state category scheme.

The verdict resolved the scheme (D20) and the requirements page did not, so an
SEBC aspirant of Gujarat was shown the General age window. Both now go through
``schema2.scheme_view``. Checked on the builder, on the HTTP route, and against
the summary verdict, on the real Gujarat packs.
"""
from __future__ import annotations

from datetime import date, timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import exam_intelligence as ei_api
from app.core.auth import get_current_user
from app.exam_eligibility.evaluator import invalidate_eligibility_rules_cache, summarize_user_eligibility
from tests.exam_eligibility._pack_harness import USER, ed, load_pack, pack_db, person, requirements_for
from tests.persona_questions._stub import SBStub

CJ = "gujarat-civil-judge/2025"
LLB = ed("graduation", "LL.B.", "Law", pct=60, declared="2010-06-30")
#: (pack, stream, General earliest DOB, SEBC earliest DOB), from the packs' rules.
STREAMS = [
    (CJ, "civil-judge", "1990-03-02", "1987-03-02"),
    ("gujarat-gpsc-class-1-2/2026", "chief-officer", "1991-04-17", "1986-04-17"),
    ("gujarat-gpsc-dyso-deputy-mamlatdar/2025", "dso-secretariat", "1990-07-10", "1985-07-10"),
]
_IDS = [s[0] for s in STREAMS]


def _who(dob, *, state="GJ", state_category="sebc", category="obc"):
    return person(category, dob, LLB, certifications=("CCC",), profile={"domicile_state": state},
                  reservations={"state_category": state_category})


def _day_before(iso):
    return (date.fromisoformat(iso) - timedelta(days=1)).isoformat()


@pytest.mark.parametrize("pack_id,stream,general,sebc", STREAMS, ids=_IDS)
def test_builder_shows_the_sebc_window_and_the_verdict_agrees(pack_id, stream, general, sebc):
    pack = load_pack(pack_id)
    out = requirements_for(pack, _who(sebc), stream)
    age = out["age"]
    assert age["window"]["born_on_or_after"] == general  # the unrelaxed window
    assert age["born_on_or_after"] == sebc
    assert [a["label"] for a in age["applied"]] == ["SEBC"]
    assert age["status"] == "eligible"
    assert not [r for r in out["verdict"]["reasons"] if "relaxation" in r or r.startswith("Age:")]
    # One day older is outside the window on the page and in the verdict.
    late = requirements_for(pack, _who(_day_before(sebc)), stream)
    assert late["age"]["born_on_or_after"] == sebc
    assert late["age"]["status"] != "eligible" and late["verdict"]["status"] != "eligible"


@pytest.mark.parametrize("pack_id,stream,general,sebc", STREAMS, ids=_IDS)
def test_builder_treats_an_outsider_as_the_scheme_says(pack_id, stream, general, sebc):
    """``non_domicile_category`` is ``general``: an OBC aspirant of another State
    gets the General window, even with a state category on the profile."""
    pack = load_pack(pack_id)
    for state_category in (None, "sebc"):
        out = requirements_for(pack, _who(_day_before(general), state="RJ", state_category=state_category), stream)
        assert out["age"]["born_on_or_after"] == general
        assert out["age"]["applied"] == []
        assert out["age"]["status"] != "eligible" and out["verdict"]["status"] != "eligible"
        assert any("not domiciled in Gujarat" in e for e in out["verdict"]["explanations"])
        assert {c["age"]["born_on_or_after"] for c in out["cases"] if not c["pwbd"]} == {general}


def _route(monkeypatch, who):
    sb = SBStub({**pack_db(load_pack(CJ)), **{k: v for k, v in who.items() if not k.startswith("_")}})
    monkeypatch.setattr(ei_api, "get_supabase_admin", lambda: sb)
    app = FastAPI()
    app.include_router(ei_api.router, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: {"id": USER, "role": "user"}
    r = TestClient(app).get("/api/exam-intelligence/exams/gujarat-civil-judge/eligibility/requirements")
    assert r.status_code == 200, r.text
    return sb, r.json()


@pytest.mark.parametrize("state,dob,window,status", [
    ("GJ", "1987-03-02", "1987-03-02", "eligible"),
    ("RJ", "1990-03-02", "1990-03-02", "eligible"),
    ("RJ", "1987-03-02", "1990-03-02", "conditional"),  # only an unchecked relaxation is left
], ids=["sebc-of-gujarat", "outsider-inside-general", "outsider-over-general"])
def test_route_window_and_summary_verdict_agree(monkeypatch, state, dob, window, status):
    sb, body = _route(monkeypatch, _who(dob, state=state))
    assert body["age"]["born_on_or_after"] == window
    assert body["verdict"]["status"] == status
    invalidate_eligibility_rules_cache()
    summary = summarize_user_eligibility(sb, USER)
    assert [x["slug"] for x in summary[status]] == ["gujarat-civil-judge"]


def test_cases_table_follows_the_scheme():
    out = requirements_for(load_pack(CJ), _who("1995-01-01"), "civil-judge")
    case = {c["category"]: c["age"]["born_on_or_after"] for c in out["cases"] if not c["pwbd"]}
    # OBC is not a category of the Gujarat scheme, so it adds nothing.
    assert case == {"general": "1990-03-02", "obc": "1990-03-02", "ews": "1987-03-02",
                    "sc": "1987-03-02", "st": "1987-03-02"}


@pytest.mark.parametrize("state,state_category,asked", [
    (None, "sebc", "domicile_state"), ("GJ", None, "state_category"), ("GJ", "sebc", None), ("RJ", None, None)])
def test_only_the_fields_the_scheme_reads_are_asked_for(state, state_category, asked):
    out = requirements_for(load_pack(CJ), _who("1995-01-01", state=state, state_category=state_category, category=None),
                           "civil-judge")
    fields = [m["field"] for m in out["missing_inputs"]]
    assert fields == ([asked] if asked else [])
    # Inside the General window a category can only add relaxations.
    assert out["verdict"]["status"] == "eligible"
