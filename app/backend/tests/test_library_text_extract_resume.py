"""ELIG-EXTRACT-1 — resumable text extraction.

A fake PDF whose pages each cost time on a patched clock stands in for pypdf:
``_open_pdf_pages`` returns the fake pages, ``_monotonic`` is the fake clock.
The per-run budget stays ``EXTRACT_TIMEOUT_SECONDS`` (30 s).
"""
from __future__ import annotations

import pytest

from app.library import text_extract as text_extract_svc
from tests.test_library_text_extract import USER_A, _app, _seed_doc, sb  # noqa: F401  (fixture)

DOC = "5e5e5e5e-0000-4000-8000-000000000001"


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


class FakePage:
    def __init__(self, number: int, text: str, cost: float, clock: Clock, calls: list[int]):
        self.number, self.text, self.cost, self.clock, self.calls = number, text, cost, clock, calls

    def extract_text(self) -> str:
        self.calls.append(self.number)
        self.clock.now += self.cost
        return self.text


@pytest.fixture
def pdf(monkeypatch):
    """``pdf(texts, cost)`` installs a fake PDF; returns the per-page call log."""
    clock = Clock()
    calls: list[int] = []
    state = {"pages": []}

    def install(texts: list[str], cost: float) -> list[int]:
        state["pages"] = [FakePage(n, t, cost, clock, calls) for n, t in enumerate(texts, start=1)]
        return calls

    monkeypatch.setattr(text_extract_svc, "_monotonic", clock)
    monkeypatch.setattr(text_extract_svc, "_open_pdf_pages", lambda _b: list(state["pages"]))
    install.clock, install.calls = clock, calls
    return install


@pytest.fixture
def rpc_log(sb, monkeypatch):  # noqa: F811
    calls: list[tuple[str, dict]] = []
    original = sb.rpc

    def capture(name, params):
        calls.append((name, dict(params)))
        return original(name, params)

    monkeypatch.setattr(sb, "rpc", capture)
    return calls


@pytest.fixture
def ocr_calls(monkeypatch):
    from app.library import ocr

    calls: list[dict] = []
    monkeypatch.setattr(ocr, "auto_enqueue_from_text_extract", lambda _sb, **kw: calls.append(kw))
    return calls


def _process(sb):  # noqa: F811
    r = _app(sb, USER_A).post(f"/api/library/items/{DOC}/process-text")
    assert r.status_code == 200, r.text
    return r.json()


def _job_row(sb):  # noqa: F811
    (job,) = [j for j in sb.db["document_processing_jobs"] if j["document_id"] == DOC]
    return job


def _pages(sb):  # noqa: F811
    return [p for p in sb.db.get("document_pages", []) if p["document_id"] == DOC]


def test_a_document_that_needs_three_runs_completes_in_three_runs(sb, pdf, rpc_log):  # noqa: F811
    _seed_doc(sb, doc_id=DOC)
    calls = pdf([f"page {n} text" for n in range(1, 10)], cost=12)  # 3 pages fit in 30 s

    first = _process(sb)
    assert first["job"]["status"] == "queued" and first["document"]["status"] == "processing"
    assert first["job"]["metrics"]["next_page"] == 4 and first["job"]["metrics"]["stored_page_count"] == 3
    assert [p["page_number"] for p in _pages(sb)] == [1, 2, 3]

    second = _process(sb)
    assert second["job"]["id"] == first["job"]["id"]           # the same job, resumed
    assert second["job"]["status"] == "queued" and second["job"]["metrics"]["next_page"] == 7
    assert second["job"]["metrics"]["run_start_page"] == 4

    third = _process(sb)
    assert third["job"]["id"] == first["job"]["id"]
    assert third["job"]["status"] == "succeeded" and third["document"]["status"] == "processed"
    metrics = third["job"]["metrics"]
    assert metrics["runs"] == 3 and metrics["stored_page_count"] == 9 and "next_page" not in metrics
    assert metrics["extracted_page_count"] == 9 and metrics["likely_needs_ocr"] is False

    # Parsing never restarted at page 1: every page was read exactly once, in order.
    assert calls == list(range(1, 10))
    stored = _pages(sb)
    assert [p["page_number"] for p in stored] == list(range(1, 10))
    assert [p["text_content"] for p in stored] == [f"page {n} text" for n in range(1, 10)]
    assert len(sb.db["document_processing_jobs"]) == 1

    batches = [(n, p["p_replace"], p["p_complete"], [r["page_number"] for r in p["p_pages"]])
               for n, p in rpc_log if n == "store_document_extraction_pages"]
    assert batches == [
        ("store_document_extraction_pages", True, False, [1, 2, 3]),
        ("store_document_extraction_pages", False, False, [4, 5, 6]),
        ("store_document_extraction_pages", False, True, [7, 8, 9]),
    ]
    assert not [n for n, _ in rpc_log if n == "finalize_document_extraction"]


