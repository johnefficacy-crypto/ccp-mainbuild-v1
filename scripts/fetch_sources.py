#!/usr/bin/env python3
r"""EI-VC-4 — operator-run downloader for official source PDFs (VC-D22).

    python scripts/fetch_sources.py <list.csv> --root D:\GovtExamAgent\Resources\Notifications
        [--allowlist workbench/competition/sources/official_domains.txt]

CSV columns: exam_slug, cycle_year, document_kind, url, file_name, notes.
Each row's url is downloaded to <root>/<exam_slug>/results/<file_name>:

  * redirects are followed; every hop's host must end in .gov.in or .nic.in or
    be (a subdomain of) a domain in the allowlist file;
  * the response must be Content-Type application/pdf AND start with %PDF-;
  * an existing file with the same bytes is kept ("exists"); with different
    bytes the download goes to <file_name>.conflict and is reported. An earlier
    conflict download is never replaced: different bytes go to the next free
    <file_name>.conflict.<n>; bytes already kept in a conflict file are reused;
  * one request at a time, browser User-Agent, 3 retries with backoff.

Writes <list.csv>.result.csv: the input columns + status, bytes, sha256, detail.
Exit 0 when every row is downloaded/exists, else 1.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import re
import sys
import time
from pathlib import Path
from typing import Callable
from urllib.parse import urljoin, urlsplit

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ALLOWLIST = REPO_ROOT / "workbench" / "competition" / "sources" / "official_domains.txt"
COLUMNS = ("exam_slug", "cycle_year", "document_kind", "url", "file_name", "notes")
RESULT_COLUMNS = (*COLUMNS, "status", "bytes", "sha256", "detail")
GOV_SUFFIXES = (".gov.in", ".nic.in")
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
RETRIES = 3
BACKOFF_SECONDS = 2.0
MAX_REDIRECTS = 10
TIMEOUT = 120
_SAFE_PART = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,199}$")


class FetchError(Exception):
    """This row is refused or failed; the message goes into the result CSV."""

    def __init__(self, status: str, detail: str):
        super().__init__(detail)
        self.status = status
        self.detail = detail


def load_allowlist(path: Path) -> list[str]:
    if not path.is_file():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip().lower().lstrip(".")
        if line:
            out.append(line)
    return out


def host_allowed(host: str | None, allowlist: list[str]) -> bool:
    host = (host or "").lower().rstrip(".")
    if not host:
        return False
    if host.endswith(GOV_SUFFIXES):
        return True
    return any(host == d or host.endswith("." + d) for d in allowlist)


def _check_url(url: str, allowlist: list[str]) -> None:
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https"):
        raise FetchError("refused_url", f"not an http(s) url: {url}")
    if not host_allowed(parts.hostname, allowlist):
        raise FetchError("refused_host", f"host {parts.hostname!r} is not .gov.in / .nic.in "
                                         "or in the official domain allowlist")


def _target(root: Path, row: dict[str, str]) -> Path:
    slug, name = (row.get("exam_slug") or "").strip(), (row.get("file_name") or "").strip()
    if not _SAFE_PART.match(slug) or not _SAFE_PART.match(name):
        raise FetchError("refused_row", "exam_slug / file_name must be plain names "
                                        "(letters, digits, . _ -)")
    if not name.lower().endswith(".pdf"):
        raise FetchError("refused_row", "file_name must end in .pdf")
    return root / slug / "results" / name


def download(session, url: str, allowlist: list[str], *,
             sleep: Callable[[float], None] = time.sleep) -> bytes:
    """GET with manual redirects (each hop's host checked) and retries."""
    last: FetchError | None = None
    for attempt in range(1, RETRIES + 1):
        try:
            return _download_once(session, url, allowlist)
        except FetchError as exc:
            if exc.status != "http_error":
                raise
            last = exc
        if attempt < RETRIES:
            sleep(BACKOFF_SECONDS * (2 ** (attempt - 1)))
    assert last is not None
    raise last


def _download_once(session, url: str, allowlist: list[str]) -> bytes:
    current = url
    for _ in range(MAX_REDIRECTS + 1):
        _check_url(current, allowlist)
        try:
            resp = session.get(current, headers={"User-Agent": USER_AGENT, "Accept": "application/pdf,*/*"},
                               timeout=TIMEOUT, allow_redirects=False)
        except Exception as exc:  # noqa: BLE001 — network errors are retried
            raise FetchError("http_error", f"{type(exc).__name__}: {exc}") from None
        if resp.status_code in (301, 302, 303, 307, 308):
            location = resp.headers.get("Location")
            if not location:
                raise FetchError("http_error", f"HTTP {resp.status_code} without Location")
            current = urljoin(current, location)
            continue
        if resp.status_code >= 500 or resp.status_code == 429:
            raise FetchError("http_error", f"HTTP {resp.status_code}")
        if resp.status_code >= 400:
            raise FetchError("http_refused", f"HTTP {resp.status_code}")
        content_type = (resp.headers.get("Content-Type") or "").split(";", 1)[0].strip().lower()
        if content_type not in ("application/pdf", "application/x-pdf"):
            raise FetchError("not_pdf", f"Content-Type {content_type or 'missing'!r} is not PDF")
        data = resp.content
        if not data.startswith(b"%PDF-"):
            raise FetchError("not_pdf", "body does not start with %PDF-")
        return data
    raise FetchError("http_error", f"more than {MAX_REDIRECTS} redirects")


def _keep_conflict(target: Path, data: bytes, sha: str) -> Path:
    """Write ``data`` beside ``target`` without replacing any earlier conflict
    download: ``<name>.conflict``, then ``<name>.conflict.2``, ``.3``, ...
    A conflict file that already holds these bytes is reused."""
    n = 1
    while True:
        suffix = ".conflict" if n == 1 else f".conflict.{n}"
        candidate = target.with_name(target.name + suffix)
        if not candidate.exists():
            candidate.write_bytes(data)
            return candidate
        if hashlib.sha256(candidate.read_bytes()).hexdigest() == sha:
            return candidate
        n += 1


def fetch_row(session, row: dict[str, str], root: Path, allowlist: list[str], *,
              sleep: Callable[[float], None] = time.sleep) -> dict[str, str]:
    result = {c: row.get(c, "") for c in COLUMNS}
    try:
        target = _target(root, row)
        url = (row.get("url") or "").strip()
        _check_url(url, allowlist)
        data = download(session, url, allowlist, sleep=sleep)
    except FetchError as exc:
        return {**result, "status": exc.status, "bytes": "", "sha256": "", "detail": exc.detail}
    sha = hashlib.sha256(data).hexdigest()
    out = {**result, "bytes": str(len(data)), "sha256": sha}
    if target.exists():
        if hashlib.sha256(target.read_bytes()).hexdigest() == sha:
            return {**out, "status": "exists", "detail": str(target)}
        conflict = _keep_conflict(target, data, sha)
        return {**out, "status": "conflict",
                "detail": f"{target} has different bytes; download kept as {conflict}"}
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(target.name + ".part")
    tmp.write_bytes(data)
    tmp.replace(target)
    return {**out, "status": "downloaded", "detail": str(target)}


def run(csv_path: Path, root: Path, allowlist_path: Path, session=None, *,
        sleep: Callable[[float], None] = time.sleep, out=print) -> int:
    if session is None:
        import requests

        session = requests.Session()
    allowlist = load_allowlist(allowlist_path)
    with csv_path.open(newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            out(f"error: CSV is missing columns: {', '.join(missing)}")
            return 2
        rows = list(reader)
    results = []
    for row in rows:
        res = fetch_row(session, row, root, allowlist, sleep=sleep)
        results.append(res)
        out(f"{res['status']:<12} {res['exam_slug']}/{res['file_name']}  {res['detail']}")
    result_path = csv_path.with_name(csv_path.name + ".result.csv")
    with result_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=RESULT_COLUMNS)
        writer.writeheader()
        writer.writerows(results)
    bad = [r for r in results if r["status"] not in ("downloaded", "exists")]
    out(f"{len(results)} row(s); {len(bad)} not downloaded. Results: {result_path}")
    return 1 if bad else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="fetch_sources.py", description=__doc__.split("\n\n")[0])
    parser.add_argument("csv", type=Path)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--allowlist", type=Path, default=DEFAULT_ALLOWLIST)
    args = parser.parse_args(argv)
    if not args.csv.is_file():
        print(f"error: CSV not found: {args.csv}", file=sys.stderr)
        return 2
    return run(args.csv, args.root, args.allowlist)


if __name__ == "__main__":
    raise SystemExit(main())
