"""EI-VC-4 — scripts/comp_pack_batch.py with a fake API; no network, no live run."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[4]
_SPEC = importlib.util.spec_from_file_location("comp_pack_batch", _ROOT / "scripts/comp_pack_batch.py")
cpb = importlib.util.module_from_spec(_SPEC)
sys.modules["comp_pack_batch"] = cpb
_SPEC.loader.exec_module(cpb)


# ── fixtures ────────────────────────────────────────────────────────────────

def _pdf(content: bytes) -> tuple[bytes, str]:
    data = b"%PDF-1.4\n" + content
    return data, hashlib.sha256(data).hexdigest()


def _write_pack(repo: Path, packs: Path, name: str, pdf_sha: str, cutoffs=None) -> Path:
    stem = name.removesuffix(".json")
    src = repo / "sources"
    src.mkdir(parents=True, exist_ok=True)
    (src / f"{stem}.server.txt").write_text("server", encoding="utf-8")
    (src / f"{stem}.txt").write_text("layout", encoding="utf-8")
    (src / f"{stem}.manifest.json").write_text(json.dumps(
        {"pdf_sha256": pdf_sha, "server_text_path": f"sources/{stem}.server.txt"}), encoding="utf-8")
    pack = {"pack_version": 1, "exam_slug": "demo", "cycle": {"year": 2024},
            "source": {"pdf_sha256": pdf_sha, "document_kind": "cutoff_notice", "title": "t",
                       "manifest_path": f"sources/{stem}.manifest.json", "text_path": f"sources/{stem}.txt"},
            "streams": [],
            "metrics": [{"kind": "phase_cutoff", "phase_slug": "prelims",
                         "cutoff_by_category": cutoffs or {"general": {"marks": 90}, "obc": {"marks": 85}},
                         "evidence": []}]}
    path = packs / name
    path.write_text(json.dumps(pack), encoding="utf-8")
    return path


@pytest.fixture
def env(tmp_path):
    repo, packs, pdfs = tmp_path / "repo", tmp_path / "repo" / "packs", tmp_path / "pdfs"
    packs.mkdir(parents=True)
    pdfs.mkdir()
    shas = {}
    for name in ("a.json", "b.json"):
        data, sha = _pdf(name.encode())
        (pdfs / f"{name}.pdf").write_bytes(data)
        _write_pack(repo, packs, name, sha)
        shas[name] = sha
    return {"repo": repo, "packs": packs, "pdfs": pdfs, "state": tmp_path / "b1.state.json", "shas": shas}


class FakeApi:
    """Records calls; every response is scripted per import."""

    def __init__(self):
        self.calls: list[tuple] = []
        self.status_seq: dict[str, list[str]] = {}
        self.fail: dict[tuple, tuple[int, object]] = {}
        self.review_ok = True
        self._n = 0

    def _maybe_fail(self, key):
        return self.fail.get(key)

    def stage(self, pack_path, pdf_path, extra):
        self.calls.append(("stage", pack_path.name, pdf_path.name, tuple(sorted(extra))))
        if (hit := self._maybe_fail(("stage", pack_path.name))):
            return hit
        self._n += 1
        return 200, {"import_id": f"imp-{pack_path.stem}-{self._n}", "status": "awaiting_extraction",
                     "existing": False}

    def status(self, import_id):
        self.calls.append(("status", import_id))
        seq = self.status_seq.get(import_id) or ["ready"]
        state = seq.pop(0) if len(seq) > 1 else seq[0]
        return 200, {"import_id": import_id, "status": state,
                     "report": {"evidence": {"ok": False, "failures": [{"reason": "quote_not_found"}]}}}

    def commit(self, import_id):
        self.calls.append(("commit", import_id))
        if (hit := self._maybe_fail(("commit", import_id))):
            return hit
        return 200, {"import_id": import_id, "status": "committed"}

    def review(self, import_id, mode, reason):
        self.calls.append(("review", import_id, mode, reason))
        if (hit := self._maybe_fail(("review", mode, import_id))):
            return hit
        steps = [{"key": "k", "metric_id": "m1", "ok": self.review_ok,
                  **({"result": "x"} if self.review_ok else {"error": "missing_evidence"})}]
        return 200, {"import_id": import_id, "status": "committed",
                     "review": {"ok": self.review_ok, "mode": mode, "steps": steps}}

    def kinds(self, kind):
        return [c for c in self.calls if c[0] == kind]


def _ok_linter(pack_path, repo_root):
    return {"ok": True, "errors": [], "warnings": []}


def _runner(env, api, *, linter=_ok_linter, clock=None, sleeps=None, out=None):
    sleeps = [] if sleeps is None else sleeps
    return cpb.Runner(api, env["state"], repo_root=env["repo"], linter=linter,
                      sleep=sleeps.append, clock=clock or (lambda: 0.0),
                      out=(out.append if out is not None else (lambda *_: None)))


def _state(env):
    return json.loads(env["state"].read_text(encoding="utf-8"))


# ── run ─────────────────────────────────────────────────────────────────────

def test_run_happy_path_stages_commits_submits_in_sorted_order(env):
    api = FakeApi()
    assert _runner(env, api).run(env["packs"], env["pdfs"]) == 0
    assert [c[1] for c in api.kinds("stage")] == ["a.json", "b.json"]
    assert api.kinds("stage")[0][3] == ("manifest", "server_text", "source_text")
    assert api.kinds("stage")[0][2] == "a.json.pdf"
    reviews = api.kinds("review")
    assert [r[2] for r in reviews] == ["submit", "submit"]
    assert reviews[0][3] == "EI-VC-4 batch b1: a.json"
    st = _state(env)
    assert st["batch"] == "b1"
    assert {k: v["step"] for k, v in st["packs"].items()} == {"a.json": "submitted", "b.json": "submitted"}
    assert st["packs"]["a.json"]["import_id"].startswith("imp-a")


def test_run_polls_every_15s_until_ready(env):
    api = FakeApi()
    api.status_seq["imp-a-1"] = ["awaiting_extraction", "awaiting_extraction", "ready"]
    sleeps = []
    assert _runner(env, api, sleeps=sleeps).run(env["packs"], env["pdfs"]) == 0
    assert sleeps == [15, 15]


def test_run_times_out_after_10_minutes_and_stops(env):
    api = FakeApi()
    api.status_seq["imp-a-1"] = ["awaiting_extraction"]
    now = [0.0]
    runner = cpb.Runner(api, env["state"], repo_root=env["repo"], linter=_ok_linter,
                        sleep=lambda s: now.__setitem__(0, now[0] + s), clock=lambda: now[0],
                        out=lambda *_: None)
    assert runner.run(env["packs"], env["pdfs"]) == 1
    assert 600 <= now[0] <= 615
    assert _state(env)["packs"]["a.json"]["step"] == "staged"
    assert not api.kinds("commit")
    assert [c[1] for c in api.kinds("stage")] == ["a.json"]


def test_stops_at_first_failure_and_prints_server_detail(env):
    api = FakeApi()
    api.fail[("stage", "a.json")] = (422, {"detail": {"error": "pdf_mismatch", "got": "abc"}})
    out = []
    assert _runner(env, api, out=out).run(env["packs"], env["pdfs"]) == 1
    assert [c[1] for c in api.kinds("stage")] == ["a.json"]
    text = "\n".join(out)
    assert "pdf_mismatch" in text and "HTTP 422" in text
    assert "b.json" not in _state(env)["packs"]


def test_never_restages_a_staged_pack_and_resumes_at_poll(env):
    api = FakeApi()
    api.status_seq["imp-a-1"] = ["awaiting_extraction"]
    now = [0.0]
    runner = cpb.Runner(api, env["state"], repo_root=env["repo"], linter=_ok_linter,
                        sleep=lambda s: now.__setitem__(0, now[0] + s), clock=lambda: now[0],
                        out=lambda *_: None)
    assert runner.run(env["packs"], env["pdfs"]) == 1

    api2 = FakeApi()
    api2._n = 1  # b's import id becomes imp-b-2
    assert _runner(env, api2).run(env["packs"], env["pdfs"]) == 0
    assert [c[1] for c in api2.kinds("stage")] == ["b.json"]
    assert ("status", "imp-a-1") in api2.calls
    assert ("commit", "imp-a-1") in api2.calls


@pytest.mark.parametrize("stop_at, resumed_calls", [
    ("ready", [("commit", "imp-a-1"), ("review", "imp-a-1", "submit")]),
    ("committed", [("review", "imp-a-1", "submit")]),
    ("submitted", []),
])
def test_resumes_from_each_step(env, stop_at, resumed_calls):
    pack_sha = cpb.sha256_file(env["packs"] / "a.json")
    cpb.save_state(env["state"], {"batch": "b1", "packs": {
        "a.json": {"step": stop_at, "import_id": "imp-a-1", "pack_sha256": pack_sha}}})
    # Only pack a: remove b.
    (env["packs"] / "b.json").unlink()
    api = FakeApi()
    assert _runner(env, api).run(env["packs"], env["pdfs"]) == 0
    trimmed = [c[:3] if c[0] == "review" else c for c in api.calls]
    assert not api.kinds("stage")
    assert not api.kinds("status")
    assert trimmed == resumed_calls
    assert _state(env)["packs"]["a.json"]["step"] == "submitted"


def test_resume_from_linted_restages_only_without_import_id(env):
    (env["packs"] / "b.json").unlink()
    cpb.save_state(env["state"], {"batch": "b1", "packs": {"a.json": {"step": "linted"}}})
    api = FakeApi()
    assert _runner(env, api).run(env["packs"], env["pdfs"]) == 0
    assert len(api.kinds("stage")) == 1


def test_server_failed_import_is_not_restaged_unless_pack_changes(env):
    (env["packs"] / "b.json").unlink()
    api = FakeApi()
    api.status_seq["imp-a-1"] = ["failed"]
    out = []
    assert _runner(env, api, out=out).run(env["packs"], env["pdfs"]) == 1
    assert "quote_not_found" in "\n".join(out)
    assert _state(env)["packs"]["a.json"]["failed_import_id"] == "imp-a-1"

    api2 = FakeApi()
    assert _runner(env, api2).run(env["packs"], env["pdfs"]) == 1
    assert not api2.calls  # unchanged pack: no second stage

    _write_pack(env["repo"], env["packs"], "a.json", env["shas"]["a.json"],
                cutoffs={"general": {"marks": 91}})
    api3 = FakeApi()
    api3._n = 5
    assert _runner(env, api3).run(env["packs"], env["pdfs"]) == 0
    assert len(api3.kinds("stage")) == 1
    entry = _state(env)["packs"]["a.json"]
    assert entry["previous_imports"] == ["imp-a-1"] and entry["step"] == "submitted"


def test_pack_edited_after_staging_is_refused(env):
    (env["packs"] / "b.json").unlink()
    cpb.save_state(env["state"], {"batch": "b1", "packs": {
        "a.json": {"step": "staged", "import_id": "imp-a-1", "pack_sha256": "0" * 64}}})
    api = FakeApi()
    out = []
    assert _runner(env, api, out=out).run(env["packs"], env["pdfs"]) == 1
    assert not api.calls
    assert "changed after it was staged" in "\n".join(out)


def test_local_lint_failure_stops_before_stage(env):
    def bad(*_):
        return {"ok": False, "errors": [{"code": "evidence_missing", "path": "metrics[0]", "message": "m"}]}

    api = FakeApi()
    out = []
    assert _runner(env, api, linter=bad, out=out).run(env["packs"], env["pdfs"]) == 1
    assert not api.calls
    assert "evidence_missing" in "\n".join(out)


def test_review_submit_refusal_stops_batch(env):
    api = FakeApi()
    api.review_ok = False
    out = []
    assert _runner(env, api, out=out).run(env["packs"], env["pdfs"]) == 1
    assert _state(env)["packs"]["a.json"]["step"] == "committed"
    assert "missing_evidence" in "\n".join(out)
    assert len(api.kinds("stage")) == 1


def test_commit_refusal_stops_batch(env):
    api = FakeApi()
    api.fail[("commit", "imp-a-1")] = (409, {"detail": {"code": "SCOPE_OCCUPIED", "scopes": []}})
    out = []
    assert _runner(env, api, out=out).run(env["packs"], env["pdfs"]) == 1
    assert _state(env)["packs"]["a.json"]["step"] == "ready"
    assert "SCOPE_OCCUPIED" in "\n".join(out)


# ── PDF matching ────────────────────────────────────────────────────────────

def test_pdf_match_zero(env):
    for p in env["pdfs"].iterdir():
        p.unlink()
    api = FakeApi()
    out = []
    assert _runner(env, api, out=out).run(env["packs"], env["pdfs"]) == 1
    assert "found 0" in "\n".join(out) and not api.calls


def test_pdf_match_one_in_subfolder_case_insensitive(tmp_path):
    data, sha = _pdf(b"x")
    (tmp_path / "deep").mkdir()
    (tmp_path / "deep" / "N.PDF").write_bytes(data)
    (tmp_path / "other.pdf").write_bytes(_pdf(b"y")[0])
    assert cpb.PdfIndex(tmp_path).find(sha.upper()) == tmp_path / "deep" / "N.PDF"


def test_pdf_match_two_fails(env):
    (env["pdfs"] / "copy.pdf").write_bytes((env["pdfs"] / "a.json.pdf").read_bytes())
    api = FakeApi()
    out = []
    assert _runner(env, api, out=out).run(env["packs"], env["pdfs"]) == 1
    assert "found 2" in "\n".join(out) and not api.calls


# ── publish ─────────────────────────────────────────────────────────────────

def test_publish_only_submitted(tmp_path):
    state = tmp_path / "b1.state.json"
    cpb.save_state(state, {"batch": "b1", "packs": {
        "a.json": {"step": "submitted", "import_id": "ia"},
        "b.json": {"step": "committed", "import_id": "ib"},
        "c.json": {"step": "published", "import_id": "ic"},
        "d.json": {"step": "submitted", "import_id": "id"}}})
    api = FakeApi()
    assert cpb.publish(api, state, " Asha Rao ", out=lambda *_: None) == 0
    assert [(c[1], c[2]) for c in api.kinds("review")] == [("ia", "publish"), ("id", "publish")]
    assert api.kinds("review")[0][3] == "EI-VC-4 batch publish, signed off by Asha Rao"
    packs = json.loads(state.read_text(encoding="utf-8"))["packs"]
    assert packs["a.json"]["step"] == "published" and packs["b.json"]["step"] == "committed"
    assert packs["d.json"]["signed_off_by"] == "Asha Rao"


def test_publish_stops_at_first_failure(tmp_path):
    state = tmp_path / "b1.state.json"
    cpb.save_state(state, {"batch": "b1", "packs": {
        "a.json": {"step": "submitted", "import_id": "ia"},
        "b.json": {"step": "submitted", "import_id": "ib"}}})
    api = FakeApi()
    api.fail[("review", "publish", "ia")] = (409, {"detail": {"code": "IMPORT_NOT_COMMITTED"}})
    out = []
    assert cpb.publish(api, state, "Asha", out=out.append) == 1
    assert [c[1] for c in api.kinds("review")] == ["ia"]
    assert "IMPORT_NOT_COMMITTED" in "\n".join(out)
    packs = json.loads(state.read_text(encoding="utf-8"))["packs"]
    assert packs["a.json"]["step"] == "submitted"


def test_publish_requires_name_and_state(tmp_path):
    with pytest.raises(cpb.UsageError):
        cpb.publish(FakeApi(), tmp_path / "missing.state.json", "A")
    state = tmp_path / "s.state.json"
    cpb.save_state(state, {"packs": {}})
    with pytest.raises(cpb.UsageError):
        cpb.publish(FakeApi(), state, "   ")


# ── report ──────────────────────────────────────────────────────────────────

def test_report_flags_shared_values_and_writes_markdown(tmp_path):
    packs = tmp_path / "packs" / "demo"
    packs.mkdir(parents=True)
    pack = {"exam_slug": "demo", "cycle": {"year": 2024}, "source": {"document_kind": "cutoff_notice"},
            "metrics": [
                {"kind": "phase_cutoff", "phase_slug": "prelims", "stream_key": "s1",
                 "cutoff_by_category": {"general": {"marks": 90}, "obc": {"marks": 90.0},
                                        "sc": {"marks": 80}}},
                {"kind": "cycle_summary", "vacancy_total": 10,
                 "vacancy_by_category": {"general": 5, "sc": 5, "st": 0}}]}
    (packs / "2024-x.json").write_text(json.dumps(pack), encoding="utf-8")
    code, target = cpb.report(packs, out=lambda *_: None)
    assert code == 0
    assert target == tmp_path / "packs" / "reports" / "demo_mapping.md"
    text = target.read_text(encoding="utf-8")
    assert "| phase_cutoff | prelims | s1 | cutoff_by_category | general | 90 | DUP with obc |" in text
    assert "| cycle_summary | - | - | vacancy_by_category | sc | 5 | DUP with general |" in text
    assert "| cycle_summary | - | - | vacancy_by_category | st | 0 |  |" in text
    assert "| cycle_summary | - | - | vacancy_total | (total) | 10 |  |" in text
    assert "4 row(s) flagged DUP" in text


def test_report_on_real_packs_needs_no_network(tmp_path, monkeypatch):
    import shutil

    src = _ROOT / "workbench/competition/packs/upsc-cse"
    dst = tmp_path / "packs" / "upsc-cse"
    shutil.copytree(src, dst)
    monkeypatch.setitem(sys.modules, "requests", None)
    code, target = cpb.report(dst, batch="b1", out=lambda *_: None)
    assert code == 0 and target.name == "b1_mapping.md"


# ── CLI / env ───────────────────────────────────────────────────────────────

def test_cli_requires_token(monkeypatch, tmp_path, capsys):
    monkeypatch.delenv("COMP_PACK_ADMIN_TOKEN", raising=False)
    assert cpb.main(["publish", "--state", str(tmp_path / "s.json"), "--signed-off-by", "A"]) == 2
    assert "COMP_PACK_ADMIN_TOKEN" in capsys.readouterr().err


def test_api_sends_bearer_and_never_prints_token(tmp_path, capsys):
    class Resp:
        status_code = 200

        def json(self):
            return {"import_id": "i", "status": "ready"}

    class Session:
        def __init__(self):
            self.seen = []

        def request(self, method, url, headers=None, **kwargs):
            self.seen.append((method, url, headers, kwargs))
            return Resp()

    session = Session()
    api = cpb.Api("http://h:8000/", "SECRET-TOKEN", session=session)
    assert api.status("i") == (200, {"import_id": "i", "status": "ready"})
    method, url, headers, _ = session.seen[0]
    assert url == "http://h:8000/api/admin/exam-intelligence/competition-packs/i"
    assert headers["Authorization"] == "Bearer SECRET-TOKEN"
    api.review("i", "submit", "reason text")
    assert session.seen[1][3]["json"] == {"mode": "submit", "reason": "reason text"}
    assert "SECRET-TOKEN" not in capsys.readouterr().out


def test_stage_files_follow_comp_pack_ps1_contract(env):
    pack = json.loads((env["packs"] / "a.json").read_text(encoding="utf-8"))
    files = cpb.stage_files(pack, env["repo"])
    assert {k: (p.name, m) for k, (p, m) in files.items()} == {
        "manifest": ("a.manifest.json", "application/json"),
        "source_text": ("a.txt", "text/plain"),
        "server_text": ("a.server.txt", "text/plain")}
    pack["source"].pop("text_path")
    with pytest.raises(cpb.BatchError):
        cpb.stage_files(pack, env["repo"])


def test_run_has_no_categories_flag(capsys):
    with pytest.raises(SystemExit):
        cpb.main(["run", "--packs", "p", "--pdf-root", "r", "--state", "s", "--categories", "general"])
    assert "--categories" in capsys.readouterr().err


def test_local_lint_is_offline_and_passes_no_category_list(monkeypatch, tmp_path):
    seen = {}

    class Proc:
        returncode = 0
        stdout = json.dumps({"ok": True, "errors": [], "warnings": [{"code": "category_unverified"}]})
        stderr = ""

    def fake_run(cmd, **kwargs):
        seen["cmd"] = cmd
        return Proc()

    monkeypatch.setattr(cpb.subprocess, "run", fake_run)
    assert cpb.run_linter(tmp_path / "p.json", tmp_path)["ok"] is True
    assert "--categories" not in seen["cmd"]


def test_stage_sends_the_pack_file_unchanged(env):
    (env["packs"] / "b.json").unlink()
    original = (env["packs"] / "a.json").read_bytes()
    sent = {}

    class Resp:
        status_code = 200

        def __init__(self, body):
            self._body = body

        def json(self):
            return self._body

    class Session:
        def request(self, method, url, headers=None, files=None, **kwargs):
            if url.endswith("/stage"):
                sent["pack"] = files["pack"][1]
                return Resp({"import_id": "i1", "status": "awaiting_extraction"})
            if url.endswith("/commit"):
                return Resp({"import_id": "i1", "status": "committed"})
            if url.endswith("/review"):
                return Resp({"import_id": "i1", "review": {"ok": True, "steps": []}})
            return Resp({"import_id": "i1", "status": "ready"})

    api = cpb.Api("http://h", "t", session=Session())
    assert _runner(env, api).run(env["packs"], env["pdfs"]) == 0
    assert sent["pack"] == original


def test_report_dup_covers_horizontal_categories(tmp_path):
    packs = tmp_path / "packs" / "demo"
    packs.mkdir(parents=True)
    pack = {"exam_slug": "demo", "cycle": {"year": 2024}, "source": {"document_kind": "cutoff_notice"},
            "metrics": [{"kind": "phase_cutoff", "phase_slug": "prelims",
                         "cutoff_by_category": {"general": {"marks": 90}, "pwbd_3": {"marks": 40.66},
                                                "pwbd_5": {"marks": 40.66}, "esm": {"marks": 70}}}]}
    (packs / "x.json").write_text(json.dumps(pack), encoding="utf-8")
    _, target = cpb.report(packs, out=lambda *_: None)
    text = target.read_text(encoding="utf-8")
    assert "| pwbd_3 | 40.66 | DUP with pwbd_5 |" in text
    assert "| pwbd_5 | 40.66 | DUP with pwbd_3 |" in text
    assert "| esm | 70 |  |" in text


# ── validate (offline) — EI-DATA-3-FIX1 ─────────────────────────────────────

def _checker(results: dict[str, dict]):
    calls: list[tuple[str, str]] = []

    def check(pack_path, pdf_path, repo_root):
        calls.append((pack_path.name, pdf_path.name))
        return results[pack_path.name]
    return check, calls


_OK = {"ok": True, "errors": [], "summary": {"evidence": 3}}


def _fail(code: str, path: str) -> dict:
    return {"ok": False, "errors": [{"code": code, "path": path, "message": "m"}]}


def test_validate_all_pass_exits_0(env):
    check, calls = _checker({"a.json": _OK, "b.json": _OK})
    out: list[str] = []
    assert cpb.validate([env["packs"]], env["pdfs"], repo_root=env["repo"], checker=check, out=out.append) == 0
    assert calls == [("a.json", "a.json.pdf"), ("b.json", "b.json.pdf")]
    assert out[-1] == "2 pack(s) checked, 0 failed."
    assert all(line.startswith("ok   ") for line in out[:-1])


def test_validate_checks_every_pack_and_reports_code_and_path(env):
    check, calls = _checker({"a.json": _fail("server_evidence_quote_not_found", "metrics.0.evidence.1"),
                             "b.json": _fail("pdf_mismatch", "source.pdf_sha256")})
    out: list[str] = []
    assert cpb.validate([env["packs"]], env["pdfs"], repo_root=env["repo"], checker=check, out=out.append) == 1
    assert [c[0] for c in calls] == ["a.json", "b.json"]  # never stops at the first failure
    text = "\n".join(out)
    assert "FAIL packs/a.json (a.json.pdf):" in text
    assert "  [server_evidence_quote_not_found] metrics.0.evidence.1: m" in text
    assert "FAIL packs/b.json (b.json.pdf):" in text
    assert "  [pdf_mismatch] source.pdf_sha256: m" in text
    assert out[-1] == "2 pack(s) checked, 2 failed."


def test_validate_one_failure_exits_1_and_still_checks_the_rest(env):
    check, calls = _checker({"a.json": _fail("schema_invalid", "metrics.0"), "b.json": _OK})
    out: list[str] = []
    assert cpb.validate([env["packs"]], env["pdfs"], repo_root=env["repo"], checker=check, out=out.append) == 1
    assert len(calls) == 2
    assert out[-1] == "2 pack(s) checked, 1 failed."


def test_validate_missing_pdf_is_a_failure_not_a_stop(env):
    (env["pdfs"] / "a.json.pdf").unlink()
    check, calls = _checker({"a.json": _OK, "b.json": _OK})
    out: list[str] = []
    assert cpb.validate([env["packs"]], env["pdfs"], repo_root=env["repo"], checker=check, out=out.append) == 1
    assert calls == [("b.json", "b.json.pdf")]
    assert out[0].startswith("FAIL packs/a.json: expected exactly one PDF")


def test_validate_several_directories(env, tmp_path):
    more = tmp_path / "repo" / "more"
    more.mkdir()
    data, sha = _pdf(b"c")
    (env["pdfs"] / "c.pdf").write_bytes(data)
    _write_pack(env["repo"], more, "c.json", sha)
    check, calls = _checker({"a.json": _OK, "b.json": _OK, "c.json": _OK})
    assert cpb.validate([env["packs"], more], env["pdfs"], repo_root=env["repo"], checker=check,
                        out=lambda _line: None) == 0
    assert [c[0] for c in calls] == ["a.json", "b.json", "c.json"]


def test_validate_no_packs_is_a_usage_error(tmp_path, capsys):
    empty, pdfs = tmp_path / "empty", tmp_path / "pdfs"
    empty.mkdir()
    pdfs.mkdir()
    with pytest.raises(cpb.UsageError, match="no \\*.json packs"):
        cpb.validate([empty], pdfs, checker=lambda *a: _OK, out=lambda _line: None)
    assert cpb.main(["validate", "--packs", str(empty), "--pdf-root", str(pdfs)]) == 2
    assert "no *.json packs" in capsys.readouterr().err
