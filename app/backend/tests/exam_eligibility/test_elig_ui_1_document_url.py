"""ELIG-UI-1 L2 — the notification viewer's signed URL.

Only a document that is the source of a VERIFIED eligibility rule is served,
through a URL that expires within ten minutes. Never public.
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import exam_intelligence as ei_api
from app.core.auth import get_current_user
from tests.persona_questions._stub import SBStub

DOC = "d0000000-0000-0000-0000-000000000001"
DOC_PENDING = "d0000000-0000-0000-0000-000000000002"
DOC_UNLINKED = "d0000000-0000-0000-0000-000000000003"
DOC_BASELINE = "d0000000-0000-0000-0000-000000000004"
CYC = "c0000000-0000-0000-0000-000000000001"


class _Storage:
    def __init__(self):
        self.calls: list[tuple[str, str, int]] = []
        self._bucket = None

    def from_(self, bucket):
        self._bucket = bucket
        return self

    def create_signed_url(self, path, ttl):
        self.calls.append((self._bucket, path, ttl))
        return {"signedURL": f"https://storage.test/{self._bucket}/{path}?token=t&ttl={ttl}"}


def _asset(doc_id, title):
    return {"id": doc_id, "title": title, "storage_bucket": "exam-intel", "storage_path": f"n/{doc_id}.pdf",
            "mime_type": "application/pdf", "page_count": 12}


def _sb():
    sb = SBStub({
        "document_assets": [_asset(DOC, "RBI Grade B 2026 notification"), _asset(DOC_PENDING, "Draft"),
                            _asset(DOC_UNLINKED, "Someone's upload"), _asset(DOC_BASELINE, "Baseline notice")],
        "exam_cycles": [{"id": CYC, "source_url": "https://rbi.org.in/notice.pdf", "reviewer_status": "verified"}],
        "exam_cycle_stream_eligibility": [
            {"id": "r1", "exam_cycle_id": CYC, "source_document_id": DOC, "reviewer_status": "verified",
             "source_url": "https://www.sarkariresult.com/rbi"},
            {"id": "r2", "exam_cycle_id": CYC, "source_document_id": DOC_PENDING, "reviewer_status": "pending"},
            {"id": "r3", "exam_cycle_id": CYC, "source_document_id": DOC_PENDING, "reviewer_status": "rejected"},
        ],
        "exam_eligibility_rules": [
            {"id": "b1", "source_document_id": DOC_BASELINE, "reviewer_status": "verified", "source_url": None},
        ],
    })
    sb.storage = _Storage()
    return sb


def _client(sb, *, authed=True):
    app = FastAPI()
    app.include_router(ei_api.router, prefix="/api")
    ei_api.get_supabase_admin = lambda: sb  # type: ignore[assignment]
    if authed:
        app.dependency_overrides[get_current_user] = lambda: {"id": "u1", "role": "user"}
    return TestClient(app)


def _url(doc_id):
    return f"/api/exam-intelligence/eligibility-documents/{doc_id}/url"


def test_document_cited_by_a_verified_rule_gets_a_short_lived_signed_url():
    sb = _sb()
    r = _client(sb).get(_url(DOC))
    assert r.status_code == 200
    body = r.json()
    assert body["title"] == "RBI Grade B 2026 notification" and body["page_count"] == 12
    assert body["url"].startswith("https://storage.test/exam-intel/n/")
    assert 0 < body["expires_in"] <= 600
    assert sb.storage.calls == [("exam-intel", f"n/{DOC}.pdf", body["expires_in"])]
    # The rule's aggregator URL is dropped; the verified cycle's official one is offered.
    assert body["original_url"] == "https://rbi.org.in/notice.pdf"


def test_ttl_is_capped_at_ten_minutes(monkeypatch):
    from app.core import config

    monkeypatch.setattr(config, "get_settings",
                        lambda: type("S", (), {"LIBRARY_DOWNLOAD_URL_TTL_SECONDS": 86400})())
    assert _client(_sb()).get(_url(DOC)).json()["expires_in"] == 600


def test_baseline_rule_document_is_served_too():
    body = _client(_sb()).get(_url(DOC_BASELINE)).json()
    assert body["title"] == "Baseline notice" and body["original_url"] is None


@pytest.mark.parametrize("doc_id", [DOC_UNLINKED, DOC_PENDING, "d0000000-0000-0000-0000-00000000ffff"])
def test_unlinked_or_unverified_document_is_404_and_never_signed(doc_id):
    sb = _sb()
    r = _client(sb).get(_url(doc_id))
    assert r.status_code == 404
    assert sb.storage.calls == []


def test_unauthenticated_is_401_and_never_signed():
    sb = _sb()
    assert _client(sb, authed=False).get(_url(DOC)).status_code == 401
    assert sb.storage.calls == []


def test_malformed_id_is_rejected():
    assert _client(_sb()).get(_url("not-a-uuid")).status_code == 422
