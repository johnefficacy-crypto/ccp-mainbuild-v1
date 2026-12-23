"""ELIG-UI-1 L1 — personal requirements.

Preflight P1 (RBI Grade B 2026 has verified cycle rules on the evaluator path
and the public route), the golden tests from every pack report, the property
tests, and the endpoint. Packs are loaded through ``_pack_harness``; nothing is
seeded and no pack is changed.
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import exam_intelligence as ei_api
from app.core.auth import get_current_user
from app.exam_eligibility import evaluator as ev
from app.exam_eligibility import public_rules, requirements
from app.exam_eligibility.evaluator import invalidate_eligibility_rules_cache, summarize_user_eligibility
from tests.exam_eligibility._pack_golden import GOLDEN, GRAD, PG
from tests.exam_eligibility._pack_harness import (
    CYCLE, DOC, USER, ed, load_pack, pack_db, pack_ids, person, report_profiles, requirements_for,
)
from tests.persona_questions._stub import SBStub

RBI = "rbi-grade-b/2026"

#: Report expectations the evaluator does not produce. Neither side is changed
#: here; each is reported as a finding with both values and the clause.
# Report expectations the evaluator disagrees with (neither side changed).
# PFRDA 2026 #7 (Actuary, no qualification rule) was one until ELIG-FIX-2.
FINDINGS: dict = {}


def _client(sb, *, authed=True):
    app = FastAPI()
    app.include_router(ei_api.router, prefix="/api")
    ei_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    if authed:
        app.dependency_overrides[get_current_user] = lambda: {"id": USER, "role": "user"}
    return TestClient(app)


def _sb(pack_id, who, **kw):
    db = {**pack_db(load_pack(pack_id), **kw), **{k: v for k, v in who.items() if not k.startswith("_")}}
    return SBStub(db)


def _get(pack_id, who, stream=None):
    pack = load_pack(pack_id)
    url = f"/api/exam-intelligence/exams/{pack['exam_slug']}/eligibility/requirements"
    r = _client(_sb(pack_id, who)).get(url, params={"stream": stream} if stream else None)
    assert r.status_code == 200, r.text
    return r.json()


COMPLETE = person("general", "1998-05-05", ed(GRAD, "B.Com", pct=65, declared="2020-06-30"))


# ── preflight P1 ────────────────────────────────────────────────────────────

def test_p1_rbi_2026_verified_cycle_rules_reach_the_public_route_and_the_evaluator():
    sb = _sb(RBI, COMPLETE)
    body = _client(sb).get("/api/exam-intelligence/exams/rbi-grade-b/eligibility-rules").json()
    assert body["has_verified_rules"] is True
    assert body["cycle"]["id"] == CYCLE and body["basis"] == "current_notification"
    assert len(body["cycle_rules"]) == len(load_pack(RBI)["rules"]) == 52
    dob = next(r for r in body["cycle_rules"] if r["rule_type"] == "dob_window")
    assert dob["source"]["document_id"] == DOC and dob["source"]["page_start"] == 3
    assert dob["source"]["quote"].startswith("have been born not earlier than April 02, 1996")

    invalidate_eligibility_rules_cache()
    summary = summarize_user_eligibility(sb, USER)
    item = next(x for bucket in ("eligible", "conditional", "not_eligible", "unknown")
                for x in summary[bucket] if x["slug"] == "rbi-grade-b")
    assert {s["stream_key"] for s in item["cycle"]["cycles"][0]["streams"]} == {"general", "depr", "dsim"}


# ── golden tests from the pack reports ──────────────────────────────────────

_GOLDEN_CASES = [(pid, n) for pid in sorted(GOLDEN) for n in sorted(GOLDEN[pid])]


def test_every_pack_and_every_report_profile_is_covered():
    assert sorted(GOLDEN) == pack_ids()
    for pid in pack_ids():
        rows = {r["n"]: r for r in report_profiles(pid)}
        assert rows and set(rows) == set(GOLDEN[pid]), pid
        for n, row in rows.items():
            entry = GOLDEN[pid][n]
            assert row["expected"] == entry["expected"], (pid, n)
            if row["stream"] not in ("—", "18-27 posts"):
                assert row["stream"] == entry["stream"], (pid, n)


@pytest.mark.parametrize("pack_id,n", _GOLDEN_CASES, ids=[f"{p}#{n}" for p, n in _GOLDEN_CASES])
def test_golden_profile(pack_id, n):
    entry = GOLDEN[pack_id][n]
    out = requirements_for(load_pack(pack_id), entry["who"], entry["stream"])
    assert out["unknown_stream"] is False
    got = out["verdict"]["evaluator_status"]
    finding = FINDINGS.get((pack_id, n))
    if finding:
        assert entry["expected"] == finding["report"] and got == finding["evaluator"]
    else:
        assert got == entry["expected"], out["verdict"]
    if entry["cutoff"]:
        assert out["age"]["born_on_or_after"] == entry["cutoff"]
    if entry["pct"]:
        assert entry["pct"] in [p["required_pct"] for p in out["education"]["paths"]]


@pytest.mark.parametrize("pack_id,n", _GOLDEN_CASES, ids=[f"{p}#{n}" for p, n in _GOLDEN_CASES])
def test_requirements_verdict_is_the_summary_verdict(pack_id, n):
    """No second verdict: the stream verdict here is the one the summary gives."""
    entry = GOLDEN[pack_id][n]
    if entry["who"].get("_attempts") is not None:
        pytest.skip("attempts used is not a profile column; the summary cannot see it")
    sb = _sb(pack_id, entry["who"])
    invalidate_eligibility_rules_cache()
    summary = summarize_user_eligibility(sb, USER)
    slug = load_pack(pack_id)["exam_slug"]
    item = next((dict(x, status=b) for b in ("eligible", "conditional", "not_eligible", "unknown")
                 for x in summary[b] if x["slug"] == slug))
    out = requirements_for(load_pack(pack_id), entry["who"], entry["stream"])
    if entry["stream"] is None:
        assert out["verdict"]["evaluator_status"] == item["status"]
    else:
        st = next(s for s in item["cycle"]["cycles"][0]["streams"] if s["stream_key"] == entry["stream"])
        assert out["verdict"]["evaluator_status"] == st["status"]
        assert out["verdict"]["reasons"] == st["reasons"]


# ── property tests ──────────────────────────────────────────────────────────

_RESERVED_KEY = {"ews": "ews", "obc": "obc", "sc": "sc", "st": "st"}


def _streams(pack):
    return [s["stream_key"] for s in pack["streams"]] or [None]


def _stream_rules(pack, key):
    """A stream's cycle rules, merged as the evaluator merges them."""
    from app.exam_eligibility.cycle_semantics import merge_cycle_rules

    rows = pack_db(pack)["exam_cycle_stream_eligibility"]
    wide = [r for r in rows if r["stream_id"] is None]
    own = [r for r in rows if key and r["stream_id"] == f"stream-{key}"]
    return merge_cycle_rules(wide, own)


