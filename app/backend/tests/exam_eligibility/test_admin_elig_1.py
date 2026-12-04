"""ELIG-1 L4 — admin writer for streams, cycle rules and CGPA formulas.

Every create lands ``draft`` with ``created_by``; promotion only through the
document-gated review RPCs; every write is audited and drops the evaluator's
rules cache; ``value_json`` errors are 422 with field paths.
"""
from __future__ import annotations

from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import admin_exam_eligibility as admin_api
from app.core.auth import get_current_user
from tests.persona_questions._stub import SBStub, _RpcCall

EXAM = "11111111-1111-4111-8111-111111111111"
OTHER_EXAM = "22222222-2222-4222-8222-222222222222"
CYCLE = "c1c1c1c1-0000-4000-8000-000000000001"
STREAM = "5a5a5a5a-0000-4000-8000-000000000001"
LOOSE_STREAM = "5b5b5b5b-0000-4000-8000-000000000002"
FOREIGN_STREAM = "5c5c5c5c-0000-4000-8000-000000000003"
RULE_ID = "7a7a7a7a-0000-4000-8000-000000000001"
FORMULA_ID = "f0f0f0f0-0000-4000-8000-000000000001"
ADMIN = {"id": "admin-1", "email": "a@example.invalid", "role": "super_admin", "permissions": []}

_BASE = "/api/admin/exam-eligibility"


class _RpcStub(SBStub):
    """SBStub whose review RPCs record their call and return / raise a canned result."""

    def __init__(self, db, rpc_result: Any = None, rpc_error: str | None = None):
        super().__init__(db)
        self.rpc_calls: list[tuple[str, dict]] = []
        self._rpc_result = rpc_result
        self._rpc_error = rpc_error

    def rpc(self, name, params=None):
        if name.startswith("review_"):
            self.rpc_calls.append((name, dict(params or {})))
            if self._rpc_error:
                raise RuntimeError(self._rpc_error)
            return _RpcCall(self._rpc_result)
        return super().rpc(name, params)


def _world():
    return {
        "exams": [{"id": EXAM, "slug": "sidbi-grade-a", "name": "SIDBI"},
                  {"id": OTHER_EXAM, "slug": "other", "name": "Other"}],
        "exam_streams": [
            {"id": STREAM, "exam_id": EXAM, "stream_key": "general", "name": "General",
             "is_active": True, "metadata": {"provenance": "seed"}},
            {"id": LOOSE_STREAM, "exam_id": EXAM, "stream_key": "it", "name": "IT",
             "is_active": True, "metadata": {}},
            {"id": FOREIGN_STREAM, "exam_id": OTHER_EXAM, "stream_key": "x", "name": "X",
             "is_active": True, "metadata": {}},
        ],
        "exam_cycles": [{"id": CYCLE, "exam_id": EXAM, "cycle_name": "2026", "year": 2026,
                         "status": "open", "reviewer_status": "verified",
                         "notification_date": "2026-11-21"}],
        "exam_cycle_streams": [{"exam_cycle_id": CYCLE, "stream_id": STREAM}],
        "exam_cycle_stream_eligibility": [],
        "exam_eligibility_rules": [],
        "cgpa_conversion_formulas": [],
        "admin_audit_logs": [],
    }


@pytest.fixture
def cache_drops(monkeypatch):
    calls = {"n": 0}

    def _drop():
        calls["n"] += 1

    monkeypatch.setattr(admin_api, "invalidate_eligibility_rules_cache", _drop)
    return calls


def _client(sb):
    app = FastAPI()
    app.include_router(admin_api.router, prefix="/api")
    admin_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    app.dependency_overrides[get_current_user] = lambda: ADMIN
    return TestClient(app, raise_server_exceptions=False)


def _audits(sb, action):
    return [a for a in sb.db["admin_audit_logs"] if a["action"] == action]


_DOB = {"born_on_or_after": "1996-11-21", "born_on_or_before": "2005-11-21",
        "age_as_on": "2026-11-21"}


