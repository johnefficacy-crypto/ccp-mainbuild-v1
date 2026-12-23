#!/usr/bin/env python3
"""VERIFY-1: read-only live verification of the go-live tech checklist.

Usage (from the repo root):

    python scripts/ops/verify_golive.py \
        --frontend https://ccp-web-demo.vercel.app \
        --api https://ccp-api-demo.onrender.com

It prints one row per check and writes ``docs/ops/verify-1-report.md``.

Safety rules, enforced in ``Http`` below:

* only GET, HEAD and OPTIONS are ever sent; there is no code path for a write;
* requests are spaced so the run stays under 100 a minute;
* secrets found in a bundle are redacted before they reach the table, the
  report or the log; the optional ``CCP_TEST_LEARNER_TOKEN`` is never printed.

Dependencies: the standard library and ``httpx``.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import gzip
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse

try:  # httpx is only needed for the live half; the parsing helpers are pure.
    import httpx
except ImportError:  # pragma: no cover - reported by main()
    httpx = None

REPO_ROOT = Path(__file__).resolve().parents[2]
REPORT_PATH = "docs/ops/verify-1-report.md"

PASS, FAIL, PARTLY, BLOCKED = "Pass", "Fail", "Partly", "Blocked"
VERIFY_JOHN = "Verify (John)"

BUNDLE_BUDGET_BYTES = 220 * 1024
MIN_REQUEST_GAP_SEC = 0.7  # about 85 requests a minute
ALLOWED_METHODS = ("GET", "HEAD", "OPTIONS")
ZERO_UUID = "00000000-0000-0000-0000-000000000000"

# Cloudflare's documented Turnstile testing site keys.
TURNSTILE_TEST_KEYS = (
    "1x00000000000000000000AA",
    "2x00000000000000000000AB",
    "3x00000000000000000000FF",
    "1x00000000000000000000BB",
    "2x00000000000000000000BB",
)

# Routes probed without a token. GET only.
LEARNER_PRIVATE_GETS = (
    "/api/profile/me",
    "/api/notifications/me",
    "/api/study/mission-control",
    "/api/study/reports/subject-mastery",
    "/api/subscriptions/me",
)
ADMIN_GETS = (
    "/api/admin/overview",
    "/api/admin/kpis",
    "/api/admin/users",
)
# A learner GET that only reads (/api/profile/me may create the profile row).
LEARNER_OK_GET = "/api/subscriptions/me"
# Public lists: counted for sample-looking names (counts only, never contents).
PUBLIC_LIST_GETS = ("/api/recruitments", "/api/marketplace/resources", "/api/community/spaces", "/api/blogs")
# Candidates for a public JSON body over 1 KB.
COMPRESSION_GETS = ("/api/recruitments", "/api/blogs", "/openapi.json")
UPLOAD_PROBE = "/api/library/upload-url"

# Demo/sample/seed switches: (name, file, pattern, production default in code).
DEMO_FLAGS = (
    ("REACT_APP_ENABLE_DEMO_DATA", "app/frontend/src/shared/config/env.js",
     r"REACT_APP_ENABLE_DEMO_DATA", 'off unless exactly "true"'),
    ("REACT_APP_ENABLE_PROTOTYPE", "app/frontend/src/shared/config/env.js",
     r"REACT_APP_ENABLE_PROTOTYPE", "off; a production build throws if it is on"),
    ("FF_ENABLE_PLACEHOLDER_ENDPOINTS", "app/backend/server.py",
     r'getenv\("FF_ENABLE_PLACEHOLDER_ENDPOINTS"\)', "off unless 1/true/yes/on"),
    ("FF_CA_LLM", "app/backend/app/current_affairs/generation/adapters.py",
     r"environ.*FF_CA_LLM|getenv.*FF_CA_LLM", "off (deterministic generator)"),
)

# Every upload route: (route, who, file with the route, route pattern,
#  file with the checks, type-check pattern, size-check pattern).
_B = "app/backend/app/"
UPLOAD_ROUTES = (
    ("POST /api/library/upload-url", "learner", _B + "api/library.py", r'@router\.post\("/upload-url"',
     _B + "api/library.py", r"mime_type not in ALLOWED_MIME_TYPES", r"LIBRARY_MAX_UPLOAD_MB\} MB limit"),
    ("POST /api/library/complete-upload", "learner", _B + "api/library.py", r'@router\.post\("/complete-upload"',
     _B + "api/library.py", r"mime_type not in ALLOWED_MIME_TYPES", r"LIBRARY_MAX_UPLOAD_MB\} MB limit"),
    ("POST /api/study/descriptive/attempts/{id}/pages", "learner", _B + "api/descriptive_practice.py",
     r'@router\.post\("/attempts/\{attempt_id\}/pages"', _B + "study_os/descriptive.py",
     r"mime not in PAGE_MIME_TYPES", r"size > MAX_PAGE_BYTES"),
    ("POST /api/admin/exam-intelligence-cms/documents/upload-url", "admin", _B + "api/admin_exam_intel_documents.py",
     r'@router\.post\("/upload-url"\)', _B + "api/admin_exam_intel_documents.py",
     r"mime_type not in ACCEPTED_UPLOAD_MIMES", r"size_bytes > _max_bytes\(\)"),
    ("POST /api/admin/mocks/questions/import/dry-run", "admin", _B + "api/admin_mocks.py",
     r'@router\.post\("/questions/import/dry-run"\)', _B + "api/admin_mocks.py",
     r"ALLOWED_[A-Z_]*(TYPES|EXT)|status_code=415", r"MAX_[A-Z_]*BYTES|status_code=413"),
    ("POST /api/admin/exam-eligibility/packs/stage", "admin", _B + "api/admin_exam_eligibility_packs.py",
     r'@router\.post\("/stage"\)', _B + "api/admin_exam_eligibility_packs.py",
     r"ALLOWED_[A-Z_]*(TYPES|EXT)|status_code=415", r"await _read\(pack, MAX_PACK_BYTES"),
    ("POST /api/admin/exam-intelligence/competition-packs/stage", "admin", _B + "api/admin_exam_intel_competition_packs.py",
     r'@router\.post\("/stage"\)', _B + "api/admin_exam_intel_competition_packs.py",
     r"ALLOWED_[A-Z_]*(TYPES|EXT)|status_code=415", r"await _read\(pack, MAX_PACK_BYTES"),
    ("POST /api/admin/exam-intelligence/pattern-packs/stage", "admin", _B + "exam_intelligence/pattern_packs/routes.py",
     r'@router\.post\("/stage"\)', _B + "exam_intelligence/pattern_packs/routes.py",
     r"ALLOWED_[A-Z_]*(TYPES|EXT)|status_code=415", r"await _read\(pack, MAX_PACK_BYTES"),
)


# ───────────────────────── pure helpers (unit-tested) ─────────────────────────


def redact(value: str, keep: int = 6) -> str:
    """Show only the first few characters of a secret-shaped value."""
    value = str(value)
    if len(value) <= keep:
        return "…" * 3
    return f"{value[:keep]}…({len(value)} chars)"


def _b64url_json(segment: str):
    try:
        padded = segment + "=" * (-len(segment) % 4)
        data = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")))
    except (ValueError, UnicodeError):
        return None
    return data if isinstance(data, dict) else None


def jwt_payload(token: str):
    """Decoded payload of a JWT, or None when it is not one."""
    parts = str(token).split(".")
    if len(parts) != 3 or _b64url_json(parts[0]) is None:
        return None
    return _b64url_json(parts[1])


def jwt_role(token: str):
    payload = jwt_payload(token)
    return payload.get("role") if payload else None


_JWT_RE = re.compile(r"eyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")


def find_jwts(text: str) -> list[str]:
    return sorted({m for m in _JWT_RE.findall(text) if jwt_payload(m) is not None})


# name → (pattern, is this a secret value?)
_SECRET_PATTERNS = {
    "stripe live secret (sk_live)": (re.compile(r"\bsk_live_[A-Za-z0-9]{10,}"), True),
    "razorpay live key id (rzp_live_)": (re.compile(r"\brzp_live_[A-Za-z0-9]{8,}"), False),
    "razorpay test key id (rzp_test_)": (re.compile(r"\brzp_test_[A-Za-z0-9]{8,}"), False),
    "anthropic key (sk-ant-)": (re.compile(r"\bsk-ant-[A-Za-z0-9_-]{16,}"), True),
    "resend key (re_)": (re.compile(r"\bre_[A-Za-z0-9]{8,}_[A-Za-z0-9]{16,}\b"), True),
    "supabase secret key (sb_secret_)": (re.compile(r"\bsb_secret_[A-Za-z0-9_-]{16,}"), True),
    "supabase publishable key (sb_publishable_)": (re.compile(r"\bsb_publishable_[A-Za-z0-9_-]{16,}"), False),
    "private key block": (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), True),
}
# Names only: a variable name in a bundle is a smell, not a leaked value.
_NAME_PATTERNS = {
    "ANTHROPIC": re.compile(r"ANTHROPIC[A-Z_]*"),
    "RESEND": re.compile(r"RESEND[A-Z_]*"),
    "SERVICE_ROLE": re.compile(r"SUPABASE_SERVICE[A-Z_]*|SERVICE_ROLE[A-Z_]*"),
    "RAZORPAY secret name": re.compile(r"RAZORPAY_[A-Z_]*SECRET[A-Z_]*|key_secret"),
}


def scan_secrets(text: str) -> dict:
    """Classify secret-shaped strings in ``text``. Every value is redacted.

    Returns ``{"secrets": [...], "expected": [...], "names": [...]}`` where each
    entry is a short human-readable string that is safe to print.
    """
    secrets, expected, names = set(), set(), set()
    for token in find_jwts(text):
        payload = jwt_payload(token) or {}
        role = payload.get("role")
        ref = payload.get("ref")
        label = f"JWT role={role or '-'}" + (f" ref={ref}" if ref else "") + f" {redact(token)}"
        if role == "service_role":
            secrets.add(label)
        elif role == "anon":
            expected.add(label)
        else:
            names.add(label)
    for name, (pattern, is_secret) in _SECRET_PATTERNS.items():
        for match in set(pattern.findall(text)):
            label = f"{name} {redact(match, keep=9)}"
            (secrets if is_secret else expected).add(label)
    for name, pattern in _NAME_PATTERNS.items():
        found = sorted(set(pattern.findall(text)))
        if found:
            names.add(f"{name} name ({', '.join(found[:4])})")
    return {"secrets": sorted(secrets), "expected": sorted(expected), "names": sorted(names)}


_TURNSTILE_RE = re.compile(r"\b(0x4[A-Za-z0-9_-]{18,24}|[123]x0{20}[A-Z]{2})\b")


def find_turnstile_keys(text: str) -> list[str]:
    return sorted(set(_TURNSTILE_RE.findall(text)))


def is_turnstile_test_key(key: str) -> bool:
    return str(key).strip() in TURNSTILE_TEST_KEYS


_SENTRY_DSN_RE = re.compile(r"https://[0-9a-f]{16,}@[a-z0-9.-]*sentry\.io/\d+")


def find_sentry_dsns(text: str) -> list[str]:
    return sorted(set(_SENTRY_DSN_RE.findall(text)))


def redact_dsn(dsn: str) -> str:
    return re.sub(r"//[0-9a-f]+@", lambda m: "//" + m.group(0)[2:6] + "…@", dsn)


def parse_security_headers(headers) -> dict:
    """Pick the five headers T-SC-04 asks about out of a header mapping."""
    low = {str(k).lower(): str(v) for k, v in dict(headers).items()}
    csp = low.get("content-security-policy")
    csp_ro = low.get("content-security-policy-report-only")
    any_csp = csp or csp_ro or ""
    ancestors = re.search(r"frame-ancestors\s+([^;]+)", any_csp)
    return {
        "hsts": low.get("strict-transport-security"),
        "csp_mode": "enforced" if csp else ("report-only" if csp_ro else None),
        "csp": csp or csp_ro,
        "x_frame_options": low.get("x-frame-options"),
        "frame_ancestors": ancestors.group(1).strip() if ancestors else None,
        "frame_ancestors_enforced": bool(csp and "frame-ancestors" in csp),
        "referrer_policy": low.get("referrer-policy"),
        "x_content_type_options": low.get("x-content-type-options"),
    }


def security_header_verdict(parsed: dict, html: bool = True) -> tuple[str, list[str]]:
    """Pass when all five are present and CSP is enforced; Partly otherwise.

    A JSON API (``html=False``) renders nothing, so it is not marked down for
    having no CSP.
    """
    missing = []
    if not parsed["hsts"]:
        missing.append("HSTS")
    if html and not parsed["csp_mode"]:
        missing.append("CSP")
    if not (parsed["x_frame_options"] or parsed["frame_ancestors_enforced"]):
        missing.append("X-Frame-Options/frame-ancestors")
    if not parsed["referrer_policy"]:
        missing.append("Referrer-Policy")
    if not parsed["x_content_type_options"]:
        missing.append("X-Content-Type-Options")
    if len(missing) >= 3:
        return FAIL, missing
    if missing:
        return PARTLY, missing
    if html and parsed["csp_mode"] == "report-only":
        return PARTLY, ["CSP is report-only"]
    return PASS, []


def cors_allows(headers, origin: str) -> bool:
    low = {str(k).lower(): str(v) for k, v in dict(headers).items()}
    allowed = low.get("access-control-allow-origin", "")
    return allowed == origin or allowed == "*"


def cache_control_verdict(value, kind: str) -> bool:
    """``kind`` is "asset" (hashed file) or "html"."""
    value = (value or "").lower()
    if kind == "asset":
        age = re.search(r"max-age=(\d+)", value)
        return bool(age and int(age.group(1)) >= 2592000 and "immutable" in value)
    return any(word in value for word in ("no-cache", "no-store", "max-age=0", "must-revalidate"))


class _PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self._in_title = False
        self.meta: dict[str, str] = {}
        self.scripts: list[str] = []
        self.styles: list[str] = []
        self.icons: list[str] = []
        self.manifest = None
        self.images: list[dict] = []
        self.canonical = None

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "title":
            self._in_title = True
        elif tag == "meta":
            key = a.get("name") or a.get("property")
            if key and "content" in a:
                self.meta[key.lower()] = a["content"]
        elif tag == "script" and a.get("src"):
            self.scripts.append(a["src"])
        elif tag == "link":
            rel = a.get("rel", "").lower()
            href = a.get("href")
            if not href:
                return
            if "stylesheet" in rel:
                self.styles.append(href)
            elif "manifest" in rel:
                self.manifest = href
            elif "icon" in rel:
                self.icons.append(href)
            elif rel == "canonical":
                self.canonical = href
        elif tag == "img":
            self.images.append({"src": a.get("src", ""), "loading": a.get("loading", ""),
                                "width": a.get("width", ""), "height": a.get("height", "")})

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data


def parse_page(html: str) -> dict:
    """Title, meta tags, assets and images from a served HTML document."""
    parser = _PageParser()
    parser.feed(html or "")
    meta = parser.meta
    return {
        "title": parser.title.strip(),
        "description": meta.get("description", ""),
        "og": {k: v for k, v in meta.items() if k.startswith("og:")},
        "twitter": {k: v for k, v in meta.items() if k.startswith("twitter:")},
        "canonical": parser.canonical,
        "scripts": parser.scripts,
        "styles": parser.styles,
        "icons": parser.icons,
        "manifest": parser.manifest,
        "images": parser.images,
    }


def count_sitemap_urls(xml: str) -> int:
    return len(re.findall(r"<loc>\s*[^<\s]+\s*</loc>", xml or ""))


def sitemap_urls(xml: str) -> list[str]:
    return [u.strip() for u in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml or "")]


_SAMPLE_RE = re.compile(r"\b(sample|demo|test|dummy|lorem|placeholder|fixture)\b", re.I)


def count_sample_records(payload) -> tuple[int, int]:
    """(records, records whose name/title looks like sample data)."""
    rows = payload
    if isinstance(payload, dict):
        for key in ("items", "data", "results", "spaces", "exams", "recruitments", "listings", "rows"):
            if isinstance(payload.get(key), list):
                rows = payload[key]
                break
    if not isinstance(rows, list):
        return 0, 0
    flagged = 0
    for row in rows:
        if not isinstance(row, dict):
            continue
        label = " ".join(str(row.get(k) or "") for k in ("name", "title", "exam_name", "display_name", "short_name", "slug"))
        if _SAMPLE_RE.search(label):
            flagged += 1
    return len(rows), flagged


def gzip_size(body: bytes) -> int:
    return len(gzip.compress(body, compresslevel=9, mtime=0))


def md_cell(text: str) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


# ───────────────────────────── code evidence ─────────────────────────────────


def code_refs(relpath: str, pattern: str, root: Path = REPO_ROOT, limit: int = 20) -> list[tuple[str, str]]:
    """``[("path:line", line text)]`` for lines of a repo file matching ``pattern``."""
    path = root / relpath
    if not path.is_file():
        return []
    rx = re.compile(pattern)
    out = []
    for n, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        if rx.search(line):
            out.append((f"{relpath}:{n}", line.strip()))
            if len(out) >= limit:
                break
    return out


def code_ref(relpath: str, pattern: str, root: Path = REPO_ROOT) -> str:
    refs = code_refs(relpath, pattern, root, limit=1)
    return refs[0][0] if refs else f"{relpath} (pattern not found)"


def grep_tree(subdir: str, pattern: str, globs=("*.py",), root: Path = REPO_ROOT, limit: int = 200,
              skip=("tests", "__tests__", "node_modules", "__pycache__")) -> list[tuple[str, str]]:
    rx = re.compile(pattern)
    out = []
    base = root / subdir
    if not base.is_dir():
        return out
    for glob in globs:
        for path in sorted(base.rglob(glob)):
            rel = path.relative_to(root).as_posix()
            if any(part in skip for part in path.parts) or ".test." in path.name:
                continue
            try:
                lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                continue
            for n, line in enumerate(lines, 1):
                if rx.search(line):
                    out.append((f"{rel}:{n}", line.strip()))
                    if len(out) >= limit:
                        return out
    return out


# ───────────────────────────────── HTTP ──────────────────────────────────────


class Http:
    """A throttled, read-only client. Anything but GET/HEAD/OPTIONS raises."""

    def __init__(self, timeout: float = 30.0):
        self._client = httpx.Client(timeout=timeout, follow_redirects=True,
                                    headers={"User-Agent": "ccp-verify-golive/1"})
        self._last = 0.0
        self.count = 0

    def request(self, method: str, url: str, headers=None, timeout=None):
        method = method.upper()
        if method not in ALLOWED_METHODS:
            raise RuntimeError(f"verify_golive is read-only; refusing {method}")
        wait = MIN_REQUEST_GAP_SEC - (time.monotonic() - self._last)
        if wait > 0:
            time.sleep(wait)
        self._last = time.monotonic()
        self.count += 1
        kwargs = {"headers": headers or {}}
        if timeout:
            kwargs["timeout"] = timeout
        return self._client.request(method, url, **kwargs)

    def get(self, url, **kw):
        return self.request("GET", url, **kw)

    def close(self):
        self._client.close()


@dataclass
class Check:
    id: str
    name: str
    result: str
    evidence: list[str] = field(default_factory=list)
    fix: str = ""
    john: list[str] = field(default_factory=list)
    summary: str = ""  # one line for "Fails first"; defaults to the first evidence item


class Run:
    def __init__(self, frontend: str, api: str, token, email_domain, dkim_selector, max_chunks, skip_lighthouse):
        self.frontend = frontend.rstrip("/")
        self.api = api.rstrip("/")
        self.token = token or None
        self.email_domain = email_domain
        self.dkim_selector = dkim_selector
        self.max_chunks = max_chunks
        self.skip_lighthouse = skip_lighthouse
        self.http = Http()
        self.checks: list[Check] = []
        self.home = None  # (response, parsed page)
        self.bundle_text = ""
        self.chunks: dict[str, bytes] = {}
        self.index_scripts: list[str] = []
        self.manifest_files: dict[str, str] = {}
        self.notes: list[str] = []

    def add(self, *args, **kwargs):
        check = Check(*args, **kwargs)
        self.checks.append(check)
        ev = "; ".join(check.evidence)
        print(f"{check.id:<16} | {check.name:<34} | {check.result:<8} | {ev[:400]}", flush=True)
        return check

    def guarded(self, check_id, name, fn):
        try:
            fn()
        except Exception as exc:  # a broken check must not stop the run
            kind = type(exc).__name__
            detail = str(exc).splitlines()[0][:160] if str(exc) else ""
            self.add(check_id, name, BLOCKED, [f"could not run: {kind} {detail}".strip()])

    # ── fetch the frontend once ──────────────────────────────────────────────

    def load_frontend(self):
        resp = self.http.get(self.frontend + "/", headers={"Accept-Encoding": "gzip"})
        self.home = (resp, parse_page(resp.text))
        page = self.home[1]
        self.index_scripts = [urljoin(self.frontend + "/", s) for s in page["scripts"]]
        wanted = list(self.index_scripts)
        try:
            man = self.http.get(self.frontend + "/asset-manifest.json")
            if man.status_code == 200 and "json" in man.headers.get("content-type", ""):
                self.manifest_files = dict(man.json().get("files") or {})
        except (httpx.HTTPError, ValueError):
            self.manifest_files = {}
        for path in self.manifest_files.values():
            url = urljoin(self.frontend + "/", path)
            if url.endswith(".js") and url not in wanted:
                wanted.append(url)
        same_origin = [u for u in wanted if urlparse(u).netloc == urlparse(self.frontend).netloc]
        if len(same_origin) > self.max_chunks:
            self.notes.append(f"{len(same_origin)} JS files listed; only the first {self.max_chunks} were scanned")
            same_origin = same_origin[: self.max_chunks]
        for url in same_origin:
            r = self.http.get(url, headers={"Accept-Encoding": "gzip"})
            if r.status_code == 200:
                self.chunks[url] = r.content
        self.bundle_text = "\n".join(body.decode("utf-8", errors="replace") for body in self.chunks.values())

    # ── security ─────────────────────────────────────────────────────────────

    def t_sc_03(self):
        url = self.api + "/api/health"
        ev, result = [], PASS

        def preflight(origin):
            return self.http.request("OPTIONS", url, headers={
                "Origin": origin, "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "authorization"})

        evil = preflight("https://evil.example")
        acao = evil.headers.get("access-control-allow-origin")
        ev.append(f"evil origin → {evil.status_code}, Access-Control-Allow-Origin: {acao or 'absent'}")
        if cors_allows(evil.headers, "https://evil.example"):
            result = FAIL
        good = preflight(self.frontend)
        acao = good.headers.get("access-control-allow-origin")
        ev.append(f"{self.frontend} → {good.status_code}, Access-Control-Allow-Origin: {acao or 'absent'}")
        if not cors_allows(good.headers, self.frontend):
            result = FAIL
        elif acao == "*":
            result = FAIL
        ev.append("config: " + code_ref("app/backend/server.py", r"CORS_ORIGINS")
                  + " (env CORS_ORIGINS, else " + code_ref("app/backend/app/core/config.py", r"BACKEND_CORS_ORIGINS")
                  + " = localhost only); credentials on at " + code_ref("app/backend/server.py", r"allow_credentials"))
        self.add("T-SC-03", "CORS", result, ev,
                 fix="Set CORS_ORIGINS on Render to the exact production frontend origin(s)." if result == FAIL else "",
                 john=["Render → ccp-api-demo → Environment → CORS_ORIGINS: confirm it lists only production origins."])

    def t_sc_04(self):
        ev, verdicts = [], []
        api_resp = self.http.get(self.api + "/api/health")
        for label, resp in (("frontend /", self.home[0]), ("API /api/health", api_resp)):
            parsed = parse_security_headers(resp.headers)
            verdict, missing = security_header_verdict(parsed, html=label.startswith("frontend"))
            verdicts.append(verdict)
            frame = parsed["x_frame_options"] or (f"frame-ancestors {parsed['frame_ancestors']}" if parsed["frame_ancestors"] else "absent")
            ev.append(f"{label}: HSTS={parsed['hsts'] or 'absent'}; CSP={parsed['csp_mode'] or 'absent'}; "
                      f"frame={frame}; Referrer-Policy={parsed['referrer_policy'] or 'absent'}; "
                      f"X-Content-Type-Options={parsed['x_content_type_options'] or 'absent'}"
                      + (f" [{', '.join(missing)}]" if missing else ""))
        result = FAIL if FAIL in verdicts else (PARTLY if PARTLY in verdicts else PASS)
        ev.append("set in " + code_ref("app/frontend/vercel.json", r"Content-Security-Policy") + " and "
                  + code_ref("app/backend/app/core/security_headers.py", r"class SecurityHeadersMiddleware"))
        self.add("T-SC-04", "Security headers", result, ev,
                 fix="Switch the frontend CSP from Report-Only to enforced once the report stream is clean." if result != PASS else "")

    def t_sc_06(self):
        found = scan_secrets(self.bundle_text + "\n" + self.home[0].text)
        ev = [f"scanned {len(self.chunks)} JS files ({sum(map(len, self.chunks.values())) // 1024} KB) and index.html"]
        ev += self.notes
        result = PASS
        if found["secrets"]:
            result = FAIL
            ev.append("SECRETS: " + ", ".join(found["secrets"]))
        else:
            ev.append("no service-role JWT, sk_live, sk-ant-, Resend key, sb_secret_ or private key")
        if found["expected"]:
            ev.append("expected public keys: " + ", ".join(found["expected"]))
        if found["names"]:
            ev.append("names only (no value): " + ", ".join(found["names"]))
        if self.notes and result == PASS:
            result = PARTLY
        if not self.chunks:
            result = BLOCKED
        self.add("T-SC-06", "Bundle secrets", result, ev,
                 fix="Rotate the leaked key and remove it from the frontend build environment." if result == FAIL else "")

    def t_auth(self):
        ev, bad = [], []

        def probe(paths, headers, want):
            codes = []
            for path in paths:
                r = self.http.get(self.api + path, headers=headers)
                codes.append(f"{path} {r.status_code}")
                if r.status_code not in want:
                    bad.append(f"{path} {r.status_code}")
            return codes

        ev.append("no token, learner: " + ", ".join(probe(LEARNER_PRIVATE_GETS, {}, (401, 403))))
        ev.append("no token, admin: " + ", ".join(probe(ADMIN_GETS, {}, (401, 403))))
        result = FAIL if bad else PASS
        if self.token:
            auth = {"Authorization": f"Bearer {self.token}"}
            ev.append("learner token, admin: " + ", ".join(probe(ADMIN_GETS, auth, (403,))))
            ev.append("learner token, learner: " + ", ".join(probe((LEARNER_OK_GET,), auth, (200,))))
            result = FAIL if bad else PASS
        else:
            ev.append("learner-token half: Blocked (no token)")
            if result == PASS:
                result = PARTLY
        if bad:
            ev.append("UNEXPECTED: " + ", ".join(bad))
        self.add("T-AU-11/T-SC-07", "Auth boundaries", result, ev,
                 fix="Add the auth dependency to the routes listed as unexpected." if result == FAIL else "")

    def t_au_06(self):
        keys = find_turnstile_keys(self.bundle_text)
        src = code_ref("app/frontend/src/shared/config/env.js", r"REACT_APP_TURNSTILE_SITE_KEY")
        if not keys:
            self.add("T-AU-06", "Turnstile site key", FAIL,
                     [f"no Turnstile site key in the live bundle (read at {src}; unset means the captcha is off for anonymous forms)"],
                     fix="Set REACT_APP_TURNSTILE_SITE_KEY on Vercel, turn CAPTCHA on in Supabase Auth, and redeploy.",
                     john=["Vercel → Environment Variables → REACT_APP_TURNSTILE_SITE_KEY; Supabase → Authentication → Attack Protection → CAPTCHA (the secret lives there; our API does not verify the token)."])
            return
        test = [k for k in keys if is_turnstile_test_key(k)]
        ev = [f"site key(s): {', '.join(redact(k, 8) for k in keys)}", f"read at {src}"]
        if test:
            ev.append("a Cloudflare TEST key is live: " + ", ".join(test))
        self.add("T-AU-06", "Turnstile site key", FAIL if test else PASS, ev,
                 fix="Replace the Cloudflare test key with the production site key." if test else "",
                 john=["Supabase → Authentication → Attack Protection → CAPTCHA is on with the matching production secret."])

    def t_sc_08(self):
        ev, gaps = [], []
        for route, who, route_file, route_rx, check_file, type_rx, size_rx in UPLOAD_ROUTES:
            where = code_refs(route_file, route_rx, limit=1)
            kind = code_refs(check_file, type_rx, limit=1)
            size = code_refs(check_file, size_rx, limit=1)
            ev.append(f"{route} ({who}) {where[0][0] if where else route_file + ' (route not found)'}: "
                      f"type {kind[0][0] if kind else 'NO CHECK'}, size {size[0][0] if size else 'NO CHECK'}")
            if not (where and kind and size):
                gaps.append(route)
        r = self.http.request("OPTIONS", self.api + UPLOAD_PROBE,
                              headers={"Origin": self.frontend, "Access-Control-Request-Method": "POST"})
        ev.append(f"live OPTIONS {UPLOAD_PROBE} → {r.status_code} (no upload sent)")
        ev.append("learner uploads go to Supabase Storage by signed URL; type and size are declared by the client")
        ev.append("the three pack routes are admin-only and must parse as JSON; they check size but not content type")
        self.add("T-SC-08", "Upload checks", PARTLY if gaps else PASS, ev,
                 fix=("Add a size cap and a content-type allow-list to: " + "; ".join(gaps)) if gaps else "",
                 john=["Supabase → Storage → each bucket (library, answer-pages, documents): file size limit and allowed MIME types."])

    # ── performance and hosting ──────────────────────────────────────────────

    def t_pf_07_and_rl_01(self):
        url = self.api + "/api/health"
        t0 = time.monotonic()
        first = self.http.get(url, timeout=180)
        t1 = time.monotonic() - t0
        t0 = time.monotonic()
        second = self.http.get(url, timeout=60)
        t2 = time.monotonic() - t0
        result = PASS if (first.status_code == 200 and second.status_code == 200) else FAIL
        if result == PASS and t1 > 5:
            result = PARTLY
        self.add("T-PF-07", "Cold start", result,
                 [f"first /api/health {first.status_code} in {t1:.2f}s", f"second {second.status_code} in {t2:.2f}s",
                  "instance was not forced idle; a slow first call means it was asleep"],
                 fix="Move the API to an always-on Render plan or keep it warm." if result == PARTLY else "",
                 john=["Render → ccp-api-demo → Settings → Instance type (free instances sleep after 15 minutes idle)."])
        body_ok = False
        try:
            body = second.json()
            body_ok = isinstance(body, (dict, list))
        except ValueError:
            body = None
        keys = ", ".join(sorted(body)[:6]) if isinstance(body, dict) else ""
        self.add("T-RL-01", "Health endpoint", PASS if (second.status_code == 200 and body_ok) else FAIL,
                 [f"GET /api/health → {second.status_code}, {second.headers.get('content-type', '')}, keys: {keys or 'n/a'}",
                  code_ref("app/backend/server.py", r'@api\.get\("/health"')])

    def t_pf_04(self):
        ev, ok = [], True
        html_cc = self.home[0].headers.get("cache-control")
        ev.append(f"index.html: Cache-Control: {html_cc or 'absent'}")
        ok &= cache_control_verdict(html_cc, "html")
        page = self.home[1]
        host = urlparse(self.frontend).netloc
        own = lambda urls: [u for u in (urljoin(self.frontend + "/", x) for x in urls) if urlparse(u).netloc == host]  # noqa: E731
        samples = own(page["scripts"])[:1] + own(page["styles"])[:1]
        for url in samples:
            r = self.http.request("HEAD", url)
            cc = r.headers.get("cache-control")
            ev.append(f"{urlparse(url).path}: Cache-Control: {cc or 'absent'}")
            ok &= cache_control_verdict(cc, "asset")
        if not samples:
            self.add("T-PF-04", "Cache headers", BLOCKED, ev + ["no hashed JS/CSS found in index.html"])
            return
        ev.append("set in " + code_ref("app/frontend/vercel.json", r"max-age=31536000, immutable"))
        self.add("T-PF-04", "Cache headers", PASS if ok else FAIL, ev,
                 fix="Serve /static/* with max-age=31536000, immutable and index.html with no-cache." if not ok else "")

    def t_pf_05(self):
        ev = []
        for path in COMPRESSION_GETS:
            plain = self.http.get(self.api + path, headers={"Accept-Encoding": "identity"})
            size = len(plain.content)
            if plain.status_code != 200 or size <= 1024 or "json" not in plain.headers.get("content-type", ""):
                ev.append(f"{path}: {plain.status_code}, {size} B (not usable)")
                continue
            r = self.http.get(self.api + path, headers={"Accept-Encoding": "gzip, br"})
            enc = r.headers.get("content-encoding")
            ev.append(f"{path}: {size} B JSON → Content-Encoding: {enc or 'absent'}")
            ev.append("gzip from 1 KB at " + code_ref("app/backend/server.py", r"SelectiveGZipMiddleware, minimum_size"))
            self.add("T-PF-05", "API compression", PASS if enc in ("gzip", "br") else FAIL, ev,
                     fix="Enable gzip for JSON responses over 1 KB." if enc not in ("gzip", "br") else "")
            return
        self.add("T-PF-05", "API compression", BLOCKED, ev + ["no public JSON response over 1 KB found"])

    def t_pf_06(self):
        if not self.index_scripts:
            self.add("T-PF-06", "Initial bundle size", BLOCKED, ["no script tags in index.html"])
            return
        sizes = [(urlparse(u).path, gzip_size(self.chunks[u])) for u in self.index_scripts if u in self.chunks]
        if not sizes:
            self.add("T-PF-06", "Initial bundle size", BLOCKED, ["index.html scripts could not be downloaded"])
            return
        main = max(sizes, key=lambda s: s[1])
        total = sum(s for _, s in sizes)
        ok = main[1] <= BUNDLE_BUDGET_BYTES
        self.add("T-PF-06", "Initial bundle size", PASS if ok else FAIL,
                 [f"main chunk {main[0]} = {main[1] / 1024:.1f} KB gzipped (budget 220 KB)",
                  f"all {len(sizes)} script(s) in index.html = {total / 1024:.1f} KB gzipped"],
                 fix="Split the largest static imports out of the entry chunk." if not ok else "")

    def t_pf_11(self):
        page = self.home[1]
        media = {k: v for k, v in self.manifest_files.items()
                 if re.search(r"\.(png|jpe?g|gif|webp|avif|svg)$", k, re.I)}
        ev = [f"static HTML has {len(page['images'])} <img> (the landing page renders in the browser; its art is inline SVG)"]
        heavy, formats = [], {}
        for name, path in sorted(media.items())[:25]:
            r = self.http.request("HEAD", urljoin(self.frontend + "/", path))
            size = int(r.headers.get("content-length") or 0)
            ext = name.rsplit(".", 1)[-1].lower()
            formats[ext] = formats.get(ext, 0) + 1
            if size > 200 * 1024:
                heavy.append(f"{name.rsplit('/', 1)[-1]} {size // 1024} KB")
        ev.append(f"{len(media)} image files in the build: " + (", ".join(f"{n} {e}" for e, n in sorted(formats.items())) or "none"))
        if heavy:
            ev.append("over 200 KB: " + ", ".join(heavy))
        landing_imgs = grep_tree("app/frontend/src", r"<img\b", globs=("landingapp.jsx",), limit=50)
        landing_dir = grep_tree("app/frontend/src/features/landing", r"<img\b", globs=("*.jsx",), limit=50)
        imgs = landing_imgs + landing_dir
        lazy = grep_tree("app/frontend/src", r'loading="lazy"', globs=("landingapp.jsx",)) + \
            grep_tree("app/frontend/src/features/landing", r'loading="lazy"', globs=("*.jsx",))
        ev.append(f"landing source: {len(imgs)} <img>, {len(lazy)} with loading=\"lazy\""
                  + (f" (first at {imgs[0][0]})" if imgs else ""))
        modern = formats.get("webp", 0) + formats.get("avif", 0) + formats.get("svg", 0)
        raster = formats.get("png", 0) + formats.get("jpg", 0) + formats.get("jpeg", 0)
        if heavy or (imgs and len(lazy) < len(imgs)) or (raster and not modern):
            result = PARTLY
        else:
            result = PASS
        self.add("T-PF-11", "Landing images", result, ev,
                 fix="Convert large PNG/JPEG files to WebP/AVIF and add loading=\"lazy\" below the fold." if result == PARTLY else "")

    def t_ds_07(self):
        if self.skip_lighthouse:
            self.add("T-DS-07", "Lighthouse (mobile)", BLOCKED, ["skipped with --skip-lighthouse"])
            return
        if not shutil.which("npx"):
            self.add("T-DS-07", "Lighthouse (mobile)", BLOCKED, ["Blocked (no lighthouse): npx not found"])
            return
        ev, scores = [], []
        env = dict(os.environ)
        chrome = env.get("CHROME_PATH") or shutil.which("chromium") or shutil.which("google-chrome") \
            or ("/opt/pw-browsers/chromium" if os.path.exists("/opt/pw-browsers/chromium") else "")
        if chrome:
            env["CHROME_PATH"] = chrome
        proxy = env.get("HTTPS_PROXY") or env.get("https_proxy") or ""
        proxy_flag = f" --proxy-server={proxy}" if proxy else ""
        for label, path in (("landing", "/"), ("sign-in", "/login")):
            with tempfile.TemporaryDirectory() as tmp:
                out = os.path.join(tmp, "lh.json")
                cmd = ["npx", "--yes", "lighthouse", self.frontend + path, "--quiet", "--output=json",
                       f"--output-path={out}", "--only-categories=performance", "--form-factor=mobile",
                       "--chrome-flags=--headless=new --no-sandbox --disable-gpu" + proxy_flag]
                try:
                    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300, env=env)
                    data = json.loads(Path(out).read_text())
                    if data.get("runtimeError"):
                        raise RuntimeError(data["runtimeError"].get("code", "runtime error"))
                    audits = data["audits"]
                    score = round(data["categories"]["performance"]["score"] * 100)
                    scores.append(score)
                    ev.append(f"{label} {path}: performance {score}, LCP {audits['largest-contentful-paint']['displayValue']}, "
                              f"TBT {audits['total-blocking-time']['displayValue']}")
                except Exception as exc:
                    tail = ""
                    if "proc" in locals() and proc.stderr:
                        tail = proc.stderr.strip().splitlines()[-1][:120]
                    ev.append(f"{label}: lighthouse did not produce a result ({type(exc).__name__} {str(exc)[:80]} {tail})".strip())
        if len(scores) < 2:
            self.add("T-DS-07", "Lighthouse (mobile)", BLOCKED, ["Blocked (no lighthouse)"] + ev,
                     john=["Run Lighthouse (mobile) in Chrome DevTools on / and /login."])
            return
        worst = min(scores)
        self.add("T-DS-07", "Lighthouse (mobile)", PASS if worst >= 70 else (PARTLY if worst >= 50 else FAIL), ev,
                 fix="Cut main-thread work in the entry chunk; see the Lighthouse opportunities list." if worst < 70 else "")

    # ── monitoring ───────────────────────────────────────────────────────────

    def t_mn_01(self):
        dsns = find_sentry_dsns(self.bundle_text)
        ev = [("frontend DSN in bundle: " + ", ".join(redact_dsn(d) for d in dsns)) if dsns
              else "no Sentry DSN in the live bundle (REACT_APP_SENTRY_DSN unset at build: "
              + code_ref("app/frontend/src/lib/observability.js", r"REACT_APP_SENTRY_DSN") + ")",
              "backend enables Sentry only when SENTRY_DSN is set: "
              + code_ref("app/backend/app/core/observability.py", r'os\.environ\.get\("SENTRY_DSN"\)')
              + "; Render's value is not visible from here"]
        self.add("T-MN-01", "Sentry", PARTLY if dsns else FAIL, ev,
                 fix="Set REACT_APP_SENTRY_DSN on Vercel and redeploy." if not dsns else "",
                 john=["Render → ccp-api-demo → Environment → SENTRY_DSN is set; then Sentry → Issues shows a test event."])

    # ── email DNS ────────────────────────────────────────────────────────────

    def _txt(self, name: str) -> list[str]:
        for tool, cmd in (("dig", ["dig", "+short", "TXT", name]), ("nslookup", ["nslookup", "-type=TXT", name])):
            if shutil.which(tool):
                out = subprocess.run(cmd, capture_output=True, text=True, timeout=20).stdout
                found = re.findall(r'"([^"]*)"', out)
                if found or tool == "dig":
                    return found
        r = self.http.get(f"https://dns.google/resolve?name={name}&type=TXT", timeout=20)
        data = r.json()
        return [str(a.get("data", "")).strip('"') for a in data.get("Answer", []) if a.get("type") == 16]

    def t_nt_04(self):
        default = code_refs("app/backend/app/notifications/dispatcher.py", r"onboarding@resend\.dev", limit=1)
        env_ref = code_ref("app/backend/app/notifications/dispatcher.py", r"RESEND_FROM_EMAIL")
        john = ["Render → ccp-api-demo → Environment → RESEND_FROM_EMAIL (sender address); Resend → Domains shows the domain as Verified."]
        if not self.email_domain:
            ev = [f"sender comes from env RESEND_FROM_EMAIL ({env_ref}); it is not in the repo",
                  ("code default is onboarding@resend.dev (" + default[0][0] + "), Resend's shared test sender") if default else "no default sender in code",
                  "re-run with --email-domain <domain> to check SPF, DKIM and DMARC"]
            self.add("T-NT-04", "Email DNS (SPF/DKIM/DMARC)", BLOCKED, ev, john=john)
            return
        d = self.email_domain
        spf = [t for t in self._txt(d) + self._txt(f"send.{d}") if t.lower().startswith("v=spf1")]
        dkim = self._txt(f"{self.dkim_selector}._domainkey.{d}")
        dmarc = [t for t in self._txt(f"_dmarc.{d}") if t.lower().startswith("v=dmarc1")]
        ev = [f"domain {d}", f"SPF: {spf[0][:80] if spf else 'absent'}",
              f"DKIM {self.dkim_selector}._domainkey: {'present' if dkim else 'absent'}",
              f"DMARC: {dmarc[0][:80] if dmarc else 'absent'}"]
        ok = bool(spf and dkim and dmarc)
        self.add("T-NT-04", "Email DNS (SPF/DKIM/DMARC)", PASS if ok else FAIL, ev,
                 fix="Add the missing DNS records shown in Resend → Domains." if not ok else "", john=john)

    # ── discovery ────────────────────────────────────────────────────────────

    def t_discovery(self):
        robots = self.http.get(self.frontend + "/robots.txt")
        robots_ok = robots.status_code == 200 and "user-agent" in robots.text.lower()
        sm_urls = re.findall(r"(?im)^sitemap:\s*(\S+)", robots.text) if robots_ok else []
        sm_url = sm_urls[0] if sm_urls else self.frontend + "/sitemap.xml"
        sm = self.http.get(sm_url)
        sm_is_xml = sm.status_code == 200 and ("<urlset" in sm.text or "<sitemapindex" in sm.text)
        urls = sitemap_urls(sm.text) if sm_is_xml else []
        exam_url = next((u for u in urls if re.search(r"/exams?/[^/]+", u)), None)
        exam_path = urlparse(exam_url).path if exam_url else "/exams/upsc-cse"

        pages, ev = {}, []
        for path in ("/", "/pricing", exam_path):
            r = self.home[0] if path == "/" else self.http.get(self.frontend + path)
            pages[path] = (r.status_code, parse_page(r.text))
        distinct_titles = {p["title"] for _, p in pages.values()}
        missing = []
        for path, (code, p) in pages.items():
            og = [k for k in ("og:title", "og:description", "og:image") if p["og"].get(k)]
            tw = [k for k in ("twitter:card",) if p["twitter"].get(k)]
            ev.append(f"{path} → {code}, title \"{p['title'][:60]}\", description {len(p['description'])} chars, "
                      f"OG {len(og)}/3, Twitter card {'yes' if tw else 'no'}")
            if code != 200 or not p["title"] or not p["description"] or len(og) < 3 or not tw:
                missing.append(path)
        if not exam_url:
            ev.append("no public /pricing or exam page exists in the router ("
                      + code_ref("app/frontend/src/routes/publicRoutes.jsx", r'path="/login"')
                      + "); both URLs get the app shell through the Vercel rewrite")
        if missing:
            result = FAIL
        elif len(distinct_titles) == 1:
            result = PARTLY
            ev.append("every route serves the same static tags; per-page tags are only set in the browser ("
                      + code_ref("app/frontend/src/shared/seo/useDocumentHead.js", r"document\.title") + ")")
        else:
            result = PASS
        self.add("T-DS-01/02", "Title, description, OG/Twitter", result, ev,
                 fix="Serve per-route title/description/OG tags in the HTML (prerender or edge injection)." if result != PASS else "")

        ev = [f"robots.txt → {robots.status_code}" + (f", Sitemap: {sm_urls[0]}" if sm_urls else ", no Sitemap line"),
              f"{urlparse(sm_url).path} → {sm.status_code}, {sm.headers.get('content-type', '')}, {len(urls)} URLs"]
        if sm.status_code == 200 and not sm_is_xml:
            ev.append("the sitemap URL returns the app HTML, not XML")
        foreign = [u for u in urls if urlparse(u).netloc != urlparse(self.frontend).netloc]
        if foreign:
            ev.append(f"{len(foreign)} sitemap URLs point at another host ({urlparse(foreign[0]).netloc})")
        ok = robots_ok and sm_is_xml and urls
        self.add("T-DS-03/05", "robots.txt and sitemap.xml", PASS if (ok and not foreign) else (PARTLY if ok or robots_ok else FAIL), ev,
                 fix="Publish a real sitemap.xml at the URL robots.txt names." if not ok else "")

        page = self.home[1]
        targets = {urljoin(self.frontend + "/", "favicon.ico")}
        targets.update(urljoin(self.frontend + "/", i) for i in page["icons"])
        ev, bad = [], []
        if page["manifest"]:
            man_url = urljoin(self.frontend + "/", page["manifest"])
            man = self.http.get(man_url)
            try:
                icons = man.json().get("icons", []) if man.status_code == 200 else []
            except ValueError:
                icons = []
                bad.append("manifest is not JSON")
            ev.append(f"manifest {urlparse(man_url).path} → {man.status_code}, {len(icons)} icons")
            targets.update(urljoin(man_url, i.get("src", "")) for i in icons if i.get("src"))
        else:
            bad.append("no manifest link")
        og_image = page["og"].get("og:image")
        if og_image:
            targets.add(urljoin(self.frontend + "/", og_image))
        for url in sorted(targets):
            r = self.http.request("HEAD", url)
            ctype = r.headers.get("content-type", "")
            ev.append(f"{urlparse(url).path} → {r.status_code} {ctype.split(';')[0]}")
            if r.status_code != 200 or "html" in ctype:
                bad.append(urlparse(url).path)
        self.add("T-DS-06", "Favicon and manifest icons", FAIL if bad else PASS, ev + (["BROKEN: " + ", ".join(bad)] if bad else []),
                 fix="Add the missing icon files to app/frontend/public." if bad else "")

    # ── operations ───────────────────────────────────────────────────────────

    def t_op_05(self):
        ev = []
        for name, rel, rx, default in DEMO_FLAGS:
            refs = code_refs(rel, rx, limit=1)
            ev.append(f"{name}: {default} ({refs[0][0] if refs else rel + ' (not found)'})")
        sample_total, live_seen, where = 0, False, []
        for path in PUBLIC_LIST_GETS:
            r = self.http.get(self.api + path)
            try:
                rows, flagged = count_sample_records(r.json()) if r.status_code == 200 else (0, 0)
            except ValueError:
                rows, flagged = 0, 0
            live_seen |= r.status_code == 200
            sample_total += flagged
            if flagged:
                where.append(f"{flagged} on {path}")
            ev.append(f"live {path} → {r.status_code}, {rows} records, {flagged} with sample-looking names")
        unflagged = []
        for rel, rx in (("app/frontend/src/features/community/PartnersScreen.jsx", r"useState\(SEED_STATE\)"),
                        ("app/frontend/src/features/community/CommunityScreen.jsx", r"useState\(SEED_(SPACES|USERS|THREADS)\)")):
            unflagged += [ref for ref, _ in code_refs(rel, rx, limit=1)]
        if unflagged:
            ev.append("signed-in community screens start from seed data with no flag: " + ", ".join(unflagged))
        result = FAIL if sample_total else (PARTLY if (unflagged or not live_seen) else PASS)
        fix = ""
        if sample_total:
            fix = "Remove or unpublish the sample-named records."
        elif unflagged:
            fix = "Start the community screens empty (or behind REACT_APP_ENABLE_DEMO_DATA) instead of from seed state."
        summary = ("public records with sample-looking names: " + ", ".join(where)) if where else ""
        self.add("T-OP-05", "Demo data", result, ev, fix=fix, summary=summary,
                 john=["Vercel → Environment Variables → REACT_APP_ENABLE_DEMO_DATA and REACT_APP_ENABLE_PROTOTYPE are absent; Render → FF_ENABLE_PLACEHOLDER_ENDPOINTS is absent.",
                       "Supabase SQL: confirm none of app/supabase/seeds/*demo*.sql was applied to production."])

    def t_rl_06(self):
        route = code_refs("app/backend/app/api/mock_engine.py", r'@router\.post\("/attempts/\{attempt_id\}/answer"', limit=1)
        table = code_refs("app/backend/app/study_os/mock_engine.py", r'table\("mock_attempt_responses"\)', limit=20)
        write = None
        lines = (REPO_ROOT / "app/backend/app/study_os/mock_engine.py").read_text(encoding="utf-8").splitlines()
        for ref, _ in table:
            n = int(ref.rsplit(":", 1)[1])
            if any(".update(payload)" in line for line in lines[n - 1:n + 2]):
                write = ref
        client = code_refs("app/frontend/src/pages/study/mocks/MockAttemptShell.jsx", r"/answer", limit=1)
        ev = []
        if route:
            ev.append(f"POST /api/study/mocks/attempts/{{id}}/answer at {route[0][0]}")
        if write:
            ev.append(f"one row of mock_attempt_responses updated per answer at {write}")
        if client:
            ev.append(f"client saves each answer at {client[0][0]}")
        ok = bool(route and write)
        if not ok:
            ev.append("could not locate the per-answer save in code")
        self.add("T-RL-06", "Mock answers saved per answer", PASS if ok else PARTLY, ev)

    def t_flags(self):
        pattern = (r"""(getenv|environ\.get)\(\s*["']((FF_|ENABLE_|DISABLE_)[A-Z0-9_]+|[A-Z0-9_]+_(ENABLED|DISABLED|PAUSED|KILL_SWITCH)|AUTH_DEBUG|AI_DAILY_MSG_CAP|ELIG_SINGLE_OPERATOR_REVIEW|LIBRARY_OCR_ENGINE)["']"""
                   r"""(\s*,\s*["']?([^"')]*)["']?)?""")
        rx = re.compile(pattern)
        seen = {}
        for ref, line in grep_tree("app/backend", pattern, limit=400):
            m = rx.search(line)
            if m and m.group(2) not in seen:
                seen[m.group(2)] = (ref, (m.group(6) or "").strip() or "unset")
        fe = {}
        for ref, line in grep_tree("app/frontend/src", r"process\.env\.REACT_APP_[A-Z0-9_]*(ENABLED|DISABLED|ENABLE_|FLAG|FF_|TURNSTILE|SENTRY_DSN)[A-Z0-9_]*", globs=("*.js", "*.jsx"), limit=200):
            m = re.search(r"REACT_APP_[A-Z0-9_]+", line)
            if m:
                fe.setdefault(m.group(0), ref)
        ev = [f"{len(seen)} backend flags, {len(fe)} frontend flags (full list in the report appendix)"]
        for name in ("ENABLE_SCHEDULER", "DISABLE_SCHEDULER", "PAYMENTS_ENABLED", "SUBSCRIPTIONS_ENABLED",
                     "ADMIN_STUDY_OS_ENABLED", "FF_ENABLE_PLACEHOLDER_ENDPOINTS"):
            if name in seen:
                ev.append(f"{name} default {seen[name][1]} at {seen[name][0]}")
        ev.append("notification kill switch is the DB row admin_settings.notifications_paused at "
                  + code_ref("app/backend/app/notifications/dispatcher.py", r'"notifications_paused"')
                  + " (default: not paused)")
        self.flag_table = (seen, fe)
        self.add("T-NT-11/T-OP-04", "Kill switches and flags", PASS if seen else PARTLY, ev,
                 john=["Render and Vercel → Environment: compare each flag's live value with the default in the appendix.",
                       "Admin → Notifications: the kill switch shows 'not paused' (or SQL: select value from admin_settings where key = 'notifications_paused')."])

    # ── run ──────────────────────────────────────────────────────────────────

    def run(self):
        self.flag_table = ({}, {})
        self.guarded("T-PF-07", "Cold start", self.t_pf_07_and_rl_01)
        try:
            self.load_frontend()
            frontend_ok = self.home[0].status_code == 200
            why = f"frontend returned {self.home[0].status_code}"
        except Exception as exc:
            frontend_ok, why = False, f"frontend unreachable: {type(exc).__name__} {str(exc)[:120]}"
        api_only = [("T-SC-03", "CORS", self.t_sc_03), ("T-AU-11/T-SC-07", "Auth boundaries", self.t_auth),
                    ("T-SC-08", "Upload checks", self.t_sc_08), ("T-PF-05", "API compression", self.t_pf_05),
                    ("T-NT-04", "Email DNS (SPF/DKIM/DMARC)", self.t_nt_04), ("T-OP-05", "Demo data", self.t_op_05),
                    ("T-RL-06", "Mock answers saved per answer", self.t_rl_06),
                    ("T-NT-11/T-OP-04", "Kill switches and flags", self.t_flags)]
        needs_frontend = [("T-SC-04", "Security headers", self.t_sc_04), ("T-SC-06", "Bundle secrets", self.t_sc_06),
                          ("T-AU-06", "Turnstile site key", self.t_au_06), ("T-PF-04", "Cache headers", self.t_pf_04),
                          ("T-PF-06", "Initial bundle size", self.t_pf_06), ("T-PF-11", "Landing images", self.t_pf_11),
                          ("T-DS-07", "Lighthouse (mobile)", self.t_ds_07), ("T-MN-01", "Sentry", self.t_mn_01),
                          ("T-DS-01/02", "Discovery", self.t_discovery)]
        for cid, name, fn in api_only:
            self.guarded(cid, name, fn)
        for cid, name, fn in needs_frontend:
            if frontend_ok:
                self.guarded(cid, name, fn)
            else:
                self.add(cid, name, BLOCKED, [why])
        self.http.close()
        order = ["T-SC-03", "T-SC-04", "T-SC-06", "T-AU-11/T-SC-07", "T-AU-06", "T-SC-08", "T-PF-04", "T-PF-05",
                 "T-PF-06", "T-PF-07", "T-PF-11", "T-RL-01", "T-DS-07", "T-MN-01", "T-NT-04", "T-DS-01/02",
                 "T-DS-03/05", "T-DS-06", "T-OP-05", "T-RL-06", "T-NT-11/T-OP-04"]
        self.checks.sort(key=lambda c: order.index(c.id) if c.id in order else len(order))
        return self.checks


# ───────────────────────────────── report ────────────────────────────────────

STATIC_JOHN = [
    "Supabase → Authentication → URL Configuration: Site URL and redirect URLs are the production domain only.",
    "Supabase → Authentication → Providers / Attack Protection: email confirmation on, leaked-password protection on, CAPTCHA (Turnstile) on.",
    "Supabase → Database → Backups: daily backups or PITR on the production project.",
    "Render → ccp-api-demo → Settings: instance type and health check path `/api/health`.",
    "Razorpay Dashboard → Settings → API Keys / Webhooks: live mode keys and the webhook secret match Render's values.",
    "Google Cloud Console → OAuth consent screen and Supabase → Providers → Google: production redirect URI only.",
    "SMS DLT portal: sender ID and templates approved (no SMS is sent by this script).",
]


def counts(checks) -> dict:
    return {k: sum(1 for c in checks if c.result == k) for k in (PASS, FAIL, PARTLY, BLOCKED)}


def render_report(run: "Run", checks, when: str) -> str:
    c = counts(checks)
    out = ["# VERIFY-1: live go-live verification report", "",
           "Generated by `scripts/ops/verify_golive.py`. Do not edit by hand; re-run the script.", "",
           f"- Run at: {when}",
           f"- Frontend: {run.frontend}",
           f"- API: {run.api}",
           f"- Learner token: {'provided' if run.token else 'not provided'}",
           f"- Requests sent: {run.http.count} (GET/HEAD/OPTIONS only)",
           f"- Result: {c[PASS]} Pass, {c[FAIL]} Fail, {c[PARTLY]} Partly, {c[BLOCKED]} Blocked", ""]
    out += ["## Fails first", ""]
    fails = [x for x in checks if x.result == FAIL]
    if not fails:
        out.append("No check failed.")
    for x in fails:
        out.append(f"- **{x.id} {x.name}**: {md_cell(x.summary or (x.evidence[0] if x.evidence else ''))}."
                   + (f" Suggested fix: {x.fix}" if x.fix else ""))
    out += ["", "## Results", "", "| ID | Check | Result | Evidence |", "| --- | --- | --- | --- |"]
    for x in checks:
        out.append(f"| {x.id} | {md_cell(x.name)} | {x.result} | {md_cell('; '.join(x.evidence))} |")
    partly = [x for x in checks if x.result == PARTLY and x.fix]
    if partly:
        out += ["", "## Partly: suggested fixes", ""]
        out += [f"- **{x.id}**: {x.fix}" for x in partly]
    out += ["", f"## {VERIFY_JOHN}", "", "These cannot be seen from outside. Where to look:", ""]
    for x in checks:
        out += [f"- {x.id}: {item}" for item in x.john]
    out += [f"- {item}" for item in STATIC_JOHN]
    seen, fe = getattr(run, "flag_table", ({}, {}))
    if seen or fe:
        out += ["", "## Appendix: flags and their defaults in code", "",
                "| Flag | Default when unset | Read at |", "| --- | --- | --- |"]
        out += [f"| `{n}` | {md_cell(d)} | {ref} |" for n, (ref, d) in sorted(seen.items())]
        out += [f"| `{n}` | build-time | {ref} |" for n, ref in sorted(fe.items())]
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--frontend", default="https://ccp-web-demo.vercel.app")
    ap.add_argument("--api", default="https://ccp-api-demo.onrender.com")
    ap.add_argument("--email-domain", default=os.environ.get("CCP_EMAIL_DOMAIN", ""),
                    help="sending domain to check for SPF/DKIM/DMARC")
    ap.add_argument("--dkim-selector", default="resend")
    ap.add_argument("--max-chunks", type=int, default=400)
    ap.add_argument("--skip-lighthouse", action="store_true")
    ap.add_argument("--report", default=str(REPO_ROOT / REPORT_PATH))
    ap.add_argument("--no-report", action="store_true")
    ap.add_argument("--strict", action="store_true", help="exit 1 when any check fails")
    args = ap.parse_args(argv)
    if httpx is None:
        print("httpx is required: pip install httpx", file=sys.stderr)
        return 2
    run = Run(args.frontend, args.api, os.environ.get("CCP_TEST_LEARNER_TOKEN"), args.email_domain.strip(),
              args.dkim_selector, args.max_chunks, args.skip_lighthouse)
    print(f"{'ID':<16} | {'Check':<34} | {'Result':<8} | Evidence")
    checks = run.run()
    c = counts(checks)
    print(f"\n{c[PASS]} Pass, {c[FAIL]} Fail, {c[PARTLY]} Partly, {c[BLOCKED]} Blocked; {run.http.count} requests")
    if not args.no_report:
        when = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        Path(args.report).parent.mkdir(parents=True, exist_ok=True)
        Path(args.report).write_text(render_report(run, checks, when), encoding="utf-8")
        print(f"report: {args.report}")
    return 1 if (args.strict and c[FAIL]) else 0


if __name__ == "__main__":
    sys.exit(main())
