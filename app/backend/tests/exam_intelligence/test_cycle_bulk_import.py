"""CYC-1 / CYC-2 — bulk exam-cycle import (one row per cycle-phase): commit by one
admin, verify by another.

POST /api/admin/exam-intelligence-cms/exam-cycles/bulk-import
     ?mode=dry_run|commit|verify_dry_run|verify

``review_exam_cycle`` and the 261 block trigger live in Postgres; CI has no live
DB on this path. The stub reuses ``_CycleRpc`` from test_exam_cycle_review (the
SQL gate: transition matrix, CAS, reviewer separation) and ``_TriggerQuery``:

* the real rule of ``trg_exam_cycles_block_verified_material_edit`` (261:116-135):
  a material-field change on a reviewed/verified row is rejected unless the same
  statement sets reviewer_status='draft';
* a deliberately STRICTER tripwire than the database: any exam_cycles insert or
  update whose payload carries reviewer_status / reviewed_by / reviewed_at
  raises. The real trigger would let a direct status write through; the importer
  must never attempt one, so the emulator fails the test if it does.
"""
from __future__ import annotations

import hashlib
import importlib.util
import pathlib
from datetime import date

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
AUTHOR = "99999999-9999-4999-8999-999999999999"  # some third admin who authored fixtures
ACTOR_ID = "88888888-8888-4888-8888-888888888888"
ADMIN = {"id": ACTOR_ID, "email": "rev@example.com", "role": "admin",
         "permissions": [cms_api.PERM_CMS, cms_api.PERM_REVIEW]}
ADMIN_B = {"id": "bbbbbbbb-0000-4000-8000-00000000000b", "email": "b@example.com", "role": "admin",
           "permissions": [cms_api.PERM_CMS, cms_api.PERM_REVIEW]}
_REVIEW_COLS = ("reviewer_status", "reviewed_by", "reviewed_at")

_MATERIAL = ("exam_id", "year", "cycle_name", "notification_date", "application_start",
             "application_end", "exam_start", "exam_end", "source_url", "metadata")


class _TriggerQuery(_Query):
    """261 trigger + column defaults + the direct-review-write tripwire (see module doc)."""

    def execute(self):
        if self.name == "exam_cycles":
            written = self._pending_insert if self._pending_insert is not None else self._pending_update
            payloads = written if isinstance(written, list) else [written]
            for payload in payloads:
                if isinstance(payload, dict) and any(c in payload for c in _REVIEW_COLS):
                    _SB.direct_review_writes += 1
                    raise Exception("TRIPWIRE: direct review-state write to exam_cycles")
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
    direct_review_writes: int = 0  # class-level: bumped by _TriggerQuery

    def __init__(self, db):
        super().__init__(db)
        _SB.direct_review_writes = 0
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
        "exam_phases": [],
        "admin_audit_logs": [],
    }


_BASE_ROW = {
    "exam_slug": "ssc-cgl", "cycle_id": "", "year": "2025", "session": "",
    "cycle_name": "SSC CGL 2025", "status": "completed",
    "notification_date": "2025-06-09", "phase_name": "", "phase_start": "", "phase_end": "",
    "source_url": "https://ssc.gov.in/notice.pdf", "source_note": "",
    "planner_activation_enabled": "false",
}


def _csv(*rows, header=None, base=None):
    """Default row = a cycle-only row (phase columns blank)."""
    cols = svc.CSV_COLUMNS
    lines = [",".join(header or cols)]
    for over in rows:
        row = {**(base or _BASE_ROW), **over}
        lines.append(",".join(row[c] for c in cols))
    return ("\n".join(lines) + "\n").encode("utf-8")


def _client(sb, user=ADMIN):
    app = FastAPI()
    app.include_router(bulk_api.router, prefix="/api")
    bulk_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    app.dependency_overrides[cms_api._flag_enabled] = lambda: None
    if user is not None:
        app.dependency_overrides[get_current_user] = lambda: user
    return TestClient(app, raise_server_exceptions=False)


def _post(client, body, mode="dry_run", reviewer="R. Reviewer"):
    params = {"mode": mode, "reviewer": reviewer}
    return client.post(URL, params=params, content=body, headers={"content-type": "text/csv"})


def _dry_errors(*rows, cycles=(), **kw):
    sb = _SB(_world(*cycles))
    r = _post(_client(sb), _csv(*rows), **kw)
    assert r.status_code == 200, r.text
    return r.json()


_dry = _dry_errors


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
        b"\n# a comment\n\nssc-cgl,,2025,,\"Name, with comma\",open,,,,,https://ssc.gov.in/a,,\n"
    )
    rows = svc.parse_csv(body)
    assert [n for n, _ in rows] == [4]
    assert rows[0][1]["cycle_name"] == "Name, with comma"