def _relax(**over):
    v = {"kind": "category", "years": 3, "category": "obc", "requires_reserved_posts": True,
         "cumulative_with_category": False, "method": "standard"}
    v.update(over)
    return v


# ── streams ────────────────────────────────────────────────────────────────

def test_create_stream_lands_draft_inactive_and_audited(cache_drops):
    sb = _RpcStub(_world())
    r = _client(sb).post(f"{_BASE}/exams/{EXAM}/streams",
                         json={"stream_key": "post_a", "name": "Post A", "metadata": {"unit": "post"}})
    assert r.status_code == 200, r.text
    st = r.json()["stream"]
    assert st["is_active"] is False
    assert st["metadata"] == {"unit": "post", "provenance": "draft"}
    assert _audits(sb, "exam_stream.create") and cache_drops["n"] == 1


@pytest.mark.parametrize("body,path", [
    ({"stream_key": "Bad Key", "name": "x"}, "stream_key"),
    ({"stream_key": "ok", "name": "x", "metadata": {"unit": "grade"}}, "metadata.unit"),
    ({"stream_key": "ok", "name": "x", "metadata": {"provenance": "verified"}}, "metadata.provenance"),
])
def test_create_stream_rejects_bad_input_with_paths(body, path):
    r = _client(_RpcStub(_world())).post(f"{_BASE}/exams/{EXAM}/streams", json=body)
    assert r.status_code == 422
    assert r.json()["detail"]["errors"][0]["path"] == path


def test_create_stream_conflict_and_unknown_exam():
    c = _client(_RpcStub(_world()))
    dup = c.post(f"{_BASE}/exams/{EXAM}/streams", json={"stream_key": "general", "name": "G"})
    assert dup.status_code == 409 and dup.json()["detail"]["stream_id"] == STREAM
    missing = c.post(f"{_BASE}/exams/{CYCLE}/streams", json={"stream_key": "a", "name": "A"})
    assert missing.status_code == 404


def test_patch_stream_edits_only_allowed_fields_and_keeps_provenance(cache_drops):
    sb = _RpcStub(_world())
    c = _client(sb)
    r = c.patch(f"{_BASE}/exams/{EXAM}/streams/{STREAM}",
                json={"name": "General Stream", "is_active": False, "metadata": {"unit": "post"}})
    assert r.status_code == 200, r.text
    st = r.json()["stream"]
    assert (st["name"], st["is_active"]) == ("General Stream", False)
    assert st["metadata"] == {"provenance": "seed", "unit": "post"}
    assert _audits(sb, "exam_stream.update") and cache_drops["n"] == 1
    assert c.patch(f"{_BASE}/exams/{EXAM}/streams/{STREAM}",
                   json={"stream_key": "renamed"}).status_code == 422
    assert c.patch(f"{_BASE}/exams/{OTHER_EXAM}/streams/{STREAM}",
                   json={"name": "x"}).status_code == 404


# ── cycle rules ────────────────────────────────────────────────────────────

def _create(c, body):
    return c.post(f"{_BASE}/cycles/{CYCLE}/rules", json=body)


def test_create_cycle_wide_rule_is_draft_with_creator(cache_drops):
    sb = _RpcStub(_world())
    r = _create(_client(sb), {"rule_type": "dob_window", "value_json": _DOB,
                              "explainer": "Age 21–30 on 21 Nov 2026", "clause_ref": "§4.1"})
    assert r.status_code == 200, r.text
    row = r.json()["rule"]
    assert row["stream_id"] is None and row["reviewer_status"] == "draft"
    assert row["created_by"] == "admin-1" and row["clause_ref"] == "§4.1"
    assert _audits(sb, "eligibility_cycle_rule.create") and cache_drops["n"] == 1


