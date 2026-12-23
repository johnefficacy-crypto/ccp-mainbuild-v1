"""EI-DATA-3-FIX1 — the offline server check (competition_packs.offline_check).

Runs on the SYNTHETIC fixture pack. ``offline_check.server_pages`` is
monkeypatched, so no PDF is parsed: the "server extraction" is the fixture's
committed ``.server.txt`` (or an edited copy of it).
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.exam_eligibility.packs.text import split_pages
from app.exam_intelligence.competition_packs import offline_check

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "competition_packs"
RAW = json.loads((FIXTURES / "synthetic-officers-2026.json").read_bytes().decode("utf-8-sig"))
SERVER_PAGES = split_pages((FIXTURES / "synthetic-officers-2026.server.txt").read_bytes().decode("utf-8-sig"))
#: The bytes whose sha256 the fixture pack and manifest name (see the fixture README).
FAKE_PDF = b"%PDF-1.4 EI-VC-3 SYNTHETIC competition pack fixture (not a real PDF)\n"


def _pages(**edits: str) -> dict[int, str]:
    pages = {n: text for n, text in enumerate(SERVER_PAGES, start=1)}
    for key, text in edits.items():
        pages[int(key.removeprefix("p"))] = text
    return pages


@pytest.fixture
def extraction(monkeypatch):
    """Set what the server's extraction of the PDF returns; records the bytes it was given."""
    seen: list[bytes] = []

    def use(pages: dict[int, str]) -> list[bytes]:
        def fake(pdf_bytes: bytes) -> dict[int, str]:
            seen.append(pdf_bytes)
            return pages
        monkeypatch.setattr(offline_check, "server_pages", fake)
        return seen
    return use


def _codes(report) -> list[str]:
    return [e["code"] for e in report["errors"]]


def test_ok_when_quotes_are_on_the_server_pages(extraction):
    seen = extraction(_pages())
    report = offline_check.check_pack(RAW, FAKE_PDF)
    assert report["ok"] is True, report["errors"]
    assert report["errors"] == []
    assert report["server_pages_extracted"] == len(SERVER_PAGES)
    assert seen == [FAKE_PDF]


def test_pdf_mismatch(extraction):
    extraction(_pages())
    report = offline_check.check_pack(RAW, b"%PDF-1.4 some other document\n")
    assert report["ok"] is False
    assert _codes(report) == ["pdf_mismatch"]
    assert report["errors"][0]["path"] == "source.pdf_sha256"


def test_page_not_extracted(extraction):
    pages = _pages()
    del pages[2]
    extraction(pages)
    report = offline_check.check_pack(RAW, FAKE_PDF)
    assert report["ok"] is False
    missing = [e for e in report["errors"] if e["code"] == "server_page_not_extracted"]
    assert missing and all(e["path"].startswith("metrics.") for e in missing)
    assert all("[2]" in e["message"] for e in missing)


def test_quote_missing_from_server_page(extraction):
    extraction(_pages(p1=SERVER_PAGES[0].replace("Total vacancies: 120", "Total posts: 120")))
    report = offline_check.check_pack(RAW, FAKE_PDF)
    assert report["ok"] is False
    not_found = [e for e in report["errors"] if e["code"] == "server_evidence_quote_not_found"]
    assert [e["path"] for e in not_found] == ["metrics.0.evidence.0"]


def test_server_text_drift(extraction):
    extraction(_pages(p2=SERVER_PAGES[1] + "\n   Footnote added by a different extractor\n"))
    report = offline_check.check_pack(RAW, FAKE_PDF)
    assert report["ok"] is False
    assert _codes(report) == ["server_text_drift"]
    assert report["errors"][0]["path"] == "manifest.server_text_path"
    assert "[2]" in report["errors"][0]["message"]


def test_main_reports_unreadable_json(tmp_path, extraction, capsys):
    extraction(_pages())
    pack, pdf = tmp_path / "broken.json", tmp_path / "notice.pdf"
    pack.write_text("{not json", encoding="utf-8")
    pdf.write_bytes(FAKE_PDF)
    assert offline_check.main([str(pack), "--pdf", str(pdf)]) == 1
    out = json.loads(capsys.readouterr().out)
    assert out["ok"] is False
    assert [e["code"] for e in out["errors"]] == ["schema_invalid"]


def test_main_exit_0_on_ok(tmp_path, extraction, capsys):
    extraction(_pages())
    pdf = tmp_path / "notice.pdf"
    pdf.write_bytes(FAKE_PDF)
    assert offline_check.main([str(FIXTURES / "synthetic-officers-2026.json"), "--pdf", str(pdf)]) == 0
    assert json.loads(capsys.readouterr().out)["ok"] is True
