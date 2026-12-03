"""CYC-1 — bulk exam-cycle import (dry-run / commit, verified via review RPC).

POST /api/admin/exam-intelligence-cms/exam-cycles/bulk-import?mode=dry_run|commit

``review_exam_cycle`` and the 261 block trigger live in Postgres; CI has no live
DB on this path, so the stub reuses ``_CycleRpc`` from test_exam_cycle_review
(which mirrors the SQL gate, reviewer separation included) and adds an
emulation of ``trg_exam_cycles_block_verified_material_edit`` so a write that
the real trigger would reject fails here too.
"""
from __future__ import annotations

import importlib.util
import pathlib

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import admin_exam_cycle_bulk_import as bulk_api
from app.api import admin_exam_intel_cms as cms_api
from app.core.auth import get_current_user
from app.exam_intelligence import cycle_bulk_import as svc
from tests.exam_intelligence.test_exam_cycle_review import _CycleRpc
from tests.persona_questions._stub import SBStub, _Query

URL = "/api/admin/exam-intelligence-cms/exam-cycles/bulk-import"
SSC = "11111111-1111-4111-8111-111111111111"
UPSC = "33333333-3333-4333-8333-333333333333"
RETIRED = "44444444-4444-4444-8444-444444444444"
NO_ORG = "55555555-5555-4555-8555-555555555555"
ORG_SSC = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
ORG_UPSC = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
ORG_OTHER = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
OTHER_ORG_EXAM = "66666666-6666-4666-8666-666666666666"
C1 = "22222222-2222-4222-8222-222222222222"
C2 = "77777777-7777-4777-8777-777777777777"
AUTHOR = "99999999-9999-4999-8999-999999999999"
ACTOR_ID = "88888888-8888-4888-8888-888888888888"
ADMIN = {"id": ACTOR_ID, "email": "rev@example.com", "role": "admin",
         "permissions": [cms_api.PERM_CMS, cms_api.PERM_REVIEW]}

_MATERIAL = ("exam_id", "year", "cycle_name", "notification_date", "application_start",
             "application_end", "exam_start", "exam_end", "source_url", "metadata")


class _TriggerQuery(_Query):
    """Emulates trg_exam_cycles_block_verified_material_edit (migration 261)
    and the exam_cycles review-column defaults."""

    def execute(self):
        if self.name == "exam_cycles" and self._pending_insert is not None:
            # Column defaults the real table applies (migrations 030 / 261).
            defaults = {"reviewer_status": "draft", "reviewed_by": None, "reviewed_at": None}
            payloads = self._pending_insert
            payloads = payloads if isinstance(payloads, list) else [payloads]
            self._pending_insert = [{**defaults, **p} for p in payloads]
        patch = self._pending_update
        if self.name == "exam_cycles" and isinstance(patch, dict):
            for old in [r for r in self.db.get(self.name, []) if self._matches(r)]:
                new = {**old, **patch}
                if (old.get("reviewer_status") in ("reviewed", "verified")
                        and new.get("reviewer_status") != "draft"
                        and any(old.get(f) != new.get(f) for f in _MATERIAL)):
                    raise Exception("exam_cycles: cannot mutate reviewed content (P0422)")
        return super().execute()


class _SB(SBStub):
    fail_rpc_at: int | None = None  # 1-based index of the review RPC call to fail
    fail_audit: bool = False

    def __init__(self, db):
        super().__init__(db)
        self.rpc_calls: list[dict] = []

    def table(self, name):
        if name == "admin_audit_logs" and self.fail_audit:
            raise Exception("audit insert failed")
        return _TriggerQuery(name, self.db)

    def rpc(self, name, params=None):
        if name == "review_exam_cycle":
            self.rpc_calls.append(dict(params or {}))
            if self.fail_rpc_at == len(self.rpc_calls):
                raise Exception("boom: review rpc unavailable")
            return _CycleRpc(params or {}, self.db)
        return super().rpc(name, params)