@pytest.mark.parametrize("rule_type,value_json,paths", [
    ("dob_window", {"born_on_or_after": "2026-02-30", "born_on_or_before": "2005-11-21",
                    "age_as_on": "2026-11-21"},
     ["value_json.born_on_or_after"]),
    ("dob_window", {"born_on_or_after": "1996-11-21", "born_on_or_before": "2005-11-21"},
     ["value_json.age_as_on"]),
    ("dob_window", {"born_on_or_after": "1996-11-21", "born_on_or_before": "2005-11-21",
                    "age_as_on": "21 Nov 2026"},
     ["value_json.age_as_on"]),
    ("age_relaxation", _relax(years=True, extra=1), ["value_json.years", "value_json.extra"]),
    ("marks_policy", {"basis": "aggregate_all_semesters", "rounding": "truncate",
                      "university_formula_first": True,
                      "cgpa_equivalence": {"scale": 10, "points": [[6.75, 60], [11, 50]]}},
     ["value_json.cgpa_equivalence.points.1"]),
    ("experience_requirement", {"kind": "knockout", "min_years": 2,
                                "experience_types": ["lending_credit"],
                                "post_qualification": True, "reckoned_on": "2026-12-11",
                                "alternatives": [{"kind": "knockout", "min_years": 1,
                                                  "experience_types": ["lending_credit"],
                                                  "post_qualification": True,
                                                  "reckoned_on": "2026-12-11",
                                                  "waived_by": []}]},
     ["value_json.alternatives.0.waived_by"]),
    ("reserved_posts", {"ur": 1, "ews": 0, "obc": -1, "sc": 0, "st": 0, "pwbd": 0},
     ["value_json.obc"]),
    ("result_awaited_policy", {"allowed": True, "proof_by": "by_date"}, ["value_json"]),
    ("qualification_as_on", {"date": "11-12-2026"}, ["value_json.date"]),
    ("application_limit", {"max_posts": 0}, ["value_json.max_posts"]),
])
def test_invalid_value_json_is_422_with_field_paths(rule_type, value_json, paths):
    r = _create(_client(_RpcStub(_world())), {"rule_type": rule_type, "value_json": value_json})
    assert r.status_code == 422, r.text
    detail = r.json()["detail"]
    assert detail["error"] == "invalid_value_json" and detail["rule_type"] == rule_type
    assert [e["path"] for e in detail["errors"]] == paths


def test_age_rows_must_be_scope_all():
    r = _create(_client(_RpcStub(_world())),
                {"rule_type": "age_relaxation", "scope": "obc", "value_json": _relax()})
    assert r.status_code == 422
    assert r.json()["detail"]["errors"][0]["path"] == "scope"


def test_create_rejects_non_draft_unknown_cycle_and_foreign_streams():
    c = _client(_RpcStub(_world()))
    assert _create(c, {"rule_type": "dob_window", "value_json": _DOB,
                       "reviewer_status": "verified"}).status_code == 422
    assert c.post(f"{_BASE}/cycles/{EXAM}/rules",
                  json={"rule_type": "dob_window", "value_json": _DOB}).status_code == 404
    foreign = _create(c, {"rule_type": "reserved_posts", "stream_id": FOREIGN_STREAM,
                          "value_json": {"ur": 1, "ews": 0, "obc": 0, "sc": 0, "st": 0, "pwbd": 0}})
    assert foreign.status_code == 422 and foreign.json()["detail"]["error"] == "stream_not_in_exam"
    unlinked = _create(c, {"rule_type": "reserved_posts", "stream_id": LOOSE_STREAM,
                           "value_json": {"ur": 1, "ews": 0, "obc": 0, "sc": 0, "st": 0, "pwbd": 0}})
    assert unlinked.status_code == 422 and unlinked.json()["detail"]["error"] == "stream_not_in_cycle"


def test_duplicate_detection_follows_315_unique_indexes():
    c = _client(_RpcStub(_world()))
    assert _create(c, {"rule_type": "dob_window", "value_json": _DOB}).status_code == 200
    assert _create(c, {"rule_type": "dob_window", "value_json": _DOB}).status_code == 409
    # Same type on a stream is a different identity (stream overrides cycle-wide).
    assert _create(c, {"rule_type": "dob_window", "stream_id": STREAM,
                       "value_json": _DOB}).status_code == 200
    # age_relaxation identity is (kind, category, qualification, label).
    assert _create(c, {"rule_type": "age_relaxation", "value_json": _relax()}).status_code == 200
    assert _create(c, {"rule_type": "age_relaxation",
                       "value_json": _relax(category="sc", years=5)}).status_code == 200
    assert _create(c, {"rule_type": "age_relaxation",
                       "value_json": _relax(years=4)}).status_code == 409


