"""EI-VC-4 — scripts/fetch_sources.py with a fake HTTP session; no network."""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[4]
_SPEC = importlib.util.spec_from_file_location("fetch_sources", _ROOT / "scripts/fetch_sources.py")
fs = importlib.util.module_from_spec(_SPEC)
sys.modules["fetch_sources"] = fs
_SPEC.loader.exec_module(fs)

PDF = b"%PDF-1.7\nbody"
ALLOW = ["upsc.gov.in", "rbi.org.in", "nabard.org"]


class Resp:
    def __init__(self, status=200, body=b"", ctype="application/pdf", location=None, headers=None):
        self.status_code = status
        self.content = body
        self.headers = {"Content-Type": ctype, **(headers or {})}
        if location:
            self.headers["Location"] = location


class Session:
    def __init__(self, routes):
        self.routes = routes  # url -> Resp or list[Resp|Exception]
        self.calls = []

    def get(self, url, headers=None, timeout=None, allow_redirects=True):
        self.calls.append((url, headers))
        assert allow_redirects is False
        hit = self.routes[url]
        if isinstance(hit, list):
            hit = hit.pop(0)
        if isinstance(hit, Exception):
            raise hit
        return hit


def _row(url, name="n.pdf", slug="upsc-cse", original_url=""):
    return {"exam_slug": slug, "cycle_year": "2024", "document_kind": "cutoff_notice",
            "url": url, "file_name": name, "notes": "", "original_url": original_url}


def test_downloads_pdf_with_browser_user_agent(tmp_path):
    s = Session({"https://upsc.gov.in/a.pdf": Resp(body=PDF)})
    res = fs.fetch_row(s, _row("https://upsc.gov.in/a.pdf"), tmp_path, ALLOW)
    assert res["status"] == "downloaded"
    target = tmp_path / "upsc-cse" / "results" / "n.pdf"
    assert target.read_bytes() == PDF
    assert res["sha256"] == hashlib.sha256(PDF).hexdigest() and res["bytes"] == str(len(PDF))
    assert "Mozilla/5.0" in s.calls[0][1]["User-Agent"]


@pytest.mark.parametrize("host, ok", [
    ("upsc.gov.in", True), ("www.upsc.gov.in", True), ("x.nic.in", True), ("nabard.org", True),
    ("opportunities.rbi.org.in", True), ("evil.com", False), ("upsc.gov.in.evil.com", False),
    ("notnabard.org", False), ("gov.in.example.org", False)])
def test_host_allowlist(host, ok):
    assert fs.host_allowed(host, ALLOW) is ok


def test_rejects_non_allowlisted_host_without_request(tmp_path):
    s = Session({})
    res = fs.fetch_row(s, _row("https://mirror.example.com/a.pdf"), tmp_path, ALLOW)
    assert res["status"] == "refused_host" and not s.calls


def test_rejects_redirect_to_non_allowlisted_host(tmp_path):
    s = Session({"https://upsc.gov.in/a": Resp(302, location="https://cdn.example.com/a.pdf")})
    res = fs.fetch_row(s, _row("https://upsc.gov.in/a"), tmp_path, ALLOW)
    assert res["status"] == "refused_host"
    assert [c[0] for c in s.calls] == ["https://upsc.gov.in/a"]


def test_follows_allowed_relative_redirect(tmp_path):
    s = Session({"https://upsc.gov.in/a": Resp(301, location="/files/a.pdf"),
                 "https://upsc.gov.in/files/a.pdf": Resp(body=PDF)})
    assert fs.fetch_row(s, _row("https://upsc.gov.in/a"), tmp_path, ALLOW)["status"] == "downloaded"


@pytest.mark.parametrize("resp", [
    Resp(body=b"<html>not a pdf</html>", ctype="text/html"),
    Resp(body=b"<html>pdf header lie</html>", ctype="application/pdf"),
    Resp(body=PDF, ctype="application/octet-stream")])
def test_rejects_non_pdf(tmp_path, resp):
    s = Session({"https://upsc.gov.in/a.pdf": resp})
    res = fs.fetch_row(s, _row("https://upsc.gov.in/a.pdf"), tmp_path, ALLOW)
    assert res["status"] == "not_pdf"
    assert not (tmp_path / "upsc-cse").exists()


