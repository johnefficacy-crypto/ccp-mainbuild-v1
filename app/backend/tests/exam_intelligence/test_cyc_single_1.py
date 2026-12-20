"""CYC-SINGLE-1 — single-operator verification for exam cycles (application layer).

The RPC contract itself (service-role only, https source_url, reason >= 20,
audit review_mode) is proven against real Postgres in
test_cyc_single_1_migration_integration.py. These tests cover what the
application adds on top:

  * the ELIG_SINGLE_OPERATOR_REVIEW flag gate (403 when off),
  * the official-domain check of the stored source_url,
  * the bulk-import dry-run report (which cycles qualify and why not),
  * the verify call sending p_review_mode='single_operator',
  * the CLI --single-operator flag,
  * the CMS single-cycle review endpoint and its config endpoint,
  * two-person behaviour unchanged.
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import admin_exam_cycle_bulk_import as bulk_api
from app.api import admin_exam_intel_cms as cms_api
from app.core.auth import get_current_user
from app.core.config import get_settings
from app.exam_intelligence import official_domains
from tests.exam_intelligence import test_cycle_bulk_import as base
from tests.exam_intelligence.test_exam_cycle_review import _CycleRpc

ADMIN = base.ADMIN          # the single operator
ACTOR_ID = base.ACTOR_ID
C1, C2, SSC = base.C1, base.C2, base.SSC
_CMS = "/api/admin/exam-intelligence-cms"
_SO_REASON = "dates match the official SSC notice PDF"


class _SoRpc(_CycleRpc):
    """_CycleRpc plus the 325 single_operator branch (the real gate is tested in SQL)."""

    def execute(self):
        p = self._p
        if p.get("p_review_mode", "two_person") == "single_operator":
            if len((p.get("p_reason") or "").strip()) < 20:
                raise Exception("invalid_reason: single_operator review needs a reason of at least 20 characters")
            cyc = next(c for c in self._db["exam_cycles"] if c["id"] == p["p_cycle_id"])
            if not str(cyc.get("source_url") or "").startswith("https://"):
                raise Exception("single_operator_not_allowed: the cycle has no https source_url")
            if p["p_target_status"] == "verified" and cyc.get("created_by") is None:
                raise Exception("creator_missing")
            cyc["reviewer_status"] = p["p_target_status"]
            cyc["reviewed_by"] = p["p_actor_id"]
            self._db["admin_audit_logs"].append({
                "id": "a", "action": "exam_intel.cms.cycle.review", "entity_id": p["p_cycle_id"],
                "new_value": {"to_status": p["p_target_status"], "review_mode": "single_operator"},
            })
            from tests.persona_questions._stub import _Exec
            return _Exec({"ok": True, "audit_id": "a", "row": dict(cyc)})
        return super().execute()


class _SB(base._SB):
    def rpc(self, name, params=None):
        if name == "review_exam_cycle":
            self.rpc_calls.append(dict(params or {}))
            return _SoRpc(params or {}, self.db)
        return super().rpc(name, params)


@pytest.fixture
def flag_on(monkeypatch):
    monkeypatch.setattr(get_settings(), "ELIG_SINGLE_OPERATOR_REVIEW", True)


@pytest.fixture
def flag_off(monkeypatch):
    monkeypatch.setattr(get_settings(), "ELIG_SINGLE_OPERATOR_REVIEW", False)


def _bulk_client(sb, monkeypatch, user=ADMIN):
    monkeypatch.setattr(bulk_api, "get_supabase_admin", lambda: sb)
    app = FastAPI()
    app.include_router(bulk_api.router, prefix="/api")
    app.dependency_overrides[cms_api._flag_enabled] = lambda: None
    app.dependency_overrides[get_current_user] = lambda: user
    return TestClient(app, raise_server_exceptions=False)


def _bulk(client, body, mode, single_operator=True, reviewer="A. Operator"):
    params = {"mode": mode, "reviewer": reviewer}
    if single_operator:
        params["single_operator"] = "true"
    return client.post(base.URL, params=params, content=body, headers={"content-type": "text/csv"})


def _own_reviewed(**over):
    """A cycle authored by the operator, committed to `reviewed`."""
    return base._cycle(**{"reviewer_status": "reviewed", "created_by": ACTOR_ID,
                          "reviewed_by": ACTOR_ID, **over})


# ── official-domain check (shared module) ────────────────────────────────────


@pytest.mark.parametrize("url, org, fragment", [
    ("https://upsc.gov.in/exams/notice.pdf", "UPSC", None),
    ("https://www.upsc.gov.in/x", "Union Public Service Commission", None),
    (None, "UPSC", "no source_url"),
    ("http://upsc.gov.in/x", "UPSC", "not an https URL"),
    ("https://upsc-results.example.com/x", "UPSC", "not an official domain"),
    ("https://upsc.gov.in.evil.com/x", "UPSC", "not an official domain"),
    ("https://upsc.gov.in/x", "Some State PSC", "no official-domain allowlist"),
])
def test_single_operator_source_problem(url, org, fragment):
    problem = official_domains.single_operator_source_problem(url, org)
    if fragment is None:
        assert problem is None
    else:
        assert fragment in problem


# EI-DATA-3-FIX1 F1-c: a Wayback copy is checked by its original's host (VC-D26).
SSC_2018_WAYBACK = ("https://web.archive.org/web/20180508021456id_/http://ssc.nic.in/"
                    "SSC_WEBSITE_LATEST/notice/notice_pdf/CGLE_Notice_2018_05.05.2018.pdf")


@pytest.mark.parametrize("url, original", [
    (SSC_2018_WAYBACK, "http://ssc.nic.in/SSC_WEBSITE_LATEST/notice/notice_pdf/CGLE_Notice_2018_05.05.2018.pdf"),
    ("https://web.archive.org/web/20170522194836/https://ssc.nic.in/a.pdf?x=1", "https://ssc.nic.in/a.pdf?x=1"),
    ("https://web.archive.org/", None),
    ("https://web.archive.org/web/2018/http://ssc.nic.in/a.pdf", None),
    ("https://web.archive.org/web/20180508021456*/http://ssc.nic.in/a.pdf", None),
    ("https://web.archive.org/web/20180508021456if_/http://ssc.nic.in/a.pdf", None),
    ("http://web.archive.org/web/20180508021456id_/http://ssc.nic.in/a.pdf", None),
    ("https://web.archive.org/web/20180508021456id_/ftp://ssc.nic.in/a.pdf", None),
    ("https://ssc.nic.in/a.pdf", None),
])
def test_wayback_original(url, original):
    assert official_domains.wayback_original(url) == original


@pytest.mark.parametrize("url, org, fragment", [
    (SSC_2018_WAYBACK, "Staff Selection Commission", None),
    ("https://web.archive.org/web/20180508021456id_/http://ssc-results.example.com/a.pdf",
     "Staff Selection Commission", "host 'ssc-results.example.com' is not an official domain"),
    ("https://web.archive.org/", "Staff Selection Commission",
     "host 'web.archive.org' is not an official domain"),
    ("http://web.archive.org/web/20180508021456id_/http://ssc.nic.in/a.pdf",
     "Staff Selection Commission", "not an https URL"),
    ("https://web.archive.org/web/20180508021456*/http://ssc.nic.in/a.pdf",
     "Staff Selection Commission", "host 'web.archive.org' is not an official domain"),
])
def test_single_operator_source_problem_wayback(url, org, fragment):
    problem = official_domains.single_operator_source_problem(url, org)
    if fragment is None:
        assert problem is None
    else:
        assert fragment in problem


def test_bulk_import_module_reexports_the_one_allowlist():
    from app.exam_intelligence import cycle_bulk_import as svc
    assert svc.OFFICIAL_DOMAINS is official_domains.OFFICIAL_DOMAINS
    assert svc.host_allowed is official_domains.host_allowed


# ── bulk import: flag gate ───────────────────────────────────────────────────


def test_bulk_single_operator_is_403_when_flag_off(flag_off, monkeypatch):
    sb = _SB(base._world(_own_reviewed()))
    for mode in ("verify_dry_run", "verify"):
        r = _bulk(_bulk_client(sb, monkeypatch), base._csv({}), mode)
        assert r.status_code == 403
        assert r.json()["detail"]["code"] == "SINGLE_OPERATOR_REVIEW_DISABLED"
    assert sb.rpc_calls == []


@pytest.mark.parametrize("mode", ["dry_run", "commit"])
def test_bulk_single_operator_refused_outside_verify(flag_on, monkeypatch, mode):
    sb = _SB(base._world())
    r = _bulk(_bulk_client(sb, monkeypatch), base._csv({}), mode)
    assert r.status_code == 422
    assert "verify" in r.text


# ── bulk import: dry-run lists qualifying cycles ─────────────────────────────


def test_bulk_dry_run_lists_which_cycles_qualify_and_why_not(flag_on, monkeypatch):
    sb = _SB(base._world(
        _own_reviewed(),                                                    # qualifies
        _own_reviewed(id=C2, cycle_name="SSC CGL 2025 II", created_by=None),  # no author
    ))
    body = base._csv({}, {"cycle_name": "SSC CGL 2025 II"})
    r = _bulk(_bulk_client(sb, monkeypatch), body, "verify_dry_run")
    assert r.status_code == 200, r.text
    rep = r.json()
    assert rep["review_mode"] == "single_operator" and rep["committed"] is False
    by_name = {c["cycle_name"]: c["single_operator"] for c in rep["cycles"]}
    assert by_name["SSC CGL 2025"] == {"qualifies": True, "already_verified": False, "why_not": []}
    assert by_name["SSC CGL 2025 II"]["qualifies"] is False
    assert any("no author" in w for w in by_name["SSC CGL 2025 II"]["why_not"])
    assert sb.rpc_calls == []


def test_bulk_dry_run_names_a_non_official_stored_source(flag_on, monkeypatch):
    # Stored URL is http (legacy); the file carries the official https URL.
    sb = _SB(base._world(_own_reviewed(source_url="http://ssc.gov.in/notice.pdf")))
    rep = _bulk(_bulk_client(sb, monkeypatch), base._csv({}), "verify_dry_run").json()
    why = rep["cycles"][0]["single_operator"]["why_not"]
    assert rep["cycles"][0]["single_operator"]["qualifies"] is False
    assert any("source_url" in w for w in why)
    assert any("not an https URL" in w for w in why)


def test_bulk_dry_run_reports_already_verified(flag_on, monkeypatch):
    sb = _SB(base._world(base._cycle(created_by=ACTOR_ID)))  # verified already
    rep = _bulk(_bulk_client(sb, monkeypatch), base._csv({}), "verify_dry_run").json()
    assert rep["cycles"][0]["single_operator"]["already_verified"] is True


# ── bulk import: verify sends the mode ───────────────────────────────────────


def test_bulk_verify_sends_single_operator_mode(flag_on, monkeypatch):
    sb = _SB(base._world(_own_reviewed()))
    r = _bulk(_bulk_client(sb, monkeypatch), base._csv({}), "verify")
    assert r.status_code == 200, r.text
    assert r.json()["committed"] is True and r.json()["review_mode"] == "single_operator"
    [call] = sb.rpc_calls
    assert call["p_review_mode"] == "single_operator"
    assert call["p_actor_id"] == ACTOR_ID
    assert (call["p_expected_status"], call["p_target_status"]) == ("reviewed", "verified")
    assert len(call["p_reason"]) >= 20 and "single-operator" in call["p_reason"]
    assert sb.db["exam_cycles"][0]["reviewer_status"] == "verified"
    audit = next(a for a in sb.db["admin_audit_logs"] if a["action"] == base.svc.AUDIT_ACTION)
    assert audit["new_value"]["review_mode"] == "single_operator"


def test_bulk_verify_refuses_the_whole_file_if_one_cycle_does_not_qualify(flag_on, monkeypatch):
    sb = _SB(base._world(
        _own_reviewed(),
        _own_reviewed(id=C2, cycle_name="SSC CGL 2025 II", created_by=None),
    ))
    body = base._csv({}, {"cycle_name": "SSC CGL 2025 II"})
    r = _bulk(_bulk_client(sb, monkeypatch), body, "verify")
    assert r.status_code == 422
    assert sb.rpc_calls == []
    assert {c["reviewer_status"] for c in sb.db["exam_cycles"]} == {"reviewed"}


def test_bulk_two_person_verify_unchanged_for_the_author(flag_on, monkeypatch):
    sb = _SB(base._world(_own_reviewed()))
    r = _bulk(_bulk_client(sb, monkeypatch), base._csv({}), "verify_dry_run", single_operator=False)
    assert r.json()["review_mode"] == "two_person"
    assert "you authored this cycle" in r.json()["rows"][0]["errors"][0]
    assert "single_operator" not in r.json()["cycles"][0]


def test_bulk_two_person_verify_sends_no_mode(monkeypatch):
    sb = _SB(base._world(_own_reviewed()))
    other = base.ADMIN_B
    r = _bulk(_bulk_client(sb, monkeypatch, user=other), base._csv({}), "verify", single_operator=False)
    assert r.status_code == 200, r.text
    assert "p_review_mode" not in sb.rpc_calls[0]


# ── CLI ──────────────────────────────────────────────────────────────────────


def test_cli_single_operator_dry_run_then_verify(flag_on, tmp_path, monkeypatch, capsys):
    cli = base._cli()
    sb = _SB(base._world(
        _own_reviewed(),
        _own_reviewed(id=C2, cycle_name="SSC CGL 2025 II", created_by=None),
    ))
    calls = []

    def fake_post(url, token, content, timeout=0):
        calls.append(url)
        path, _, query = url.partition("?")
        r = _bulk_client(sb, monkeypatch).post(
            path.replace("http://api.test", "") + "?" + query, content=content)
        return r.status_code, r.json()

    monkeypatch.setattr(cli, "post_csv", fake_post)
    monkeypatch.setenv("CCP_API_BASE", "http://api.test/")
    monkeypatch.setenv("CCP_ADMIN_JWT", "tok")
    f = tmp_path / "c.csv"
    f.write_bytes(base._csv({}, {"cycle_name": "SSC CGL 2025 II"}))

    assert cli.main([str(f), "--reviewer", "A", "--mode", "verify-dry-run", "--single-operator"]) == 1
    out = capsys.readouterr().out
    assert "single_operator=true" in calls[-1] and "mode=verify_dry_run" in calls[-1]
    assert "SINGLE-OPERATOR: 1 qualify, 0 already verified, 1 do not qualify" in out
    assert "QUALIFIES     ssc-cgl / SSC CGL 2025" in out
    assert "NOT ELIGIBLE  ssc-cgl / SSC CGL 2025 II" in out and "no author" in out

    f.write_bytes(base._csv({}))
    assert cli.main([str(f), "--reviewer", "A", "--mode", "verify-dry-run", "--single-operator"]) == 0
    assert "Re-run with --mode verify --single-operator" in capsys.readouterr().out
    assert cli.main([str(f), "--reviewer", "A", "--mode", "verify", "--single-operator"]) == 0
    assert "mode=verify&" in calls[-1] and "single_operator=true" in calls[-1]
    assert sb.rpc_calls[-1]["p_review_mode"] == "single_operator"
    assert next(c for c in sb.db["exam_cycles"] if c["id"] == C1)["reviewer_status"] == "verified"


def test_cli_single_operator_outside_verify_is_usage_error(tmp_path, monkeypatch, capsys):
    cli = base._cli()
    monkeypatch.setenv("CCP_API_BASE", "http://api.test/")
    monkeypatch.setenv("CCP_ADMIN_JWT", "tok")
    f = tmp_path / "c.csv"
    f.write_bytes(base._csv({}))
    assert cli.main([str(f), "--reviewer", "A", "--mode", "commit", "--single-operator"]) == 2
    assert "verify" in capsys.readouterr().err


def test_cli_build_url_adds_flag_only_when_asked():
    cli = base._cli()
    assert "single_operator" not in cli.build_url("http://x", mode="verify", reviewer="A")
    assert "single_operator=true" in cli.build_url("http://x", mode="verify", reviewer="A",
                                                   single_operator=True)


# ── CMS single-cycle review endpoint ─────────────────────────────────────────


def _cms_client(sb, monkeypatch, user=ADMIN):
    monkeypatch.setattr(cms_api, "get_supabase_admin", lambda: sb)
    app = FastAPI()
    app.include_router(cms_api.router, prefix="/api")
    app.dependency_overrides[cms_api._flag_enabled] = lambda: None
    app.dependency_overrides[get_current_user] = lambda: user
    return TestClient(app, raise_server_exceptions=False)


def _cms_review(client, mode="single_operator", reason=_SO_REASON, status="verified", cycle=C1):
    return client.post(f"{_CMS}/exam-cycles/{cycle}/review",
                       json={"status": status, "reason": reason, "mode": mode})


def test_cms_single_operator_verifies_own_cycle(flag_on, monkeypatch):
    sb = _SB(base._world(_own_reviewed()))
    r = _cms_review(_cms_client(sb, monkeypatch))
    assert r.status_code == 200, r.text
    assert sb.rpc_calls[0]["p_review_mode"] == "single_operator"
    assert sb.db["exam_cycles"][0]["reviewer_status"] == "verified"


def test_cms_single_operator_403_when_flag_off(flag_off, monkeypatch):
    sb = _SB(base._world(_own_reviewed()))
    r = _cms_review(_cms_client(sb, monkeypatch))
    assert r.status_code == 403
    assert sb.rpc_calls == []


def test_cms_single_operator_needs_20_char_reason(flag_on, monkeypatch):
    sb = _SB(base._world(_own_reviewed()))
    r = _cms_review(_cms_client(sb, monkeypatch), reason="dates checked ok")  # 16 chars
    assert r.status_code == 422 and "20 characters" in r.text
    assert sb.rpc_calls == []


@pytest.mark.parametrize("url, fragment", [
    ("http://ssc.gov.in/notice.pdf", "not an https URL"),
    ("https://sarkari-result.example.com/ssc", "not an official domain"),
    (None, "no source_url"),
])
def test_cms_single_operator_needs_official_https_source(flag_on, monkeypatch, url, fragment):
    sb = _SB(base._world(_own_reviewed(source_url=url)))
    r = _cms_review(_cms_client(sb, monkeypatch))
    assert r.status_code == 422 and fragment in r.text
    assert sb.rpc_calls == []


def test_cms_single_operator_only_for_reviewed_to_verified(flag_on, monkeypatch):
    sb = _SB(base._world(_own_reviewed()))
    r = _cms_review(_cms_client(sb, monkeypatch), status="draft")
    assert r.status_code == 422 and "reviewed -> verified" in r.text
    sb2 = _SB(base._world(base._cycle(reviewer_status="draft", created_by=ACTOR_ID)))
    r2 = _cms_review(_cms_client(sb2, monkeypatch), cycle=C1)
    assert r2.status_code == 422
    assert sb.rpc_calls == [] and sb2.rpc_calls == []


def test_cms_two_person_unchanged(flag_on, monkeypatch):
    sb = _SB(base._world(_own_reviewed()))
    r = _cms_review(_cms_client(sb, monkeypatch), mode="two_person")
    assert r.status_code == 422 and "reviewer_is_creator" in r.text
    assert "p_review_mode" not in sb.rpc_calls[0]
    # default mode is two_person too
    r2 = _cms_client(sb, monkeypatch).post(
        f"{_CMS}/exam-cycles/{C1}/review", json={"status": "verified", "reason": _SO_REASON})
    assert r2.status_code == 422 and "reviewer_is_creator" in r2.text


def test_cms_unknown_mode_is_422(flag_on, monkeypatch):
    sb = _SB(base._world(_own_reviewed()))
    r = _cms_review(_cms_client(sb, monkeypatch), mode="solo")
    assert r.status_code == 422
    assert sb.rpc_calls == []


@pytest.mark.parametrize("on", [True, False])
def test_cms_review_config_reports_the_flag(monkeypatch, on):
    monkeypatch.setattr(get_settings(), "ELIG_SINGLE_OPERATOR_REVIEW", on)
    sb = _SB(base._world())
    r = _cms_client(sb, monkeypatch).get(f"{_CMS}/exam-cycles/review-config")
    assert r.status_code == 200
    assert r.json() == {"single_operator_enabled": on, "single_operator_min_reason": 20}


def test_cms_review_config_needs_review_permission(monkeypatch):
    sb = _SB(base._world())
    user = {"id": "u", "email": "u@x", "role": "admin", "permissions": [cms_api.PERM_CMS]}
    r = _cms_client(sb, monkeypatch, user=user).get(f"{_CMS}/exam-cycles/review-config")
    assert r.status_code == 403