def _state_scheme(pack):
    """The home state of a pack with a state category scheme (D20), else None."""
    v = next((r["value_json"] for r in pack["rules"] if r["rule_type"] == "category_scheme"), {})
    return v.get("state_code") if v.get("scheme") == "state" else None


@pytest.mark.parametrize("pack_id", pack_ids())
def test_reserved_posts_only_relaxation_never_applies_with_zero_posts(pack_id):
    pack = load_pack(pack_id)
    checked = 0
    for key in _streams(pack):
        rules = _stream_rules(pack, key)
        reserved = next((r["value_json"] for r in rules if r["rule_type"] == "reserved_posts"), None)
        state = _state_scheme(pack)
        for cat in ("ews", "obc", "sebc", "sc", "st"):
            row = next((r["value_json"] for r in rules if r["rule_type"] == "age_relaxation"
                        and r["value_json"].get("kind") == "category"
                        and r["value_json"].get("category") == cat), None)
            if not row or not row.get("requires_reserved_posts") or reserved is None:
                continue
            if int(reserved.get(_RESERVED_KEY.get(cat, cat)) or 0) != 0:
                continue
            checked += 1
            home = {"profile": {"domicile_state": state}, "reservations": {"state_category": cat}} if state else {}
            out = requirements_for(pack, person("obc" if cat == "sebc" else cat, "1990-01-01", **home), key)
            age = out["age"]
            assert age["relaxation_years"] == 0, (pack_id, key, cat)
            assert age["born_on_or_after"] == age["window"]["born_on_or_after"]
            assert not [a for a in age["applied"] if a["kind"] == "category"]
            refused = [a for a in age["not_applied"] if a["kind"] == "category"]
            assert refused and "so the General limit applies" in refused[0]["reason"]
            assert refused[0]["source"]["clause_ref"] and refused[0]["source"]["page_start"]
            case = next((c for c in out["cases"] if c["category"] == cat and not c["pwbd"]), None)
            assert (case is None) == (cat == "sebc")  # the cases table lists the central categories
            assert case is None or case["age"]["relaxation_years"] == 0
    if pack_id in (RBI, "pfrda-grade-a/2026", "sebi-grade-a/2025", "ifsca-grade-a/2025"):
        assert checked > 0