def _cycle(cid=C1, **over):
    row = {"id": cid, "exam_id": SSC, "year": 2025, "cycle_name": "SSC CGL 2025",
           "status": "completed", "notification_date": "2025-06-09",
           "application_start": "2025-06-09", "application_end": "2025-07-04",
           "exam_start": "2025-09-12", "exam_end": "2025-09-26",
           "source_url": "https://ssc.gov.in/notice.pdf", "metadata": {},
           "planner_activation_enabled": False, "reviewer_status": "verified",
           "reviewed_by": "old-rev", "reviewed_at": "2025-01-01T00:00:00+00:00",
           "created_by": AUTHOR, "updated_at": "2025-01-01T00:00:00+00:00"}
    row.update(over)
    return row


def _world(*cycles):
    return {
        "exams": [
            {"id": SSC, "slug": "ssc-cgl", "name": "SSC CGL", "is_active": True,
             "conducting_organization_id": ORG_SSC},
            {"id": UPSC, "slug": "upsc-cse", "name": "UPSC CSE", "is_active": True,
             "conducting_organization_id": ORG_UPSC},
            {"id": RETIRED, "slug": "retired-exam", "name": "Retired", "is_active": False,
             "conducting_organization_id": ORG_SSC},
            {"id": NO_ORG, "slug": "no-org-exam", "name": "No org", "is_active": True,
             "conducting_organization_id": None},
            {"id": OTHER_ORG_EXAM, "slug": "state-exam", "name": "State", "is_active": True,
             "conducting_organization_id": ORG_OTHER},
        ],
        "organizations": [
            {"id": ORG_SSC, "name": "Staff Selection Commission"},
            {"id": ORG_UPSC, "name": "Union Public Service Commission"},
            {"id": ORG_OTHER, "name": "Some State Public Service Commission"},
        ],
        "exam_cycles": [dict(c) for c in cycles],
        "admin_audit_logs": [],
    }


_BASE_ROW = {
    "cycle_id": "", "exam_slug": "ssc-cgl", "year": "2025", "session": "",
    "cycle_name": "SSC CGL 2025", "status": "completed",
    "notification_date": "2025-06-09", "application_start": "2025-06-09",
    "application_end": "2025-07-04", "exam_start": "2025-09-12", "exam_end": "2025-09-26",
    "source_url": "https://ssc.gov.in/notice.pdf", "source_note": "",
    "planner_activation_enabled": "false", "reviewer_note": "",
}


def _csv(*rows, header=None):
    lines = [",".join(header or svc.CSV_COLUMNS)]
    for over in rows:
        row = {**_BASE_ROW, **over}
        lines.append(",".join(row[c] for c in svc.CSV_COLUMNS))
    return ("\n".join(lines) + "\n").encode("utf-8")


def _client(sb, user=ADMIN, admins=(AUTHOR,)):
    app = FastAPI()
    app.include_router(bulk_api.router, prefix="/api")
    bulk_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    bulk_api._author_is_admin = lambda _sb, uid: uid in admins  # type: ignore[assignment]
    app.dependency_overrides[cms_api._flag_enabled] = lambda: None
    if user is not None:
        app.dependency_overrides[get_current_user] = lambda: user
    return TestClient(app, raise_server_exceptions=False)


def _post(client, body, mode="dry_run", author=AUTHOR, reviewer="R. Reviewer"):
    params = {"mode": mode, "reviewer": reviewer}
    if author:
        params["author_id"] = author
    return client.post(URL, params=params, content=body, headers={"content-type": "text/csv"})


def _dry_errors(*rows, cycles=(), **kw):
    sb = _SB(_world(*cycles))
    r = _post(_client(sb), _csv(*rows), **kw)
    assert r.status_code == 200, r.text
    return r.json()


def _first_errors(*rows, **kw):
    return " | ".join(_dry_errors(*rows, **kw)["rows"][0]["errors"])


# ── contract pins ───────────────────────────────────────────────────────────


def test_status_set_matches_cms():
    assert svc.CYCLE_STATUSES == cms_api._CYCLE_STATUSES


def test_material_fields_match_cms_minus_exam_id():
    assert svc.MATERIAL_FIELDS == cms_api._CYCLE_MATERIAL_FIELDS - {"exam_id"}


def test_template_header_and_commented_examples():
    path = pathlib.Path(__file__).resolve().parents[4] / "workbench/cycles/CYC_TEMPLATE.csv"
    content = path.read_bytes()
    assert content.decode().splitlines()[0] == ",".join(svc.CSV_COLUMNS)
    with pytest.raises(svc.CycleImportError, match="no data rows"):
        svc.parse_csv(content)


