#!/usr/bin/env python3
"""CYC-1 — post an exam-cycle CSV to the bulk-import endpoint and print the report.

Dry-run is the default; nothing is written unless ``--commit`` is passed.

    # bash
    export CCP_API_BASE=https://<host>
    export CCP_ADMIN_JWT=<admin access token>
    python scripts/cycles_bulk_import.py workbench/cycles/my_cycles.csv --reviewer "R. Reviewer"

    # PowerShell
    $env:CCP_API_BASE = "https://<host>"
    $env:CCP_ADMIN_JWT = "<admin access token>"
    python scripts\\cycles_bulk_import.py workbench\\cycles\\my_cycles.csv --reviewer "R. Reviewer"
    python scripts\\cycles_bulk_import.py workbench\\cycles\\my_cycles.csv --reviewer "R. Reviewer" `
        --author-id <uuid of the admin who prepared the CSV> --commit

``--author-id`` is needed whenever a row creates a cycle or re-verifies a cycle
that has no recorded author: ``review_exam_cycle()`` refuses to verify a cycle
whose author is unknown or is the admin running the import.

Exit codes: 0 = report clean (and committed, with --commit); 1 = rows have
errors or the server refused/failed; 2 = usage / environment problem.

Standard library only — no ``pip install`` needed.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

ENDPOINT = "/api/admin/exam-intelligence-cms/exam-cycles/bulk-import"
DEFAULT_TIMEOUT = 180  # the API cold-starts on an idle free instance


def build_url(base: str, *, mode: str, reviewer: str, author_id: str | None) -> str:
    params = {"mode": mode, "reviewer": reviewer}
    if author_id:
        params["author_id"] = author_id
    return f"{base.rstrip('/')}{ENDPOINT}?{urllib.parse.urlencode(params)}"


def post_csv(url: str, token: str, content: bytes, timeout: int = DEFAULT_TIMEOUT) -> tuple[int, Any]:
    req = urllib.request.Request(
        url, data=content, method="POST",
        headers={"Authorization": f"Bearer {token}",
                 "Content-Type": "text/csv; charset=utf-8",
                 "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 - operator-supplied base URL
            status, raw = resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        status, raw = exc.code, exc.read()
    try:
        return status, json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return status, {"detail": raw.decode("utf-8", errors="replace")[:500]}


def extract_report(status: int, payload: Any) -> tuple[dict[str, Any] | None, str | None]:
    """Return ``(report, message)`` from a 200 body or a 422 commit refusal."""
    if status == 200 and isinstance(payload, dict) and "rows" in payload:
        return payload, None
    detail = payload.get("detail") if isinstance(payload, dict) else payload
    if isinstance(detail, dict):
        report = detail.get("report")
        message = detail.get("message")
        if detail.get("rollback_errors"):
            message = f"{message} | ROLLBACK INCOMPLETE: {detail['rollback_errors']}"
        elif "rolled_back" in detail:
            message = f"{message} | rolled back: {detail['rolled_back']}"
        return (report if isinstance(report, dict) else None), message
    return None, str(detail)


def format_report(report: dict[str, Any]) -> str:
    lines: list[str] = []
    t = report.get("totals", {})
    lines.append(
        f"mode={report.get('mode')} committed={report.get('committed')} "
        f"reviewer={report.get('reviewer')!r} author_id={report.get('author_id')}"
    )
    lines.append(
        f"rows={t.get('rows', 0)}  create={t.get('create', 0)}  update={t.get('update', 0)}  "
        f"skip={t.get('skip', 0)}  error={t.get('error', 0)}"
    )
    for row in report.get("rows", []):
        lines.append(
            f"line {row.get('row_num')}: {str(row.get('action', '')).upper():6} "
            f"{row.get('exam_slug')} / {row.get('cycle_name')}"
            + (f"  [{row['cycle_id']}]" if row.get("cycle_id") else "")
        )
        for field, change in (row.get("diffs") or {}).items():
            lines.append(f"    {field}: {change.get('from')!r} -> {change.get('to')!r}")
        for err in row.get("errors") or []:
            lines.append(f"    ERROR {err}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("csv_path", help="CSV file (see workbench/cycles/CYC_TEMPLATE.csv)")
    ap.add_argument("--reviewer", required=True, help="who reviewed the CSV (recorded in the audit trail)")
    ap.add_argument("--author-id", help="UUID of the admin who prepared the CSV")
    ap.add_argument("--commit", action="store_true", help="write the rows (default: dry-run)")
    ap.add_argument("--api-base", help="API base URL (default: $CCP_API_BASE)")
    ap.add_argument("--json", action="store_true", help="print the raw JSON response")
    ap.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    args = ap.parse_args(argv)

    for stream in (sys.stdout, sys.stderr):  # Windows consoles default to cp1252
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    base = args.api_base or os.environ.get("CCP_API_BASE")
    token = os.environ.get("CCP_ADMIN_JWT", "")
    if not base or not token:
        print("error: set CCP_API_BASE and CCP_ADMIN_JWT", file=sys.stderr)
        return 2
    try:
        with open(args.csv_path, "rb") as fh:
            content = fh.read()
    except OSError as exc:
        print(f"error: cannot read {args.csv_path}: {exc}", file=sys.stderr)
        return 2

    mode = "commit" if args.commit else "dry_run"
    url = build_url(base, mode=mode, reviewer=args.reviewer, author_id=args.author_id)
    try:
        status, payload = post_csv(url, token, content, timeout=args.timeout)
    except (urllib.error.URLError, TimeoutError) as exc:
        print(f"error: request failed: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    report, message = extract_report(status, payload)
    if report is not None and not args.json:
        print(format_report(report))
    if message:
        print(f"HTTP {status}: {message}", file=sys.stderr)
    if status != 200 or report is None or not report.get("ok"):
        return 1
    if mode == "dry_run":
        print("dry-run only - nothing was written. Re-run with --commit to apply.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
