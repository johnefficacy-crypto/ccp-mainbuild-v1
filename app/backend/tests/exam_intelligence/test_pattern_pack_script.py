"""PATTERN-DATA-1-FIX2 G1: ``scripts/pattern_pack.ps1`` output.

The script renders the importer's responses. ``-RenderFile`` prints a saved
response body exactly as the command prints the server's answer, without a
token or a server, so its output is tested here over responses RECORDED from
the importer (``tests/fixtures/pattern_pack_script``, written by
:func:`record_fixtures` against the in-memory stub of
``test_pattern_pack_importer``). ``test_the_recorded_fixtures_have_the_importers_shape``
fails when the importer's response shape moves away from a recording.

Needs Windows PowerShell 5.1 (``powershell``) or PowerShell 7 (``pwsh``);
skipped where neither is installed.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import admin_exam_intel_documents as docs_api
from app.core.auth import get_current_user
from app.exam_intelligence.pattern_packs import routes as packs_api
from tests.exam_intelligence import test_pattern_pack_importer as t
from tests.exam_intelligence._pattern_pack_stub import PatternPackSB

SCRIPT = Path(__file__).resolve().parents[4] / "scripts" / "pattern_pack.ps1"
FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "pattern_pack_script"
SHELL = next((p for p in (shutil.which(n) for n in ("powershell", "pwsh")) if p), None)
needs_shell = pytest.mark.skipif(SHELL is None, reason="no PowerShell on this machine")
# Windows only: PowerShell on other systems has no execution policy to bypass.
_POLICY = ["-ExecutionPolicy", "Bypass"] if os.name == "nt" else []

# fixture name -> the HTTP status it was recorded with
RECORDED = {
    "check_orphan_referenced.json": 200,
    "commit_blocked.json": 409,
    "commit_plan_drift.json": 409,
    "commit_ok.json": 200,
    "check_pool_unavailable.json": 503,
}


# ── recording ──────────────────────────────────────────────────────────────

def _client(monkeypatch) -> SimpleNamespace:
    sb = PatternPackSB(t._world())
    state = SimpleNamespace(sb=sb, user=t.ADMIN)
    monkeypatch.setattr(packs_api, "get_supabase_admin", lambda: sb)
    monkeypatch.setattr(docs_api, "get_supabase_admin", lambda: sb)
    app = FastAPI()
    app.include_router(packs_api.router, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: state.user
    state.client = TestClient(app, raise_server_exceptions=False)
    return state


def _record(name: str, monkeypatch):
    """The importer's response for one recorded scenario."""
    ctx = _client(monkeypatch)
    if name in ("check_orphan_referenced.json", "commit_blocked.json"):
        import_id = t._ready(ctx)               # the live Quant section is referenced and absent
        if name == "check_orphan_referenced.json":
            return ctx.client.get(f"{t._BASE}/{import_id}")
        return ctx.client.post(f"{t._BASE}/{import_id}/commit")
    if name in ("commit_plan_drift.json", "commit_ok.json"):
        import_id = t._ready(ctx, t.REPLACE_PACK)
        if name == "commit_ok.json":
            return ctx.client.post(f"{t._BASE}/{import_id}/commit")
        ctx.sb.db["exam_phase_sections"].append(
            {**t._section(ctx, t.S_OLD), "id": "5ec00000-0000-4000-8000-0000000000bb", "section_label": "Added Later"})
        return ctx.client.post(f"{t._BASE}/{import_id}/commit")
    assert name == "check_pool_unavailable.json"
    from app.exam_intelligence import diagnostics

    def broken(_query):
        raise RuntimeError("canceling statement due to statement timeout")
    monkeypatch.setattr(diagnostics, "apply_authored_filters", broken)
    return t._stage(ctx)


def record_fixtures() -> None:
    """Re-record every fixture (run by hand after an intended response change)."""
    with pytest.MonkeyPatch.context() as mp:
        for name, status in RECORDED.items():
            response = _record(name, mp)
            assert response.status_code == status, response.text
            (FIXTURES / name).write_text(json.dumps(response.json(), indent=2, sort_keys=True) + "\n",
                                         encoding="utf-8")