@pytest.mark.parametrize("pack_id", pack_ids())
def test_pwbd_total_never_exceeds_the_rules_stated_cap(pack_id):
    pack = load_pack(pack_id)
    for key in _streams(pack):
        rules = _stream_rules(pack, key)
        relax = [r["value_json"] for r in rules if r["rule_type"] == "age_relaxation"]
        pw = [v for v in relax if v.get("kind") == "pwbd"]
        if not pw:
            continue
        for cat in ("general", "ews", "obc", "sc", "st"):
            row = next((v for v in pw if v.get("category") == cat), None) or next(
                (v for v in pw if v.get("category") is None), None)
            cat_years = max([int(v.get("years") or 0) for v in relax
                             if v.get("kind") == "category" and v.get("category") == cat] or [0])
            cap = max(int((row or {}).get("years") or 0), cat_years)
            out = requirements_for(pack, person(cat, "1980-01-01", pwbd=True), key)
            assert out["age"]["relaxation_years"] <= cap, (pack_id, key, cat, out["age"])


@pytest.mark.parametrize("pack_id", pack_ids())
def test_missing_category_never_adds_eligible(pack_id):
    pack = load_pack(pack_id)
    ctx = requirements._Ctx(public_rules.load_verified(SBStub(pack_db(pack)), pack["exam_slug"]))  # noqa: SLF001
    seen = 0
    # Under a state category scheme (D20) the state category is the one read.
    asked = "state_category" if _state_scheme(pack) else "category"
    for entry in GOLDEN[pack_id].values():
        rows = dict(entry["who"])
        rows["profiles"] = [{**rows["profiles"][0], "category": None}]
        if asked == "state_category":
            rows["profiles"][0]["domicile_state"] = _state_scheme(pack)
            rows["aspirant_reservations"] = [{**r, "category": None, "state_category": None}
                                             for r in rows["aspirant_reservations"]]
        out = requirements_for(pack, rows, entry["stream"])
        fields = [m["field"] for m in out["missing_inputs"]]
        # Eligible only where the evaluator itself says so: a missing category
        # is asked for but never turns another verdict into "eligible".
        if out["verdict"]["status"] == "eligible":
            assert out["verdict"]["evaluator_status"] == "eligible", (pack_id, entry["stream"])
            assert [f for f in fields if f != asked] == [], (pack_id, entry["stream"])
        assert len(out["cases"]) == 10
        # Asked for wherever a rule of the stream turns on category.
        stream = next((s for s in ctx.streams if s["stream_key"] == entry["stream"]), None)
        assert (asked in fields) == requirements._category_matters(ctx, stream)[0]  # noqa: SLF001
        seen += asked in fields
    # A pack with no category-dependent rule (UPSC NDA & NA, CDS) never asks for it.
    assert seen or not any(requirements._category_matters(ctx, s)[0]  # noqa: SLF001
                           for s in (ctx.streams or [None]))


def test_attempts_unlimited_beats_any_number():
    rows = [
        {"rule_type": "attempts_max", "scope": "all", "value_num": 6, "value_text": None},
        {"rule_type": "attempts_max", "scope": "obc", "value_num": 9, "value_text": None},
        {"rule_type": "attempts_max", "scope": "sc", "value_num": None, "value_text": "Unlimited"},
    ]
    assert ev.attempts_limit(rows, ["sc", "all"]) == {"rows": [rows[0], rows[2]], "unlimited": True, "limit": None}
    assert ev.attempts_limit(rows, ["obc", "all"])["limit"] == 9  # most lenient number
    assert ev.attempts_limit(rows, ["all"])["limit"] == 6
    for n in (0, 5, 99, 10_000):
        profile = {"category": "sc", "attempts_used": n}
        assert ev.evaluate_exam_for_user(rows, profile)["status"] == "eligible"
    assert ev.evaluate_exam_for_user(rows, {"category": "obc", "attempts_used": 9})["status"] == "not_eligible"


