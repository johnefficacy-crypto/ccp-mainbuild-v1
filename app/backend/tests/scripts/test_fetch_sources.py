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
    def __init__(self, status=200, body=b"", ctype="application/pdf", location=None):
        self.status_code = status
        self.content = body
        self.headers = {"Content-Type": ctype}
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


def _row(url, name="n.pdf", slug="upsc-cse"):
    return {"exam_slug": slug, "cycle_year": "2024", "document_kind": "cutoff_notice",
            "url": url, "file_name": name, "notes": ""}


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


def test_existing_same_bytes_is_kept(tmp_path):
    target = tmp_path / "upsc-cse" / "results" / "n.pdf"
    target.parent.mkdir(parents=True)
    target.write_bytes(PDF)
    s = Session({"https://upsc.gov.in/a.pdf": Resp(body=PDF)})
    assert fs.fetch_row(s, _row("https://upsc.gov.in/a.pdf"), tmp_path, ALLOW)["status"] == "exists"


def test_never_overwrites_different_bytes(tmp_path):
    target = tmp_path / "upsc-cse" / "results" / "n.pdf"
    target.parent.mkdir(parents=True)
    target.write_bytes(b"%PDF-1.0 original")
    s = Session({"https://upsc.gov.in/a.pdf": Resp(body=PDF)})
    res = fs.fetch_row(s, _row("https://upsc.gov.in/a.pdf"), tmp_path, ALLOW)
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
    res1 = fs.fetch_row(s, _row(url), tmp_path, ALLOW)
    res2 = fs.fetch_row(s, _row(url), tmp_path, ALLOW)
    assert res1["status"] == res2["status"] == "conflict"
    assert (target.parent / "n.pdf.conflict").read_bytes() == first
    assert (target.parent / "n.pdf.conflict.2").read_bytes() == second
    # Bytes already kept are reused, not written again.
    res3 = fs.fetch_row(s, _row(url), tmp_path, ALLOW)
    res4 = fs.fetch_row(s, _row(url), tmp_path, ALLOW)
    assert res3["detail"].endswith("n.pdf.conflict")
    assert res4["detail"].endswith("n.pdf.conflict.2")
    assert sorted(p.name for p in target.parent.iterdir()) == ["n.pdf", "n.pdf.conflict", "n.pdf.conflict.2"]
    assert target.read_bytes() == b"%PDF-1.0 original"
