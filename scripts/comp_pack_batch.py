#!/usr/bin/env python3
"""EI-VC-4 — bulk competition-pack loading (VC-D20/D21).

Drives the same API as ``scripts/comp_pack.ps1`` over a directory of packs:

  run      --packs <dir> --pdf-root <dir> --state <file>
           For each ``*.json`` pack (sorted): find its PDF under --pdf-root by
           ``source.pdf_sha256`` (exactly one match), lint it locally with the
           repo linter, stage (same multipart contract as comp_pack.ps1), poll
           status every 15 s for up to 10 min until ``ready``, commit, then
           review ``submit``. The state file is rewritten after every step, so a
           re-run resumes where it stopped and never stages a pack twice. The
           whole batch stops at the first failure.
  publish  --state <file> --signed-off-by "<name>"
           Review ``publish`` for every pack at ``submitted``. Stops at the
           first failure.
  report   --packs <dir> [--batch <name>]
           Category → value mapping table per metric; flags rows where two
           categories share a value. Written to <dir>/../reports/<batch>_mapping.md.
           No network.
  validate --packs <dir> [--packs <dir> ...] --pdf-root <dir>
           Offline server check (EI-DATA-3): for each pack, find its PDF by
           sha256 under --pdf-root, then run
           ``app.exam_intelligence.competition_packs.offline_check`` — the
           repo linter plus the server's own evidence check against pages the
           server's extraction code pulls from that PDF. Every pack is checked;
           exit 1 if any fails. No network, no database.

Environment (run / publish): COMP_PACK_ADMIN_TOKEN (exam_intelligence.review
admin token; never printed) and COMP_PACK_API_URL (default http://localhost:8000).

Exit codes: 0 ok, 1 a pack failed (detail printed), 2 usage / configuration.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Callable

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = REPO_ROOT / "app" / "backend"
API_PATH = "/api/admin/exam-intelligence/competition-packs"

POLL_SECONDS = 15
POLL_LIMIT_SECONDS = 10 * 60
HTTP_TIMEOUT = 300

# Steps in order. A pack's ``step`` is the last one it completed.
STEPS = ("linted", "staged", "ready", "committed", "submitted", "published")


class BatchError(Exception):
    """One pack failed; the message is printed and the batch stops."""


class UsageError(Exception):
    """Bad arguments or environment (exit 2)."""


# ── small helpers ───────────────────────────────────────────────────────────

def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _step_index(step: str | None) -> int:
    return STEPS.index(step) if step in STEPS else -1


def batch_name(state_path: Path) -> str:
    name = state_path.name
    for suffix in (".state.json", ".json"):
        if name.endswith(suffix):
            return name[: -len(suffix)]
    return name


def list_packs(packs_dir: Path) -> list[Path]:
    if not packs_dir.is_dir():
        raise UsageError(f"--packs is not a directory: {packs_dir}")
    return sorted((p for p in packs_dir.glob("*.json")
                   if p.is_file() and not p.name.endswith(".state.json")), key=lambda p: p.name)


def read_pack(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_bytes().decode("utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise BatchError(f"{path.name}: not readable JSON: {exc}") from exc


# ── state ───────────────────────────────────────────────────────────────────

def load_state(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"batch": batch_name(path), "packs": {}}
    data = json.loads(path.read_text(encoding="utf-8"))
    data.setdefault("batch", batch_name(path))
    data.setdefault("packs", {})
    return data


def save_state(path: Path, state: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


# ── PDF lookup ──────────────────────────────────────────────────────────────

class PdfIndex:
    """sha256 → paths for every PDF under a root, hashed once, lazily."""

    def __init__(self, root: Path):
        if not root.is_dir():
            raise UsageError(f"--pdf-root is not a directory: {root}")
        self.root = root
        self._by_sha: dict[str, list[Path]] | None = None

    def _build(self) -> dict[str, list[Path]]:
        by_sha: dict[str, list[Path]] = {}
        for path in sorted(self.root.rglob("*")):
            if path.is_file() and path.suffix.lower() == ".pdf":
                by_sha.setdefault(sha256_file(path), []).append(path)
        return by_sha

    def find(self, sha: str) -> Path:
        if self._by_sha is None:
            self._by_sha = self._build()
        matches = self._by_sha.get(sha.lower(), [])
        if len(matches) != 1:
            listed = ", ".join(str(m) for m in matches) or "none"
            raise BatchError(f"expected exactly one PDF with sha256 {sha.lower()} under "
                             f"{self.root}, found {len(matches)}: {listed}")
        return matches[0]


# ── stage inputs (comp_pack.ps1 lines 221-246) ──────────────────────────────

def stage_files(pack: dict[str, Any], repo_root: Path) -> dict[str, tuple[Path, str]]:
    source = pack.get("source") or {}
    manifest_rel, text_rel = source.get("manifest_path"), source.get("text_path")
    if not manifest_rel or not text_rel:
        raise BatchError("the pack has no source.manifest_path / source.text_path")
    manifest = repo_root / manifest_rel
    text = repo_root / text_rel
    for what, path in (("manifest cited by the pack", manifest), ("source text cited by the pack", text)):
        if not path.is_file():
            raise BatchError(f"{what} not found: {path}")
    try:
        server_rel = json.loads(manifest.read_bytes().decode("utf-8-sig")).get("server_text_path")
    except ValueError as exc:
        raise BatchError(f"manifest is not JSON: {manifest}: {exc}") from exc
    if not server_rel:
        raise BatchError(f"the manifest has no server_text_path: {manifest}")
    server = repo_root / server_rel
    if not server.is_file():
        raise BatchError(f"server text named by the manifest not found: {server}")
    return {"manifest": (manifest, "application/json"), "source_text": (text, "text/plain"),
            "server_text": (server, "text/plain")}


# ── local lint ──────────────────────────────────────────────────────────────

def run_linter(pack_path: Path, repo_root: Path) -> dict[str, Any]:
    """The repo linter (``python -m app.exam_intelligence.competition_packs.lint``),
    offline: category codes are checked for shape only (``category_unverified``
    warning). Whether a code is an active reservation category -- horizontal
    pwbd_* / esm included -- is the server's check at stage, not the client's."""
    cmd = [sys.executable, "-m", "app.exam_intelligence.competition_packs.lint",
           str(pack_path.resolve()), "--repo-root", str(repo_root)]
    proc = subprocess.run(cmd, cwd=str(repo_root / "app" / "backend"), capture_output=True,
                          text=True, encoding="utf-8", check=False)
    try:
        report = json.loads(proc.stdout)
    except ValueError:
        report = {"ok": False, "errors": [{"code": "linter_crashed", "path": "",
                                           "message": (proc.stderr or proc.stdout).strip()[-2000:]}]}
    if proc.returncode != 0:
        report["ok"] = False
    return report


def run_offline_check(pack_path: Path, pdf_path: Path, repo_root: Path) -> dict[str, Any]:
    """``python -m app.exam_intelligence.competition_packs.offline_check``: the
    linter plus the server evidence check on the server's extraction of
    ``pdf_path`` (both imported from the backend, not reimplemented)."""
    cmd = [sys.executable, "-m", "app.exam_intelligence.competition_packs.offline_check",
           str(pack_path.resolve()), "--pdf", str(pdf_path.resolve()), "--repo-root", str(repo_root)]
    proc = subprocess.run(cmd, cwd=str(repo_root / "app" / "backend"), capture_output=True,
                          text=True, encoding="utf-8", check=False)
    try:
        report = json.loads(proc.stdout)
    except ValueError:
        report = {"ok": False, "errors": [{"code": "offline_check_crashed", "path": "",
                                           "message": (proc.stderr or proc.stdout).strip()[-2000:]}]}
    if proc.returncode != 0:
        report["ok"] = False
    return report


def _lint_failure(report: dict[str, Any]) -> str:
    lines = ["local lint failed:"]
    for issue in report.get("errors") or []:
        lines.append(f"  [{issue.get('code')}] {issue.get('path')}: {issue.get('message')}")
    return "\n".join(lines)


# ── HTTP ────────────────────────────────────────────────────────────────────

class Api:
    def __init__(self, base_url: str, token: str, session=None):
        import requests  # only needed for run / publish

        self.root = base_url.rstrip("/") + API_PATH
        self._token = token
        self.session = session or requests.Session()

    def _call(self, method: str, url: str, **kwargs) -> tuple[int, Any]:
        headers = {"Authorization": f"Bearer {self._token}"}
        try:
            resp = self.session.request(method, url, headers=headers, timeout=HTTP_TIMEOUT, **kwargs)
        except Exception as exc:  # noqa: BLE001 — network errors stop the batch
            raise BatchError(f"{method} {url} failed: {type(exc).__name__}: {exc}") from None
        try:
            body = resp.json()
        except ValueError:
            body = resp.text
        return resp.status_code, body

    def stage(self, pack_path: Path, pdf_path: Path, extra: dict[str, tuple[Path, str]]):
        files = {"pack": (pack_path.name, pack_path.read_bytes(), "application/json"),
                 "pdf": (pdf_path.name, pdf_path.read_bytes(), "application/pdf")}
        for part, (path, media) in extra.items():
            files[part] = (path.name, path.read_bytes(), media)
        return self._call("POST", self.root + "/stage", files=files)

    def status(self, import_id: str):
        return self._call("GET", f"{self.root}/{import_id}")

    def commit(self, import_id: str):
        return self._call("POST", f"{self.root}/{import_id}/commit")

    def review(self, import_id: str, mode: str, reason: str):
        return self._call("POST", f"{self.root}/{import_id}/review", json={"mode": mode, "reason": reason})


def _refused(what: str, status: int, body: Any) -> BatchError:
    detail = body.get("detail", body) if isinstance(body, dict) else body
    text = detail if isinstance(detail, str) else json.dumps(detail, indent=2, ensure_ascii=False)
    return BatchError(f"{what}: HTTP {status}\n{text}")


def _review_failure(mode: str, body: dict[str, Any]) -> BatchError:
    review = body.get("review") or {}
    failed = next((s for s in review.get("steps") or [] if not s.get("ok")), None)
    return BatchError(f"review {mode} stopped: "
                      + json.dumps(failed or review, indent=2, ensure_ascii=False))


# ── run ─────────────────────────────────────────────────────────────────────

class Runner:
    def __init__(self, api: Api, state_path: Path, *, repo_root: Path = REPO_ROOT,
                 linter: Callable[..., dict[str, Any]] = run_linter,
                 sleep: Callable[[float], None] = time.sleep, clock: Callable[[], float] = time.monotonic,
                 out=print):
        self.api, self.state_path, self.repo_root = api, state_path, repo_root
        self.linter = linter
        self.sleep, self.clock, self.out = sleep, clock, out
        self.state = load_state(state_path)

    def _mark(self, key: str, **fields) -> dict[str, Any]:
        entry = self.state["packs"].setdefault(key, {})
        entry.update(fields, updated_at=_now())
        save_state(self.state_path, self.state)
        return entry

    def run(self, packs_dir: Path, pdf_root: Path) -> int:
        index = PdfIndex(pdf_root)
        packs = list_packs(packs_dir)
        if not packs:
            raise UsageError(f"no *.json packs in {packs_dir}")
        for pack_path in packs:
            key = pack_path.name
            try:
                self.run_pack(key, pack_path, index)
            except BatchError as exc:
                self._mark(key, error=str(exc))
                self.out(f"FAILED {key} at step after "
                         f"'{self.state['packs'][key].get('step') or 'start'}':\n{exc}")
                self.out(f"Batch stopped. Fix it and re-run with the same --state to resume.")
                return 1
        self.out(f"Batch {self.state['batch']}: {len(packs)} pack(s) at 'submitted' or later. "
                 f"After sign-off: comp_pack_batch.py publish --state {self.state_path} "
                 f"--signed-off-by \"<name>\"")
        return 0

    def run_pack(self, key: str, pack_path: Path, index: PdfIndex) -> None:
        entry = self.state["packs"].get(key) or {}
        pack_sha = sha256_file(pack_path)
        changed = entry.get("pack_sha256") not in (None, pack_sha)
        failed_import = entry.get("failed_import_id")
        if failed_import and entry.get("import_id") == failed_import:
            if not changed:
                raise BatchError(f"import {failed_import} failed its evidence check; fix the pack "
                                 "and re-run (an unchanged pack is not staged again)")
            # A corrected pack is staged anew; the server supersedes the failed import.
            entry = self._mark(key, import_id=None, step=None,
                               previous_imports=[*(entry.get("previous_imports") or []), failed_import])
        elif entry.get("import_id") and changed:
            raise BatchError("the pack changed after it was staged (import "
                             f"{entry['import_id']}); restore it or start a new --state")
        step = entry.get("step")
        if _step_index(step) >= _step_index("submitted"):
            self.out(f"skip {key}: already {step}")
            return
        entry = self._mark(key, pack=str(pack_path), pack_sha256=pack_sha, error=None)

        if not entry.get("import_id"):
            pack = read_pack(pack_path)
            pdf_path = index.find(str((pack.get("source") or {}).get("pdf_sha256") or ""))
            extra = stage_files(pack, self.repo_root)
            report = self.linter(pack_path, self.repo_root)
            if not report.get("ok"):
                raise BatchError(_lint_failure(report))
            entry = self._mark(key, step="linted", pdf=str(pdf_path))
            status, body = self.api.stage(pack_path, pdf_path, extra)
            if status >= 400 or not isinstance(body, dict) or not body.get("import_id"):
                raise _refused("stage refused", status, body)
            entry = self._mark(key, step="staged", import_id=body["import_id"],
                               existing=bool(body.get("existing")))
            self.out(f"{key}: staged {body['import_id']} ({body.get('status')})"
                     + (" — existing import reused" if body.get("existing") else ""))
            if body.get("status") == "failed":
                self._mark(key, failed_import_id=body["import_id"])
                raise BatchError("staged import is failed:\n" + json.dumps(
                    (body.get("report") or {}).get("evidence"), indent=2, ensure_ascii=False))

        import_id = entry["import_id"]
        if _step_index(entry.get("step")) < _step_index("ready"):
            server_status = self._wait_ready(key, import_id)
            entry = self._mark(key, step="committed" if server_status == "committed" else "ready")

        if _step_index(entry.get("step")) < _step_index("committed"):
            status, body = self.api.commit(import_id)
            if status >= 400 or not isinstance(body, dict) or body.get("status") != "committed":
                raise _refused("commit refused", status, body)
            entry = self._mark(key, step="committed")
            self.out(f"{key}: committed {import_id}")

        reason = f"EI-VC-4 batch {self.state['batch']}: {key}"
        status, body = self.api.review(import_id, "submit", reason)
        if status >= 400 or not isinstance(body, dict):
            raise _refused("review submit refused", status, body)
        if not (body.get("review") or {}).get("ok"):
            raise _review_failure("submit", body)
        self._mark(key, step="submitted")
        self.out(f"{key}: submitted for review")

    def _wait_ready(self, key: str, import_id: str) -> str:
        deadline = self.clock() + POLL_LIMIT_SECONDS
        while True:
            status, body = self.api.status(import_id)
            if status >= 400 or not isinstance(body, dict):
                raise _refused("status refused", status, body)
            server_status = body.get("status")
            if server_status in ("ready", "committed"):
                return server_status
            if server_status == "failed":
                self._mark(key, failed_import_id=import_id)
                evidence = (body.get("report") or {}).get("evidence") or body.get("report")
                raise BatchError("evidence check failed on the server's pages:\n"
                                 + json.dumps(evidence, indent=2, ensure_ascii=False))
            if server_status != "awaiting_extraction":
                raise BatchError(f"import {import_id} is '{server_status}', not awaiting_extraction/ready")
            if self.clock() >= deadline:
                extraction = (body.get("report") or {}).get("extraction")
                raise BatchError(f"still awaiting_extraction after {POLL_LIMIT_SECONDS // 60} min: "
                                 + json.dumps(extraction, ensure_ascii=False))
            self.out(f"{key}: awaiting extraction; next check in {POLL_SECONDS} s")
            self.sleep(POLL_SECONDS)


def publish(api: Api, state_path: Path, signed_off_by: str, out=print) -> int:
    if not state_path.exists():
        raise UsageError(f"state file not found: {state_path}")
    name = signed_off_by.strip()
    if not name:
        raise UsageError("--signed-off-by must name the person who signed off")
    state = load_state(state_path)
    reason = f"EI-VC-4 batch publish, signed off by {name}"
    count = 0
    for key in sorted(state["packs"]):
        entry = state["packs"][key]
        if entry.get("step") != "submitted":
            continue
        status, body = api.review(entry["import_id"], "publish", reason)
        try:
            if status >= 400 or not isinstance(body, dict):
                raise _refused("review publish refused", status, body)
            if not (body.get("review") or {}).get("ok"):
                raise _review_failure("publish", body)
        except BatchError as exc:
            entry.update(error=str(exc), updated_at=_now())
            save_state(state_path, state)
            out(f"FAILED {key}:\n{exc}\nPublish stopped.")
            return 1
        entry.update(step="published", error=None, signed_off_by=name, updated_at=_now())
        save_state(state_path, state)
        count += 1
        out(f"{key}: published")
    out(f"Published {count} pack(s).")
    return 0


# ── report ──────────────────────────────────────────────────────────────────

def _fmt(value: Any) -> str:
    return "" if value is None else str(value)


def mapping_rows(pack: dict[str, Any]) -> list[dict[str, Any]]:
    """One row per (metric, category) value, with a duplicate flag when another
    category of the same metric and field carries the same value."""
    rows: list[dict[str, Any]] = []
    for metric in pack.get("metrics") or []:
        scope = {"kind": metric.get("kind"), "phase": metric.get("phase_slug") or "-",
                 "stream": metric.get("stream_key") or "-"}
        groups: list[tuple[str, dict[str, Any]]] = []
        if metric.get("vacancy_total") is not None:
            rows.append({**scope, "field": "vacancy_total", "category": "(total)",
                         "value": metric["vacancy_total"], "shared_with": []})
        if metric.get("vacancy_by_category"):
            groups.append(("vacancy_by_category", dict(metric["vacancy_by_category"])))
        if metric.get("cutoff_by_category"):
            groups.append(("cutoff_by_category", {
                code: (v.get("marks") if isinstance(v, dict) else v)
                for code, v in metric["cutoff_by_category"].items()}))
        for field, values in groups:
            for code, value in values.items():
                shared = [c for c, v in values.items() if c != code and v is not None and v == value]
                rows.append({**scope, "field": field, "category": code, "value": value,
                             "shared_with": shared})
    return rows


def render_report(packs: list[tuple[str, dict[str, Any]]], batch: str) -> str:
    lines = [f"# Competition pack mapping — {batch}", "",
             "Every value a pack carries, by metric and category. **DUP** marks a value "
             "two or more categories of the same metric share; check each against the "
             "quote before sign-off (it may be genuine).", ""]
    total_dups = 0
    for name, pack in packs:
        cycle = pack.get("cycle") or {}
        lines += [f"## {name}", "",
                  f"exam `{pack.get('exam_slug')}` · cycle {cycle.get('year')}"
                  + (f" ({cycle['cycle_name']})" if cycle.get("cycle_name") else "")
                  + f" · {(pack.get('source') or {}).get('document_kind')}", "",
                  "| metric | phase | stream | field | category | value | flag |",
                  "|---|---|---|---|---|---|---|"]
        for row in mapping_rows(pack):
            flag = ""
            if row["shared_with"]:
                total_dups += 1
                flag = "DUP with " + ", ".join(row["shared_with"])
            lines.append(f"| {row['kind']} | {row['phase']} | {row['stream']} | {row['field']} | "
                         f"{row['category']} | {_fmt(row['value'])} | {flag} |")
        lines.append("")
    lines.append(f"{len(packs)} pack(s); {total_dups} row(s) flagged DUP.")
    return "\n".join(lines) + "\n"


def report(packs_dir: Path, batch: str | None = None, out=print) -> tuple[int, Path]:
    paths = list_packs(packs_dir)
    if not paths:
        raise UsageError(f"no *.json packs in {packs_dir}")
    loaded = []
    for path in paths:
        try:
            loaded.append((path.name, read_pack(path)))
        except BatchError as exc:
            raise UsageError(str(exc)) from exc
    name = batch or packs_dir.resolve().name
    text = render_report(loaded, name)
    target = packs_dir.resolve().parent / "reports" / f"{name}_mapping.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    out(text)
    out(f"Written: {target}")
    return 0, target


# ── validate (offline) ──────────────────────────────────────────────────────

def validate(packs_dirs: list[Path], pdf_root: Path, *, repo_root: Path = REPO_ROOT,
             checker: Callable[..., dict[str, Any]] = run_offline_check, out=print) -> int:
    """Check every pack of every directory; never stops early. 0 when all pass."""
    index = PdfIndex(pdf_root)
    paths = [p for d in packs_dirs for p in list_packs(d)]
    if not paths:
        raise UsageError("no *.json packs in " + ", ".join(str(d) for d in packs_dirs))
    failed = 0
    for path in paths:
        label = f"{path.parent.name}/{path.name}"
        try:
            pack = read_pack(path)
            pdf = index.find(str((pack.get("source") or {}).get("pdf_sha256") or ""))
        except BatchError as exc:
            failed += 1
            out(f"FAIL {label}: {exc}")
            continue
        report = checker(path, pdf, repo_root)
        evidence = (report.get("summary") or {}).get("evidence")
        if report.get("ok"):
            out(f"ok   {label}: {evidence} evidence entries on {pdf.name}")
            continue
        failed += 1
        out(f"FAIL {label} ({pdf.name}):")
        for issue in report.get("errors") or []:
            out(f"  [{issue.get('code')}] {issue.get('path')}: {issue.get('message')}")
    out(f"{len(paths)} pack(s) checked, {failed} failed.")
    return 1 if failed else 0


# ── CLI ─────────────────────────────────────────────────────────────────────

def _api_from_env() -> Api:
    token = os.environ.get("COMP_PACK_ADMIN_TOKEN", "").strip()
    if not token:
        raise UsageError("Set COMP_PACK_ADMIN_TOKEN to an admin access token first.")
    base = os.environ.get("COMP_PACK_API_URL", "").strip() or "http://localhost:8000"
    return Api(base, token)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="comp_pack_batch.py", description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p_run = sub.add_parser("run", help="lint, stage, commit and submit every pack in a directory")
    p_run.add_argument("--packs", type=Path, required=True)
    p_run.add_argument("--pdf-root", type=Path, required=True)
    p_run.add_argument("--state", type=Path, required=True)
    p_pub = sub.add_parser("publish", help="publish every submitted pack in a state file")
    p_pub.add_argument("--state", type=Path, required=True)
    p_pub.add_argument("--signed-off-by", required=True)
    p_rep = sub.add_parser("report", help="category mapping table with duplicate flags (no network)")
    p_rep.add_argument("--packs", type=Path, required=True)
    p_rep.add_argument("--batch", default=None, help="report name (default: the packs directory name)")
    p_val = sub.add_parser("validate", help="offline server check of every pack against its PDF (no network)")
    p_val.add_argument("--packs", type=Path, action="append", required=True,
                       help="pack directory (repeat for several)")
    p_val.add_argument("--pdf-root", type=Path, required=True)
    args = parser.parse_args(argv)

    try:
        if args.command == "report":
            return report(args.packs, args.batch)[0]
        if args.command == "validate":
            return validate(args.packs, args.pdf_root)
        api = _api_from_env()
        if args.command == "run":
            return Runner(api, args.state).run(args.packs, args.pdf_root)
        return publish(api, args.state, args.signed_off_by)
    except UsageError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