def test_existing_file_is_not_requested(tmp_path):
    """EI-DATA-3: the exists-check runs before any request."""
    target = tmp_path / "upsc-cse" / "results" / "n.pdf"
    target.parent.mkdir(parents=True)
    target.write_bytes(b"%PDF-1.0 local")
    s = Session({})
    res = fs.fetch_row(s, _row("https://upsc.gov.in/a.pdf"), tmp_path, ALLOW)
    assert res["status"] == "exists" and not s.calls
    assert res["sha256"] == hashlib.sha256(b"%PDF-1.0 local").hexdigest()
    assert res["bytes"] == str(len(b"%PDF-1.0 local")) and res["fetched_url"] == ""
    assert "not requested" in res["detail"]


def test_existing_file_row_is_still_checked(tmp_path):
    target = tmp_path / "upsc-cse" / "results" / "n.pdf"
    target.parent.mkdir(parents=True)
    target.write_bytes(PDF)
    s = Session({})
    res = fs.fetch_row(s, _row("https://mirror.example.com/a.pdf"), tmp_path, ALLOW)
    assert res["status"] == "refused_host" and not s.calls


def test_existing_archive_row_is_not_requested(tmp_path):
    target = tmp_path / "upsc-cse" / "results" / "n.pdf"
    target.parent.mkdir(parents=True)
    target.write_bytes(PDF)
    s = Session({})
    res = fs.fetch_row(s, _row(WB, original_url=OFFICIAL), tmp_path, ALLOW)
    assert res["status"] == "exists" and not s.calls and res["original_url"] == OFFICIAL


def test_refetch_same_bytes_is_kept(tmp_path):
    target = tmp_path / "upsc-cse" / "results" / "n.pdf"
    target.parent.mkdir(parents=True)
    target.write_bytes(PDF)
    s = Session({"https://upsc.gov.in/a.pdf": Resp(body=PDF)})
    res = fs.fetch_row(s, _row("https://upsc.gov.in/a.pdf"), tmp_path, ALLOW, refetch=True)
    assert res["status"] == "exists" and len(s.calls) == 1


def test_never_overwrites_different_bytes(tmp_path):
    target = tmp_path / "upsc-cse" / "results" / "n.pdf"
    target.parent.mkdir(parents=True)
    target.write_bytes(b"%PDF-1.0 original")
    s = Session({"https://upsc.gov.in/a.pdf": Resp(body=PDF)})
    res = fs.fetch_row(s, _row("https://upsc.gov.in/a.pdf"), tmp_path, ALLOW, refetch=True)
    assert res["status"] == "conflict"
    assert target.read_bytes() == b"%PDF-1.0 original"
    assert (target.parent / "n.pdf.conflict").read_bytes() == PDF


def test_retries_three_times_with_backoff(tmp_path):
    s = Session({"https://upsc.gov.in/a.pdf": [Resp(503), ConnectionError("reset"), Resp(body=PDF)]})
    sleeps = []
    res = fs.fetch_row(s, _row("https://upsc.gov.in/a.pdf"), tmp_path, ALLOW, sleep=sleeps.append)
    assert res["status"] == "downloaded" and sleeps == [2.0, 4.0]


def test_gives_up_after_three_attempts(tmp_path):
    s = Session({"https://upsc.gov.in/a.pdf": [Resp(500), Resp(500), Resp(500), Resp(body=PDF)]})
    sleeps = []
    res = fs.fetch_row(s, _row("https://upsc.gov.in/a.pdf"), tmp_path, ALLOW, sleep=sleeps.append)
    assert res["status"] == "http_error" and len(s.calls) == 3


def test_retry_after_seconds_is_honoured_when_longer(tmp_path):
    s = Session({"https://upsc.gov.in/a.pdf": [Resp(429, headers={"Retry-After": "7"}), Resp(body=PDF)]})
    sleeps = []
    res = fs.fetch_row(s, _row("https://upsc.gov.in/a.pdf"), tmp_path, ALLOW, sleep=sleeps.append)
    assert res["status"] == "downloaded" and sleeps == [7.0]


