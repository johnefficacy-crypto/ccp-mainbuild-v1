#!/usr/bin/env python3
r"""EI-VC-4 — operator-run downloader for official source PDFs (VC-D22, VC-D26).

    python scripts/fetch_sources.py <list.csv> --root D:\GovtExamAgent\Resources\Notifications
        [--allowlist workbench/competition/sources/official_domains.txt]

CSV columns: exam_slug, cycle_year, document_kind, url, file_name, notes, original_url.
Each row's url is downloaded to <root>/<exam_slug>/results/<file_name>:

  * a direct url's host must end in .gov.in or .nic.in or be (a subdomain of) a
    domain in the allowlist file; original_url is blank or equals url;
  * a Wayback copy, https://web.archive.org/web/<timestamp>[id_]/<original-url>
    (VC-D26), is accepted only when <original-url>'s host passes the same rule,
    and original_url must equal that embedded <original-url>. It is fetched in
    the id_ form (the raw archived bytes, no Wayback toolbar). web.archive.org
    itself is never on the allowlist;
  * redirects are followed one hop at a time and every hop is checked: a direct
    row may only reach official hosts; an archive row may also stay on
    web.archive.org, but only on a /web/<timestamp>[id_]/ URL whose embedded
    original is official (rewritten to id_ again);
  * the response must be Content-Type application/pdf AND start with %PDF-;
  * a row whose target file already exists is not requested at all: it is
    reported "exists" with the local file's size and sha256 (EI-DATA-3). With
    --refetch the row is downloaded again and compared: the same bytes are kept
    ("exists"); different bytes go to <file_name>.conflict and are reported. An
    earlier conflict download is never replaced: different bytes go to the next
    free <file_name>.conflict.<n>; bytes already kept in a conflict file are reused;
  * one request at a time, browser User-Agent, 3 attempts. A retryable failure
    (network error, HTTP 5xx, 429) waits with exponential backoff (2 s, 4 s; 15 s,
    30 s for web.archive.org); a 429/503 Retry-After (seconds or HTTP date) is
    honoured when longer, capped at 300 s;
  * consecutive requests to web.archive.org are spaced at least 5 s apart
    (EI-DATA-3: the archive rate-limits bursts).

Writes <list.csv>.result.csv: the input columns (original_url filled with url
for a direct row) + fetched_url (the URL that served the bytes), status, bytes,
sha256, detail. Exit 0 when every row is downloaded/exists, else 1.
"""
from __future__ import annotations

import argparse
import csv
import email.utils
import hashlib
import re
import sys
import time
from pathlib import Path
from typing import Callable
from urllib.parse import urljoin, urlsplit

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ALLOWLIST = REPO_ROOT / "workbench" / "competition" / "sources" / "official_domains.txt"
COLUMNS = ("exam_slug", "cycle_year", "document_kind", "url", "file_name", "notes", "original_url")
RESULT_COLUMNS = (*COLUMNS, "fetched_url", "status", "bytes", "sha256", "detail")
GOV_SUFFIXES = (".gov.in", ".nic.in")
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
RETRIES = 3
BACKOFF_SECONDS = 2.0
ARCHIVE_BACKOFF_SECONDS = 15.0
ARCHIVE_DELAY_SECONDS = 5.0
MAX_RETRY_AFTER_SECONDS = 300.0
MAX_REDIRECTS = 10
TIMEOUT = 120
_SAFE_PART = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,199}$")

WAYBACK_HOST = "web.archive.org"
# https://web.archive.org/web/<timestamp>[id_]/<http(s) original url>. Any other
# Wayback form (if_/im_/js_ modifiers, wildcards, /save/, a scheme-less
# original) is refused.
_WAYBACK = re.compile(r"^https?://web\.archive\.org/web/(\d{1,14})(id_)?/(https?://.+)$", re.IGNORECASE)