def test_baseline_writer_points_cycle_only_types_at_cycle_route():
    r = _client(_RpcStub(_world())).post(f"{_BASE}/exams/{EXAM}/rules",
                                         json={"rule_type": "dob_window", "value_json": _DOB})
    assert r.status_code == 400 and "cycle-only" in r.json()["detail"]


# ── ELIG-3-FIX-1: attempts_max 'unlimited' on both writers ──────────────────

def _post_attempts(writer, sb, **value):
    url = f"{_BASE}/cycles/{CYCLE}/rules" if writer == "cycle" else f"{_BASE}/exams/{EXAM}/rules"
    return _client(sb).post(url, json={"rule_type": "attempts_max", "scope": "sc", **value})


@pytest.mark.parametrize("writer,table", [("cycle", "exam_cycle_stream_eligibility"),
                                          ("baseline", "exam_eligibility_rules")])
@pytest.mark.parametrize("text", ["unlimited", "Unlimited"])
def test_attempts_max_unlimited_is_accepted(writer, table, text, cache_drops):
    sb = _RpcStub(_world())
    r = _post_attempts(writer, sb, value_text=text)
    assert r.status_code == 200, r.text
    row = sb.db[table][0]
    assert row["value_num"] is None and row["value_text"] == text


@pytest.mark.parametrize("writer", ["cycle", "baseline"])
@pytest.mark.parametrize("value", [
    {},                                        # a bare null
    {"value_text": "many"},                    # text other than 'unlimited'
    {"value_text": "  "},
    {"value_num": 2.5},                        # not a whole number
])
def test_attempts_max_other_shapes_are_rejected(writer, value):
    sb = _RpcStub(_world())
    r = _post_attempts(writer, sb, **value)
    assert r.status_code == 400 and "attempts_max requires value_num" in r.json()["detail"]
    assert not sb.db["exam_cycle_stream_eligibility"] and not sb.db["exam_eligibility_rules"]


@pytest.mark.parametrize("writer", ["cycle", "baseline"])
def test_attempts_max_whole_number_still_accepted(writer, cache_drops):
    r = _post_attempts(writer, _RpcStub(_world()), value_num=6)
    assert r.status_code == 200, r.text


def test_baseline_display_fields_round_trip():
    sb = _RpcStub(_world())
    r = _client(sb).post(f"{_BASE}/exams/{EXAM}/rules", json={
        "rule_type": "nationality", "value_text": "Indian",
        "explainer": "Indian citizens only", "clause_ref": "§3", "worked_example": "—"})
    assert r.status_code == 200, r.text
    row = sb.db["exam_eligibility_rules"][0]
    assert (row["explainer"], row["clause_ref"], row["worked_example"]) == (
        "Indian citizens only", "§3", "—")


def _verified_rule(sb, **over):
    row = {"id": RULE_ID, "exam_cycle_id": CYCLE, "stream_id": None, "scope": "all",
           "rule_type": "dob_window", "value_num": None, "value_text": None, "value_json": _DOB,
           "cutoff_date_basis": None, "cutoff_date": None, "is_knockout": True,
           "source_url": "https://sidbi.in/n.pdf", "source_notes": None,
           "source_document_id": None, "source_page_start": 3, "source_page_end": 3,
           "created_by": "author", "reviewer_status": "verified", "verified_by": "rev",
           "verified_at": "2026-11-25T00:00:00Z", "explainer": None, "clause_ref": None,
           "worked_example": None}
    row.update(over)
    sb.db["exam_cycle_stream_eligibility"].append(row)
    return row