def _shape(value):
    if isinstance(value, dict):
        return {k: _shape(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_shape(value[0])] if value else []
    return type(value).__name__


@pytest.mark.parametrize("name", sorted(RECORDED))
def test_the_recorded_fixtures_have_the_importers_shape(name, monkeypatch):
    response = _record(name, monkeypatch)
    assert response.status_code == RECORDED[name]
    recorded = json.loads((FIXTURES / name).read_text(encoding="utf-8"))
    assert _shape(response.json()) == _shape(recorded)


# ── the script ─────────────────────────────────────────────────────────────

def _render(command: str, name: str, *, env: dict | None = None) -> subprocess.CompletedProcess:
    run_env = {k: v for k, v in os.environ.items() if k != "PATTERN_PACK_ADMIN_TOKEN"}
    run_env.update(env or {})
    return subprocess.run(
        [SHELL, "-NoProfile", "-NonInteractive", *_POLICY, "-File", str(SCRIPT), command,
         "-RenderFile", str(FIXTURES / name), "-RenderStatus", str(RECORDED[name])],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=run_env, timeout=120, check=False)


def _recorded(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


@needs_shell
def test_the_script_parses_under_the_powershell_parser():
    cmd = ("$t = $null; $e = $null; "
           f"[void][System.Management.Automation.Language.Parser]::ParseFile('{SCRIPT}', [ref]$t, [ref]$e); "
           "'{0} {1}' -f $PSVersionTable.PSVersion.Major, $e.Count")
    out = subprocess.run([SHELL, "-NoProfile", "-NonInteractive", "-Command", cmd],
                         capture_output=True, text=True, timeout=120, check=True).stdout.split()
    assert out[-1] == "0", out
    if os.name == "nt" and Path(SHELL).stem.lower() == "powershell":
        assert out[-2] == "5"                  # Windows PowerShell 5.1


def test_the_script_is_ascii_and_never_prints_the_token():
    text = SCRIPT.read_text(encoding="utf-8")
    assert text.isascii()                      # PowerShell 5.1 reads a BOM-less file as ANSI
    uses = [line.strip() for line in text.splitlines() if "$token" in line]
    assert uses == [
        "$request.Headers.Authorization = New-Object System.Net.Http.Headers.AuthenticationHeaderValue("
        "'Bearer', $token)",
        "$token = $env:PATTERN_PACK_ADMIN_TOKEN",
        "if ([string]::IsNullOrWhiteSpace($token)) {",
    ]
    assert "orphan_referenced (kept)" not in text


@needs_shell
def test_a_referenced_orphan_is_listed_under_blocks_commit():
    body = _recorded("check_orphan_referenced.json")
    out = _render("status", "check_orphan_referenced.json")
    assert out.returncode == 0, out.stderr
    text = out.stdout
    assert f"Plan:    {body['plan_sha256'][:12]}" in text
    assert "planned: 1 insert, 1 update, 0 replace   delete on commit: 1   orphan_elective: 1   blocks commit: 1" in text
    block = text[text.index("BLOCKS COMMIT (1):"):]
    assert (f"[orphan_referenced]  'Quantitative Aptitude'  section_id {t.S_REF}  "
            "referenced by exam_topic_coverage") in block
    assert "(kept)" not in text
    assert f"{t.S_OLD}  Obsolete Test" in text                     # delete on commit
    assert f"{t.S_ELEC}  Optional Paper" in text                   # orphan_elective
    # The pool is the check report's; below the question count it is SHORT.
    assert "[update] Reasoning  questions: 50  subjects: Reasoning (primary)  penalty: -0.6667  " \
           "pool: 3 SHORT (needs 50)" in text
    assert "[insert] Essay and Precis  questions: -" in text and "pool: -" in text
    assert "commit will be refused" in text


@needs_shell
@pytest.mark.parametrize("name, code", [
    ("commit_blocked.json", "commit_blocked"),
    ("commit_plan_drift.json", "plan_drift"),
    ("check_pool_unavailable.json", "pool_unavailable"),
])
def test_a_refusal_prints_its_code_and_the_server_detail_and_exits_non_zero(name, code):
    out = _render("commit", name)
    assert out.returncode == 1
    assert f"Refused: {code}" in out.stdout
    detail = out.stdout.split("Server detail:", 1)[1]          # the server's detail, as JSON
    assert json.loads(detail) == _recorded(name)["detail"]
    if code == "commit_blocked":
        assert "BLOCKS COMMIT (1):" in out.stdout and t.S_REF in out.stdout


@needs_shell
def test_a_commit_prints_each_phase_and_the_plan_sha():
    body = _recorded("commit_ok.json")
    out = _render("commit", "commit_ok.json")
    assert out.returncode == 0, out.stderr
    assert f"Commit  (plan {body['commit']['plan_sha256'][:12]})" in out.stdout
    assert "Phase phase-i: inserted 0, updated 1, replaced 1, deleted 1, orphan_elective 1" in out.stdout
    assert f"replaced  {t.S_REF}  phase-i:Quantitative Aptitude and Data Interpretation  " \
           "(was 'Quantitative Aptitude')" in out.stdout
    assert "Phase phase-ii: inserted 1, updated 0, replaced 0, deleted 0, orphan_elective 0" in out.stdout


@needs_shell
def test_render_needs_no_token_and_never_prints_one():
    sentinel = "tok-SENTINEL-7d3315b-never-printed"
    out = _render("status", "check_orphan_referenced.json", env={"PATTERN_PACK_ADMIN_TOKEN": sentinel})
    assert out.returncode == 0 and sentinel not in out.stdout + out.stderr
    assert _render("status", "check_orphan_referenced.json").returncode == 0      # no token set