class FetchError(Exception):
    """This row is refused or failed; the message goes into the result CSV."""

    def __init__(self, status: str, detail: str, retry_after: float | None = None):
        super().__init__(detail)
        self.status = status
        self.detail = detail
        self.retry_after = retry_after


class ArchivePacer:
    """Spaces consecutive web.archive.org requests ``ARCHIVE_DELAY_SECONDS``
    apart; requests to any other host pass straight through."""

    def __init__(self, sleep: Callable[[float], None] = time.sleep,
                 clock: Callable[[], float] = time.monotonic, delay: float = ARCHIVE_DELAY_SECONDS):
        self.sleep, self.clock, self.delay = sleep, clock, delay
        self._last: float | None = None

    def before(self, url: str) -> None:
        if not is_wayback(url):
            return
        if self._last is not None:
            wait = self.delay - (self.clock() - self._last)
            if wait > 0:
                self.sleep(wait)
        self._last = self.clock()


def parse_retry_after(value: str | None, now: Callable[[], float] = time.time) -> float | None:
    """Seconds to wait from a Retry-After header (delta-seconds or HTTP date);
    None when absent or unparseable."""
    value = (value or "").strip()
    if not value:
        return None
    if value.isdigit():
        return float(value)
    try:
        when = email.utils.parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    if when is None or when.tzinfo is None:
        return None
    return max(0.0, when.timestamp() - now())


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


def is_wayback(url: str) -> bool:
    try:
        return (urlsplit(url).hostname or "").lower() == WAYBACK_HOST
    except ValueError:
        return False


def parse_wayback(url: str, allowlist: list[str]) -> tuple[str, str]:
    """``(id_ url, embedded original url)`` for a Wayback copy of an official
    URL; refuses any other Wayback form and any non-official original."""
    match = _WAYBACK.match(url)
    if not match:
        raise FetchError("refused_url", "unsupported Wayback URL; use "
                                        "https://web.archive.org/web/<timestamp>[id_]/<original-url>")
    timestamp, _, original = match.groups()
    try:
        _check_url(original, allowlist)
    except FetchError as exc:
        raise FetchError(exc.status, f"archived original {original!r}: {exc.detail}") from None
    return f"https://{WAYBACK_HOST}/web/{timestamp}id_/{original}", original


def _hop(url: str, allowlist: list[str], archive: bool) -> str:
    """The URL to request for one hop, after its checks."""
    if archive and is_wayback(url):
        return parse_wayback(url, allowlist)[0]
    _check_url(url, allowlist)
    return url


def _target(root: Path, row: dict[str, str]) -> Path:
    slug, name = (row.get("exam_slug") or "").strip(), (row.get("file_name") or "").strip()
    if not _SAFE_PART.match(slug) or not _SAFE_PART.match(name):
        raise FetchError("refused_row", "exam_slug / file_name must be plain names "
                                        "(letters, digits, . _ -)")
    if not name.lower().endswith(".pdf"):
        raise FetchError("refused_row", "file_name must end in .pdf")
    return root / slug / "results" / name


def resolve_row(row: dict[str, str], allowlist: list[str]) -> tuple[str, str, bool]:
    """``(url to request, original url, is archive)`` after the row's checks."""
    url = (row.get("url") or "").strip()
    given = (row.get("original_url") or "").strip()
    if is_wayback(url):
        fetch_url, original = parse_wayback(url, allowlist)
        if given != original:
            raise FetchError("refused_row", f"original_url {given or '(blank)'!r} does not equal the "
                                            f"archived original {original!r}")
        return fetch_url, original, True
    _check_url(url, allowlist)
    if given and given != url:
        raise FetchError("refused_row", f"original_url {given!r} is set on a direct row and differs "
                                        "from url (leave it blank or equal to url)")
    return url, url, False