def test_material_edit_of_verified_cycle_rule_demotes(cache_drops):
    sb = _RpcStub(_world())
    _verified_rule(sb)
    c = _client(sb)
    r = c.put(f"{_BASE}/cycle-rules/{RULE_ID}", json={"explainer": "Born 21 Nov 1996 – 21 Nov 2005"})
    assert r.status_code == 200, r.text
    row = sb.db["exam_cycle_stream_eligibility"][0]
    assert row["reviewer_status"] == "draft" and row["verified_at"] is None
    assert _audits(sb, "eligibility_cycle_rule.demote") and cache_drops["n"] == 1
    assert c.put(f"{_BASE}/cycle-rules/{RULE_ID}",
                 json={"reviewer_status": "verified"}).status_code == 422
    bad = c.put(f"{_BASE}/cycle-rules/{RULE_ID}",
                json={"value_json": {"born_on_or_after": "2005-01-01",
                                     "born_on_or_before": "1996-01-01",
                                     "age_as_on": "2026-11-21"}})
    assert bad.status_code == 422 and bad.json()["detail"]["errors"][0]["path"] == "value_json"


def test_cycle_review_calls_rpc_and_maps_blocking_fields(cache_drops):
    sb = _RpcStub(_world(), rpc_result={"audit_id": "au-1", "row": {"id": RULE_ID}})
    _verified_rule(sb, reviewer_status="draft", verified_by=None, verified_at=None)
    c = _client(sb)
    r = c.post(f"{_BASE}/cycle-rules/{RULE_ID}/review",
               json={"status": "verified", "reason": "checked against the PDF p.3"})
    assert r.status_code == 200, r.text
    name, params = sb.rpc_calls[0]
    assert name == "review_exam_cycle_eligibility_rule"
    assert params["p_rule_id"] == RULE_ID and params["p_expected_status"] == "draft"
    assert params["p_actor_id"] == "admin-1" and cache_drops["n"] == 1

    sb2 = _RpcStub(_world(), rpc_error=(
        "provenance_incomplete: blocking_fields=cycle_not_found,source_document_id_missing"))
    _verified_rule(sb2, reviewer_status="draft")
    r2 = _client(sb2).post(f"{_BASE}/cycle-rules/{RULE_ID}/review",
                           json={"status": "verified", "reason": "checked against the PDF"})
    assert r2.status_code == 422
    assert r2.json()["detail"]["blocking_fields"] == ["cycle_not_found", "source_document_id_missing"]


def test_cycle_rule_archive_requires_source_and_is_audited(cache_drops):
    sb = _RpcStub(_world())
    _verified_rule(sb)
    r = _client(sb).delete(f"{_BASE}/cycle-rules/{RULE_ID}")
    assert r.status_code == 200 and r.json()["hard"] is False
    assert sb.db["exam_cycle_stream_eligibility"][0]["reviewer_status"] == "archived"
    assert _audits(sb, "eligibility_cycle_rule.archive") and cache_drops["n"] == 1


def test_list_cycle_rules_groups_by_cycle():
    sb = _RpcStub(_world())
    _verified_rule(sb)
    r = _client(sb).get(f"{_BASE}/exams/{EXAM}/cycle-rules")
    assert r.status_code == 200
    cycles = r.json()["cycles"]
    assert cycles[0]["id"] == CYCLE and cycles[0]["rules"][0]["id"] == RULE_ID


# ── CGPA formulas ──────────────────────────────────────────────────────────

def test_formula_create_is_draft_and_keeps_decimal_digits(cache_drops):
    sb = _RpcStub(_world())
    c = _client(sb)
    r = c.post(f"{_BASE}/cgpa-formulas", json={
        "university_name": "University of Mumbai", "scale_max": "10",
        "multiplier": "7.1", "offset": "11", "source_url": "https://mu.ac.in/x.pdf",
        "source_page_start": 2, "source_page_end": 2})
    assert r.status_code == 200, r.text
    row = sb.db["cgpa_conversion_formulas"][0]
    assert (row["multiplier"], row["offset"], row["scale_max"]) == ("7.1", "11", "10")
    assert row["reviewer_status"] == "draft" and row["created_by"] == "admin-1"
    assert _audits(sb, "cgpa_formula.create") and cache_drops["n"] == 1
    assert c.post(f"{_BASE}/cgpa-formulas", json={
        "university_name": "X Univ", "scale_max": "10", "multiplier": "9.5",
        "reviewer_status": "verified"}).status_code == 422
    assert c.post(f"{_BASE}/cgpa-formulas", json={
        "university_name": "X Univ", "scale_max": "0", "multiplier": "9.5"}).status_code == 422