# ── CSV parsing ─────────────────────────────────────────────────────────────


def test_parse_strips_bom_comments_blank_lines_and_keeps_line_numbers():
    body = b"\xef\xbb\xbf" + ",".join(svc.CSV_COLUMNS).encode() + (
        b"\n# a comment\n\n,ssc-cgl,2025,,\"Name, with comma\",open,,,,,,https://ssc.gov.in/a,,,\n"
    )
    rows = svc.parse_csv(body)
    assert [n for n, _ in rows] == [4]
    assert rows[0][1]["cycle_name"] == "Name, with comma"


@pytest.mark.parametrize("body, msg", [
    (b"", "empty"),
    (b"exam_slug,year\nx,2025\n", "header must be exactly"),
    (",".join(svc.CSV_COLUMNS).encode() + b"\na,b\n", "expected 15 columns"),
    (b"\xff\xfe\x00", "UTF-8"),
])
def test_parse_rejects_malformed_files(body, msg):
    with pytest.raises(svc.CycleImportError, match=msg):
        svc.parse_csv(body)


def test_reordered_header_is_rejected_422():
    header = list(svc.CSV_COLUMNS)
    header[0], header[1] = header[1], header[0]
    r = _post(_client(_SB(_world())), _csv({}, header=header))
    assert r.status_code == 422


def test_empty_body_422():
    assert _post(_client(_SB(_world())), b"").status_code == 422


# ── L3 validation: every rule, pass + fail ──────────────────────────────────


def test_valid_row_passes_all_rules():
    rep = _dry_errors({})
    assert rep["ok"] is True
    assert rep["rows"][0]["action"] == "create" and rep["rows"][0]["errors"] == []


@pytest.mark.parametrize("over, fragment", [
    ({"exam_slug": "nope"}, "does not exist"),
    ({"exam_slug": "retired-exam"}, "is not active"),
    ({"exam_slug": ""}, "exam_slug: required"),
    ({"year": "2019"}, "between 2020 and 2026"),
    ({"year": "2027"}, "between 2020 and 2026"),
    ({"year": "20x5"}, "4-digit year"),
    ({"session": "III"}, "session:"),
    ({"cycle_name": ""}, "cycle_name: required"),
    ({"status": "live"}, "status: must be one of"),
    ({"status": ""}, "status: must be one of"),
    ({"exam_start": "12-09-2025"}, "ISO YYYY-MM-DD"),
    ({"exam_end": "2025-02-30"}, "not a real calendar date"),
    ({"source_url": ""}, "source_url: required"),
    ({"source_url": "http://ssc.gov.in/notice.pdf"}, "must be an https URL"),
    ({"source_url": "https://ssc.gov.in.evil.example/notice.pdf"}, "not an official domain"),
    ({"source_url": "https://upsc.gov.in/notice.pdf"}, "not an official domain"),
    ({"notification_date": "2025-06-10"}, "date order: notification_date"),
    ({"application_end": "2025-06-01"}, "date order: application_start"),
    ({"exam_start": "2025-07-01"}, "date order: application_end"),
    ({"exam_end": "2025-09-01"}, "date order: exam_start"),
    ({"year": "2023"}, "must be within 2022..2024"),
    ({"planner_activation_enabled": "yes"}, "planner_activation_enabled: must be"),
    ({"cycle_id": "not-a-uuid"}, "cycle_id: must be a UUID"),
    ({"exam_slug": "no-org-exam"}, "no conducting organization"),
    ({"exam_slug": "state-exam"}, "no official-domain allowlist"),
])
def test_validation_failures(over, fragment):
    rep = _dry_errors(over)
    assert rep["ok"] is False and rep["rows"][0]["action"] == "error"
    assert fragment in " | ".join(rep["rows"][0]["errors"])


def test_dry_run_reports_every_failure_on_a_row_and_writes_nothing():
    sb = _SB(_world())
    r = _post(_client(sb), _csv({"year": "1999", "status": "bogus", "source_url": ""}))
    errors = r.json()["rows"][0]["errors"]
    assert len(errors) >= 3
    assert sb.db["exam_cycles"] == [] and sb.db["admin_audit_logs"] == [] and sb.rpc_calls == []


