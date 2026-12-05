"""ELIG-UI-AUDIT — the profile endpoints behind the "Eligibility details"
section: domicile and state category on /eligibility-details, the controlled
lists on /eligibility-options, and PUT /me keeping an RPwD Act type."""
from __future__ import annotations

import asyncio

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.api import canonical
from app.eligibility import experience as vocab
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


def test_state_category_lives_in_sub_category_and_never_clears_an_obc_sub_category(api):
    sb, _ = api
    _put(state_category="sebc")
    assert sb.db["aspirant_reservations"][0]["sub_category"] == "sebc"
    assert _run(canonical.get_eligibility_details(U))["item"]["state_category"] == "sebc"
    _put(state_category=None)
    assert sb.db["aspirant_reservations"][0]["sub_category"] is None
    sb.db["aspirant_reservations"][0]["sub_category"] = "ncl"
    assert _run(canonical.get_eligibility_details(U))["item"]["state_category"] is None
    _put(state_category=None)
    assert sb.db["aspirant_reservations"][0]["sub_category"] == "ncl"


def test_state_category_needs_a_category_first(api):
    with pytest.raises(HTTPException) as exc:
        _put({"id": "u3", "email": "c@example.com"}, state_category="sebc")
    assert exc.value.status_code == 422 and exc.value.detail["error"] == "category_required"


@pytest.mark.parametrize("bad", [{"domicile_state": "atlantis"}, {"state_category": "ncl"},
                                 {"state_category": "Bad Code"}])
def test_bad_domicile_or_state_category_is_rejected(bad):
    with pytest.raises(ValidationError):
        canonical.EligibilityDetailsIn(**bad)


def test_a_legacy_pwbd_status_word_is_not_returned_as_a_type(api):
    sb, _ = api
    sb.db["aspirant_reservations"].append({"id": "r", "user_id": "u1", "category": "obc", "pwd_type": "orthopedic"})
    assert _run(canonical.get_eligibility_details(U))["item"]["pwd_type"] is None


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


def test_profile_save_keeps_an_rpwd_type_while_pwbd(api, monkeypatch):
    sb, _ = api
    sb.db["aspirant_reservations"].append({"id": "r", "user_id": "u1", "category": "obc", "pwd_type": "OL"})
    monkeypatch.setattr(canonical, "_ensure_profile_row", lambda *_a, **_k: {})
    _run(canonical.update_profile(canonical.ProfileUpdate(pwbd_status="orthopedic"), U))
    row = sb.db["aspirant_reservations"][0]
    assert row["pwd_type"] == "OL" and row["is_pwd"] is True
    _run(canonical.update_profile(canonical.ProfileUpdate(pwbd_status="none"), U))
    assert sb.db["aspirant_reservations"][0]["pwd_type"] == "none"


def test_profile_shows_the_chosen_status_not_the_type():
    out = canonical._assemble_profile_payload({"pwbd_status": "orthopedic"}, {}, {}, {}, {"pwd_type": "OL"})
    assert out["pwbd_status"] == "orthopedic"
    out = canonical._assemble_profile_payload({"pwbd_status": "orthopedic"}, {}, {}, {}, {"pwd_type": "visual"})
    assert out["pwbd_status"] == "visual"


def test_profile_save_with_an_empty_obc_sub_category_keeps_a_state_category(api, monkeypatch):
    sb, _ = api
    sb.db["aspirant_reservations"].append({"id": "r", "user_id": "u1", "category": "obc", "sub_category": "sebc"})
    monkeypatch.setattr(canonical, "_ensure_profile_row", lambda *_a, **_k: {})
    _run(canonical.update_profile(canonical.ProfileUpdate(sub_category=""), U))
    assert sb.db["aspirant_reservations"][0]["sub_category"] == "sebc"
    sb.db["aspirant_reservations"][0]["sub_category"] = "ncl"
    _run(canonical.update_profile(canonical.ProfileUpdate(sub_category=""), U))
    assert sb.db["aspirant_reservations"][0]["sub_category"] is None


# ── U6: display lines the eligibility page shows (never computed there) ─────

from app.exam_eligibility import public_rules, schema2  # noqa: E402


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