def test_upsc_attempts_unlimited_for_sc_and_numbered_for_general():
    pack = load_pack("upsc-cse/2026")
    sc = requirements_for(pack, person("sc", "1995-01-01", ed(GRAD, "B.A.")))["attempts"]
    assert sc["unlimited"] is True and sc["limit"] is None and sc["known"] is True
    gen = requirements_for(pack, person("general", "1995-01-01", ed(GRAD, "B.A.")))["attempts"]
    assert gen["unlimited"] is False and gen["limit"] == 6
    assert gen["source"]["clause_ref"] and gen["source"]["page_start"]


# ── endpoint ────────────────────────────────────────────────────────────────

def test_complete_profile_rbi_general():
    out = _get(RBI, COMPLETE, "general")
    assert out["stream"] == {"stream_key": "general", "name": "GENERAL", "selected_by": "request"}
    assert out["basis"] == "current_notification" and out["basis_cycle"]["year"] == 2026
    assert out["verdict"]["status"] == out["verdict"]["evaluator_status"] == "eligible"
    assert out["missing_inputs"] == []
    age = out["age"]
    assert age["window"]["born_on_or_after"] == "1996-04-02" and age["window"]["age_as_on"] == "2026-04-01"
    assert age["born_on_or_after"] == "1996-04-02" and age["relaxation_years"] == 0
    assert age["window"]["source"]["clause_ref"] == "Para 4(a)" and age["window"]["source"]["page_start"] == 3
    paths = out["education"]["paths"]
    assert [(p["level"], p["required_pct"]) for p in paths] == [("graduation", "60.00"), ("post_graduation", "55.00")]
    assert paths[0]["result"] == "pass" and paths[1]["result"] == "fail"
    assert paths[0]["check"]["pct"] == "65.00" and paths[0]["equivalent_cgpa"] == "6.75"
    assert all(p["source"]["clause_ref"] and p["source"]["page_start"] for p in paths)
    assert out["education"]["any_path_passes"] is True
    assert out["education"]["result_awaited"]["allowed"] is False
    assert out["attempts"]["limit"] == 6 and out["attempts"]["unlimited"] is False
    assert out["posts"]["reserved"] == {"ur": 16, "ews": 4, "obc": 9, "sc": 7, "st": 4, "pwbd": 2}
    assert out["posts"]["total"] == 40 and out["posts"]["your_category"]["count"] == 16
    assert {s["stream_key"] for s in out["streams"]} == {"general", "depr", "dsim"}
    assert out["inputs"]["education"][0]["percentage"] == 65


def test_default_stream_and_unknown_stream():
    out = _get(RBI, COMPLETE)
    assert out["stream"]["selected_by"] == "default" and out["stream"]["stream_key"] == "general"
    assert _get(RBI, COMPLETE, "nope")["unknown_stream"] is True


@pytest.mark.parametrize("who,field", [
    (person(None, "1998-05-05", ed(GRAD, "B.Com", pct=65)), "category"),
    (person("general", None, ed(GRAD, "B.Com", pct=65)), "date_of_birth"),
    (person("general", "1998-05-05"), "education"),
    (person("general", "1998-05-05", ed(GRAD, "B.Com", pct=65), pwbd=None), "pwbd_status"),
    (person("general", "1998-05-05", ed(GRAD, "B.Tech", cgpa="7.10")), None),
    (person("general", "1998-05-05", ed(GRAD, "B.Com")), "qualification_details"),
])
def test_each_missing_input_is_named_and_never_eligible(who, field):
    out = _get(RBI, who, "general")
    fields = [m["field"] for m in out["missing_inputs"]]
    if field is None:  # CGPA above the notification's 6.75 = 60% point needs nothing more
        assert fields == [] and out["verdict"]["status"] == "eligible"
        assert out["education"]["paths"][0]["cgpa_basis"] == "notification_equivalence"
        return
    assert field in fields
    assert all(m["prompt"] for m in out["missing_inputs"])
    if field == "category":  # only adds relaxations: the evaluator's own verdict stands
        assert out["verdict"]["status"] == out["verdict"]["evaluator_status"] == "eligible"
        return
    assert out["verdict"]["status"] != "eligible"