@pytest.mark.parametrize("over", [
    {"year": "2020", "notification_date": "", "application_start": "", "application_end": "",
     "exam_start": "2021-01-05", "exam_end": ""},                       # exam_start year = year+1
    {"notification_date": "", "application_start": "", "application_end": "",
     "exam_start": "", "exam_end": ""},                                 # all dates empty
    {"notification_date": "2025-06-09", "application_start": "", "application_end": "",
     "exam_start": "2025-06-09", "exam_end": ""},                       # equal dates, gaps skipped
    {"session": "II"},
    {"source_url": "https://www.ssc.gov.in/x"},                         # subdomain
    {"source_url": "https://SSC.NIC.IN/x"},                             # host case-insensitive
    {"planner_activation_enabled": ""},
])
def test_validation_passes(over):
    assert _dry_errors(over)["ok"] is True


def test_allowlist_covers_the_locked_domains():
    listed = {d for e in svc.OFFICIAL_DOMAINS for d in e["domains"]}
    assert {"upsc.gov.in", "ssc.gov.in", "ssc.nic.in", "ibps.in", "rbi.org.in",
            "opportunities.rbi.org.in", "sebi.gov.in", "pfrda.org.in", "ifsca.gov.in",
            "nabard.org", "sbi.co.in", "licindia.in", "nta.ac.in", "ctet.nic.in",
            "cbse.gov.in", "rrbcdg.gov.in"} <= listed
    nta = svc.domains_for_organization("national testing agency")
    assert svc.host_allowed("ugcnet.nta.ac.in", nta)
    assert not svc.host_allowed("nta.ac.in.example.com", nta)
    assert not svc.host_allowed("fakenta.ac.in", nta)
    assert svc.domains_for_organization("Unknown Board") is None


def test_cycle_name_must_be_unique_per_exam_within_file():
    rep = _dry_errors({}, {"year": "2026", "exam_start": "", "exam_end": ""})
    assert rep["rows"][0]["errors"] == []
    assert "duplicate of line 2" in rep["rows"][1]["errors"][0]


def test_same_cycle_name_under_different_exams_is_fine():
    rep = _dry_errors({}, {"exam_slug": "upsc-cse", "source_url": "https://upsc.gov.in/n.pdf"})
    assert rep["ok"] is True


# ── planner-activation uniqueness (file + DB combined) ──────────────────────


def test_two_enabled_rows_in_file_for_one_exam_fail():
    rep = _dry_errors({"planner_activation_enabled": "true"},
                      {"cycle_name": "SSC CGL 2026", "year": "2026", "exam_start": "",
                       "exam_end": "", "planner_activation_enabled": "true"})
    assert all("at most one cycle per exam" in " ".join(r["errors"]) for r in rep["rows"])


def test_enabled_row_conflicts_with_untouched_enabled_db_cycle():
    existing = _cycle(C2, cycle_name="SSC CGL 2024", year=2024, planner_activation_enabled=True)
    rep = _dry_errors({"planner_activation_enabled": "true"}, cycles=(existing,))
    assert f"existing cycle {C2}" in rep["rows"][0]["errors"][0]


def test_flag_can_move_between_cycles_when_file_disables_the_old_one():
    old = _cycle(C2, cycle_name="SSC CGL 2024", year=2024, exam_start="2024-09-09",
                 exam_end="2024-09-26", notification_date="2024-06-09",
                 application_start="2024-06-09", application_end="2024-07-04",
                 planner_activation_enabled=True)
    sb = _SB(_world(old))
    body = _csv(
        {"cycle_name": "SSC CGL 2024", "year": "2024", "notification_date": "2024-06-09",
         "application_start": "2024-06-09", "application_end": "2024-07-04",
         "exam_start": "2024-09-09", "exam_end": "2024-09-26",
         "planner_activation_enabled": "false"},
        {"planner_activation_enabled": "true"},
    )
    r = _post(_client(sb), body, mode="commit")
    assert r.status_code == 200, r.text
    flags = {c["cycle_name"]: c["planner_activation_enabled"] for c in sb.db["exam_cycles"]}
    assert flags == {"SSC CGL 2024": False, "SSC CGL 2025": True}
    # Flag-only change on a verified cycle: no demotion, no re-review.
    assert not any(p["p_cycle_id"] == C2 for p in sb.rpc_calls)
    assert next(c for c in sb.db["exam_cycles"] if c["id"] == C2)["reviewer_status"] == "verified"