def test_short_retry_after_keeps_backoff(tmp_path):
    s = Session({"https://upsc.gov.in/a.pdf": [Resp(503, headers={"Retry-After": "1"}), Resp(body=PDF)]})
    sleeps = []
    fs.fetch_row(s, _row("https://upsc.gov.in/a.pdf"), tmp_path, ALLOW, sleep=sleeps.append)
    assert sleeps == [2.0]


def test_retry_after_is_capped(tmp_path):
    s = Session({"https://upsc.gov.in/a.pdf": [Resp(429, headers={"Retry-After": "86400"}), Resp(body=PDF)]})
    sleeps = []
    fs.fetch_row(s, _row("https://upsc.gov.in/a.pdf"), tmp_path, ALLOW, sleep=sleeps.append)
    assert sleeps == [fs.MAX_RETRY_AFTER_SECONDS]


def test_retry_after_is_reported_when_attempts_run_out(tmp_path):
    s = Session({"https://upsc.gov.in/a.pdf": [Resp(429, headers={"Retry-After": "3"})] * 3})
    res = fs.fetch_row(s, _row("https://upsc.gov.in/a.pdf"), tmp_path, ALLOW, sleep=lambda _: None)
    assert res["status"] == "http_error" and "Retry-After 3 s" in res["detail"]


@pytest.mark.parametrize("value, expected", [
    ("120", 120.0), (" 0 ", 0.0), ("", None), (None, None), ("soon", None), ("-5", None),
    ("Wed, 21 Oct 2015 07:28:30 GMT", 30.0),     # 30 s after the fake now
    ("Wed, 21 Oct 2015 07:27:00 GMT", 0.0),      # in the past
])
def test_parse_retry_after(value, expected):
    now = lambda: 1445412480.0  # Wed, 21 Oct 2015 07:28:00 GMT
    assert fs.parse_retry_after(value, now=now) == expected


def test_archive_retries_back_off_longer(tmp_path):
    s = Session({WB_ID: [Resp(503), Resp(502), Resp(body=PDF)]})
    sleeps = []
    res = fs.fetch_row(s, _row(WB, original_url=OFFICIAL), tmp_path, ALLOW, sleep=sleeps.append)
    assert res["status"] == "downloaded" and sleeps == [15.0, 30.0]


def test_404_is_not_retried(tmp_path):
    s = Session({"https://upsc.gov.in/a.pdf": [Resp(404)]})
    res = fs.fetch_row(s, _row("https://upsc.gov.in/a.pdf"), tmp_path, ALLOW, sleep=lambda _: None)
    assert res["status"] == "http_refused" and len(s.calls) == 1


@pytest.mark.parametrize("slug, name", [("../x", "n.pdf"), ("upsc-cse", "../n.pdf"),
                                        ("upsc-cse", "n.txt"), ("", "n.pdf")])
def test_rejects_unsafe_row_names(tmp_path, slug, name):
    s = Session({})
    res = fs.fetch_row(s, _row("https://upsc.gov.in/a.pdf", name=name, slug=slug), tmp_path, ALLOW)
    assert res["status"] == "refused_row" and not s.calls


def test_run_writes_result_csv_sequentially(tmp_path):
    csv_path = tmp_path / "list.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fs.COLUMNS)
        w.writeheader()
        w.writerow(_row("https://upsc.gov.in/a.pdf", name="a.pdf"))
        w.writerow(_row("https://bad.example.com/b.pdf", name="b.pdf"))
    allow = tmp_path / "allow.txt"
    allow.write_text("# comment\nupsc.gov.in\n", encoding="utf-8")
    s = Session({"https://upsc.gov.in/a.pdf": Resp(body=PDF)})
    code = fs.run(csv_path, tmp_path / "root", allow, session=s, out=lambda *_: None)
    assert code == 1
    rows = list(csv.DictReader((tmp_path / "list.csv.result.csv").open(encoding="utf-8")))
    assert [r["status"] for r in rows] == ["downloaded", "refused_host"]
    assert rows[0]["sha256"] == hashlib.sha256(PDF).hexdigest()
    assert list(rows[0]) == list(fs.RESULT_COLUMNS)


def test_run_refuses_csv_missing_columns(tmp_path):
    csv_path = tmp_path / "list.csv"
    csv_path.write_text("exam_slug,url\nx,y\n", encoding="utf-8")
    assert fs.run(csv_path, tmp_path, tmp_path / "none.txt", session=Session({}), out=lambda *_: None) == 2


