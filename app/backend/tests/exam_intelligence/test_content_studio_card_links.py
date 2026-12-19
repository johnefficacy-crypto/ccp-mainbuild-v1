"""NOTES-2 — Content Studio link review path.

``GET  /admin/content-studio/content-card-links``          list (no card body)
``POST /admin/content-studio/content-card-links/{id}/review`` → cms_review_content_card_link

The RPC's own behaviour (CAS, transition matrix, section_key re-validation,
audit row, service_role-only EXECUTE) is proven against real Postgres in
tests/content/test_notes_2_migration_integration.py; here we prove the router
contract: auth, filters, projection, parameter marshalling and error mapping.
"""
from __future__ import annotations

import pytest

from tests.exam_intelligence.test_content_studio_quant_heuristics import (
    AUTHOR, REVIEW, CSSBStub, _client,
)

_BASE = "/api/admin/content-studio"
_NOTE = "00000000-0000-0000-0000-0000000000e1"
_STRAT = "00000000-0000-0000-0000-0000000000e2"
_L1 = "00000000-0000-0000-0000-00000000f001"
_L2 = "00000000-0000-0000-0000-00000000f002"
_L3 = "00000000-0000-0000-0000-00000000f003"


def _seed():
    return {
        "content_cards": [
            {"id": _NOTE, "content_type": "topic_note", "card_code": "fin-tvm-annuities",
             "body": {"sections": [{"key": "rates", "title": "Nominal and effective rates"}]},
             "body_schema": "ccp.topic_note/v1", "reviewer_status": "verified", "is_active": True},
            {"id": _STRAT, "content_type": "reasoning_strategy", "card_code": "rs-venn",
             "body": None, "body_schema": None, "reviewer_status": "verified", "is_active": True},
        ],
        "content_card_links": [
            {"id": _L1, "card_id": _NOTE, "question_id": "q1", "stimulus_id": None,
             "section_key": "rates", "relevance": "primary", "reviewer_status": "pending",
             "reviewed_by": "rev-x", "reviewed_at": None, "created_at": "2026-12-12T03:00:00Z"},
            {"id": _L2, "card_id": _NOTE, "question_id": "q2", "stimulus_id": None,
             "section_key": None, "relevance": "secondary", "reviewer_status": "verified",
             "reviewed_by": "rev-y", "reviewed_at": "2026-12-12T02:30:00Z",
             "created_at": "2026-12-12T02:00:00Z"},
            {"id": _L3, "card_id": _STRAT, "question_id": "q3", "stimulus_id": None,
             "section_key": None, "relevance": "primary", "reviewer_status": "verified",
             "reviewed_by": "rev-z", "reviewed_at": "2026-12-11T00:00:00Z",
             "created_at": "2026-12-11T00:00:00Z"},
        ],
    }


def _list(sb, qs="", **kw):
    return _client(sb, **kw).get(f"{_BASE}/content-card-links{qs}")


def _review(sb, link_id=_L1, body=None, **kw):
    body = body if body is not None else {"expected_status": "pending", "new_status": "verified"}
    return _client(sb, **kw).post(f"{_BASE}/content-card-links/{link_id}/review", json=body)


# ── auth ────────────────────────────────────────────────────────────────────

def test_list_denied_without_content_permission():
    assert _list(CSSBStub(_seed()), permissions=["some.other"]).status_code == 403


def test_list_denied_for_anonymous():
    assert _list(CSSBStub(_seed()), anonymous=True).status_code == 403


def test_review_denied_without_review_permission():
    sb = CSSBStub(_seed())
    r = _review(sb, permissions=[AUTHOR])
    assert r.status_code == 403
    assert sb.rpc_calls == []


def test_review_denied_for_non_admin_user():
    sb = CSSBStub(_seed())
    assert _review(sb, permissions=[], role="user").status_code == 403
    assert sb.rpc_calls == []


# ── list ────────────────────────────────────────────────────────────────────

def test_list_projection_has_section_title_and_no_body():
    r = _list(CSSBStub(_seed()))
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["total"] == 3
    first = data["items"][0]
    assert first["id"] == _L1  # newest first
    assert first == {
        "id": _L1, "card_id": _NOTE, "question_id": "q1", "stimulus_id": None,
        "card_code": "fin-tvm-annuities", "content_type": "topic_note",
        "section_key": "rates", "section_title": "Nominal and effective rates",
        "reviewer_status": "pending", "relevance": "primary", "reviewed_at": None,
        "created_at": "2026-12-12T03:00:00Z",
    }
    for item in data["items"]:
        assert "body" not in item and "body_schema" not in item and "reviewed_by" not in item