def test_single_enabled_row_passes():
    assert _dry_errors({"planner_activation_enabled": "true"})["ok"] is True


# ── L2 matching ─────────────────────────────────────────────────────────────


def test_no_match_creates():
    assert _dry_errors({})["rows"][0]["action"] == "create"


def test_empty_cycle_id_matches_on_exam_and_cycle_name():
    rep = _dry_errors({"exam_end": "2025-09-27"}, cycles=(_cycle(),))
    row = rep["rows"][0]
    assert row["action"] == "update" and row["cycle_id"] == C1
    assert row["diffs"] == {"exam_end": {"from": "2025-09-26", "to": "2025-09-27"}}


def test_cycle_id_updates_that_cycle_and_can_rename_it():
    rep = _dry_errors({"cycle_id": C1, "cycle_name": "CGL 2025"}, cycles=(_cycle(),))
    assert rep["rows"][0]["action"] == "update"
    assert rep["rows"][0]["diffs"]["cycle_name"] == {"from": "SSC CGL 2025", "to": "CGL 2025"}


def test_cycle_id_must_exist():
    assert "does not exist" in _first_errors({"cycle_id": C2}, cycles=(_cycle(),))


def test_cycle_id_must_belong_to_exam_slug():
    other = _cycle(C2, exam_id=UPSC)
    assert "does not belong to exam" in _first_errors({"cycle_id": C2}, cycles=(other,))


def test_ambiguous_name_match_requires_cycle_id():
    a, b = _cycle(C1, year=2024), _cycle(C2, year=2025)
    assert "supply cycle_id" in _first_errors({}, cycles=(a, b))


def test_two_rows_targeting_the_same_cycle_fail():
    rep = _dry_errors({"cycle_id": C1}, {"cycle_id": C1, "cycle_name": "Other"},
                      cycles=(_cycle(),))
    assert "same cycle as line 2" in rep["rows"][1]["errors"][0]


def test_rename_colliding_with_existing_unique_key_fails():
    a = _cycle(C1)
    b = _cycle(C2, cycle_name="SSC CGL 2025 Tier II")
    assert "already holds" in _first_errors(
        {"cycle_id": C2, "cycle_name": "SSC CGL 2025"}, cycles=(a, b))


def test_cycles_not_in_csv_are_never_touched():
    untouched = _cycle(C2, cycle_name="SSC CGL 2024", year=2024)
    sb = _SB(_world(untouched))
    assert _post(_client(sb), _csv({}), mode="commit").status_code == 200
    assert next(c for c in sb.db["exam_cycles"] if c["id"] == C2) == untouched
    assert len(sb.db["exam_cycles"]) == 2


# ── commit: create lands verified through the RPC ───────────────────────────


def test_commit_creates_verified_with_metadata_and_one_import_audit_row():
    sb = _SB(_world())
    r = _post(_client(sb), _csv({"session": "II", "source_note": "Notice 12/2025",
                                 "reviewer_note": "checked"}), mode="commit")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["committed"] is True and body["totals"]["create"] == 1
    (row,) = sb.db["exam_cycles"]
    assert row["reviewer_status"] == "verified" and row["reviewed_by"] == ACTOR_ID
    assert row["created_by"] == AUTHOR and row["exam_id"] == SSC and row["year"] == 2025
    assert row["metadata"] == {"session": "II", "source_note": "Notice 12/2025"}
    assert body["rows"][0]["cycle_id"] == row["id"]
    # Promotion is two RPC steps, both carrying the locked reason.
    assert [(p["p_expected_status"], p["p_target_status"]) for p in sb.rpc_calls] == [
        ("draft", "reviewed"), ("reviewed", "verified")]
    assert {p["p_reason"] for p in sb.rpc_calls} == {
        "CYC-1 bulk import; CSV reviewed by R. Reviewer"}
    imports = [a for a in sb.db["admin_audit_logs"] if a["action"] == svc.AUDIT_ACTION]
    assert len(imports) == 1
    assert imports[0]["entity_id"] == row["id"] and imports[0]["actor_id"] == ACTOR_ID
    assert imports[0]["new_value"]["reviewer"] == "R. Reviewer"
    assert imports[0]["new_value"]["reviewer_note"] == "checked"
    assert sum(a["action"] == "exam_intel.cms.cycle.review" for a in sb.db["admin_audit_logs"]) == 2