def test_formula_material_edit_demotes_and_review_uses_rpc(cache_drops):
    sb = _RpcStub(_world(), rpc_result={"audit_id": "au-2", "row": {"id": FORMULA_ID}})
    sb.db["cgpa_conversion_formulas"].append({
        "id": FORMULA_ID, "university_name": "VTU", "applies_to": None, "scale_max": 10,
        "multiplier": 10, "offset": -7.5, "source_document_id": None, "source_url": "u",
        "source_page_start": 1, "source_page_end": 1, "reviewer_status": "verified",
        "created_by": "author", "verified_by": "rev", "verified_at": "2026-01-01T00:00:00Z"})
    c = _client(sb)
    # Same value in another spelling is not a material change.
    same = c.put(f"{_BASE}/cgpa-formulas/{FORMULA_ID}", json={"offset": "-7.50"})
    assert same.status_code == 200
    assert sb.db["cgpa_conversion_formulas"][0]["reviewer_status"] == "verified"
    r = c.put(f"{_BASE}/cgpa-formulas/{FORMULA_ID}", json={"multiplier": "9.5"})
    assert r.status_code == 200
    assert sb.db["cgpa_conversion_formulas"][0]["reviewer_status"] == "draft"
    assert _audits(sb, "cgpa_formula.demote")

    rv = c.post(f"{_BASE}/cgpa-formulas/{FORMULA_ID}/review",
                json={"status": "verified", "reason": "university circular, page 1"})
    assert rv.status_code == 200, rv.text
    assert sb.rpc_calls[0][0] == "review_cgpa_conversion_formula"
    assert sb.rpc_calls[0][1]["p_formula_id"] == FORMULA_ID


def test_formula_review_maps_missing_row_to_formula_not_found():
    sb = _RpcStub(_world(), rpc_error="not_found: formula f-1")
    sb.db["cgpa_conversion_formulas"].append({"id": FORMULA_ID, "reviewer_status": "draft"})
    r = _client(sb).post(f"{_BASE}/cgpa-formulas/{FORMULA_ID}/review",
                         json={"status": "verified", "reason": "university circular"})
    assert r.status_code == 404 and r.json()["detail"] == "formula_not_found"


def test_formula_list_filters():
    sb = _RpcStub(_world())
    sb.db["cgpa_conversion_formulas"] += [
        {"id": FORMULA_ID, "university_name": "University of Mumbai", "reviewer_status": "verified"},
        {"id": "f-2", "university_name": "VTU", "reviewer_status": "draft"},
    ]
    c = _client(sb)
    assert [f["id"] for f in c.get(f"{_BASE}/cgpa-formulas?university=mumbai").json()["formulas"]] == [FORMULA_ID]
    assert [f["id"] for f in c.get(f"{_BASE}/cgpa-formulas?status=draft").json()["formulas"]] == ["f-2"]


def test_new_routes_require_permission():
    sb = _RpcStub(_world())
    app = FastAPI()
    app.include_router(admin_api.router, prefix="/api")
    admin_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    app.dependency_overrides[get_current_user] = lambda: {"id": "u", "role": "user", "permissions": []}
    c = TestClient(app)
    assert c.post(f"{_BASE}/cgpa-formulas", json={}).status_code == 403
    assert c.post(f"{_BASE}/cycles/{CYCLE}/rules", json={}).status_code == 403
    assert c.post(f"{_BASE}/exams/{EXAM}/streams", json={}).status_code == 403