@pytest.mark.parametrize("qs,expected", [
    (f"?card_id={_NOTE}", [_L1, _L2]),
    (f"?card_id={_STRAT}", [_L3]),
    ("?status=pending", [_L1]),
    ("?status=verified", [_L2, _L3]),
    ("?has_section_key=true", [_L1]),
    ("?has_section_key=false", [_L2, _L3]),
    (f"?card_id={_NOTE}&status=verified&has_section_key=false", [_L2]),
])
def test_list_filters(qs, expected):
    r = _list(CSSBStub(_seed()), qs)
    assert r.status_code == 200, r.text
    assert [i["id"] for i in r.json()["items"]] == expected


def test_list_pagination():
    r = _list(CSSBStub(_seed()), "?limit=2&offset=1")
    assert r.status_code == 200, r.text
    body = r.json()
    assert [i["id"] for i in body["items"]] == [_L2, _L3]
    assert (body["total"], body["limit"], body["offset"]) == (3, 2, 1)


def test_list_rejects_unknown_status():
    assert _list(CSSBStub(_seed()), "?status=needs_correction").status_code == 422


def test_list_empty_when_nothing_linked():
    r = _list(CSSBStub({"content_card_links": [], "content_cards": []}))
    assert r.status_code == 200 and r.json()["items"] == []


# ── review ──────────────────────────────────────────────────────────────────

def test_review_happy_path_marshals_rpc_with_admin_actor():
    sb = CSSBStub(_seed())
    sb.rpc_result = {"ok": True, "audit_id": "aud-1", "link_id": _L1,
                     "prev_status": "pending", "new_status": "verified"}
    r = _review(sb)
    assert r.status_code == 200, r.text
    assert r.json() == {"ok": True, "result": sb.rpc_result}
    [(fn, params)] = sb.rpc_calls
    assert fn == "cms_review_content_card_link"
    assert params == {"p_link_id": _L1, "p_expected_status": "pending",
                      "p_new_status": "verified", "p_actor": "op-1", "p_reason": None}


def test_reject_passes_trimmed_reason():
    sb = CSSBStub(_seed())
    r = _review(sb, body={"expected_status": "verified", "new_status": "rejected",
                          "reason": "  wrong section for this question  "})
    assert r.status_code == 200, r.text
    assert sb.rpc_calls[0][1]["p_reason"] == "wrong section for this question"


@pytest.mark.parametrize("body", [
    {"expected_status": "pending", "new_status": "pending"},
    {"expected_status": "verified", "new_status": "verified"},
    {"expected_status": "rejected", "new_status": "verified"},
    {"expected_status": "verified", "new_status": "needs_correction"},
    {"expected_status": "pending", "new_status": "rejected"},             # no reason
    {"expected_status": "pending", "new_status": "rejected", "reason": "   "},
    {"expected_status": "pending", "new_status": "verified", "reason": "short"},
    {"expected_status": "pending", "new_status": "verified", "extra": 1},  # extra=forbid
])
def test_review_refuses_bad_requests_before_rpc(body):
    sb = CSSBStub(_seed())
    r = _review(sb, body=body)
    assert r.status_code == 422, r.text
    assert sb.rpc_calls == []


@pytest.mark.parametrize("error,status", [
    ("concurrent_modification: expected status=pending but found verified. Re-fetch and retry.", 409),
    ("transition_not_allowed: verified -> verified is not a permitted transition", 422),
    ("invalid_reason: p_reason is required when rejecting a link", 422),
    ("invalid_target_status: pending is not a permitted target status", 422),
    ("missing_actor_id: p_actor must not be NULL", 422),
    ("section_key_missing: rates is no longer a section key of card x; the link cannot be verified", 422),
    ("not_found: content_card_link x does not exist", 404),
    ("connection reset by peer", 500),
])
def test_review_maps_rpc_errors(error, status):
    sb = CSSBStub(_seed())
    sb.rpc_error = error
    r = _review(sb)
    assert r.status_code == status, r.text