def test_insert_never_sends_reviewer_status():
    sb = _SB(_world())
    seen = []
    orig = _TriggerQuery.insert

    def spy(self, payload):
        if self.name == "exam_cycles":
            seen.append(dict(payload))
        return orig(self, payload)

    _TriggerQuery.insert = spy
    try:
        assert _post(_client(sb), _csv({}), mode="commit").status_code == 200
    finally:
        _TriggerQuery.insert = orig
    assert seen and all("reviewer_status" not in p for p in seen)


def test_one_audit_row_per_cycle_across_many_rows():
    sb = _SB(_world())
    body = _csv({}, {"cycle_name": "SSC CGL 2026", "year": "2026", "exam_start": "", "exam_end": "",
                     "notification_date": "", "application_start": "", "application_end": ""},
                {"exam_slug": "upsc-cse", "source_url": "https://upsc.gov.in/n.pdf"})
    assert _post(_client(sb), body, mode="commit").status_code == 200
    imports = [a for a in sb.db["admin_audit_logs"] if a["action"] == svc.AUDIT_ACTION]
    assert sorted(a["entity_id"] for a in imports) == sorted(c["id"] for c in sb.db["exam_cycles"])


# ── idempotency ─────────────────────────────────────────────────────────────


def test_rerun_of_same_file_is_all_skip_and_writes_nothing():
    sb = _SB(_world())
    client = _client(sb)
    body = _csv({"session": "I", "source_note": "n"},
                {"cycle_name": "SSC CGL 2026", "year": "2026", "exam_start": "2026-09-01",
                 "exam_end": "", "notification_date": "", "application_start": "",
                 "application_end": "", "planner_activation_enabled": "true"})
    assert _post(client, body, mode="commit").status_code == 200
    snapshot = [dict(c) for c in sb.db["exam_cycles"]]
    audits, rpcs = len(sb.db["admin_audit_logs"]), len(sb.rpc_calls)

    r = _post(client, body, mode="commit")
    assert r.status_code == 200, r.text
    assert r.json()["totals"] == {"create": 0, "update": 0, "skip": 2, "error": 0, "rows": 2}
    assert all(row["diffs"] == {} for row in r.json()["rows"])
    assert sb.db["exam_cycles"] == snapshot
    assert len(sb.db["admin_audit_logs"]) == audits and len(sb.rpc_calls) == rpcs


# ── all-or-nothing ──────────────────────────────────────────────────────────


def test_commit_refuses_whole_file_on_one_bad_row():
    sb = _SB(_world(_cycle()))
    before = [dict(c) for c in sb.db["exam_cycles"]]
    body = _csv({"exam_end": "2025-09-30"},
                {"cycle_name": "SSC CGL 2026", "year": "2031"})
    r = _post(_client(sb), body, mode="commit")
    assert r.status_code == 422
    report = r.json()["detail"]["report"]
    assert report["committed"] is False
    assert [x["action"] for x in report["rows"]] == ["update", "error"]
    assert sb.db["exam_cycles"] == before
    assert sb.db["admin_audit_logs"] == [] and sb.rpc_calls == []


def test_mid_file_failure_rolls_back_created_and_updated_rows():
    verified = _cycle()
    sb = _SB(_world(verified))
    # Row 1 updates the verified cycle (demote + 2 promotions = RPC calls 1-3);
    # row 2 creates a cycle whose final promotion (call 5) fails.
    sb.fail_rpc_at = 5
    body = _csv({"exam_end": "2025-09-30"},
                {"cycle_name": "SSC CGL 2026", "year": "2026", "exam_start": "", "exam_end": "",
                 "notification_date": "", "application_start": "", "application_end": ""})
    r = _post(_client(sb), body, mode="commit")
    assert r.status_code == 500
    detail = r.json()["detail"]
    assert detail["rolled_back"] is True and detail["rollback_errors"] == []
    assert "line 3" in detail["message"]
    # The pre-existing verified cycle is back exactly as it was — still live.
    assert sb.db["exam_cycles"] == [verified]
    # Audit is append-only: row 1's import row survives, and the rollback row
    # names every cycle that was reverted (row 1's update and row 2's create).
    (rollback,) = [a for a in sb.db["admin_audit_logs"] if a["action"] == svc.AUDIT_ROLLBACK_ACTION]
    assert rollback["new_value"]["failed_row_num"] == 3
    assert rollback["new_value"]["rolled_back_cycle_ids"][0] == C1
    assert len(rollback["new_value"]["rolled_back_cycle_ids"]) == 2


