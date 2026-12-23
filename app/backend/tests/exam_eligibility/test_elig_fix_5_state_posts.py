"""ELIG-FIX-5 — the posts table uses the cycle's own reserved-post categories.

The Gujarat packs publish ``general`` and ``sebc``; the requirements payload
read ``ur`` and ``obc``, so it said 0 General and 0 OBC posts and a short total.
"""
from __future__ import annotations

import pytest

from tests.exam_eligibility._pack_harness import ed, load_pack, pack_ids, person, requirements_for

CJ = "gujarat-civil-judge/2025"
LLB = ed("graduation", "LL.B.", "Law", pct=60, declared="2010-06-30")


def _posts(*, state="GJ", state_category="sebc", category="obc", pack_id=CJ, stream="civil-judge"):
    who = person(category, "1995-01-01", LLB, profile={"domicile_state": state},
                 reservations={"state_category": state_category})
    return requirements_for(load_pack(pack_id), who, stream)["posts"]


def test_state_scheme_rows_are_the_published_ones():
    posts = _posts()
    assert [(r["key"], r["label"], r["count"]) for r in posts["rows"]] == [
        ("general", "General", 87), ("sc", "SC", 15), ("st", "ST", 32), ("sebc", "SEBC", 57), ("ews", "EWS", 21)]
    assert posts["total"] == 212  # the advertised total
    assert posts["reserved"]["pwbd"] == 8
    assert posts["your_category"] == {"category": "sebc", "label": "SEBC", "count": 57}
    assert [r["key"] for r in posts["rows"] if r["yours"]] == ["sebc"] and posts["add_field"] is None


def test_an_outsiders_row_is_the_schemes_non_domicile_category():
    posts = _posts(state="RJ")
    assert posts["your_category"] == {"category": "general", "label": "General", "count": 87}
    assert [r["key"] for r in posts["rows"] if r["yours"]] == ["general"] and posts["add_field"] is None


@pytest.mark.parametrize("state,state_category,field", [
    (None, "sebc", "domicile_state"), ("GJ", None, "state_category")])
def test_no_row_is_marked_until_the_scheme_can_be_resolved(state, state_category, field):
    posts = _posts(state=state, state_category=state_category)
    assert posts["your_category"] is None and posts["add_field"] == field
    assert not [r for r in posts["rows"] if r["yours"]]


def test_central_rows_are_unchanged():
    posts = _posts(pack_id="rbi-grade-b/2026", stream="dr-general")
    assert [(r["key"], r["label"]) for r in posts["rows"]] == [
        ("ur", "General (UR)"), ("ews", "EWS"), ("obc", "OBC"), ("sc", "SC"), ("st", "ST")]
    assert [r["key"] for r in posts["rows"] if r["yours"]] == ["obc"]
    assert _posts(pack_id="rbi-grade-b/2026", stream="dr-general", category=None)["add_field"] == "category"


@pytest.mark.parametrize("pack_id", pack_ids())
def test_every_published_count_reaches_the_table(pack_id):
    pack = load_pack(pack_id)
    for rule in pack["rules"]:
        value = rule["value_json"]
        if rule["rule_type"] != "reserved_posts" or value.get("region"):
            continue
        posts = _posts(pack_id=pack_id, stream=rule.get("stream_key"))
        published = {k: n for k, n in value.items() if k not in ("pwbd", "region")}
        assert {r["key"]: r["count"] for r in posts["rows"]} == published, (pack_id, rule.get("stream_key"))
        assert posts["total"] == sum(published.values())
