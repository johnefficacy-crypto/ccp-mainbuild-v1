"""ELIG-UI-AUDIT (+ FIX-1) — the profile endpoints behind the "Eligibility
details" section: domicile and state category on /eligibility-details, the
controlled lists on /eligibility-options, and the migration-323 columns
(state_category, pwbd_disability_type) that stop sharing sub_category / pwd_type."""
from __future__ import annotations

import asyncio

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.api import canonical
from app.eligibility import experience as vocab
from app.exam_eligibility import evaluator as ev
from app.exam_eligibility import public_rules, schema2
from app.exam_eligibility.cycle_semantics import evaluate_cycle_stream
from tests.persona_questions._stub import SBStub

U = {"id": "u1", "email": "a@example.com"}
_MH = {"scheme": "state", "state_code": "MH", "categories": ["sc", "st", "vj_a", "nt_b", "obc", "sebc", "ews", "open"],
       "non_domicile_category": "open"}


@pytest.fixture
def api(monkeypatch):
    sb = SBStub({
        "profiles": [{"id": "u1", "category": "obc"}, {"id": "u3"}],
        "aspirant_reservations": [], "aspirant_location": [],
        "exam_cycle_stream_eligibility": [
            {"id": "r1", "rule_type": "category_scheme", "reviewer_status": "verified", "value_json": _MH},
            {"id": "r2", "rule_type": "category_scheme", "reviewer_status": "pending",
             "value_json": {**_MH, "state_code": "KA"}},
            {"id": "r3", "rule_type": "category_scheme", "reviewer_status": "verified",
             "value_json": {"scheme": "central", "categories": ["sc", "st", "obc", "ews", "general"]}},
        ],
    })
    events: list[str] = []
    monkeypatch.setattr(canonical, "get_supabase_admin", lambda: sb)
    monkeypatch.setattr(canonical, "enqueue_eligibility_recompute", lambda _sb, _u, reason, **k: events.append(reason))
    return sb, events


def _run(coro):
    return asyncio.run(coro)


def _put(user=U, **fields):
    return _run(canonical.update_eligibility_details(canonical.EligibilityDetailsIn(**fields), user))


def test_domicile_is_stored_as_a_code_in_profile_and_location(api):
    sb, events = api
    out = _put(domicile_state="maharashtra")
    assert out["item"] == {"domicile_state": "MH"}
    assert sb.db["profiles"][0]["domicile_state"] == "MH"
    assert sb.db["aspirant_location"][0]["state"] == "MH"
    assert _run(canonical.get_eligibility_details(U))["item"]["domicile_state"] == "MH"
    _put(domicile_state=None)  # remove
    assert sb.db["aspirant_location"][0]["state"] is None
    assert _run(canonical.get_eligibility_details(U))["item"]["domicile_state"] is None
    assert events == ["profile.eligibility_details_updated"] * 2


def test_a_legacy_snake_case_domicile_reads_as_its_code(api):
    sb, _ = api
    sb.db["aspirant_location"].append({"id": "l1", "user_id": "u1", "state": "uttar_pradesh"})
    assert _run(canonical.get_eligibility_details(U))["item"]["domicile_state"] == "UP"


def test_state_category_needs_a_category_first(api):
    with pytest.raises(HTTPException) as exc:
        _put({"id": "u3", "email": "c@example.com"}, state_category="sebc")
    assert exc.value.status_code == 422 and exc.value.detail["error"] == "category_required"


@pytest.mark.parametrize("bad", [{"domicile_state": "atlantis"}, {"state_category": "ncl"},
                                 {"state_category": "Bad Code"}])
def test_bad_domicile_or_state_category_is_rejected(bad):
    with pytest.raises(ValidationError):
        canonical.EligibilityDetailsIn(**bad)