def test_missing_category_gives_the_requirement_for_every_case():
    # A disability type is given so the PwBD case shows its relaxation (Para 8(2) suitability).
    out = _get(RBI, person(None, "1998-05-05", ed(GRAD, "B.Com", pct=65), reservations={"pwd_type": "OL"}), "general")
    assert out["verdict"]["evaluator_status"] == "eligible" and out["verdict"]["status"] == "eligible"
    assert out["missing_inputs"][0] == {"field": "category", "prompt": "Add your category to see your limit."}
    assert out["attempts"]["known"] is False and out["attempts"]["limit"] is None
    assert out["posts"]["your_category"] is None
    cases = {(c["category"], c["pwbd"]): c for c in out["cases"]}
    assert cases[("general", False)]["age"]["born_on_or_after"] == "1996-04-02"
    assert cases[("obc", False)]["age"]["born_on_or_after"] == "1993-04-02"
    assert cases[("sc", False)]["age"]["born_on_or_after"] == "1991-04-02"
    assert cases[("sc", True)]["age"]["born_on_or_after"] == "1981-04-02"
    assert cases[("sc", False)]["education"]["paths"][0]["required_pct"] == "50.00"
    assert cases[("sc", False)]["education"]["paths"][0]["unrelaxed_pct"] == "60.00"
    assert cases[("obc", False)]["education"]["paths"][0]["required_pct"] == "60.00"
    assert cases[("obc", False)]["attempts"]["unlimited"] is True
    assert cases[("general", False)]["attempts"]["limit"] == 6


def test_zero_reserved_posts_stream_applies_the_unrelaxed_value_and_says_why():
    # Born 1990: past 30 + 5, so the unchecked retrenched-employee relaxation
    # cannot make it conditional (ELIG-FIX-3).
    who = person("st", "1990-06-01", ed(PG, "M.Sc.", "Statistics", pct=60))
    dsim = _get(RBI, who, "dsim")
    assert dsim["posts"]["your_category"] == {"category": "st", "label": "ST", "count": 0}
    assert dsim["age"]["relaxation_years"] == 0 and dsim["age"]["born_on_or_after"] == "1996-04-02"
    refused = dsim["age"]["not_applied"]
    assert refused[0]["reason"] == "No ST posts in DSIM, so the General limit applies."
    assert refused[0]["source"]["clause_ref"] == "Para 4(b)(i)"
    assert dsim["verdict"]["status"] == "not_eligible"
    assert dsim["education"]["paths"][0]["required_pct"] == "55.00"
    assert dsim["education"]["not_applied"][0]["reason"] == (
        "No ST posts in DSIM, so the lower requirement for ST candidates does not apply here.")
    assert dsim["attempts"]["limit"] == 6

    general = _get(RBI, person("st", "1992-06-01", ed(GRAD, "B.A.", pct=55)), "general")
    assert general["age"]["relaxation_years"] == 5 and general["age"]["born_on_or_after"] == "1991-04-02"
    assert general["age"]["applied"][0]["source"]["clause_ref"] == "Para 4(b)(i)"
    assert general["education"]["paths"][0]["required_pct"] == "50.00"
    assert general["education"]["not_applied"] == []
    assert general["attempts"]["unlimited"] is True

    depr_pwbd = _get(RBI, person("general", "2000-01-01", ed(PG, "M.A.", "Economics", pct=60), pwbd=True,
                                 reservations={"pwd_type": "OL"}), "depr")
    assert depr_pwbd["attempts"]["limit"] == 6
    assert depr_pwbd["attempts"]["not_applied"][0]["reason"].startswith("No PwBD posts in DEPR")
    assert [a["label"] for a in depr_pwbd["age"]["not_applied"]] == ["PwBD"]


def test_several_paths_each_names_its_clause_and_any_pass_is_enough():
    who = person("general", "1998-05-05", ed(GRAD, "B.Com", pct=58), ed(PG, "M.Com", pct=56))
    out = _get(RBI, who, "general")
    paths = out["education"]["paths"]
    assert [(p["level"], p["required_pct"], p["result"]) for p in paths] == [
        ("graduation", "60.00", "fail"), ("post_graduation", "55.00", "pass")]
    assert all(p["source"]["clause_ref"] == "Para 5 (General)" for p in paths)
    assert out["education"]["any_path_passes"] is True and out["verdict"]["status"] == "eligible"