@pytest.mark.parametrize("body, msg", [
    (b"", "empty"),
    (b"exam_slug,year\nx,2025\n", "header must be exactly"),
    (",".join(svc.CSV_COLUMNS).encode() + b"\na,b\n", "expected 13 columns"),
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
    assert rep["cycles"][0]["action"] == "create" and rep["rows"][0]["errors"] == []
    assert rep["rows"][0]["action"] == "cycle"  # a cycle-only row


@pytest.mark.parametrize("over, fragment", [
    ({"exam_slug": "nope"}, "does not exist"),
    ({"exam_slug": "retired-exam"}, "is not active"),
    ({"exam_slug": ""}, "exam_slug: required"),
    ({"year": "2014"}, "between 2015 and "),
    ({"year": "20x5"}, "4-digit year"),
    ({"session": "III"}, "session:"),
    ({"cycle_name": ""}, "cycle_name: required"),
    ({"status": "live"}, "status: must be one of"),
    ({"status": ""}, "status: must be one of"),
    ({"notification_date": "09-06-2025"}, "ISO YYYY-MM-DD"),
    ({"phase_name": "Tier I", "phase_start": "12-09-2025"}, "phase_start: must be ISO"),
    ({"phase_name": "Tier I", "phase_start": "2025-09-12", "phase_end": "2025-02-30"},
     "phase_end: not a real calendar date"),
    ({"phase_start": "2025-09-12"}, "phase_name: required"),
    ({"phase_name": "Tier I", "phase_end": "2025-09-12"}, "phase_start: required"),
    ({"source_url": ""}, "source_url: required"),
    ({"source_url": "http://ssc.gov.in/notice.pdf"}, "must be an https URL"),
    ({"source_url": "https://ssc.gov.in.evil.example/notice.pdf"}, "not an official domain"),
    ({"source_url": "https://upsc.gov.in/notice.pdf"}, "not an official domain"),
    ({"phase_name": "Tier I", "phase_start": "2025-09-12", "phase_end": "2025-09-01"},
     "date order: phase_start"),
    ({"planner_activation_enabled": "yes"}, "planner_activation_enabled: must be"),
    ({"cycle_id": "not-a-uuid"}, "cycle_id: must be a UUID"),
    ({"exam_slug": "no-org-exam"}, "no conducting organization"),
    ({"exam_slug": "state-exam"}, "no official-domain allowlist"),
])
def test_validation_failures(over, fragment):
    rep = _dry_errors(over)
    assert rep["ok"] is False and rep["rows"][0]["action"] == "error"
    assert fragment in " | ".join(rep["rows"][0]["errors"])


# ── CYC-YEAR-1: the year bound is the Asia/Kolkata year + 1, read at validation ──

def _freeze_ist(monkeypatch, day):
    monkeypatch.setattr(svc, "ist_today", lambda: day)


def test_year_max_is_ist_year_plus_one():
    assert svc.year_max(date(2026, 12, 4)) == 2027
    assert svc.year_max(date(2027, 1, 1)) == 2028


# ── EI-CYC-RANGE-1: the floor is 2015; the upper bound is unchanged ──────────

def test_year_min_is_2015():
    assert svc.YEAR_MIN == 2015


def test_year_2015_is_accepted(monkeypatch):
    _freeze_ist(monkeypatch, date(2026, 12, 4))
    rep = _dry_errors({"year": "2015", "cycle_name": "SSC CGL 2015",
                       "notification_date": "2015-04-25"})
    assert rep["ok"] is True and rep["rows"][0]["errors"] == []


def test_year_2015_with_phase_dates_is_accepted():
    # Phase rows need an exam with phases: the PFRDA world (helpers below).
    cyc = {"year": "2015", "cycle_name": "PFRDA Grade A 2015", "notification_date": "2015-06-23"}
    plan = _plan(_SB(_pworld()), _pcsv(
        {**_P1, **cyc, "phase_start": "2015-09-06", "phase_end": "2015-09-06"},
        {**_P2, **cyc, "phase_start": "2015-10-06", "phase_end": "2015-10-07"}))
    assert plan["ok"], [r["errors"] for r in plan["rows"]]
    assert plan["cycles"][0]["action"] == "create"


def test_year_2014_is_rejected(monkeypatch):
    _freeze_ist(monkeypatch, date(2026, 12, 4))
    rep = _dry_errors({"year": "2014", "cycle_name": "SSC CGL 2014",
                       "notification_date": "2014-04-25"})
    assert rep["ok"] is False
    assert "year: must be between 2015 and 2027" in " | ".join(rep["rows"][0]["errors"])


def test_upper_bound_unchanged_by_lower_floor(monkeypatch):
    _freeze_ist(monkeypatch, date(2026, 12, 4))
    assert svc.year_max(date(2026, 12, 4)) == 2027
    assert _dry_errors({"year": "2027"})["ok"] is True
    rep = _dry_errors({"year": "2028"})
    assert rep["ok"] is False
    assert "year: must be between 2015 and 2027" in " | ".join(rep["rows"][0]["errors"])


def test_ist_today_reads_asia_kolkata_not_utc(monkeypatch):
    # 31 Dec 2026 20:00 UTC is already 1 Jan 2027 01:30 in Asia/Kolkata.
    class _FrozenDT(svc.datetime):
        @classmethod
        def now(cls, tz=None):
            return svc.datetime(2026, 12, 31, 20, 0, tzinfo=svc.timezone.utc).astimezone(tz)
    monkeypatch.setattr(svc, "datetime", _FrozenDT)
    assert svc.ist_today() == date(2027, 1, 1)
    assert svc.year_max() == 2028


def test_next_year_is_accepted_today(monkeypatch):
    _freeze_ist(monkeypatch, date(2026, 12, 4))
    assert _dry_errors({"year": "2027"})["ok"] is True


def test_current_year_plus_two_is_rejected(monkeypatch):
    _freeze_ist(monkeypatch, date(2026, 12, 4))
    rep = _dry_errors({"year": "2028"})
    assert rep["ok"] is False
    assert "year: must be between 2015 and 2027" in " | ".join(rep["rows"][0]["errors"])


def test_real_clock_accepts_next_year_and_rejects_the_one_after():
    nxt = svc.ist_today().year + 1
    assert _dry_errors({"year": str(nxt)})["ok"] is True
    assert _dry_errors({"year": str(nxt + 1)})["ok"] is False


def test_frozen_at_2027_01_01_accepts_2028(monkeypatch):
    _freeze_ist(monkeypatch, date(2027, 1, 1))
    assert _dry_errors({"year": "2028"})["ok"] is True
    rep = _dry_errors({"year": "2029"})
    assert "year: must be between 2015 and 2028" in " | ".join(rep["rows"][0]["errors"])


def test_pinned_today_drives_the_bound():
    sb = _SB(_world())
    plan = svc.build_plan(sb, ADMIN, _csv({"year": "2028"}), reviewer="R. Reviewer",
                          mode="commit", today=date(2027, 1, 1))
    assert plan["rows"][0]["errors"] == []


def test_dry_run_reports_every_failure_on_a_row_and_writes_nothing():
    sb = _SB(_world())
    r = _post(_client(sb), _csv({"year": "1999", "status": "bogus", "source_url": ""}))
    errors = r.json()["rows"][0]["errors"]
    assert len(errors) >= 3
    assert sb.db["exam_cycles"] == [] and sb.db["admin_audit_logs"] == [] and sb.rpc_calls == []


@pytest.mark.parametrize("over", [
    {"notification_date": ""},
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


def test_same_cycle_name_under_different_exams_is_fine():
    rep = _dry_errors({}, {"exam_slug": "upsc-cse", "source_url": "https://upsc.gov.in/n.pdf"})
    assert rep["ok"] is True


# ── planner-activation uniqueness (file + DB combined) ──────────────────────


def test_two_enabled_rows_in_file_for_one_exam_fail():
    rep = _dry_errors({"planner_activation_enabled": "true"},
                      {"cycle_name": "SSC CGL 2026", "year": "2026",
                       "planner_activation_enabled": "true"})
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
    assert _dry_errors({})["cycles"][0]["action"] == "create"


def test_empty_cycle_id_matches_on_exam_and_cycle_name():
    rep = _dry_errors({"notification_date": "2025-06-01"}, cycles=(_cycle(),))
    row = rep["cycles"][0]
    assert row["action"] == "update" and row["cycle_id"] == C1
    assert row["diffs"] == {"notification_date": {"from": "2025-06-09", "to": "2025-06-01"},
                            "reviewer_status": {"from": "verified", "to": "reviewed"}}


def test_cycle_id_updates_that_cycle_and_can_rename_it():
    rep = _dry_errors({"cycle_id": C1, "cycle_name": "CGL 2025"}, cycles=(_cycle(),))
    assert rep["cycles"][0]["action"] == "update"
    assert rep["cycles"][0]["diffs"]["cycle_name"] == {"from": "SSC CGL 2025", "to": "CGL 2025"}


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


# ── A1: authorship is the caller; author_id is gone ─────────────────────────


def test_author_id_is_rejected_and_absent_from_schema():
    sb = _SB(_world())
    client = _client(sb)
    r = client.post(URL, params={"mode": "commit", "reviewer": "R", "author_id": ADMIN_B["id"]},
                    content=_csv({}), headers={"content-type": "text/csv"})
    assert r.status_code == 422 and "author_id is not supported" in r.json()["detail"]
    assert sb.db["exam_cycles"] == []
    route = next(x for x in bulk_api.router.routes if x.path.endswith("/exam-cycles/bulk-import"))
    assert "author_id" not in {p.name for p in route.dependant.query_params}
    import inspect
    assert "author_id" not in inspect.signature(svc.build_plan).parameters
    assert "author" not in _cli_source().replace("authored", "")


def test_create_stamps_caller_as_created_by():
    sb = _SB(_world())
    assert _post(_client(sb), _csv({}), mode="commit").status_code == 200
    assert sb.db["exam_cycles"][0]["created_by"] == ACTOR_ID


def test_existing_non_null_created_by_is_never_touched():
    for creator in ("someone-else", ACTOR_ID, AUTHOR):
        sb = _SB(_world(_cycle(reviewer_status="draft", reviewed_by=None, reviewed_at=None,
                               created_by=creator)))
        r = _post(_client(sb), _csv({"notification_date": "2025-06-01"}), mode="commit")
        assert r.status_code == 200, r.text
        assert sb.db["exam_cycles"][0]["created_by"] == creator
        assert svc.AUTHOR_STAMP_NOTE not in " ".join(r.json()["cycles"][0]["notes"])
        (audit,) = [a for a in sb.db["admin_audit_logs"] if a["action"] == svc.AUDIT_ACTION]
        assert audit["new_value"]["author_stamped"] is False


# ── C7: a material edit of an authorless cycle stamps the caller ────────────


@pytest.mark.parametrize("state", ["verified", "reviewed", "draft"])
def test_material_edit_of_authorless_cycle_stamps_caller_and_lands_reviewed(state):
    sb = _SB(_world(_cycle(created_by=None, reviewer_status=state)))
    body = _csv({"notification_date": "2025-06-01"})
    dry = _post(_client(sb), body).json()
    assert dry["ok"] is True and dry["cycles"][0]["action"] == "update"
    assert "no author on record; you become the author of this edit" in dry["cycles"][0]["notes"]
    assert sb.db["exam_cycles"][0]["created_by"] is None  # dry-run writes nothing

    r = _post(_client(sb), body, mode="commit")
    assert r.status_code == 200, r.text
    (row,) = sb.db["exam_cycles"]
    assert row["created_by"] == ACTOR_ID and row["reviewer_status"] == "reviewed"
    assert row["notification_date"] == "2025-06-01"
    assert not any(p["p_target_status"] == "verified" for p in sb.rpc_calls)
    assert sb.direct_review_writes == 0
    (audit,) = [a for a in sb.db["admin_audit_logs"] if a["action"] == svc.AUDIT_ACTION]
    assert audit["new_value"]["author_stamped"] is True
    assert audit["new_value"]["previous"]["created_by"] is None


def test_non_material_edit_of_authorless_cycle_does_not_stamp():
    sb = _SB(_world(_cycle(created_by=None)))
    r = _post(_client(sb), _csv({"status": "closed"}), mode="commit")
    assert r.status_code == 200, r.text
    (row,) = sb.db["exam_cycles"]
    assert row["created_by"] is None and row["reviewer_status"] == "verified"
    assert r.json()["cycles"][0]["notes"] == []


def test_stamped_caller_cannot_verify_but_a_second_admin_can():
    sb = _SB(_world(_cycle(created_by=None)))
    body = _csv({"notification_date": "2025-06-01"})
    assert _post(_client(sb), body, mode="commit").status_code == 200
    sb.rpc_calls.clear()
    own = _post(_client(sb), body, mode="verify")
    assert own.status_code == 422
    assert "you authored this cycle" in own.json()["detail"]["report"]["rows"][0]["errors"][0]
    assert sb.rpc_calls == [] and sb.db["exam_cycles"][0]["reviewer_status"] == "reviewed"
    assert _post(_client(sb, user=ADMIN_B), body, mode="verify").status_code == 200
    (row,) = sb.db["exam_cycles"]
    assert row["reviewer_status"] == "verified" and row["created_by"] == ACTOR_ID


@pytest.mark.parametrize("state, fail", [("verified", "rpc"), ("draft", "audit"), ("reviewed", "audit")])
def test_rollback_returns_a_stamped_cycle_to_no_author(state, fail):
    sb = _SB(_world(_cycle(created_by=None, reviewer_status=state)))
    if fail == "rpc":
        sb.fail_rpc_at = 2  # stamped, demoted, written; the promotion fails
    else:
        sb.fail_audit = True
    r = _post(_client(sb), _csv({"notification_date": "2025-06-01"}), mode="commit")
    assert r.status_code == 500 and r.json()["detail"]["rolled_back"] is True
    (row,) = sb.db["exam_cycles"]
    assert row["created_by"] is None and row["notification_date"] == "2025-06-09"
    assert row["reviewer_status"] == ("reviewed" if state == "verified" else state)
    assert sb.direct_review_writes == 0


def test_rollback_never_clears_an_author_it_did_not_stamp():
    sb = _SB(_world(_cycle()))
    sb.fail_rpc_at = 2
    assert _post(_client(sb), _csv({"notification_date": "2025-06-01"}), mode="commit").status_code == 500
    assert sb.db["exam_cycles"][0]["created_by"] == AUTHOR


# ── A2: commit lands `reviewed` at most ─────────────────────────────────────


def test_commit_creates_reviewed_with_metadata_and_audit_fields():
    sb = _SB(_world())
    body = _csv({"session": "II", "source_note": "Notice 12/2025"})
    r = _post(_client(sb), body, mode="commit")
    assert r.status_code == 200, r.text
    rep = r.json()
    assert rep["committed"] is True and rep["totals"]["cycle_create"] == 1
    (row,) = sb.db["exam_cycles"]
    assert row["reviewer_status"] == "reviewed" and row["reviewed_by"] == ACTOR_ID
    assert row["exam_id"] == SSC and row["year"] == 2025
    assert row["metadata"] == {"session": "II", "source_note": "Notice 12/2025"}
    assert rep["cycles"][0]["cycle_id"] == row["id"]
    assert rep["cycles"][0]["diffs"]["reviewer_status"] == {"from": None, "to": "reviewed"}
    assert [(p["p_expected_status"], p["p_target_status"]) for p in sb.rpc_calls] == [
        ("draft", "reviewed")]
    assert sb.rpc_calls[0]["p_reason"] == "CYC-1 bulk import; CSV reviewed by R. Reviewer"
    # A5: mode, caller id and file sha256 on the import audit row.
    (audit,) = [a for a in sb.db["admin_audit_logs"] if a["action"] == svc.AUDIT_ACTION]
    assert audit["entity_id"] == row["id"] and audit["actor_id"] == ACTOR_ID
    nv = audit["new_value"]
    assert nv["mode"] == "commit" and nv["caller_id"] == ACTOR_ID
    assert nv["file_sha256"] == hashlib.sha256(body).hexdigest() == rep["file_sha256"]
    assert nv["reviewer"] == "R. Reviewer" and nv["row_nums"] == [2]


def test_commit_never_calls_verified_for_any_starting_state():
    for state in ("draft", "reviewed", "verified"):
        sb = _SB(_world(_cycle(reviewer_status=state)))
        r = _post(_client(sb), _csv({"notification_date": "2025-06-01"}), mode="commit")
        assert r.status_code == 200, r.text
        assert sb.db["exam_cycles"][0]["reviewer_status"] == "reviewed"
        assert sb.db["exam_cycles"][0]["notification_date"] == "2025-06-01"
        assert not any(p["p_target_status"] == "verified" for p in sb.rpc_calls)


def test_material_edit_of_verified_cycle_demotes_edits_and_lands_reviewed():
    sb = _SB(_world(_cycle()))
    r = _post(_client(sb), _csv({"notification_date": "2025-06-01", "status": "closed"}), mode="commit")
    assert r.status_code == 200, r.text
    assert [(p["p_expected_status"], p["p_target_status"]) for p in sb.rpc_calls] == [
        ("verified", "draft"), ("draft", "reviewed")]
    row = r.json()["cycles"][0]
    assert row["diffs"]["reviewer_status"] == {"from": "verified", "to": "reviewed"}
    assert "hides it from aspirants" in row["notes"][0]
    (audit,) = [a for a in sb.db["admin_audit_logs"] if a["action"] == svc.AUDIT_ACTION]
    assert audit["new_value"]["previous"]["notification_date"] == "2025-06-09"


def test_non_material_edit_of_verified_cycle_keeps_it_verified():
    sb = _SB(_world(_cycle()))
    assert _post(_client(sb), _csv({"status": "closed"}), mode="commit").status_code == 200
    assert sb.rpc_calls == []
    assert sb.db["exam_cycles"][0]["status"] == "closed"
    assert sb.db["exam_cycles"][0]["reviewer_status"] == "verified"


def test_unchanged_draft_cycle_is_promoted_to_reviewed():
    sb = _SB(_world(_cycle(reviewer_status="draft", reviewed_by=None, reviewed_at=None)))
    r = _post(_client(sb), _csv({}), mode="commit")
    assert r.json()["cycles"][0]["diffs"] == {"reviewer_status": {"from": "draft", "to": "reviewed"}}
    assert sb.db["exam_cycles"][0]["reviewer_status"] == "reviewed"


def test_one_audit_row_per_cycle_across_many_rows():
    sb = _SB(_world())
    body = _csv({}, {"cycle_name": "SSC CGL 2026", "year": "2026", "notification_date": ""},
                {"exam_slug": "upsc-cse", "source_url": "https://upsc.gov.in/n.pdf"})
    assert _post(_client(sb), body, mode="commit").status_code == 200
    imports = [a for a in sb.db["admin_audit_logs"] if a["action"] == svc.AUDIT_ACTION]
    assert sorted(a["entity_id"] for a in imports) == sorted(c["id"] for c in sb.db["exam_cycles"])


def test_rerun_of_same_file_is_all_skip_and_writes_nothing():
    sb = _SB(_world())
    client = _client(sb)
    body = _csv({"session": "I", "source_note": "n"},
                {"cycle_name": "SSC CGL 2026", "year": "2026", "notification_date": "",
                 "planner_activation_enabled": "true"})
    assert _post(client, body, mode="commit").status_code == 200
    snapshot = [dict(c) for c in sb.db["exam_cycles"]]
    audits, rpcs = len(sb.db["admin_audit_logs"]), len(sb.rpc_calls)
    r = _post(client, body, mode="commit")
    assert r.status_code == 200, r.text
    assert r.json()["totals"] == {
        "rows": 2, "error": 0, "cycle_create": 0, "cycle_update": 0, "cycle_skip": 2,
        "cycle_error": 0, "phase_create": 0, "phase_update": 0, "phase_skip": 0}
    assert all("awaiting verify" in c["notes"][0] for c in r.json()["cycles"])
    assert sb.db["exam_cycles"] == snapshot
    assert len(sb.db["admin_audit_logs"]) == audits and len(sb.rpc_calls) == rpcs


def test_commit_refuses_whole_file_on_one_bad_row():
    sb = _SB(_world(_cycle()))
    before = [dict(c) for c in sb.db["exam_cycles"]]
    r = _post(_client(sb), _csv({"notification_date": "2025-06-01"},
                                {"cycle_name": "SSC CGL 2026", "year": "2031"}), mode="commit")
    assert r.status_code == 422
    report = r.json()["detail"]["report"]
    assert report["committed"] is False
    assert [x["action"] for x in report["cycles"]] == ["update", "error"]
    assert [x["action"] for x in report["rows"]] == ["cycle", "error"]
    assert sb.db["exam_cycles"] == before
    assert sb.db["admin_audit_logs"] == [] and sb.rpc_calls == []


# ── A3: verify mode — a second admin ────────────────────────────────────────

_TWO = ({}, {"cycle_name": "SSC CGL 2026", "year": "2026", "notification_date": "",
             "source_note": "Calendar"})


def _committed(*rows):
    sb = _SB(_world())
    assert _post(_client(sb), _csv(*rows), mode="commit").status_code == 200
    sb.rpc_calls.clear()
    return sb


def test_verify_happy_path_by_a_different_admin():
    sb = _committed(*_TWO)
    body = _csv(*_TWO)
    dry = _post(_client(sb, user=ADMIN_B), body, mode="verify_dry_run")
    assert dry.status_code == 200 and dry.json()["ok"] is True
    assert dry.json()["totals"] == {
        "rows": 2, "error": 0, "cycle_verify": 2, "cycle_skip": 0, "cycle_error": 0}
    assert sb.rpc_calls == [] and all(c["reviewer_status"] == "reviewed" for c in sb.db["exam_cycles"])

    r = _post(_client(sb, user=ADMIN_B), body, mode="verify", reviewer="B. Admin")
    assert r.status_code == 200, r.text
    assert r.json()["committed"] is True and r.json()["mode"] == "verify"
    for c in sb.db["exam_cycles"]:
        assert c["reviewer_status"] == "verified"
        assert c["reviewed_by"] == ADMIN_B["id"] and c["created_by"] == ACTOR_ID
    assert [(p["p_expected_status"], p["p_target_status"], p["p_actor_id"]) for p in sb.rpc_calls] == [
        ("reviewed", "verified", ADMIN_B["id"])] * 2
    assert sb.rpc_calls[0]["p_reason"] == "CYC-1 bulk verify; CSV reviewed by B. Admin"
    audits = [a for a in sb.db["admin_audit_logs"]
              if a["action"] == svc.AUDIT_ACTION and a["new_value"]["mode"] == "verify"]
    assert len(audits) == 2
    assert {a["new_value"]["caller_id"] for a in audits} == {ADMIN_B["id"]}
    assert {a["new_value"]["file_sha256"] for a in audits} == {hashlib.sha256(body).hexdigest()}

    again = _post(_client(sb, user=ADMIN_B), body, mode="verify")
    assert again.json()["totals"] == {
        "rows": 2, "error": 0, "cycle_verify": 0, "cycle_skip": 2, "cycle_error": 0}


def test_verify_writes_no_cycle_fields():
    sb = _committed({})
    before = {k: v for k, v in sb.db["exam_cycles"][0].items()
              if k not in ("reviewer_status", "reviewed_by", "reviewed_at")}
    updates = []
    orig = _TriggerQuery.update
    _TriggerQuery.update = lambda self, patch: (updates.append((self.name, patch)), orig(self, patch))[1]
    try:
        assert _post(_client(sb, user=ADMIN_B), _csv({}), mode="verify").status_code == 200
    finally:
        _TriggerQuery.update = orig
    assert not [u for u in updates if u[0] == "exam_cycles"]
    after = {k: v for k, v in sb.db["exam_cycles"][0].items()
             if k not in ("reviewer_status", "reviewed_by", "reviewed_at")}
    assert after == before


def test_verify_by_the_same_admin_is_a_row_error():
    sb = _committed({})
    for mode in ("verify_dry_run", "verify"):
        r = _post(_client(sb), _csv({}), mode=mode)
        rep = r.json() if mode == "verify_dry_run" else r.json()["detail"]["report"]
        assert "you authored this cycle" in rep["rows"][0]["errors"][0]
    assert sb.rpc_calls == [] and sb.db["exam_cycles"][0]["reviewer_status"] == "reviewed"


def test_verify_null_created_by_is_a_row_error():
    sb = _SB(_world(_cycle(reviewer_status="reviewed", created_by=None)))
    r = _post(_client(sb, user=ADMIN_B), _csv({}), mode="verify_dry_run")
    assert "no author (created_by)" in r.json()["rows"][0]["errors"][0]
    assert _post(_client(sb, user=ADMIN_B), _csv({}), mode="verify").status_code == 422
    assert sb.rpc_calls == []


def test_verify_stored_value_mismatch_names_each_field():
    sb = _committed({"source_note": "as imported"})
    r = _post(_client(sb, user=ADMIN_B),
              _csv({"notification_date": "2025-06-01", "source_note": "edited"}),
              mode="verify_dry_run")
    assert sorted(r.json()["rows"][0]["errors"]) == [
        "stored value differs from file: metadata.source_note",
        "stored value differs from file: notification_date",
    ]


@pytest.mark.parametrize("state, fragment", [
    ("draft", "is 'draft', not 'reviewed'"),
])
def test_verify_requires_reviewed(state, fragment):
    sb = _SB(_world(_cycle(reviewer_status=state, created_by=ACTOR_ID)))
    r = _post(_client(sb, user=ADMIN_B), _csv({}), mode="verify_dry_run")
    assert fragment in r.json()["rows"][0]["errors"][0]


def test_verify_of_missing_cycle_is_a_row_error():
    r = _post(_client(_SB(_world()), user=ADMIN_B), _csv({}), mode="verify_dry_run")
    assert "does not exist; run commit mode first" in r.json()["rows"][0]["errors"][0]


def test_verify_one_bad_row_means_zero_promotions():
    sb = _committed(*_TWO)
    bad = (_TWO[0], {**_TWO[1], "source_note": "tampered"})
    r = _post(_client(sb, user=ADMIN_B), _csv(*bad), mode="verify")
    assert r.status_code == 422
    assert [x["action"] for x in r.json()["detail"]["report"]["cycles"]] == ["verify", "error"]
    assert sb.rpc_calls == []
    assert all(c["reviewer_status"] == "reviewed" for c in sb.db["exam_cycles"])
    assert not any(a["new_value"].get("mode") == "verify" for a in sb.db["admin_audit_logs"])


def test_verify_failure_rolls_promotions_back_to_reviewed():
    sb = _committed(*_TWO)
    sb.fail_rpc_at = 2  # second promotion fails
    r = _post(_client(sb, user=ADMIN_B), _csv(*_TWO), mode="verify")
    assert r.status_code == 500
    detail = r.json()["detail"]
    assert detail["rolled_back"] is True and detail["needs_reverify"] == []
    assert all(c["reviewer_status"] == "reviewed" for c in sb.db["exam_cycles"])
    assert [(p["p_expected_status"], p["p_target_status"]) for p in sb.rpc_calls] == [
        ("reviewed", "verified"), ("reviewed", "verified"), ("verified", "reviewed")]
    assert sb.direct_review_writes == 0


# ── A4: rollback goes through the RPC, never past reviewed ──────────────────


def test_failed_commit_leaves_previously_verified_cycle_reviewed_and_listed():
    verified = _cycle()
    sb = _SB(_world(verified))
    # Row 1 edits the verified cycle: demote (1) + promote (2). Row 2's create
    # then fails at its promotion (3).
    sb.fail_rpc_at = 3
    body = _csv({"notification_date": "2025-06-01"},
                {"cycle_name": "SSC CGL 2026", "year": "2026", "notification_date": ""})
    r = _post(_client(sb), body, mode="commit")
    assert r.status_code == 500
    detail = r.json()["detail"]
    assert detail["rolled_back"] is True and detail["rollback_errors"] == []
    assert "line 3" in detail["message"]
    assert detail["needs_reverify"] == [
        {"cycle_id": C1, "exam_slug": "ssc-cgl", "year": 2025, "cycle_name": "SSC CGL 2025"}]
    (row,) = sb.db["exam_cycles"]  # the created row is gone
    assert row["id"] == C1 and row["reviewer_status"] == "reviewed"
    for f in ("notification_date", "exam_start", "exam_end", "application_start", "status", "source_url", "metadata", "year", "cycle_name", "created_by"):
        assert row[f] == verified[f]
    # Every status move went through the RPC; nothing wrote review state directly.
    assert sb.direct_review_writes == 0
    assert not any(p["p_target_status"] == "verified" for p in sb.rpc_calls)
    (rollback,) = [a for a in sb.db["admin_audit_logs"] if a["action"] == svc.AUDIT_ROLLBACK_ACTION]
    nv = rollback["new_value"]
    assert nv["failed_row_num"] == 3 and nv["mode"] == "commit" and nv["caller_id"] == ACTOR_ID
    assert nv["needs_reverify"] == detail["needs_reverify"]
    assert nv["file_sha256"] == hashlib.sha256(body).hexdigest()


def test_failure_after_demotion_before_promotion_also_ends_reviewed():
    sb = _SB(_world(_cycle()))
    sb.fail_rpc_at = 2  # demoted to draft, fields written, promotion fails
    r = _post(_client(sb), _csv({"notification_date": "2025-06-01"}), mode="commit")
    assert r.status_code == 500
    assert [x["cycle_id"] for x in r.json()["detail"]["needs_reverify"]] == [C1]
    (row,) = sb.db["exam_cycles"]
    assert row["reviewer_status"] == "reviewed" and row["notification_date"] == "2025-06-09"
    assert sb.direct_review_writes == 0


def test_rollback_restores_draft_and_reviewed_rows_to_their_prior_state():
    for prior in ("draft", "reviewed"):
        sb = _SB(_world(_cycle(reviewer_status=prior)))
        sb.fail_audit = True
        r = _post(_client(sb), _csv({"notification_date": "2025-06-01"}), mode="commit")
        assert r.status_code == 500 and r.json()["detail"]["needs_reverify"] == []
        (row,) = sb.db["exam_cycles"]
        assert row["reviewer_status"] == prior and row["notification_date"] == "2025-06-09"
        assert sb.direct_review_writes == 0


def test_rollback_of_non_material_edit_keeps_verified_and_lists_nothing():
    sb = _SB(_world(_cycle()))
    sb.fail_audit = True
    r = _post(_client(sb), _csv({"status": "closed"}), mode="commit")
    assert r.status_code == 500 and r.json()["detail"]["needs_reverify"] == []
    (row,) = sb.db["exam_cycles"]
    assert row["reviewer_status"] == "verified" and row["status"] == "completed"
    assert sb.rpc_calls == [] and sb.direct_review_writes == 0


def test_audit_failure_rolls_a_created_row_back():
    sb = _SB(_world())
    sb.fail_audit = True
    r = _post(_client(sb), _csv({}), mode="commit")
    assert r.status_code == 500 and r.json()["detail"]["rolled_back"] is True
    assert sb.db["exam_cycles"] == []


def test_emulator_rejects_direct_review_state_and_material_writes():
    """The tripwire the A4 tests rely on actually fires."""
    sb = _SB(_world(_cycle()))
    for patch in ({"reviewer_status": "verified"}, {"reviewer_status": "draft"},
                  {"reviewed_by": "x"}, {"exam_end": "2025-10-01"}):
        with pytest.raises(Exception):
            sb.table("exam_cycles").update(patch).eq("id", C1).execute()
    with pytest.raises(Exception):
        sb.table("exam_cycles").insert({"exam_id": SSC, "reviewer_status": "verified"}).execute()
    sb.table("exam_cycles").update({"status": "closed"}).eq("id", C1).execute()  # non-material: ok


def test_no_exam_cycles_write_payload_mentions_review_state():
    src = pathlib.Path(svc.__file__).read_text(encoding="utf-8")
    assert '"reviewer_status": ' not in src.split("def _rollback", 1)[1].split("def _fail", 1)[0]
    assert "reviewed_by" not in src.split("_SNAPSHOT_FIELDS = (", 1)[1].split(")", 1)[0]


# ── request contract + auth ─────────────────────────────────────────────────


def test_reviewer_is_required():
    r = _client(_SB(_world())).post(URL, params={"mode": "dry_run"}, content=_csv({}))
    assert r.status_code == 422


def test_mode_must_be_one_of_the_four():
    r = _client(_SB(_world())).post(URL, params={"mode": "apply", "reviewer": "x"}, content=_csv({}))
    assert r.status_code == 422


@pytest.mark.parametrize("user", [
    {"id": "u", "email": "u@x", "role": "user", "permissions": []},
    {"id": "c", "email": "c@x", "role": "admin", "permissions": [cms_api.PERM_CMS]},
    {"id": "r", "email": "r@x", "role": "admin", "permissions": [cms_api.PERM_REVIEW]},
    {"id": "a", "is_anonymous": True, "role": "user", "permissions": []},
])
def test_non_admin_or_partial_permission_is_403(user):
    sb = _SB(_world())
    for mode in ("dry_run", "commit", "verify_dry_run", "verify"):
        assert _post(_client(sb, user=user), _csv({}), mode=mode).status_code == 403
    assert sb.db["exam_cycles"] == []


def test_super_admin_is_allowed():
    su = {"id": ACTOR_ID, "email": "s@x", "role": "super_admin", "permissions": []}
    assert _post(_client(_SB(_world()), user=su), _csv({})).status_code == 200


def test_router_is_registered_on_the_app():
    import server  # noqa: PLC0415

    paths = {r.path for r in server.app.routes}
    assert "/api/admin/exam-intelligence-cms/exam-cycles/bulk-import" in paths


# ── CLI (A6) ────────────────────────────────────────────────────────────────

_CLI_PATH = pathlib.Path(__file__).resolve().parents[4] / "scripts/cycles_bulk_import.py"


def _cli_source():
    return _CLI_PATH.read_text(encoding="utf-8")


def _cli():
    spec = importlib.util.spec_from_file_location("cycles_bulk_import", _CLI_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _wire_cli(cli, monkeypatch, sb, users):
    """Route the CLI's HTTP call into the test app; the bearer token picks the admin."""
    calls = []

    def fake_post(url, token, content, timeout=0):
        calls.append(url)
        path, _, query = url.partition("?")
        r = _client(sb, user=users[token]).post(
            path.replace("http://api.test", "") + "?" + query, content=content)
        return r.status_code, r.json()

    monkeypatch.setattr(cli, "post_csv", fake_post)
    monkeypatch.setenv("CCP_API_BASE", "http://api.test/")
    return calls


def test_cli_full_two_admin_flow(tmp_path, monkeypatch, capsys):
    cli = _cli()
    sb = _SB(_world())
    calls = _wire_cli(cli, monkeypatch, sb, {"tokA": ADMIN, "tokB": ADMIN_B})
    f = tmp_path / "c.csv"
    f.write_bytes(_csv({}, {"cycle_name": "Bad", "year": "1999"}))

    monkeypatch.setenv("CCP_ADMIN_JWT", "tokA")
    assert cli.main([str(f), "--reviewer", "A. Admin"]) == 1          # default = dry-run
    out = capsys.readouterr().out
    assert "mode=dry_run" in out and "cycle_create=1" in out and "error=1" in out and "ERROR year" in out
    assert "mode=dry_run" in calls[0] and "reviewer=A.+Admin" in calls[0] and "author" not in calls[0]

    assert cli.main([str(f), "--reviewer", "A", "--mode", "commit"]) == 1   # refused
    captured = capsys.readouterr()
    assert "committed=False" in captured.out and "commit refused" in captured.err

    f.write_bytes(_csv({}))
    assert cli.main([str(f), "--reviewer", "A", "--mode", "commit"]) == 0
    out = capsys.readouterr().out
    assert "committed=True" in out and "second admin must run --mode verify" in out

    assert cli.main([str(f), "--reviewer", "A", "--mode", "verify-dry-run"]) == 1  # same admin
    assert "you authored this cycle" in capsys.readouterr().out

    monkeypatch.setenv("CCP_ADMIN_JWT", "tokB")
    assert cli.main([str(f), "--reviewer", "B", "--mode", "verify-dry-run"]) == 0
    assert "cycle_verify=1" in capsys.readouterr().out
    assert cli.main([str(f), "--reviewer", "B", "--mode", "verify"]) == 0
    assert "mode=verify committed=True" in capsys.readouterr().out
    assert sb.db["exam_cycles"][0]["reviewer_status"] == "verified"


def test_cli_prints_needs_reverify_list_on_rollback(tmp_path, monkeypatch, capsys):
    cli = _cli()
    sb = _SB(_world(_cycle()))
    sb.fail_rpc_at = 2
    _wire_cli(cli, monkeypatch, sb, {"tokA": ADMIN})
    monkeypatch.setenv("CCP_ADMIN_JWT", "tokA")
    f = tmp_path / "c.csv"
    f.write_bytes(_csv({"notification_date": "2025-06-01"}))
    assert cli.main([str(f), "--reviewer", "A", "--mode", "commit"]) == 1
    err = capsys.readouterr().err
    assert "NEEDS RE-VERIFY (1)" in err and f"{C1}  ssc-cgl  2025  SSC CGL 2025" in err


def test_cli_rejects_removed_flags_and_requires_env(tmp_path, monkeypatch):
    cli = _cli()
    f = tmp_path / "c.csv"
    f.write_bytes(_csv({}))
    for removed in (["--commit"], ["--author-id", "x"]):
        with pytest.raises(SystemExit):
            cli.main([str(f), "--reviewer", "R", *removed])
    monkeypatch.delenv("CCP_API_BASE", raising=False)
    monkeypatch.delenv("CCP_ADMIN_JWT", raising=False)
    assert cli.main([str(f), "--reviewer", "R"]) == 2


# ════════════════════════════════════════════════════════════════════════════
# CYC-2 — phase rows, derived cycle dates
# ════════════════════════════════════════════════════════════════════════════


PFRDA = "12121212-1212-4212-8212-121212121212"
ORG_PFRDA = "dddddddd-dddd-4ddd-8ddd-dddddddddddd"
SRC = "a0a0a0a0-0000-4000-8000-0000000000a0"   # verified PFRDA 2024 — the structure source
OLD = "a0a0a0a0-0000-4000-8000-0000000000a1"   # verified PFRDA 2022 — older structure
DRAFT = "a0a0a0a0-0000-4000-8000-0000000000a2"  # draft PFRDA 2025 — never a source
P26 = "a0a0a0a0-0000-4000-8000-0000000000a3"   # PFRDA 2026 with its own phases
TODAY = date(2026, 12, 3)
_PFRDA_URL = "https://pfrda.org.in/advt.pdf"


def _phase(pid, cycle_id, name, order, exam_id=PFRDA, **over):
    row = {"id": pid, "exam_id": exam_id, "exam_cycle_id": cycle_id, "phase_name": name,
           "phase_slug": name.lower().replace(" ", "-"), "phase_order": order,
           "phase_kind": "objective_written", "mode": "online", "duration_mins": 120,
           "total_questions": 100, "total_marks": 200, "negative_marking": "0.25",
           "status": "completed", "metadata": {"phase_window": "old text"},
           "phase_start": None, "phase_end": None, "updated_at": "2024-01-01T00:00:00+00:00"}
    row.update(over)
    return row


def _pcycle(cid, year, **over):
    base = {"exam_id": PFRDA, "year": year, "cycle_name": f"PFRDA Grade A {year}",
            "notification_date": f"{year}-06-23", "exam_start": f"{year}-09-06",
            "exam_end": f"{year}-10-06", "source_url": _PFRDA_URL}
    return _cycle(cid, **{**base, **over})


def _pworld(*extra_cycles, phases=()):
    """PFRDA: verified 2024 (Phase I/II + a PYQ Archive phase), verified 2022 (an
    older structure), draft 2025 (newest, unverified), exam-level phases (one of
    them a stale Phase I, one cancelled)."""
    w = _world(_pcycle(SRC, 2024), _pcycle(OLD, 2022),
               _pcycle(DRAFT, 2025, reviewer_status="draft"), *extra_cycles)
    w["exams"].append({"id": PFRDA, "slug": "pfrda-grade-a", "name": "PFRDA Grade A",
                       "is_active": True, "conducting_organization_id": ORG_PFRDA})
    w["organizations"].append(
        {"id": ORG_PFRDA, "name": "Pension Fund Regulatory and Development Authority"})
    w["exam_phases"] = [
        _phase("src-1", SRC, "Phase I", 1, phase_start="2024-09-06", phase_end="2024-09-06"),
        _phase("src-2", SRC, "Phase II", 2, phase_kind="mixed_written", duration_mins=180,
               phase_start="2024-10-06", phase_end="2024-10-06"),
        _phase("src-arch", SRC, "PYQ Archive Phase I", 9),
        _phase("old-1", OLD, "Written Test", 1),
        _phase("draft-1", DRAFT, "Draft Only Phase", 1),
        _phase("tmpl-1", None, "Template Phase", 1),
        _phase("tmpl-p1", None, "Phase I", 1, duration_mins=45, phase_slug="phase-i"),
        _phase("tmpl-x", None, "Scrapped Phase", 5, status="cancelled"),
        _phase("old-x", OLD, "Skill Test", 3, status="cancelled"),
        *[dict(p) for p in phases],
    ]
    return w


_PBASE = {
    "exam_slug": "pfrda-grade-a", "cycle_id": "", "year": "2026", "session": "",
    "cycle_name": "PFRDA Grade A 2026", "status": "expected", "notification_date": "2026-06-23",
    "phase_name": "", "phase_start": "", "phase_end": "",
    "source_url": _PFRDA_URL, "source_note": "", "planner_activation_enabled": "false",
}
_P1 = {"phase_name": "Phase I", "phase_start": "2027-01-10", "phase_end": "2027-01-10"}
_P2 = {"phase_name": "Phase II", "phase_start": "2027-02-14", "phase_end": "2027-02-15"}


def _pcsv(*rows):
    return _csv(*rows, base=_PBASE)


def _plan(sb, body, mode="commit", actor=ADMIN, today=TODAY):
    return svc.build_plan(sb, actor, body, reviewer="R. Reviewer", mode=mode, today=today)


def _pcommit(sb, body, actor=ADMIN, today=TODAY):
    plan = _plan(sb, body, actor=actor, today=today)
    assert plan["ok"], [r["errors"] for r in plan["rows"]]
    return svc.apply_plan(sb, actor, plan)


def _phases_of(sb, cycle_id):
    return sorted((p for p in sb.db["exam_phases"] if p["exam_cycle_id"] == cycle_id),
                  key=lambda p: p["phase_order"])


def _existing_2026(**over):
    """A verified PFRDA 2026 cycle that already has its two phases."""
    cyc = _pcycle(P26, 2026, exam_start="2027-01-10", exam_end="2027-02-15", status="expected", **over)
    phases = (
        _phase("p26-1", P26, "Phase I", 1, status="expected",
               phase_start="2027-01-10", phase_end="2027-01-10"),
        _phase("p26-2", P26, "Phase II", 2, status="expected",
               phase_start="2027-02-14", phase_end="2027-02-15"),
    )
    return cyc, phases


# ── C1: grouping ────────────────────────────────────────────────────────────


def test_phase_rows_group_into_one_cycle():
    plan = _plan(_SB(_pworld()), _pcsv(_P1, _P2))
    assert plan["ok"] and len(plan["cycles"]) == 1
    cyc = plan["cycles"][0]
    assert cyc["action"] == "create" and cyc["row_nums"] == [2, 3]
    assert plan["totals"]["rows"] == 2 and plan["totals"]["cycle_create"] == 1
    assert plan["totals"]["phase_create"] == 2


@pytest.mark.parametrize("over, column", [
    ({"year": "2025"}, "year"),
    ({"status": "open"}, "status"),
    ({"notification_date": "2026-06-24"}, "notification_date"),
    ({"source_url": "https://pfrda.org.in/other.pdf"}, "source_url"),
    ({"source_note": "x"}, "source_note"),
    ({"session": "I"}, "session"),
    ({"planner_activation_enabled": "true"}, "planner_activation_enabled"),
    ({"cycle_id": C2}, "cycle_id"),
    ({"cycle_name": "pfrda grade a 2026"}, "cycle_name"),
])
def test_inconsistent_cycle_columns_within_a_group_are_a_row_error(over, column):
    plan = _plan(_SB(_pworld()), _pcsv(_P1, {**_P2, **over}))
    assert plan["ok"] is False
    bad = plan["rows"][1]
    assert bad["action"] == "error"
    assert any(e.startswith(f"{column}: ") and "differs from line 2" in e for e in bad["errors"])
    # The clean row of the same cycle is blocked, not applied.
    assert plan["rows"][0]["action"] == "blocked" and plan["cycles"][0]["action"] == "error"


def test_duplicate_phase_name_within_a_cycle_is_a_row_error():
    plan = _plan(_SB(_pworld()), _pcsv(_P1, {**_P1, "phase_name": "phase i"}))
    assert "phase_name: duplicate of line 2" in plan["rows"][1]["errors"][0]


def test_cycle_only_row_rules():
    # Allowed alone.
    assert _plan(_SB(_pworld()), _pcsv({}))["ok"] is True
    # Not alongside phase rows of the same cycle.
    mixed = _plan(_SB(_pworld()), _pcsv({}, _P1))
    assert "not allowed when the cycle has phase rows" in mixed["rows"][0]["errors"][0]
    # Only once per cycle.
    twice = _plan(_SB(_pworld()), _pcsv({}, {}))
    assert "allowed once per cycle (already on line 2)" in twice["rows"][1]["errors"][0]


def test_cycle_only_row_creates_no_phases_and_leaves_dates_null():
    sb = _SB(_pworld())
    _pcommit(sb, _pcsv({}))
    new = next(c for c in sb.db["exam_cycles"] if c["cycle_name"] == "PFRDA Grade A 2026")
    assert new.get("exam_start") is None and new.get("exam_end") is None
    assert _phases_of(sb, new["id"]) == []


# ── C2: derived cycle dates ─────────────────────────────────────────────────


def test_exam_start_and_end_are_derived_from_phase_rows():
    sb = _SB(_pworld())
    rep = _pcommit(sb, _pcsv(_P2, _P1))  # file order does not matter
    new = next(c for c in sb.db["exam_cycles"] if c["cycle_name"] == "PFRDA Grade A 2026")
    assert (new["exam_start"], new["exam_end"]) == ("2027-01-10", "2027-02-15")
    assert rep["cycles"][0]["diffs"]["exam_start"] == {"from": None, "to": "2027-01-10"}
    assert rep["cycles"][0]["diffs"]["exam_end"] == {"from": None, "to": "2027-02-15"}


def test_earliest_phase_must_not_precede_notification():
    plan = _plan(_SB(_pworld()), _pcsv({**_P1, "phase_start": "2026-06-01", "phase_end": "2026-06-01"}))
    assert "date order: notification_date" in " ".join(plan["rows"][0]["errors"])


# C2 amended: derived over ALL of the cycle's phases after the import (stored + file).

U24 = "c0c0c0c0-0000-4000-8000-0000000000c0"
_UBASE = {
    "exam_slug": "upsc-cse", "cycle_id": "", "year": "2024", "session": "",
    "cycle_name": "UPSC CSE 2024", "status": "completed", "notification_date": "2024-02-14",
    "phase_name": "", "phase_start": "", "phase_end": "",
    "source_url": "https://upsc.gov.in/notice.pdf", "source_note": "",
    "planner_activation_enabled": "false",
}


def _uworld(with_cycle=True, reviewer_status="draft"):
    """UPSC CSE: phases exist ONLY at exam level, as in production. The 2024
    cycle (when present) already stores Personality Test dates to 2025-04-17."""
    cycles = [_cycle(U24, exam_id=UPSC, year=2024, cycle_name="UPSC CSE 2024",
                     notification_date="2024-02-14", exam_start="2025-01-07", exam_end="2025-04-17",
                     source_url="https://upsc.gov.in/notice.pdf",
                     reviewer_status=reviewer_status)] if with_cycle else []
    w = _world(*cycles)
    w["exam_phases"] = [
        _phase("u-pre", None, "Prelims", 1, exam_id=UPSC, phase_slug="prelims"),
        _phase("u-main", None, "Mains", 2, exam_id=UPSC, phase_slug="mains",
               phase_kind="descriptive_written", duration_mins=180),
        _phase("u-pt", None, "Personality Test", 3, exam_id=UPSC, phase_slug="personality-test",
               phase_kind="interview", mode="offline"),
        _phase("u-arch", None, "PYQ Archive Prelims", 9, exam_id=UPSC, phase_slug="pyq-archive"),
        _phase("u-dead", None, "Optional Paper Screening", 4, exam_id=UPSC, status="cancelled"),
    ]
    if with_cycle:
        w["exam_phases"].append(
            _phase("u24-pt", U24, "Personality Test", 3, exam_id=UPSC, phase_slug="personality-test",
                   phase_kind="interview", phase_start="2025-01-07", phase_end="2025-04-17"))
    return w


_UPRE = {"phase_name": "Prelims", "phase_start": "2024-06-16", "phase_end": "2024-06-16"}
_UMAIN = {"phase_name": "Mains", "phase_start": "2024-09-20", "phase_end": "2024-09-29"}


def _ucsv(*rows):
    return _csv(*rows, base=_UBASE)


def test_derived_dates_span_stored_phases_the_file_does_not_carry():
    sb = _SB(_uworld())
    rep = _pcommit(sb, _ucsv(_UPRE, _UMAIN))  # no Personality Test row
    row = next(c for c in sb.db["exam_cycles"] if c["id"] == U24)
    # min over file rows, max from the stored Personality Test the file omits.
    assert (row["exam_start"], row["exam_end"]) == ("2024-06-16", "2025-04-17")
    assert rep["cycles"][0]["diffs"]["exam_start"] == {"from": "2025-01-07", "to": "2024-06-16"}
    assert "exam_end" not in rep["cycles"][0]["diffs"]
    pt = next(p for p in sb.db["exam_phases"] if p["id"] == "u24-pt")
    assert (pt["phase_start"], pt["phase_end"], pt["status"]) == ("2025-01-07", "2025-04-17", "completed")


def test_derived_dates_use_stored_min_when_the_file_only_extends_the_end():
    cyc, phases = _existing_2026(reviewer_status="draft")
    sb = _SB(_pworld(cyc, phases=phases))
    _pcommit(sb, _pcsv({**_P2, "phase_end": "2027-02-20"}))  # Phase I is not in the file
    row = next(c for c in sb.db["exam_cycles"] if c["id"] == P26)
    assert (row["exam_start"], row["exam_end"]) == ("2027-01-10", "2027-02-20")


def test_verify_compares_cycle_dates_derived_over_all_phases():
    sb = _SB(_uworld())
    body = _ucsv(_UPRE, _UMAIN)
    _pcommit(sb, body)
    plan = _plan(sb, body, mode="verify", actor=ADMIN_B)
    assert plan["ok"], [r["errors"] for r in plan["rows"]]
    # A stored phase the file omits moves afterwards: the cycle's derived end no longer matches.
    next(p for p in sb.db["exam_phases"] if p["id"] == "u24-pt")["phase_end"] = "2025-05-01"
    plan = _plan(sb, body, mode="verify", actor=ADMIN_B)
    assert plan["rows"][0]["errors"] == ["stored value differs from file: exam_end"]


# C8: a blank phase date never overwrites a stored one.


def test_blank_phase_dates_never_overwrite_stored_values():
    cyc, phases = _existing_2026()
    sb = _SB(_pworld(cyc, phases=phases))
    before = [dict(p) for p in sb.db["exam_phases"]]
    blank = {"phase_start": "", "phase_end": ""}
    rep = _pcommit(sb, _pcsv({**_P1, **blank}, {**_P2, **blank}))
    assert sb.db["exam_phases"] == before
    row = next(c for c in sb.db["exam_cycles"] if c["id"] == P26)
    assert (row["exam_start"], row["exam_end"], row["reviewer_status"]) == (
        "2027-01-10", "2027-02-15", "verified")
    assert rep["cycles"][0]["action"] == "skip" and rep["totals"]["phase_skip"] == 2
    assert sb.rpc_calls == []


def test_one_blank_phase_date_keeps_the_stored_one_and_writes_the_other():
    cyc, phases = _existing_2026(reviewer_status="draft")
    sb = _SB(_pworld(cyc, phases=phases))
    rep = _pcommit(sb, _pcsv({**_P2, "phase_start": "2027-02-10", "phase_end": ""}))
    p2 = next(p for p in sb.db["exam_phases"] if p["id"] == "p26-2")
    assert (p2["phase_start"], p2["phase_end"]) == ("2027-02-10", "2027-02-15")
    assert rep["rows"][0]["diffs"] == {"phase_start": {"from": "2027-02-14", "to": "2027-02-10"}}
    # The kept stored end still has to be on or after the new start.
    bad = _plan(sb, _pcsv({**_P2, "phase_start": "2027-03-01", "phase_end": ""}))
    assert "after keeping the stored value" in bad["rows"][0]["errors"][0]


def test_verify_treats_a_blank_file_date_as_not_asserted():
    cyc, phases = _existing_2026(reviewer_status="reviewed")
    sb = _SB(_pworld(cyc, phases=phases))
    plan = _plan(sb, _pcsv({**_P1, "phase_end": ""}, {**_P2, "phase_start": "", "phase_end": ""}),
                 mode="verify", actor=ADMIN_B)
    assert plan["ok"], [r["errors"] for r in plan["rows"]]


def test_phases_absent_from_the_file_are_never_deleted_or_changed():
    sb = _SB(_uworld())
    before = [dict(p) for p in sb.db["exam_phases"]]
    _pcommit(sb, _ucsv(_UPRE))
    after = {p["id"]: p for p in sb.db["exam_phases"]}
    for p in before:  # every pre-existing phase, exam-level ones included, is unchanged
        assert after[p["id"]] == p
    assert len(after) == len(before) + 1


def test_cycle_only_row_leaves_existing_exam_dates_untouched():
    cyc, phases = _existing_2026()
    sb = _SB(_pworld(cyc, phases=phases))
    rep = _pcommit(sb, _pcsv({"status": "open"}))
    row = next(c for c in sb.db["exam_cycles"] if c["id"] == P26)
    assert (row["exam_start"], row["exam_end"], row["status"]) == ("2027-01-10", "2027-02-15", "open")
    assert rep["cycles"][0]["diffs"] == {"status": {"from": "expected", "to": "open"}}
    assert row["reviewer_status"] == "verified" and sb.rpc_calls == []
    assert [p["phase_start"] for p in _phases_of(sb, P26)] == ["2027-01-10", "2027-02-14"]


def test_earliest_phase_start_must_be_near_the_cycle_year():
    plan = _plan(_SB(_pworld()), _pcsv({**_P1, "phase_start": "2029-01-10", "phase_end": "2029-01-10"}))
    assert "must be within 2025..2027" in " ".join(plan["rows"][0]["errors"])


# ── C3: application_* (and the other removed columns) ───────────────────────


@pytest.mark.parametrize("extra", ["application_start", "application_end", "exam_start",
                                   "exam_end", "reviewer_note", "reviewer_status"])
def test_removed_columns_are_rejected_in_the_header(extra):
    header = list(svc.CSV_COLUMNS) + [extra]
    body = (",".join(header) + "\n" + ",".join([*(_PBASE[c] for c in svc.CSV_COLUMNS), ""]) + "\n").encode()
    with pytest.raises(svc.CycleImportError, match=f"no longer accepted: {extra}"):
        svc.parse_csv(body)
    r = _post(_client(_SB(_pworld())), body, mode="commit")
    assert r.status_code == 422 and "application_start/application_end are not imported" in r.json()["detail"]


def test_application_dates_are_never_written_or_wiped():
    cyc, phases = _existing_2026(application_start="2026-06-23", application_end="2026-07-20")
    sb = _SB(_pworld(cyc, phases=phases))
    _pcommit(sb, _pcsv(_P1, {**_P2, "phase_end": "2027-02-16"}))
    row = next(c for c in sb.db["exam_cycles"] if c["id"] == P26)
    assert (row["application_start"], row["application_end"]) == ("2026-06-23", "2026-07-20")
    assert row["exam_end"] == "2027-02-16"
    # A created cycle never gets them either.
    sb2 = _SB(_pworld())
    _pcommit(sb2, _pcsv(_P1))
    new = next(c for c in sb2.db["exam_cycles"] if c["cycle_name"] == "PFRDA Grade A 2026")
    assert "application_start" not in new and "application_end" not in new
    src = pathlib.Path(svc.__file__).read_text(encoding="utf-8")
    assert "application_start" not in src.split("def _desired_state", 1)[1]


# ── C4: phase-name matching and structure copy ──────────────────────────────


@pytest.mark.parametrize("typed", ["phase i", "PHASE   I", "PhaseI", " Phase I "])
def test_phase_name_match_is_case_and_space_insensitive(typed):
    plan = _plan(_SB(_pworld()), _pcsv({**_P1, "phase_name": typed}))
    assert plan["ok"], plan["rows"][0]["errors"]
    assert [p["phase_name"] for p in plan["cycles"][0]["phases"]] == ["Phase I"]


@pytest.mark.parametrize("typed", ["Interview", "PYQ Archive Phase I", "Scrapped Phase", "Skill Test"])
def test_unknown_phase_name_is_a_row_error_naming_the_allowed_names(typed):
    plan = _plan(_SB(_pworld()), _pcsv(_P1, {**_P2, "phase_name": typed}))
    assert plan["ok"] is False
    assert plan["rows"][1]["errors"] == [
        f"phase_name: '{typed}' is not a phase of this exam; allowed: "
        "Draft Only Phase, Phase I, Template Phase, Written Test, Phase II"]


def test_allowed_names_are_exam_level_phases_plus_phases_on_any_cycle():
    w = _pworld()
    allowed = svc._allowed_phase_names(w["exam_phases"])
    # exam-level (Template Phase, Phase I), verified cycles (Phase I/II, Written
    # Test), an unverified cycle (Draft Only Phase); never PYQ Archive or cancelled.
    assert sorted(allowed.values()) == [
        "Draft Only Phase", "Phase I", "Phase II", "Template Phase", "Written Test"]


def test_new_phase_copies_latest_verified_cycles_phase_over_the_exam_level_one():
    sb = _SB(_pworld())
    rep = _pcommit(sb, _pcsv(_P1, _P2))
    new = next(c for c in sb.db["exam_cycles"] if c["cycle_name"] == "PFRDA Grade A 2026")
    created = _phases_of(sb, new["id"])
    assert [p["phase_name"] for p in created] == ["Phase I", "Phase II"]  # only the file's phases
    src1, src2 = (next(p for p in sb.db["exam_phases"] if p["id"] == i) for i in ("src-1", "src-2"))
    for copy, src in zip(created, (src1, src2)):
        for f in svc.PHASE_COPY_FIELDS:
            assert copy[f] == src[f], f
        assert copy["exam_id"] == PFRDA and copy["id"] != src["id"]
        assert "metadata" not in copy  # stale free-text windows are not copied
    assert created[0]["duration_mins"] == 120  # the 2024 cycle's Phase I, not the exam-level one (45)
    assert (created[0]["phase_start"], created[1]["phase_end"]) == ("2027-01-10", "2027-02-15")
    notes = " | ".join(rep["cycles"][0]["notes"])
    assert "phase 'Phase I' created; structure copied from verified cycle 'PFRDA Grade A 2024' (2024)" in notes
    assert [(p["phase_name"], p["row_num"], p["action"]) for p in rep["cycles"][0]["phases"]] == [
        ("Phase I", 2, "create"), ("Phase II", 3, "create")]
    assert all(p["phase_id"] for p in rep["cycles"][0]["phases"]) and rep["rows"][0]["phase_id"]
    # Source phases are untouched.
    assert src1["phase_start"] == "2024-09-06" and len(_phases_of(sb, SRC)) == 3


def test_new_phase_falls_back_to_the_exam_level_phase():
    sb = _SB(_pworld())
    rep = _pcommit(sb, _pcsv({"phase_name": "template phase", "phase_start": "2027-01-10",
                              "phase_end": "2027-01-10"}))
    new = next(c for c in sb.db["exam_cycles"] if c["cycle_name"] == "PFRDA Grade A 2026")
    (created,) = _phases_of(sb, new["id"])
    assert created["phase_name"] == "Template Phase" and created["phase_slug"] == "template-phase"
    assert "copied from the exam-level phase" in rep["cycles"][0]["notes"][0]
    tmpl = next(p for p in sb.db["exam_phases"] if p["id"] == "tmpl-1")
    assert tmpl["exam_cycle_id"] is None and tmpl["phase_start"] is None  # template untouched


def test_exam_with_only_exam_level_phases_gets_cycle_phases_from_them():
    """Production shape: UPSC CSE has no cycle-bound phases at all."""
    sb = _SB(_uworld(with_cycle=False))
    pt = {"phase_name": "personality test", "phase_start": "2025-01-07", "phase_end": "2025-04-17"}
    rep = _pcommit(sb, _ucsv(_UPRE, _UMAIN, pt))
    new = next(c for c in sb.db["exam_cycles"] if c["cycle_name"] == "UPSC CSE 2024")
    created = _phases_of(sb, new["id"])
    assert [(p["phase_name"], p["phase_slug"], p["phase_kind"]) for p in created] == [
        ("Prelims", "prelims", "objective_written"), ("Mains", "mains", "descriptive_written"),
        ("Personality Test", "personality-test", "interview")]
    assert created[1]["duration_mins"] == 180 and created[2]["mode"] == "offline"
    assert (new["exam_start"], new["exam_end"]) == ("2024-06-16", "2025-04-17")
    assert rep["totals"]["phase_create"] == 3
    # The five exam-level phases are still exam-level and undated.
    level = [p for p in sb.db["exam_phases"] if p["exam_cycle_id"] is None]
    assert len(level) == 5 and all(p["phase_start"] is None for p in level)
    for typed in ("PYQ Archive Prelims", "Optional Paper Screening", "Viva"):
        bad = _plan(sb, _ucsv({"phase_name": typed, "phase_start": "2024-06-16"}))
        assert bad["rows"][0]["errors"] == [
            f"phase_name: '{typed}' is not a phase of this exam; allowed: Prelims, Mains, Personality Test"]


def test_existing_phase_is_updated_and_a_missing_one_is_created_on_the_same_cycle():
    sb = _SB(_uworld())  # the 2024 cycle stores Personality Test only
    rep = _pcommit(sb, _ucsv(_UPRE, {"phase_name": "Personality Test", "phase_start": "2025-01-07",
                                     "phase_end": "2025-04-20"}))
    assert [(p["phase_name"], p["action"]) for p in rep["cycles"][0]["phases"]] == [
        ("Prelims", "create"), ("Personality Test", "update")]
    assert [p["phase_name"] for p in _phases_of(sb, U24)] == ["Prelims", "Personality Test"]
    assert next(p for p in sb.db["exam_phases"] if p["id"] == "u24-pt")["phase_end"] == "2025-04-20"


def test_copied_slug_colliding_with_another_phase_of_the_cycle_is_a_row_error():
    w = _uworld()
    w["exam_phases"].append(_phase("u24-odd", U24, "Preliminary", 1, exam_id=UPSC, phase_slug="prelims"))
    plan = _plan(_SB(w), _ucsv(_UPRE))
    assert "would reuse phase_slug 'prelims'" in plan["rows"][0]["errors"][0]


def test_existing_cycle_without_phases_gets_the_files_phases():
    cyc = _pcycle(P26, 2026, status="expected", reviewer_status="draft")
    sb = _SB(_pworld(cyc))
    _pcommit(sb, _pcsv(_P1, _P2))
    assert [(p["phase_name"], p["phase_start"]) for p in _phases_of(sb, P26)] == [
        ("Phase I", "2027-01-10"), ("Phase II", "2027-02-14")]
    assert next(c for c in sb.db["exam_cycles"] if c["id"] == P26)["reviewer_status"] == "reviewed"


def test_exam_without_any_phase_is_an_error():
    # SSC has no phases anywhere.
    rep = _dry({"phase_name": "Tier I", "phase_start": "2025-09-12", "phase_end": "2025-09-26"})
    assert "this exam has no phases; create them in the CMS first" in rep["rows"][0]["errors"][0]


def test_phase_on_cycle_but_not_in_file_is_left_unchanged():
    cyc, phases = _existing_2026(reviewer_status="draft")
    sb = _SB(_pworld(cyc, phases=phases))
    rep = _pcommit(sb, _pcsv({**_P1, "phase_start": "2027-01-17", "phase_end": "2027-01-17"}))
    p1, p2 = _phases_of(sb, P26)
    assert p1["phase_start"] == "2027-01-17" and p2["phase_start"] == "2027-02-14"
    assert [p["phase_name"] for p in rep["cycles"][0]["phases"]] == ["Phase I"]
    assert len(_phases_of(sb, P26)) == 2  # never deleted


# ── C6: phase status ────────────────────────────────────────────────────────


@pytest.mark.parametrize("start, end, cancelled, expected", [
    ("2026-11-01", "2026-12-02", False, "completed"),   # phase_end < today
    ("2026-12-03", "2026-12-03", False, "active"),      # today within
    ("2026-11-30", "2026-12-10", False, "active"),
    ("2026-12-04", "2026-12-05", False, "expected"),    # future
    ("2026-12-01", None, False, "completed"),           # single-day, past
    ("2026-12-03", None, False, "active"),
    (None, None, False, "expected"),
    ("2026-12-03", "2026-12-03", True, "cancelled"),
    (None, None, True, "cancelled"),
])
def test_phase_status_derivation(start, end, cancelled, expected):
    assert svc.phase_status(start, end, TODAY, cancelled=cancelled) == expected
    assert expected in svc.PHASE_STATUSES


def test_phase_status_is_written_from_dates_and_cancelled_cycle():
    sb = _SB(_pworld())
    _pcommit(sb, _pcsv({**_P1, "phase_start": "2026-11-01", "phase_end": "2026-11-01"},
                       {**_P2, "phase_start": "2026-12-01", "phase_end": "2026-12-05"}))
    new = next(c for c in sb.db["exam_cycles"] if c["cycle_name"] == "PFRDA Grade A 2026")
    assert [p["status"] for p in _phases_of(sb, new["id"])] == ["completed", "active"]
    sb2 = _SB(_pworld())
    _pcommit(sb2, _pcsv({**_P1, "status": "cancelled"}, {**_P2, "status": "cancelled"}))
    new2 = next(c for c in sb2.db["exam_cycles"] if c["cycle_name"] == "PFRDA Grade A 2026")
    assert [p["status"] for p in _phases_of(sb2, new2["id"])] == ["cancelled", "cancelled"]


def test_status_only_refresh_does_not_demote_a_verified_cycle():
    cyc, phases = _existing_2026()
    sb = _SB(_pworld(cyc, phases=phases))
    later = date(2027, 1, 20)  # Phase I is over, Phase II still ahead
    rep = _pcommit(sb, _pcsv(_P1, _P2), today=later)
    assert [p["status"] for p in _phases_of(sb, P26)] == ["completed", "expected"]
    assert rep["cycles"][0]["action"] == "update" and rep["cycles"][0]["diffs"] == {}
    assert rep["totals"]["phase_update"] == 1 and rep["totals"]["phase_skip"] == 1
    assert sb.rpc_calls == []
    assert next(c for c in sb.db["exam_cycles"] if c["id"] == P26)["reviewer_status"] == "verified"


# ── C5: trust rules with phases ─────────────────────────────────────────────


def test_phase_date_change_on_verified_cycle_demotes_writes_in_draft_and_lands_reviewed():
    cyc, phases = _existing_2026()
    sb = _SB(_pworld(cyc, phases=phases))
    seen: list[tuple[str, str]] = []
    orig = _TriggerQuery.execute

    def spy(self):
        if self.name == "exam_phases" and (self._pending_update is not None or self._pending_insert is not None):
            seen.append((self.name, next(c for c in sb.db["exam_cycles"] if c["id"] == P26)["reviewer_status"]))
        return orig(self)

    _TriggerQuery.execute = spy
    try:
        # Phase I moves (a middle date: the cycle's own derived dates do not change).
        rep = _pcommit(sb, _pcsv({**_P1, "phase_start": "2027-01-17", "phase_end": "2027-01-17"},
                                 {**_P2, "phase_start": "2027-01-10"}))
    finally:
        _TriggerQuery.execute = orig
    assert seen and all(state == "draft" for _n, state in seen)
    assert [(p["p_expected_status"], p["p_target_status"]) for p in sb.rpc_calls] == [
        ("verified", "draft"), ("draft", "reviewed")]
    row = next(c for c in sb.db["exam_cycles"] if c["id"] == P26)
    assert row["reviewer_status"] == "reviewed" and sb.direct_review_writes == 0
    assert rep["cycles"][0]["diffs"] == {"reviewer_status": {"from": "verified", "to": "reviewed"}}
    (audit,) = [a for a in sb.db["admin_audit_logs"] if a["action"] == svc.AUDIT_ACTION]
    ph = audit["new_value"]["phases"][0]
    assert ph["previous"]["phase_start"] == "2027-01-10" and ph["diffs"]["phase_start"]["to"] == "2027-01-17"


def test_phase_date_change_on_authorless_verified_cycle_stamps_the_caller():
    cyc, phases = _existing_2026(created_by=None)
    sb = _SB(_pworld(cyc, phases=phases))
    rep = _pcommit(sb, _pcsv(_P1, {**_P2, "phase_end": "2027-02-16"}))
    assert svc.AUTHOR_STAMP_NOTE in rep["cycles"][0]["notes"]
    row = next(c for c in sb.db["exam_cycles"] if c["id"] == P26)
    assert row["created_by"] == ACTOR_ID and row["reviewer_status"] == "reviewed"
    assert row["exam_end"] == "2027-02-16"
    # A phase status-only refresh is not material: no stamp.
    cyc2, phases2 = _existing_2026(created_by=None)
    sb2 = _SB(_pworld(cyc2, phases=phases2))
    _pcommit(sb2, _pcsv(_P1, _P2), today=date(2027, 1, 20))
    assert next(c for c in sb2.db["exam_cycles"] if c["id"] == P26)["created_by"] is None


def test_rollback_of_phase_edit_restores_phases_and_the_null_author():
    cyc, phases = _existing_2026(created_by=None)
    sb = _SB(_pworld(cyc, phases=phases))
    before = [dict(p) for p in sb.db["exam_phases"]]
    sb.fail_audit = True
    r = _post(_client(sb), _pcsv(_P1, {**_P2, "phase_end": "2027-02-16"}), mode="commit")
    assert r.status_code == 500 and [x["cycle_id"] for x in r.json()["detail"]["needs_reverify"]] == [P26]
    row = next(c for c in sb.db["exam_cycles"] if c["id"] == P26)
    assert row["created_by"] is None and row["exam_end"] == "2027-02-15"
    assert sb.db["exam_phases"] == before


# C2 refinement: cancelled phases never define the cycle's dates.


def test_cancelled_dated_phase_is_excluded_from_derived_dates():
    cyc, phases = _existing_2026(reviewer_status="draft")
    scrapped = _phase("p26-x", P26, "Skill Test", 3, status="cancelled",
                      phase_start="2026-12-20", phase_end="2027-06-30")
    archive = _phase("p26-a", P26, "PYQ Archive Phase I", 9, status="completed",
                     phase_start="2020-01-01", phase_end="2030-01-01")
    sb = _SB(_pworld(cyc, phases=(*phases, scrapped, archive)))
    _pcommit(sb, _pcsv({**_P1, "phase_start": "2027-01-12", "phase_end": "2027-01-12"}))
    row = next(c for c in sb.db["exam_cycles"] if c["id"] == P26)
    # Neither the cancelled Skill Test (earlier start, later end) nor the archive phase counts.
    assert (row["exam_start"], row["exam_end"]) == ("2027-01-12", "2027-02-15")
    assert next(p for p in sb.db["exam_phases"] if p["id"] == "p26-x") == scrapped


def test_cancelled_cycle_keeps_its_stored_dates():
    cyc, phases = _existing_2026(reviewer_status="draft")
    sb = _SB(_pworld(cyc, phases=phases))
    cancel = {"status": "cancelled"}
    rep = _pcommit(sb, _pcsv({**_P1, **cancel}, {**_P2, **cancel}))
    row = next(c for c in sb.db["exam_cycles"] if c["id"] == P26)
    assert (row["status"], row["exam_start"], row["exam_end"]) == ("cancelled", "2027-01-10", "2027-02-15")
    assert [p["status"] for p in _phases_of(sb, P26)] == ["cancelled", "cancelled"]
    assert "exam_start" not in rep["cycles"][0]["diffs"]


def test_commit_then_verify_with_phases_and_created_by_separation():
    sb = _SB(_pworld())
    body = _pcsv(_P1, _P2)
    _pcommit(sb, body)
    new = next(c for c in sb.db["exam_cycles"] if c["cycle_name"] == "PFRDA Grade A 2026")
    assert new["reviewer_status"] == "reviewed" and new["created_by"] == ACTOR_ID
    # The author cannot verify (unchanged rule).
    own = _plan(sb, body, mode="verify", actor=ADMIN)
    assert "you authored this cycle" in own["rows"][0]["errors"][0]
    # A second admin can; verify writes no cycle or phase fields.
    before = [dict(p) for p in sb.db["exam_phases"]]
    plan = _plan(sb, body, mode="verify", actor=ADMIN_B)
    assert plan["ok"] and plan["totals"] == {
        "rows": 2, "error": 0, "cycle_verify": 1, "cycle_skip": 0, "cycle_error": 0}
    assert [r["action"] for r in plan["rows"]] == ["verify", "verify"]
    svc.apply_verify_plan(sb, ADMIN_B, plan)
    assert new["id"] and next(c for c in sb.db["exam_cycles"] if c["id"] == new["id"])["reviewer_status"] == "verified"
    assert sb.db["exam_phases"] == before
    (audit,) = [a for a in sb.db["admin_audit_logs"] if a["new_value"].get("mode") == "verify"]
    assert [p["phase_start"] for p in audit["new_value"]["phases"]] == ["2027-01-10", "2027-02-14"]


def test_verify_phase_mismatch_names_the_phase_and_field():
    sb = _SB(_pworld())
    _pcommit(sb, _pcsv(_P1, _P2))
    # Someone edits a stored phase date after the import.
    new = next(c for c in sb.db["exam_cycles"] if c["cycle_name"] == "PFRDA Grade A 2026")
    _phases_of(sb, new["id"])[1]["phase_end"] = "2027-02-20"
    plan = _plan(sb, _pcsv(_P1, _P2), mode="verify", actor=ADMIN_B)
    assert plan["ok"] is False
    assert plan["rows"][0]["action"] == "blocked" and plan["rows"][1]["errors"] == [
        "stored value differs from file: phase 'Phase II' phase_end"]
    r = _post(_client(sb, user=ADMIN_B), _pcsv(_P1, _P2), mode="verify")
    assert r.status_code == 422 and sb.rpc_calls[-1]["p_target_status"] != "verified"


def test_verify_file_date_differs_from_stored_phase_and_missing_phase():
    sb = _SB(_pworld())
    _pcommit(sb, _pcsv(_P1, _P2))
    plan = _plan(sb, _pcsv({**_P1, "phase_start": "2027-01-09", "phase_end": "2027-01-09"}, _P2),
                 mode="verify", actor=ADMIN_B)
    assert sorted(plan["rows"][0]["errors"]) == [
        "stored value differs from file: phase 'Phase I' phase_end",
        "stored value differs from file: phase 'Phase I' phase_start"]
    missing = _plan(sb, _pcsv(_P1, {**_P2, "phase_name": "Interview"}), mode="verify", actor=ADMIN_B)
    assert missing["rows"][1]["errors"] == [
        "stored value differs from file: phase 'Interview' is not on the cycle"]


# ── rollback restores phases ────────────────────────────────────────────────


def test_rollback_deletes_created_cycle_and_its_copied_phases():
    sb = _SB(_pworld())
    before = [dict(p) for p in sb.db["exam_phases"]]
    sb.fail_audit = True
    r = _post(_client(sb), _pcsv(_P1, _P2), mode="commit")
    assert r.status_code == 500 and r.json()["detail"]["rolled_back"] is True
    assert sb.db["exam_phases"] == before
    assert not any(c["cycle_name"] == "PFRDA Grade A 2026" for c in sb.db["exam_cycles"])


def test_rollback_restores_updated_phases_and_lists_needs_reverify():
    cyc, phases = _existing_2026()
    sb = _SB(_pworld(cyc, phases=phases))
    before = [dict(p) for p in sb.db["exam_phases"]]
    sb.fail_rpc_at = 2  # demoted, phases + cycle written, promotion fails
    r = _post(_client(sb), _pcsv(_P1, {**_P2, "phase_start": "2027-03-01", "phase_end": "2027-03-02"}),
              mode="commit")
    assert r.status_code == 500, r.text
    detail = r.json()["detail"]
    assert detail["rolled_back"] is True and [x["cycle_id"] for x in detail["needs_reverify"]] == [P26]
    assert sb.db["exam_phases"] == before
    row = next(c for c in sb.db["exam_cycles"] if c["id"] == P26)
    assert (row["exam_start"], row["exam_end"]) == ("2027-01-10", "2027-02-15")
    assert row["reviewer_status"] == "reviewed" and sb.direct_review_writes == 0
    (rollback,) = [a for a in sb.db["admin_audit_logs"] if a["action"] == svc.AUDIT_ROLLBACK_ACTION]
    assert rollback["new_value"]["rolled_back_phase_ids"] == ["p26-2"]


def test_rollback_of_copied_phases_on_an_existing_cycle():
    cyc = _pcycle(P26, 2026, status="expected", reviewer_status="draft")
    sb = _SB(_pworld(cyc))
    before = [dict(p) for p in sb.db["exam_phases"]]
    sb.fail_audit = True
    r = _post(_client(sb), _pcsv(_P1, _P2), mode="commit")
    assert r.status_code == 500 and r.json()["detail"]["needs_reverify"] == []
    assert sb.db["exam_phases"] == before
    row = next(c for c in sb.db["exam_cycles"] if c["id"] == P26)
    assert row["reviewer_status"] == "draft" and row["exam_start"] == "2026-09-06"


def test_failed_phase_write_midway_rolls_back_the_first_phase():
    cyc, phases = _existing_2026(reviewer_status="draft")
    sb = _SB(_pworld(cyc, phases=phases))
    before = [dict(p) for p in sb.db["exam_phases"]]
    orig, n = _TriggerQuery.execute, {"updates": 0}

    def flaky(self):
        if self.name == "exam_phases" and self._pending_update is not None:
            n["updates"] += 1
            if n["updates"] == 2:
                raise Exception("boom: phase write failed")
        return orig(self)

    _TriggerQuery.execute = flaky
    try:
        r = _post(_client(sb), _pcsv({**_P1, "phase_start": "2027-01-05", "phase_end": "2027-01-05"},
                                     {**_P2, "phase_end": "2027-02-20"}), mode="commit")
    finally:
        _TriggerQuery.execute = orig
    assert r.status_code == 500 and r.json()["detail"]["rolled_back"] is True
    assert sb.db["exam_phases"] == before


# ── P4: the derived dates and statuses feed the study-plan target window ────


def test_imported_phases_connect_the_target_window_only_after_verify():
    from app.study_os.exam_target_window import resolve_exam_target_window

    sb = _SB(_pworld())
    # Retire the old verified cycles from targeting so only the import matters.
    for c in sb.db["exam_cycles"]:
        c["status"] = "cancelled"
    body = _pcsv(_P1, _P2)
    _pcommit(sb, body)
    new = next(c for c in sb.db["exam_cycles"] if c["cycle_name"] == "PFRDA Grade A 2026")
    assert resolve_exam_target_window(sb, exam_id=PFRDA, today=TODAY)["status"] == "not_connected"
    svc.apply_verify_plan(sb, ADMIN_B, _plan(sb, body, mode="verify", actor=ADMIN_B))
    win = resolve_exam_target_window(sb, exam_id=PFRDA, today=TODAY)
    assert (win["status"], win["reason"], win["cycle_id"]) == ("connected", "next_future_phase", new["id"])
    assert (win["target_phase_name"], win["target_date"]) == ("Phase I", "2027-01-10")


# ── CLI report ──────────────────────────────────────────────────────────────


def test_cli_report_shows_cycle_block_phases_and_row_errors():
    cli = _cli()
    ok = svc.public_report(_plan(_SB(_pworld()), _pcsv(_P1)), mode="dry_run", committed=False)
    out = cli.format_report(ok)
    assert "CYCLE CREATE pfrda-grade-a / PFRDA Grade A 2026  (lines 2)" in out
    assert "exam_start: None -> '2027-01-10'" in out
    assert "PHASE CREATE Phase I  (line 2)" in out and "Phase II" not in out
    bad = svc.public_report(_plan(_SB(_pworld()), _pcsv({**_P1, "phase_name": "Viva"})),
                            mode="dry_run", committed=False)
    out = cli.format_report(bad)
    assert "line 2: ERROR  pfrda-grade-a / PFRDA Grade A 2026 / Viva" in out and "allowed: Draft Only Phase, Phase I" in out


# ── EI-DATA-3-FIX1 F1-b: a copied phase_slug takes the target cycle's year ──

V25 = "a0a0a0a0-0000-4000-8000-0000000000a4"   # verified 2025 cycle with year-suffixed slugs
P18 = "a0a0a0a0-0000-4000-8000-0000000000a5"   # an existing 2018 cycle


def _year_row(year: int, phase: str = "Phase I") -> dict[str, str]:
    return {"year": str(year), "cycle_name": f"PFRDA Grade A {year}", "status": "completed",
            "notification_date": f"{year}-06-23", "phase_name": phase,
            "phase_start": f"{year}-09-06", "phase_end": f"{year}-09-06"}


def _created(sb, year: int) -> list[dict]:
    new = next(c for c in sb.db["exam_cycles"] if c["cycle_name"] == f"PFRDA Grade A {year}")
    return _phases_of(sb, new["id"])


def test_copied_slug_from_a_verified_2025_cycle_takes_the_new_cycles_year():
    """SEBI-shaped: the latest verified cycle (2025) holds x-phase-1-2025."""
    sb = _SB(_pworld(_pcycle(V25, 2025), phases=[
        _phase("v25-1", V25, "Phase I", 1, phase_slug="x-phase-1-2025")]))
    rep = _pcommit(sb, _pcsv(_year_row(2018)))
    (created,) = _created(sb, 2018)
    assert created["phase_slug"] == "x-phase-1-2018"
    note = rep["cycles"][0]["notes"][0]
    assert "verified cycle 'PFRDA Grade A 2025' (2025)" in note
    assert note.endswith("; slug 'x-phase-1-2025' → 'x-phase-1-2018'")
    assert next(p for p in sb.db["exam_phases"] if p["id"] == "v25-1")["phase_slug"] == "x-phase-1-2025"


def test_copied_slug_year_is_replaced_whatever_the_source_cycles_year():
    """PFRDA-shaped: the latest verified cycle is 2026 but carries x-phase-1-2025."""
    sb = _SB(_pworld(_pcycle(P26, 2026), phases=[
        _phase("p26-1", P26, "Phase I", 1, phase_slug="x-phase-1-2025")]))
    _pcommit(sb, _pcsv(_year_row(2017)))
    (created,) = _created(sb, 2017)
    assert created["phase_slug"] == "x-phase-1-2017"


@pytest.mark.parametrize("slug", ["phase-1", "tier-i", "prelims", "x-phase-1-2100", "x-2025-phase"])
def test_copied_slug_without_a_trailing_year_is_unchanged(slug):
    sb = _SB(_pworld(_pcycle(V25, 2025), phases=[_phase("v25-1", V25, "Phase I", 1, phase_slug=slug)]))
    rep = _pcommit(sb, _pcsv(_year_row(2018)))
    (created,) = _created(sb, 2018)
    assert created["phase_slug"] == slug
    assert "slug '" not in rep["cycles"][0]["notes"][0]


def test_copy_of_the_exam_level_phase_keeps_its_slug():
    sb = _SB(_pworld(phases=[_phase("tmpl-y", None, "Yearly Phase", 4, phase_slug="x-yearly-2025")]))
    rep = _pcommit(sb, _pcsv(_year_row(2018, "Yearly Phase")))
    (created,) = _created(sb, 2018)
    assert created["phase_slug"] == "x-yearly-2025"
    assert "copied from the exam-level phase" in rep["cycles"][0]["notes"][0]


def test_existing_phase_is_never_renamed():
    sb = _SB(_pworld(_pcycle(V25, 2025), _pcycle(P18, 2018, exam_start="2018-09-06", exam_end="2018-09-06"),
                     phases=[_phase("v25-1", V25, "Phase I", 1, phase_slug="x-phase-1-2025"),
                             _phase("p18-1", P18, "Phase I", 1, phase_slug="x-phase-1-2025",
                                    phase_start="2018-09-06", phase_end="2018-09-06")]))
    row = {**_year_row(2018), "cycle_id": P18, "phase_end": "2018-09-07"}
    rep = _pcommit(sb, _pcsv(row))
    assert [p["action"] for p in rep["cycles"][0]["phases"]] == ["update"]
    stored = next(p for p in sb.db["exam_phases"] if p["id"] == "p18-1")
    assert stored["phase_slug"] == "x-phase-1-2025" and stored["phase_end"] == "2018-09-07"


def test_rewritten_slug_colliding_with_an_own_slug_is_a_row_error():
    sb = _SB(_pworld(_pcycle(V25, 2025), _pcycle(P18, 2018, reviewer_status="draft"),
                     phases=[_phase("v25-1", V25, "Phase I", 1, phase_slug="x-phase-1-2025"),
                             _phase("p18-odd", P18, "Preliminary", 1, phase_slug="x-phase-1-2018")]))
    plan = _plan(sb, _pcsv({**_year_row(2018), "cycle_id": P18}))
    assert not plan["ok"]
    assert "would reuse phase_slug 'x-phase-1-2018'" in plan["rows"][0]["errors"][0]


@pytest.mark.parametrize(("source", "year", "expected"), [
    ({"phase_slug": "x-phase-1-2025", "exam_cycle_id": "c"}, 2018, "x-phase-1-2018"),
    ({"phase_slug": "x-phase-1-1999", "exam_cycle_id": "c"}, 2026, "x-phase-1-2026"),
    ({"phase_slug": "x-phase-1-2025", "exam_cycle_id": "c"}, None, "x-phase-1-2025"),
    ({"phase_slug": "x-phase-1-2025", "exam_cycle_id": None}, 2018, "x-phase-1-2025"),
    ({"phase_slug": "x-phase-1-1899", "exam_cycle_id": "c"}, 2018, "x-phase-1-1899"),
    ({"phase_slug": "phase-2025-x", "exam_cycle_id": "c"}, 2018, "phase-2025-x"),
    ({"phase_slug": None, "exam_cycle_id": "c"}, 2018, None),
])
def test_copied_phase_slug_rule(source, year, expected):
    assert svc.copied_phase_slug(source, year) == expected


# ── EI-DATA-3-FIX1 F1-c: Wayback copies of official pages (VC-D26) ──────────

_SSC_2018_WAYBACK = ("https://web.archive.org/web/20180508021456id_/http://ssc.nic.in/"
                     "SSC_WEBSITE_LATEST/notice/notice_pdf/CGLE_Notice_2018_05.05.2018.pdf")


def test_wayback_copy_of_an_official_page_passes_the_commit_check():
    rep = _dry_errors({"source_url": _SSC_2018_WAYBACK})
    assert rep["ok"] is True, rep["rows"][0]["errors"]


def test_wayback_source_url_is_stored_as_given():
    sb = _SB(_world())
    plan = svc.build_plan(sb, ADMIN, _csv({"source_url": _SSC_2018_WAYBACK}), reviewer="R. Reviewer",
                          mode="commit", today=TODAY)
    assert plan["ok"], [r["errors"] for r in plan["rows"]]
    svc.apply_plan(sb, ADMIN, plan)
    (new,) = [c for c in sb.db["exam_cycles"] if c["cycle_name"] == "SSC CGL 2025"]
    assert new["source_url"] == _SSC_2018_WAYBACK


@pytest.mark.parametrize("url, fragment", [
    ("https://web.archive.org/web/20180508021456id_/http://ssc-results.example.com/a.pdf",
     "host 'ssc-results.example.com' is not an official domain"),
    ("https://web.archive.org/", "host 'web.archive.org' is not an official domain"),
    ("http://web.archive.org/web/20180508021456id_/http://ssc.nic.in/a.pdf", "must be an https URL"),
    ("https://web.archive.org/web/20180508021456*/http://ssc.nic.in/a.pdf",
     "host 'web.archive.org' is not an official domain"),
])
def test_other_archive_urls_are_refused(url, fragment):
    rep = _dry_errors({"source_url": url})
    assert rep["ok"] is False
    assert fragment in " | ".join(rep["rows"][0]["errors"])