def test_committed_allowlist_seeds_core_bodies():
    domains = fs.load_allowlist(fs.DEFAULT_ALLOWLIST)
    for d in ("rbi.org.in", "opportunities.rbi.org.in", "sebi.gov.in", "pfrda.org.in", "ifsca.gov.in",
              "nabard.org", "ssc.gov.in", "upsc.gov.in", "pib.gov.in"):
        assert d in domains


def test_never_overwrites_an_earlier_conflict_download(tmp_path):
    target = tmp_path / "upsc-cse" / "results" / "n.pdf"
    target.parent.mkdir(parents=True)
    target.write_bytes(b"%PDF-1.0 original")
    first, second = b"%PDF-1.7 first", b"%PDF-1.7 second"
    url = "https://upsc.gov.in/a.pdf"
    s = Session({url: [Resp(body=first), Resp(body=second), Resp(body=first), Resp(body=second)]})
    res1 = fs.fetch_row(s, _row(url), tmp_path, ALLOW, refetch=True)
    res2 = fs.fetch_row(s, _row(url), tmp_path, ALLOW, refetch=True)
    assert res1["status"] == res2["status"] == "conflict"
    assert (target.parent / "n.pdf.conflict").read_bytes() == first
    assert (target.parent / "n.pdf.conflict.2").read_bytes() == second
    # Bytes already kept are reused, not written again.
    res3 = fs.fetch_row(s, _row(url), tmp_path, ALLOW, refetch=True)
    res4 = fs.fetch_row(s, _row(url), tmp_path, ALLOW, refetch=True)
    assert res3["detail"].endswith("n.pdf.conflict")
    assert res4["detail"].endswith("n.pdf.conflict.2")
    assert sorted(p.name for p in target.parent.iterdir()) == ["n.pdf", "n.pdf.conflict", "n.pdf.conflict.2"]
    assert target.read_bytes() == b"%PDF-1.0 original"



# ── Wayback copies (VC-D26) ─────────────────────────────────────────────────

OFFICIAL = "https://upsc.gov.in/sites/default/files/a.pdf?v=2"
WB = "https://web.archive.org/web/20230115000000/" + OFFICIAL
WB_ID = "https://web.archive.org/web/20230115000000id_/" + OFFICIAL


def test_archive_of_official_url_is_fetched_in_id_form(tmp_path):
    s = Session({WB_ID: Resp(body=PDF)})
    res = fs.fetch_row(s, _row(WB, original_url=OFFICIAL), tmp_path, ALLOW)
    assert res["status"] == "downloaded"
    assert [c[0] for c in s.calls] == [WB_ID]
    assert res["url"] == WB and res["original_url"] == OFFICIAL and res["fetched_url"] == WB_ID
    assert (tmp_path / "upsc-cse" / "results" / "n.pdf").read_bytes() == PDF


def test_archive_already_in_id_form_and_allowlisted_subdomain(tmp_path):
    original = "https://www.nabard.org/auth/writereaddata/file.pdf"
    url = "https://web.archive.org/web/2023id_/" + original
    s = Session({url: Resp(body=PDF)})
    res = fs.fetch_row(s, _row(url, original_url=original), tmp_path, ALLOW)
    assert res["status"] == "downloaded" and res["fetched_url"] == url


@pytest.mark.parametrize("original", [
    "https://mirror.example.com/a.pdf",
    "https://upsc.gov.in.evil.com/a.pdf",
    "https://upsc.gov.in@evil.com/a.pdf",
])
def test_archive_of_non_official_url_is_refused_without_request(tmp_path, original):
    s = Session({})
    url = "https://web.archive.org/web/20230115000000/" + original
    res = fs.fetch_row(s, _row(url, original_url=original), tmp_path, ALLOW)
    assert res["status"] == "refused_host" and not s.calls


@pytest.mark.parametrize("given", ["", "https://upsc.gov.in/sites/default/files/a.pdf",
                                   "https://upsc.gov.in/other.pdf"])
def test_archive_with_mismatched_original_url_is_refused(tmp_path, given):
    s = Session({})
    res = fs.fetch_row(s, _row(WB, original_url=given), tmp_path, ALLOW)
    assert res["status"] == "refused_row" and not s.calls
    assert "does not equal the archived original" in res["detail"]


