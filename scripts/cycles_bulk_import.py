#!/usr/bin/env python3
"""CYC-1 / CYC-2 — post an exam-cycle CSV to the bulk-import endpoint and print the report.

One CSV row per (cycle, phase) — see workbench/cycles/CYC_TEMPLATE.csv. The
cycle's exam_start / exam_end are derived from the phase rows.

Two admins, one CSV. Admin A imports; admin B verifies:

    # bash
    export CCP_API_BASE=https://<host>
    export CCP_ADMIN_JWT=<admin A access token>
    python scripts/cycles_bulk_import.py my_cycles.csv --reviewer "A. Admin"                  # dry-run
    python scripts/cycles_bulk_import.py my_cycles.csv --reviewer "A. Admin" --mode commit    # cycles -> reviewed

    export CCP_ADMIN_JWT=<admin B access token>
    python scripts/cycles_bulk_import.py my_cycles.csv --reviewer "B. Admin" --mode verify-dry-run
    python scripts/cycles_bulk_import.py my_cycles.csv --reviewer "B. Admin" --mode verify    # cycles -> verified

    # Single operator (CYC-SINGLE-1): one admin verifies cycles they authored when
    # ELIG_SINGLE_OPERATOR_REVIEW is on and each source_url is an official https URL
    python scripts/cycles_bulk_import.py my_cycles.csv --reviewer "A. Admin" --mode verify-dry-run --single-operator
    python scripts/cycles_bulk_import.py my_cycles.csv --reviewer "A. Admin" --mode verify --single-operator

    # PowerShell
    $env:CCP_API_BASE = "https://<host>"
    $env:CCP_ADMIN_JWT = "<admin access token>"
    python scripts\\cycles_bulk_import.py workbench\\cycles\\my_cycles.csv --reviewer "A. Admin" --mode commit

``--mode`` is one of dry-run (default) | commit | verify-dry-run | verify.
Commit never verifies. Verify writes no fields: it fails any row whose stored
cycle values or phase dates differ from the file, and any cycle the caller authored
unless ``--single-operator`` is given (verify modes only). The single-operator
dry-run lists which cycles qualify and why the others do not.

Exit codes: 0 = report clean (and applied, for commit/verify); 1 = rows have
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


MODES = ("dry-run", "commit", "verify-dry-run", "verify")


def build_url(base: str, *, mode: str, reviewer: str, single_operator: bool = False) -> str:
    params = {"mode": mode.replace("-", "_"), "reviewer": reviewer}
    if single_operator:
        params["single_operator"] = "true"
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


def format_needs_reverify(items: list[dict[str, Any]]) -> str:
    lines = [f"NEEDS RE-VERIFY ({len(items)}): these cycles were verified before the "
             "failed run and are now reviewed; a second admin must verify them again"]
    for it in items:
        lines.append(f"    {it.get('cycle_id')}  {it.get('exam_slug')}  {it.get('year')}  "
                     f"{it.get('cycle_name')}")
    return "\n".join(lines)


def extract_report(status: int, payload: Any) -> tuple[dict[str, Any] | None, str | None]:
    """Return ``(report, message)`` from a 200 body, a 422 refusal or a 500 rollback."""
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
        if detail.get("needs_reverify"):
            message = f"{message}\n{format_needs_reverify(detail['needs_reverify'])}"
        return (report if isinstance(report, dict) else None), message
    return None, str(detail)


def _format_diffs(diffs: dict[str, Any] | None, indent: str) -> list[str]:
    return [f"{indent}{field}: {change.get('from')!r} -> {change.get('to')!r}"
            for field, change in (diffs or {}).items()]


def format_report(report: dict[str, Any]) -> str:
    lines: list[str] = []
    t = report.get("totals", {})
    lines.append(
        f"mode={report.get('mode')} committed={report.get('committed')} "
        f"reviewer={report.get('reviewer')!r} today={report.get('today')} "
        f"sha256={report.get('file_sha256')}"
    )
    lines.append("  ".join(f"{k}={v}" for k, v in t.items()))
    if report.get("review_mode") == "single_operator":
        lines.extend(format_single_operator(report))
    # One block per cycle: its derived dates and every phase it will touch.
    for cyc in report.get("cycles", []):
        if cyc.get("action") == "error":
            continue
        lines.append(
            f"CYCLE {str(cyc.get('action', '')).upper():6} {cyc.get('exam_slug')} / "
            f"{cyc.get('cycle_name')}  (lines {', '.join(str(n) for n in cyc.get('row_nums', []))})"
            + (f"  [{cyc['cycle_id']}]" if cyc.get("cycle_id") else "")
        )
        lines.extend(_format_diffs(cyc.get("diffs"), "    "))
        for ph in cyc.get("phases") or []:
            where = f"line {ph['row_num']}" if ph.get("row_num") else "not in file"
            lines.append(f"    PHASE {str(ph.get('action', '')).upper():6} {ph.get('phase_name')}  ({where})")
            lines.extend(_format_diffs(ph.get("diffs"), "        "))
        for note in cyc.get("notes") or []:
            lines.append(f"    NOTE {note}")
    for row in report.get("rows", []):
        if not row.get("errors"):
            continue
        lines.append(
            f"line {row.get('row_num')}: ERROR  {row.get('exam_slug')} / {row.get('cycle_name')}"
            + (f" / {row['phase_name']}" if row.get("phase_name") else "")
        )
        for err in row["errors"]:
            lines.append(f"    ERROR {err}")
    return "\n".join(lines)


def format_single_operator(report: dict[str, Any]) -> list[str]:
    """Which cycles qualify for single-operator verify, and why the others do not."""
    cycles = report.get("cycles", [])
    so = [(c, c.get("single_operator") or {}) for c in cycles]
    ok = [c for c, s in so if s.get("qualifies")]
    done = [c for c, s in so if s.get("already_verified")]
    lines = [f"SINGLE-OPERATOR: {len(ok)} qualify, {len(done)} already verified, "
             f"{len(so) - len(ok) - len(done)} do not qualify"]
    for c, s in so:
        label = f"{c.get('exam_slug')} / {c.get('cycle_name')}"
        if s.get("qualifies"):
            lines.append(f"    QUALIFIES     {label}")
        elif s.get("already_verified"):
            lines.append(f"    ALREADY DONE  {label}")
        else:
            lines.append(f"    NOT ELIGIBLE  {label}")
            for why in s.get("why_not") or []:
                lines.append(f"        - {why}")
    return lines


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("csv_path", help="CSV file (see workbench/cycles/CYC_TEMPLATE.csv)")
    ap.add_argument("--reviewer", required=True, help="who reviewed the CSV (recorded in the audit trail)")
    ap.add_argument("--mode", choices=MODES, default="dry-run",
                    help="dry-run (default) | commit | verify-dry-run | verify")
    ap.add_argument("--single-operator", action="store_true",
                    help="verify modes only: verify cycles you authored (needs "
                         "ELIG_SINGLE_OPERATOR_REVIEW and an official https source_url)")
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

    mode = args.mode
    if args.single_operator and not mode.startswith("verify"):
        print("error: --single-operator applies to --mode verify-dry-run / verify only",
              file=sys.stderr)
        return 2
    url = build_url(base, mode=mode, reviewer=args.reviewer, single_operator=args.single_operator)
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
    if mode == "dry-run":
        print("dry-run only - nothing was written. Re-run with --mode commit to apply.")
    elif mode == "commit":
        print("committed - cycles are 'reviewed'. A second admin must run --mode verify.")
    elif mode == "verify-dry-run":
        again = " --single-operator" if args.single_operator else ""
        print(f"verify dry-run only - nothing was written. Re-run with --mode verify{again}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
