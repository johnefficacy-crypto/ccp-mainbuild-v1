"""``in_chunks``: the shared batching for unbounded ``.in_()`` lists (ELIG-FIX-6)."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.common.pagination import IN_CHUNK, in_chunks


def test_650_values_make_seven_requests_and_every_row_comes_back_in_order():
    sizes: list[int] = []

    def fetch(batch):
        sizes.append(len(batch))
        return [{"id": v} for v in batch]

    ids = [f"id-{i}" for i in range(650)]
    assert [r["id"] for r in in_chunks(ids, fetch)] == ids
    assert sizes == [100] * 6 + [50]
    assert IN_CHUNK == 100


def test_a_repeated_value_is_asked_for_once_even_across_batches():
    ids = ["a", "b", "c", "a"]
    rows = in_chunks(ids, lambda batch: [{"id": v} for v in batch], size=2)
    assert [r["id"] for r in rows] == ["a", "b", "c"]


def test_no_values_make_no_request():
    assert in_chunks([], lambda batch: pytest.fail("queried")) == []


def test_accepts_a_response_its_data_or_none_and_any_iterable():
    assert in_chunks({"a": 1}, lambda b: SimpleNamespace(data=[{"id": b[0]}])) == [{"id": "a"}]
    assert in_chunks({"a"}, lambda b: SimpleNamespace(data=None)) == []
    assert in_chunks(("a",), lambda b: None) == []


def test_a_failed_batch_raises_instead_of_returning_a_partial_result():
    def fetch(batch):
        if "c" in batch:
            raise RuntimeError("gateway")
        return [{"id": v} for v in batch]

    with pytest.raises(RuntimeError):
        in_chunks(["a", "b", "c"], fetch, size=2)


def test_verification_report_pages_by_source_are_the_same_as_one_ordered_read(monkeypatch):
    """The one paged list built on ``in_chunks``: pages must not depend on batches."""
    from app.api import admin_verification_reports as api
    from tests.persona_questions._stub import SBStub

    ids = [f"q-{i:03d}" for i in range(250)]
    reports = [
        {"id": f"r-{i:03d}", "scrape_queue_id": q, "lifecycle_status": "pending",
         "staleness_status": "fresh", "criticality_tier": "standard", "exam_family_key": None,
         "recruitment_id": None, "recommended_action": "review", "trigger_reason": "manual",
         "report_version": 1, "chain_root_id": None, "superseded_by": None,
         "updated_at": "2026-01-02T00:00:00+00:00", "created_at": f"2026-01-01T00:{(i * 7) % 250 // 60:02d}:{(i * 7) % 250 % 60:02d}+00:00"}
        for i, q in enumerate(ids)
    ]
    sb = SBStub({"scrape_queue": [{"id": q, "source_id": "s-1"} for q in ids],
                 "recruitment_verification_reports": reports})
    monkeypatch.setattr(api, "get_supabase_admin", lambda: sb)
    seen: list[str] = []
    for offset in range(0, 250, 50):
        page = api.list_verification_reports(
            lifecycle=None, tier=None, source_id="s-1", recommended_action=None,
            staleness_status=None, include_superseded=False, limit=50, offset=offset, _={})
        seen += [item.id for item in page.items]
    newest_first = sorted(reports, key=lambda r: r["created_at"], reverse=True)
    assert seen == [r["id"] for r in newest_first]