def test_audit_failure_rolls_the_row_back():
    sb = _SB(_world())
    sb.fail_audit = True
    r = _post(_client(sb), _csv({}), mode="commit")
    assert r.status_code == 500 and r.json()["detail"]["rolled_back"] is True
    assert sb.db["exam_cycles"] == []


# ── verified-cycle update: demote -> edit -> verify ─────────────────────────


def test_material_edit_of_verified_cycle_goes_demote_edit_verify():
    sb = _SB(_world(_cycle()))
    r = _post(_client(sb), _csv({"exam_end": "2025-09-30", "status": "closed"}), mode="commit")
    assert r.status_code == 200, r.text
    assert [(p["p_expected_status"], p["p_target_status"]) for p in sb.rpc_calls] == [
        ("verified", "draft"), ("draft", "reviewed"), ("reviewed", "verified")]
    (row,) = sb.db["exam_cycles"]
    assert row["exam_end"] == "2025-09-30" and row["status"] == "closed"
    assert row["reviewer_status"] == "verified" and row["reviewed_by"] == ACTOR_ID
    assert row["created_by"] == AUTHOR  # existing authorship is never overwritten
    (audit,) = [a for a in sb.db["admin_audit_logs"] if a["action"] == svc.AUDIT_ACTION]
    assert audit["new_value"]["action"] == "update"
    assert audit["new_value"]["previous"]["exam_end"] == "2025-09-26"


def test_non_material_edit_of_verified_cycle_skips_review():
    sb = _SB(_world(_cycle()))
    r = _post(_client(sb), _csv({"status": "closed"}), mode="commit", author=None)
    assert r.status_code == 200, r.text
    assert sb.rpc_calls == []
    assert sb.db["exam_cycles"][0]["status"] == "closed"
    assert sb.db["exam_cycles"][0]["reviewer_status"] == "verified"


def test_unchanged_draft_cycle_is_promoted_not_skipped():
    sb = _SB(_world(_cycle(reviewer_status="draft", reviewed_by=None, reviewed_at=None)))
    r = _post(_client(sb), _csv({}), mode="commit")
    assert r.json()["rows"][0]["diffs"] == {"reviewer_status": {"from": "draft", "to": "verified"}}
    assert sb.db["exam_cycles"][0]["reviewer_status"] == "verified"


def test_reviewed_cycle_without_material_change_takes_one_step():
    sb = _SB(_world(_cycle(reviewer_status="reviewed")))
    assert _post(_client(sb), _csv({}), mode="commit").status_code == 200
    assert [(p["p_expected_status"], p["p_target_status"]) for p in sb.rpc_calls] == [
        ("reviewed", "verified")]


# ── reviewer separation (the RPC's rule, surfaced at plan time) ─────────────


def test_create_without_author_id_is_an_error():
    assert "supply author_id" in _first_errors({}, author=None)


def test_legacy_cycle_without_author_needs_author_id_then_gets_stamped():
    legacy = _cycle(created_by=None)
    assert "supply author_id" in _first_errors({"exam_end": "2025-09-30"},
                                              cycles=(legacy,), author=None)
    sb = _SB(_world(legacy))
    assert _post(_client(sb), _csv({"exam_end": "2025-09-30"}), mode="commit").status_code == 200
    assert sb.db["exam_cycles"][0]["created_by"] == AUTHOR
    assert sb.db["exam_cycles"][0]["reviewer_status"] == "verified"


def test_importer_cannot_verify_a_cycle_they_authored():
    mine = _cycle(created_by=ACTOR_ID)
    assert "cannot verify it" in _first_errors({"exam_end": "2025-09-30"}, cycles=(mine,))


def test_author_id_equal_to_caller_is_rejected():
    r = _post(_client(_SB(_world()), admins=(ACTOR_ID,)), _csv({}), author=ACTOR_ID)
    assert r.status_code == 422 and "must differ" in r.json()["detail"]