def test_cgpa_bases_formula_equivalence_then_certificate():
    def run(cgpa, formula=False):
        row = ed(GRAD, "B.Tech", cgpa=cgpa, university="Anna University")
        who = person("general", "1998-05-05", row)
        if formula:
            row["cgpa_formula_id"] = "f1"
            who["cgpa_conversion_formulas"] = [
                {"id": "f1", "scale_max": 10, "multiplier": 10, "offset": 0, "reviewer_status": "verified"}]
        return _get(RBI, who, "general")

    formula = run("6.10", formula=True)["education"]["paths"][0]
    assert formula["cgpa_basis"] == "university_formula" and formula["check"]["pct"] == "61.00"
    assert formula["result"] == "pass"
    equivalence = run("6.75")["education"]["paths"][0]
    assert equivalence["cgpa_basis"] == "notification_equivalence" and equivalence["result"] == "pass"
    below = run("6.74")["education"]["paths"][0]  # below the point: never interpolated upward
    assert below["cgpa_basis"] == "notification_equivalence" and below["result"] == "fail"

    # A requirement the notification gives no point for (SSC has no table): certificate.
    nabard = load_pack("national-nabard-grade-a/2025")
    who = person("general", "2000-01-01", ed(GRAD, "B.Com", cgpa="6.80"))
    db = pack_db(nabard)
    for r in db["exam_cycle_stream_eligibility"]:
        if r["rule_type"] == "marks_policy":
            r["value_json"] = {**r["value_json"], "cgpa_equivalence": None}
    sb = SBStub({**db, **{k: v for k, v in who.items() if not k.startswith("_")}})
    out = _client(sb).get(
        "/api/exam-intelligence/exams/national-nabard-grade-a/eligibility/requirements",
        params={"stream": "rdbs-general"}).json()
    path = out["education"]["paths"][0]
    assert path["cgpa_basis"] == "conversion_certificate" and path["result"] == "missing"
    assert "university_conversion_certificate" in [m["field"] for m in out["missing_inputs"]]
    assert out["verdict"]["status"] == "conditional"


def test_stream_less_exam_and_latest_notification_basis():
    pack = load_pack("upsc-cse/2026")
    who = person("obc", "1991-08-02", ed(GRAD, "B.Sc."))
    out = requirements_for(pack, who)
    assert out["stream"] is None and out["streams"] == []
    assert out["age"]["born_on_or_after"] == "1991-08-02" and out["verdict"]["status"] == "eligible"

    # A completed cycle governs: a reserved-post relaxation is not a firm input.
    rbi = load_pack(RBI)
    st = person("st", "1992-06-01", ed(GRAD, "B.A.", pct=55))
    latest = requirements_for(rbi, st, "general", cycle_status="completed")
    assert latest["basis"] == "latest_notification"
    assert latest["age"]["born_on_or_after"] == "1996-04-02"
    assert latest["age"]["if_posts_reserved"]["born_on_or_after"] == "1991-04-02"
    assert latest["verdict"]["status"] == "conditional"


def test_no_verified_rules_and_unknown_exam():
    db = pack_db(load_pack(RBI))
    for r in db["exam_cycle_stream_eligibility"]:
        r["reviewer_status"] = "pending"
    sb = SBStub({**db, **{k: v for k, v in COMPLETE.items() if not k.startswith("_")}})
    out = _client(sb).get("/api/exam-intelligence/exams/rbi-grade-b/eligibility/requirements").json()
    assert out["has_verified_rules"] is False and out["verdict"] is None and out["cases"] == []
    assert _client(sb).get("/api/exam-intelligence/exams/nope/eligibility/requirements").status_code == 404


def test_requirements_need_a_signed_in_user():
    sb = _sb(RBI, COMPLETE)
    r = _client(sb, authed=False).get("/api/exam-intelligence/exams/rbi-grade-b/eligibility/requirements")
    assert r.status_code == 401


def test_also_check_comes_from_the_committed_pack_without_internal_reasons():
    pack = load_pack(RBI)
    db = pack_db(pack)
    for r in db["exam_cycle_stream_eligibility"]:
        r["pack_import_id"] = "imp-1"
    db["eligibility_pack_imports"] = [
        {"id": "imp-1", "exam_cycle_id": CYCLE, "status": "committed", "pack": pack,
         "document_id": DOC, "committed_at": "2026-12-01T00:00:00Z"},
        {"id": "imp-0", "exam_cycle_id": CYCLE, "status": "superseded", "pack": {"not_modelled": [
            {"clause_ref": "x", "page": 1, "summary": "old", "reason": "old"}]},
         "document_id": DOC, "committed_at": "2026-11-01T00:00:00Z"},
    ]
    body = public_rules.public_eligibility_rules(SBStub(db), "rbi-grade-b")
    assert len(body["also_check"]) == len(pack["not_modelled"]) == 9
    first = body["also_check"][0]
    assert set(first) == {"clause_ref", "page", "summary", "document_id"}
    assert first["clause_ref"] == "Para 4(b)(ix)" and first["document_id"] == DOC
    # Rules not imported from a pack carry no list.
    assert public_rules.public_eligibility_rules(SBStub(pack_db(pack)), "rbi-grade-b")["also_check"] == []