def retry_delay(attempt: int, archive: bool, retry_after: float | None) -> float:
    """Wait before attempt ``attempt + 1``: exponential backoff, or the server's
    Retry-After when that is longer, never more than ``MAX_RETRY_AFTER_SECONDS``."""
    base = ARCHIVE_BACKOFF_SECONDS if archive else BACKOFF_SECONDS
    delay = base * (2 ** (attempt - 1))
    if retry_after is not None:
        delay = max(delay, retry_after)
    return min(delay, MAX_RETRY_AFTER_SECONDS)


def download(session, url: str, allowlist: list[str], *, archive: bool = False,
             sleep: Callable[[float], None] = time.sleep,
             pacer: ArchivePacer | None = None) -> tuple[bytes, str]:
    """GET with manual redirects (each hop checked) and retries.
    Returns the bytes and the URL that served them."""
    last: FetchError | None = None
    for attempt in range(1, RETRIES + 1):
        try:
            return _download_once(session, url, allowlist, archive, pacer)
        except FetchError as exc:
            if exc.status != "http_error":
                raise
            last = exc
        if attempt < RETRIES:
            sleep(retry_delay(attempt, archive, last.retry_after))
    assert last is not None
    raise last


def _download_once(session, url: str, allowlist: list[str], archive: bool,
                   pacer: ArchivePacer | None = None) -> tuple[bytes, str]:
    current = url
    for _ in range(MAX_REDIRECTS + 1):
        current = _hop(current, allowlist, archive)
        if pacer is not None:
            pacer.before(current)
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
            retry_after = None
            if resp.status_code in (429, 503):
                retry_after = parse_retry_after(resp.headers.get("Retry-After"))
            detail = f"HTTP {resp.status_code}"
            if retry_after is not None:
                detail += f" (Retry-After {retry_after:g} s)"
            raise FetchError("http_error", detail, retry_after)
        if resp.status_code >= 400:
            raise FetchError("http_refused", f"HTTP {resp.status_code}")
        content_type = (resp.headers.get("Content-Type") or "").split(";", 1)[0].strip().lower()
        if content_type not in ("application/pdf", "application/x-pdf"):
            raise FetchError("not_pdf", f"Content-Type {content_type or 'missing'!r} is not PDF")
        data = resp.content
        if not data.startswith(b"%PDF-"):
            raise FetchError("not_pdf", "body does not start with %PDF-")
        return data, current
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
              sleep: Callable[[float], None] = time.sleep, refetch: bool = False,
              pacer: ArchivePacer | None = None) -> dict[str, str]:
    result = {c: row.get(c) or "" for c in COLUMNS}
    result["fetched_url"] = ""
    try:
        target = _target(root, row)
        fetch_url, original, archive = resolve_row(row, allowlist)
        result["original_url"] = original
        if target.exists() and not refetch:
            local = target.read_bytes()
            return {**result, "status": "exists", "bytes": str(len(local)),
                    "sha256": hashlib.sha256(local).hexdigest(),
                    "detail": f"{target} already present; not requested"}
        data, served_by = download(session, fetch_url, allowlist, archive=archive, sleep=sleep, pacer=pacer)
    except FetchError as exc:
        return {**result, "status": exc.status, "bytes": "", "sha256": "", "detail": exc.detail}
    sha = hashlib.sha256(data).hexdigest()
    out = {**result, "fetched_url": served_by, "bytes": str(len(data)), "sha256": sha}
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
        sleep: Callable[[float], None] = time.sleep, out=print, refetch: bool = False,
        clock: Callable[[], float] = time.monotonic) -> int:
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
    pacer = ArchivePacer(sleep=sleep, clock=clock)
    for row in rows:
        res = fetch_row(session, row, root, allowlist, sleep=sleep, refetch=refetch, pacer=pacer)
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
    parser.add_argument("--refetch", action="store_true",
                        help="download rows whose file already exists and compare the bytes")
    args = parser.parse_args(argv)
    if not args.csv.is_file():
        print(f"error: CSV not found: {args.csv}", file=sys.stderr)
        return 2
    return run(args.csv, args.root, args.allowlist, refetch=args.refetch)


if __name__ == "__main__":
    raise SystemExit(main())