def test_author_id_must_be_an_admin_account():
    r = _post(_client(_SB(_world()), admins=()), _csv({}))
    assert r.status_code == 422 and "admin account" in r.json()["detail"]


# ── request contract + auth ─────────────────────────────────────────────────


def test_reviewer_is_required():
    client = _client(_SB(_world()))
    r = client.post(URL, params={"mode": "dry_run"}, content=_csv({}))
    assert r.status_code == 422


def test_mode_must_be_dry_run_or_commit():
    client = _client(_SB(_world()))
    r = client.post(URL, params={"mode": "apply", "reviewer": "x"}, content=_csv({}))
    assert r.status_code == 422


@pytest.mark.parametrize("user", [
    {"id": "u", "email": "u@x", "role": "user", "permissions": []},
    {"id": "c", "email": "c@x", "role": "admin", "permissions": [cms_api.PERM_CMS]},
    {"id": "r", "email": "r@x", "role": "admin", "permissions": [cms_api.PERM_REVIEW]},
    {"id": "a", "is_anonymous": True, "role": "user", "permissions": []},
])
def test_non_admin_or_partial_permission_is_403(user):
    sb = _SB(_world())
    for mode in ("dry_run", "commit"):
        assert _post(_client(sb, user=user), _csv({}), mode=mode).status_code == 403
    assert sb.db["exam_cycles"] == []


def test_super_admin_is_allowed():
    su = {"id": ACTOR_ID, "email": "s@x", "role": "super_admin", "permissions": []}
    assert _post(_client(_SB(_world()), user=su), _csv({})).status_code == 200


def test_router_is_registered_on_the_app():
    import server  # noqa: PLC0415

    paths = {r.path for r in server.app.routes}
    assert "/api/admin/exam-intelligence-cms/exam-cycles/bulk-import" in paths


# ── CLI ─────────────────────────────────────────────────────────────────────


def _cli():
    path = pathlib.Path(__file__).resolve().parents[4] / "scripts/cycles_bulk_import.py"
    spec = importlib.util.spec_from_file_location("cycles_bulk_import", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_cli_posts_csv_and_prints_report(tmp_path, monkeypatch, capsys):
    cli = _cli()
    sb = _SB(_world(_cycle()))
    client = _client(sb)
    f = tmp_path / "c.csv"
    f.write_bytes(_csv({"exam_end": "2025-09-30"}, {"cycle_name": "Bad", "year": "1999"}))
    calls = []

    def fake_post(url, token, content, timeout=0):
        calls.append((url, token))
        path, _, query = url.partition("?")
        r = client.post(path.replace("http://api.test", "") + "?" + query, content=content)
        return r.status_code, r.json()

    monkeypatch.setattr(cli, "post_csv", fake_post)
    monkeypatch.setenv("CCP_API_BASE", "http://api.test/")
    monkeypatch.setenv("CCP_ADMIN_JWT", "tok")

    assert cli.main([str(f), "--reviewer", "R. Reviewer", "--author-id", AUTHOR]) == 1
    out = capsys.readouterr().out
    assert "mode=dry_run" in out and "error=1" in out
    assert "exam_end: '2025-09-26' -> '2025-09-30'" in out and "ERROR year" in out
    assert calls[0][0].startswith(
        "http://api.test/api/admin/exam-intelligence-cms/exam-cycles/bulk-import?mode=dry_run")
    assert "reviewer=R.+Reviewer" in calls[0][0] and calls[0][1] == "tok"

    # --commit on the same bad file: refused, report still printed, exit 1.
    assert cli.main([str(f), "--reviewer", "R", "--author-id", AUTHOR, "--commit"]) == 1
    captured = capsys.readouterr()
    assert "committed=False" in captured.out and "commit refused" in captured.err

    f.write_bytes(_csv({"exam_end": "2025-09-30"}))
    assert cli.main([str(f), "--reviewer", "R", "--author-id", AUTHOR, "--commit"]) == 0
    assert "committed=True" in capsys.readouterr().out


def test_cli_requires_env(tmp_path, monkeypatch, capsys):
    cli = _cli()
    monkeypatch.delenv("CCP_API_BASE", raising=False)
    monkeypatch.delenv("CCP_ADMIN_JWT", raising=False)
    f = tmp_path / "c.csv"
    f.write_bytes(_csv({}))
    assert cli.main([str(f), "--reviewer", "R"]) == 2