def test_options_come_from_the_shared_lists(api):
    out = _run(canonical.get_eligibility_options(U))
    assert [o["value"] for o in out["marital_statuses"]] == list(vocab.MARITAL_STATUSES)
    assert [o["value"] for o in out["nationality_statuses"]] == list(vocab.NATIONALITY_STATUSES)
    assert [o["value"] for o in out["esm_release_modes"]] == list(vocab.ESM_RELEASE_MODES)
    assert [o["value"] for o in out["pwbd_types"]] == list(vocab.PWBD_CODES)
    assert {o["value"] for o in out["states"]} == set(vocab.STATE_CODES)
    assert [o["value"] for o in out["subjects"]] == list(vocab.SUBJECTS)
    assert [o["value"] for o in out["languages"]] == list(vocab.LANGUAGES)
    assert [o["value"] for o in out["language_levels"]] == list(vocab.LANGUAGE_LEVELS)
    assert all(o["label"] for k in ("marital_statuses", "pwbd_types", "states", "subjects") for o in out[k])
    assert next(o for o in out["pwbd_types"] if o["value"] == "OL")["category"] == "c"


def test_state_schemes_come_from_verified_state_rules_only(api):
    schemes = _run(canonical.get_eligibility_options(U))["state_schemes"]
    assert list(schemes) == ["MH"]
    assert [c["value"] for c in schemes["MH"]] == _MH["categories"]
    assert next(c for c in schemes["MH"] if c["value"] == "sebc")["label"] == "SEBC"


# ── U6: display lines the eligibility page shows (never computed there) ─────

def test_exclusive_groups_get_a_plain_line_and_other_limits_keep_theirs():
    rbi = {"rule_type": "application_limit", "value_json": {"max_streams": 2, "exclusive_groups": [["depr", "dsim"]]}}
    assert schema2.plain_text(rbi) == "Apply for only one of: DEPR, DSIM"
    assert schema2.plain_text({"rule_type": "application_limit", "value_json": {"max_posts": 1}}) is None


def test_course_duration_and_cross_record_notes():
    qc = {"rule_type": "qualification_combination", "value_json": {
        "op": "and", "cross_record": True, "clauses": [
            {"rule_type": "education_min_level", "value_text": "graduation", "min_duration_years": 4},
            {"rule_type": "discipline", "value_text": "Statistics"}]}}
    assert schema2.qualification_notes(qc) == ["Each part may come from a different qualification you hold",
                                               "The course for the degree must last at least 4 years"]
    plain = {"rule_type": "qualification_combination", "value_json": {"op": "and", "clauses": [
        {"rule_type": "education_min_level", "value_text": "graduation"}]}}
    assert schema2.qualification_notes(plain) == []
    assert public_rules._shape({**qc, "id": "q"}, {}, None)["notes"] == schema2.qualification_notes(qc)
    assert "notes" not in public_rules._shape({**plain, "id": "p"}, {}, None)


# ── FIX-1: migration 323 columns ────────────────────────────────────────────

_CYCLE = {"notification_date": "2026-12-01", "status": "open", "reviewer_status": "verified",
          "cutoff_date": "2026-08-01"}


def _rule(rule_type, value_json, **extra):
    return {"id": rule_type + str(len(str(value_json))), "rule_type": rule_type, "scope": "all", "stream_id": None,
            "value_json": value_json, "value_num": None, "value_text": None, "is_knockout": True,
            "clause_ref": "Para 4 (synthetic)", "reviewer_status": "verified", **extra}


_WINDOW = _rule("dob_window", {"born_on_or_after": "1997-08-02", "born_on_or_before": "2006-08-01",
                               "age_as_on": "2026-08-01"})
_OBC_3 = _rule("age_relaxation", {"kind": "category", "category": "obc", "years": 3,
                                  "requires_reserved_posts": False, "cumulative_with_category": False,
                                  "method": "standard"})
_NTB_5 = _rule("age_relaxation", {"kind": "category", "category": "nt_b", "years": 5,
                                  "requires_reserved_posts": False, "cumulative_with_category": False,
                                  "method": "standard"})
_MH_SCHEME = _rule("category_scheme", {**_MH})


def _save_obc_ncl_with_state_category(sb, monkeypatch):
    monkeypatch.setattr(canonical, "_ensure_profile_row", lambda *_a, **_k: {})
    _run(canonical.update_profile(canonical.ProfileUpdate(category="obc", sub_category="ncl"), U))
    _put(domicile_state="MH", state_category="nt_b")
    # A later profile save (the form sends the OBC sub-category every time).
    _run(canonical.update_profile(canonical.ProfileUpdate(category="obc", sub_category="ncl"), U))