def test_a_document_that_fits_in_one_run_is_finalized_exactly_as_before(sb, pdf, rpc_log):  # noqa: F811
    _seed_doc(sb, doc_id=DOC)
    pdf(["alpha", "", "gamma"], cost=1)

    body = _process(sb)
    assert body["job"]["status"] == "succeeded" and body["document"]["status"] == "processed"
    assert [n for n, _ in rpc_log] == ["finalize_document_extraction"]
    params = rpc_log[0][1]
    assert params["p_status"] == "succeeded" and params["p_error_code"] is None
    assert [(r["page_number"], r["text_content"], r["extraction_status"]) for r in params["p_pages"]] == [
        (1, "alpha", "extracted"), (2, "", "empty"), (3, "gamma", "extracted")]
    assert set(params["p_metrics"]) == {
        "page_count", "stored_page_count", "extracted_page_count", "empty_page_count", "char_count",
        "bytes_processed", "duration_ms", "likely_needs_ocr", "truncated", "page_cap", "timed_out"}
    assert params["p_metrics"]["empty_page_count"] == 1 and params["p_metrics"]["likely_needs_ocr"] is False
    assert [p["page_number"] for p in _pages(sb)] == [1, 2, 3]


def test_a_timeout_before_the_first_page_stores_nothing_and_never_asks_for_ocr(sb, pdf, monkeypatch, ocr_calls):  # noqa: F811
    _seed_doc(sb, doc_id=DOC)
    calls = pdf(["text"] * 5, cost=1)
    real_download = text_extract_svc._download_object

    def slow_download(*args):
        pdf.clock.now += 31                    # the download alone uses the whole budget
        return real_download(*args)

    monkeypatch.setattr(text_extract_svc, "_download_object", slow_download)
    body = _process(sb)
    job = {**body["job"], **_job_row(sb)}
    assert job["status"] == "failed" and job["error_code"] == "extract_timeout"
    assert job["metrics"]["likely_needs_ocr"] is False and job["metrics"]["stored_page_count"] == 0
    assert job["metrics"]["timed_out"] is True and "next_page" not in job["metrics"]
    assert calls == [] and _pages(sb) == [] and ocr_calls == []


def test_a_stalled_run_keeps_progress_and_a_requeue_resumes_it(sb, pdf, monkeypatch):  # noqa: F811
    _seed_doc(sb, doc_id=DOC)
    calls = pdf([f"p{n}" for n in range(1, 7)], cost=12)
    first = _process(sb)
    assert first["job"]["metrics"]["next_page"] == 4

    real_download = text_extract_svc._download_object
    monkeypatch.setattr(text_extract_svc, "_download_object",
                        lambda *a: (setattr(pdf.clock, "now", pdf.clock.now + 31), real_download(*a))[1])
    stalled = _process(sb)
    assert stalled["job"]["status"] == "failed" and _job_row(sb)["error_code"] == "extract_timeout"
    assert stalled["job"]["metrics"]["next_page"] == 4 and stalled["job"]["metrics"]["likely_needs_ocr"] is False
    assert [p["page_number"] for p in _pages(sb)] == [1, 2, 3]   # earlier pages kept

    monkeypatch.setattr(text_extract_svc, "_download_object", real_download)
    requeued = text_extract_svc.requeue_text_extract(sb, DOC)
    assert requeued["requeued"] is True and requeued["job"]["id"] == first["job"]["id"]
    assert requeued["job"]["status"] == "queued"

    done = _process(sb)
    assert done["job"]["status"] == "succeeded" and done["job"]["id"] == first["job"]["id"]
    assert calls == list(range(1, 7))
    assert [p["page_number"] for p in _pages(sb)] == list(range(1, 7))


def test_an_image_only_pdf_still_sets_likely_needs_ocr(sb, pdf, ocr_calls):  # noqa: F811
    _seed_doc(sb, doc_id=DOC)
    pdf(["", "  ", ""], cost=1)
    body = _process(sb)
    assert body["job"]["status"] == "succeeded"
    assert body["job"]["metrics"]["likely_needs_ocr"] is True
    assert body["job"]["metrics"]["empty_page_count"] == 3
    assert ocr_calls == [{"item_id": DOC, "user_id": USER_A["id"]}]


def test_a_multi_run_image_only_pdf_hands_off_to_ocr_only_when_complete(sb, pdf, ocr_calls):  # noqa: F811
    _seed_doc(sb, doc_id=DOC)
    pdf([""] * 6, cost=12)
    partial = _process(sb)
    assert partial["job"]["status"] == "queued" and ocr_calls == []
    _process(sb)
    assert ocr_calls == [{"item_id": DOC, "user_id": USER_A["id"]}]


def test_the_page_cap_still_truncates_a_resumed_document(sb, pdf, monkeypatch):  # noqa: F811
    _seed_doc(sb, doc_id=DOC)
    monkeypatch.setattr(text_extract_svc, "MAX_EXTRACT_PAGES", 4)
    pdf([f"p{n}" for n in range(1, 9)], cost=12)
    _process(sb)
    done = _process(sb)
    assert done["job"]["status"] == "succeeded"
    assert done["job"]["metrics"]["truncated"] is True and done["job"]["metrics"]["page_count"] == 8
    assert [p["page_number"] for p in _pages(sb)] == [1, 2, 3, 4]