def test_direct_row_original_url_must_be_blank_or_equal(tmp_path):
    s = Session({OFFICIAL: Resp(body=PDF)})
    assert fs.fetch_row(s, _row(OFFICIAL, original_url="https://upsc.gov.in/x.pdf"),
                        tmp_path, ALLOW)["status"] == "refused_row"
    res = fs.fetch_row(s, _row(OFFICIAL, original_url=OFFICIAL), tmp_path, ALLOW)
    assert res["status"] == "downloaded" and res["original_url"] == OFFICIAL


def test_direct_row_result_records_url_as_original(tmp_path):
    s = Session({OFFICIAL: Resp(body=PDF)})
    res = fs.fetch_row(s, _row(OFFICIAL), tmp_path, ALLOW)
    assert res["original_url"] == OFFICIAL and res["fetched_url"] == OFFICIAL


@pytest.mark.parametrize("resp", [
    Resp(body=b"<!DOCTYPE html><html><div id='wm-ipp-base'>Wayback toolbar</div>"
              b"<iframe src='a.pdf'></iframe></html>", ctype="text/html"),
    Resp(body=b"<!DOCTYPE html><html><div id='wm-ipp-base'></div></html>", ctype="application/pdf"),
])
def test_toolbar_wrapped_html_is_refused(tmp_path, resp):
    s = Session({WB_ID: resp})
    res = fs.fetch_row(s, _row(WB, original_url=OFFICIAL), tmp_path, ALLOW)
    assert res["status"] == "not_pdf"
    assert not (tmp_path / "upsc-cse").exists()


@pytest.mark.parametrize("url", [
    "https://web.archive.org/web/20230115000000if_/" + OFFICIAL,
    "https://web.archive.org/web/2023*/" + OFFICIAL,
    "https://web.archive.org/save/" + OFFICIAL,
    "https://web.archive.org/web/20230115000000/upsc.gov.in/a.pdf",
])
def test_other_wayback_forms_are_refused(tmp_path, url):
    s = Session({})
    res = fs.fetch_row(s, _row(url, original_url=OFFICIAL), tmp_path, ALLOW)
    assert res["status"] == "refused_url" and not s.calls


def test_archive_redirect_within_wayback_is_rewritten_to_id_form(tmp_path):
    nearest = "https://web.archive.org/web/20230116101010/" + OFFICIAL
    nearest_id = "https://web.archive.org/web/20230116101010id_/" + OFFICIAL
    s = Session({WB_ID: Resp(302, location=nearest), nearest_id: Resp(body=PDF)})
    res = fs.fetch_row(s, _row(WB, original_url=OFFICIAL), tmp_path, ALLOW)
    assert res["status"] == "downloaded" and res["fetched_url"] == nearest_id
    assert [c[0] for c in s.calls] == [WB_ID, nearest_id]


def test_archive_redirect_to_allowlisted_host_is_followed(tmp_path):
    s = Session({WB_ID: Resp(302, location=OFFICIAL), OFFICIAL: Resp(body=PDF)})
    res = fs.fetch_row(s, _row(WB, original_url=OFFICIAL), tmp_path, ALLOW)
    assert res["status"] == "downloaded" and res["fetched_url"] == OFFICIAL


@pytest.mark.parametrize("location, status", [
    ("https://cdn.example.com/a.pdf", "refused_host"),
    ("/web/20230116101010/https://mirror.example.com/a.pdf", "refused_host"),
    ("/save/https://upsc.gov.in/a.pdf", "refused_url"),
])
def test_archive_redirect_off_wayback_or_to_non_official_archive_is_refused(tmp_path, location, status):
    s = Session({WB_ID: Resp(302, location=location)})
    res = fs.fetch_row(s, _row(WB, original_url=OFFICIAL), tmp_path, ALLOW)
    assert res["status"] == status and [c[0] for c in s.calls] == [WB_ID]


def test_direct_row_may_not_redirect_into_wayback(tmp_path):
    s = Session({OFFICIAL: Resp(302, location=WB_ID)})
    res = fs.fetch_row(s, _row(OFFICIAL), tmp_path, ALLOW)
    assert res["status"] == "refused_host" and [c[0] for c in s.calls] == [OFFICIAL]