def test_state_category_and_obc_ncl_live_in_their_own_columns(api, monkeypatch):
    sb, _ = api
    _save_obc_ncl_with_state_category(sb, monkeypatch)
    row = sb.db["aspirant_reservations"][0]
    assert (row["sub_category"], row["state_category"]) == ("ncl", "nt_b")
    assert _run(canonical.get_eligibility_details(U))["item"]["state_category"] == "nt_b"
    _put(state_category=None)
    row = sb.db["aspirant_reservations"][0]
    assert (row["sub_category"], row["state_category"]) == ("ncl", None)


def test_maharashtra_obc_ncl_keeps_both_and_gets_the_obc_relaxation_in_a_central_exam(api, monkeypatch):
    sb, _ = api
    _save_obc_ncl_with_state_category(sb, monkeypatch)
    sb.db["profiles"][0].update({"date_of_birth": "1995-06-01", "gender": "male"})
    profile = ev._load_user_profile(sb, "u1")
    assert (profile["sub_category"], profile["state_category"]) == ("ncl", "nt_b")
    assert profile["category"] == "obc"
    # Central exam (no category_scheme): born 1995-06-01 needs the OBC +3.
    central = evaluate_cycle_stream([_WINDOW, _OBC_3], profile, cycle=_CYCLE)
    assert central["status"] == "eligible", central
    assert not evaluate_cycle_stream([_WINDOW], profile, cycle=_CYCLE)["status"] == "eligible"
    # A Maharashtra-scheme exam reads the state category instead.
    state = evaluate_cycle_stream([_WINDOW, _MH_SCHEME, _NTB_5], profile, cycle=_CYCLE)
    assert state["status"] == "eligible", state
    assert any("NT(B)" in e for e in state["explanations"])


def test_pwbd_status_survives_saving_a_disability_type(api, monkeypatch):
    sb, _ = api
    monkeypatch.setattr(canonical, "_ensure_profile_row", lambda *_a, **_k: {})
    _run(canonical.update_profile(canonical.ProfileUpdate(pwbd_status="orthopedic"), U))
    _put(pwd_type="one leg")
    row = sb.db["aspirant_reservations"][0]
    assert (row["pwd_type"], row["is_pwd"], row["pwbd_disability_type"]) == ("orthopedic", True, "OL")
    assert _run(canonical.get_eligibility_details(U))["item"]["pwd_type"] == "OL"
    assembled = canonical._assemble_profile_payload({}, {}, {}, {}, row)
    assert assembled["pwbd_status"] == "orthopedic"
    # The form saves the status again: the type stays.
    _run(canonical.update_profile(canonical.ProfileUpdate(pwbd_status="orthopedic"), U))
    assert sb.db["aspirant_reservations"][0]["pwbd_disability_type"] == "OL"
    # Removing the type leaves the status.
    _put(pwd_type=None)
    row = sb.db["aspirant_reservations"][0]
    assert (row["pwd_type"], row["is_pwd"], row["pwbd_disability_type"]) == ("orthopedic", True, None)
    # Not PwBD any more: no type is kept.
    _put(pwd_type="LV")
    _run(canonical.update_profile(canonical.ProfileUpdate(pwbd_status="none"), U))
    assert sb.db["aspirant_reservations"][0]["pwbd_disability_type"] is None


def test_evaluator_reads_the_disability_type_column(api):
    sb, _ = api
    sb.db["aspirant_reservations"].append({"id": "r", "user_id": "u1", "category": "obc", "is_pwd": True,
                                           "pwd_type": "orthopedic", "pwbd_disability_type": "OL"})
    profile = ev._load_user_profile(sb, "u1")
    rule = _rule("pwbd_suitability", {"suitable": ["OA", "OL"]})
    assert schema2.pwbd_suitability([rule], {**profile, "pwbd_status": "orthopedic"})[0] == "pass"
    assert schema2.pwbd_suitability([rule], {"pwd_type": "orthopedic"})[0] == "missing"