def test_wayback_is_not_on_the_committed_allowlist():
    domains = fs.load_allowlist(fs.DEFAULT_ALLOWLIST)
    assert not any("archive.org" in d for d in domains)
    assert not fs.host_allowed("web.archive.org", domains)


def test_result_csv_records_archive_and_original_url(tmp_path):
    csv_path = tmp_path / "list.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fs.COLUMNS)
        w.writeheader()
        w.writerow(_row(WB, original_url=OFFICIAL))
    s = Session({WB_ID: Resp(body=PDF)})
    assert fs.run(csv_path, tmp_path / "root", fs.DEFAULT_ALLOWLIST, session=s, out=lambda *_: None) == 0
    row = next(csv.DictReader((tmp_path / "list.csv.result.csv").open(encoding="utf-8")))
    assert (row["url"], row["original_url"], row["fetched_url"]) == (WB, OFFICIAL, WB_ID)


# ── Archive pacing (EI-DATA-3) ───────────────────────────────────────────────

class Clock:
    def __init__(self):
        self.t = 1000.0
        self.sleeps = []

    def __call__(self):
        return self.t

    def sleep(self, secs):
        self.sleeps.append(secs)
        self.t += secs


def test_archive_pacer_spaces_archive_requests_only():
    clock = Clock()
    pacer = fs.ArchivePacer(sleep=clock.sleep, clock=clock)
    pacer.before(WB_ID)                      # first archive request: no wait
    pacer.before(OFFICIAL)                   # direct host: never paced
    clock.t += 2.0
    pacer.before(WB_ID)                      # 2 s after the last: waits 3 s
    clock.t += 9.0
    pacer.before(WB_ID)                      # 9 s after: no wait
    assert clock.sleeps == [3.0]


def test_run_paces_consecutive_archive_rows(tmp_path):
    other = "https://web.archive.org/web/20230115000000id_/https://upsc.gov.in/b.pdf"
    csv_path = tmp_path / "list.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fs.COLUMNS)
        w.writeheader()
        w.writerow(_row(WB, name="a.pdf", original_url=OFFICIAL))
        w.writerow(_row("https://upsc.gov.in/c.pdf", name="c.pdf"))
        w.writerow(_row(other, name="b.pdf", original_url="https://upsc.gov.in/b.pdf"))
    s = Session({WB_ID: Resp(body=PDF), other: Resp(body=PDF), "https://upsc.gov.in/c.pdf": Resp(body=PDF)})
    clock = Clock()
    code = fs.run(csv_path, tmp_path / "root", fs.DEFAULT_ALLOWLIST, session=s, out=lambda *_: None,
                  sleep=clock.sleep, clock=clock)
    assert code == 0 and clock.sleeps == [fs.ARCHIVE_DELAY_SECONDS]
    assert [c[0] for c in s.calls] == [WB_ID, "https://upsc.gov.in/c.pdf", other]


def test_run_skips_existing_files_and_refetch_requests_them(tmp_path):
    csv_path = tmp_path / "list.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fs.COLUMNS)
        w.writeheader()
        w.writerow(_row("https://upsc.gov.in/a.pdf", name="a.pdf"))
    target = tmp_path / "root" / "upsc-cse" / "results" / "a.pdf"
    target.parent.mkdir(parents=True)
    target.write_bytes(PDF)
    s = Session({"https://upsc.gov.in/a.pdf": Resp(body=PDF)})
    assert fs.run(csv_path, tmp_path / "root", fs.DEFAULT_ALLOWLIST, session=s, out=lambda *_: None) == 0
    assert not s.calls
    assert fs.run(csv_path, tmp_path / "root", fs.DEFAULT_ALLOWLIST, session=s, out=lambda *_: None,
                  refetch=True) == 0
    assert len(s.calls) == 1


def test_main_passes_refetch(tmp_path, monkeypatch):
    seen = {}
    monkeypatch.setattr(fs, "run", lambda *a, **k: seen.update(k) or 0)
    csv_path = tmp_path / "list.csv"
    csv_path.write_text("x\n", encoding="utf-8")
    assert fs.main([str(csv_path), "--root", str(tmp_path), "--refetch"]) == 0
    assert seen == {"refetch": True}
