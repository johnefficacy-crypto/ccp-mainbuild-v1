"""SEC-HDR-1: security and cache headers on API responses.

Covers the middleware on a small app (every branch) and on the real
``server.app`` (registered, outermost, applied to ``/api/health`` and to the
HTML receipt route).
"""
from __future__ import annotations

import importlib

import pytest
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse, StreamingResponse
from fastapi.testclient import TestClient

from app.core.security_headers import HSTS_VALUE, SecurityHeadersMiddleware

_STATIC = {
    "x-content-type-options": "nosniff",
    "referrer-policy": "no-referrer",
    "x-frame-options": "DENY",
}
_AUTH = {"Authorization": "Bearer t"}
_HTTPS = {"X-Forwarded-Proto": "https"}


def _assert_static(resp) -> None:
    for name, value in _STATIC.items():
        assert resp.headers.get(name) == value, name
    assert "content-security-policy" not in resp.headers
    assert "content-security-policy-report-only" not in resp.headers


@pytest.fixture
def client():
    app = FastAPI()
    app.add_middleware(SecurityHeadersMiddleware)

    @app.get("/json")
    def _json():
        return {"ok": True}

    @app.get("/text")
    def _text():
        return PlainTextResponse("ok")

    @app.get("/stream")
    def _stream():
        return StreamingResponse(iter([b"a", b"b"]), media_type="application/octet-stream")

    @app.get("/own-cache")
    def _own_cache():
        return JSONResponse({"ok": True}, headers={"Cache-Control": "private, max-age=30"})

    @app.get("/own-frame")
    def _own_frame():
        return JSONResponse({"ok": True}, headers={"X-Frame-Options": "SAMEORIGIN"})

    @app.get("/api/payments/{payment_id}/receipt")
    def _receipt(payment_id: str):
        return HTMLResponse("<html></html>", headers={"Cache-Control": "public, max-age=60"})

    @app.get("/api/payments/{payment_id}/receipt/extra")
    def _not_receipt(payment_id: str):
        return HTMLResponse("<html></html>")

    return TestClient(app)


@pytest.mark.parametrize("path", ["/json", "/text", "/stream", "/missing"])
def test_static_headers_on_every_response(client, path):
    _assert_static(client.get(path))


def test_hsts_absent_on_plain_http(client):
    assert "strict-transport-security" not in client.get("/json").headers
    resp = client.get("/json", headers={"X-Forwarded-Proto": "http"})
    assert "strict-transport-security" not in resp.headers


def test_hsts_when_forwarded_proto_is_https(client):
    resp = client.get("/json", headers=_HTTPS)
    assert resp.headers["strict-transport-security"] == HSTS_VALUE == "max-age=31536000; includeSubDomains"


def test_hsts_reads_the_client_facing_hop_of_a_proxy_chain(client):
    assert "strict-transport-security" in client.get("/json", headers={"X-Forwarded-Proto": "https, http"}).headers
    assert "strict-transport-security" not in client.get("/json", headers={"X-Forwarded-Proto": "http, https"}).headers


def test_hsts_on_direct_https_without_a_proxy():
    app = FastAPI()
    app.add_middleware(SecurityHeadersMiddleware)

    @app.get("/json")
    def _json():
        return {"ok": True}

    resp = TestClient(app, base_url="https://testserver").get("/json")
    assert resp.headers["strict-transport-security"] == HSTS_VALUE


def test_no_store_on_authenticated_json(client):
    assert client.get("/json", headers=_AUTH).headers["cache-control"] == "no-store"


def test_no_cache_header_on_anonymous_json(client):
    assert "cache-control" not in client.get("/json").headers


def test_no_store_on_authenticated_json_errors(client):
    resp = client.get("/missing", headers=_AUTH)
    assert resp.status_code == 404
    assert resp.headers["cache-control"] == "no-store"


def test_authenticated_non_json_is_left_alone(client):
    assert "cache-control" not in client.get("/text", headers=_AUTH).headers
    assert "cache-control" not in client.get("/stream", headers=_AUTH).headers


def test_route_set_headers_are_kept(client):
    assert client.get("/own-cache", headers=_AUTH).headers["cache-control"] == "private, max-age=30"
    assert client.get("/own-frame").headers["x-frame-options"] == "SAMEORIGIN"


@pytest.mark.parametrize("headers", [{}, _AUTH])
def test_receipt_is_private_no_store_whatever_the_route_set(client, headers):
    resp = client.get("/api/payments/abc/receipt", headers=headers)
    assert resp.headers["cache-control"] == "private, no-store"
    _assert_static(resp)


def test_receipt_rule_matches_only_the_receipt_path(client):
    assert "cache-control" not in client.get("/api/payments/abc/receipt/extra").headers


def test_streamed_body_is_untouched(client):
    assert client.get("/stream").content == b"ab"


# ── the real app ──────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def server():
    return importlib.import_module("server")


def test_registered_outermost_on_the_real_app(server):
    # Starlette builds the stack from user_middleware[0] outwards-in, so index 0
    # is the outermost layer: it also sees CORS preflight responses.
    assert server.app.user_middleware[0].cls is SecurityHeadersMiddleware


def test_health_route_carries_the_headers(server):
    client = TestClient(server.app)
    resp = client.get("/api/health")
    assert resp.status_code == 200
    _assert_static(resp)
    assert "strict-transport-security" not in resp.headers
    assert "cache-control" not in resp.headers

    resp = client.get("/api/health", headers={**_HTTPS, **_AUTH})
    assert resp.headers["strict-transport-security"] == HSTS_VALUE
    assert resp.headers["cache-control"] == "no-store"


def test_cors_preflight_carries_the_headers_and_cors_is_unchanged(server):
    origin = server.cors_origins[0]
    resp = TestClient(server.app).options(
        "/api/health",
        headers={"Origin": origin, "Access-Control-Request-Method": "GET"},
    )
    assert resp.headers["access-control-allow-origin"] == origin
    assert resp.headers["access-control-allow-credentials"] == "true"
    _assert_static(resp)


def test_real_receipt_route_is_private_no_store(server):
    from app.core.auth import get_current_user

    server.app.dependency_overrides[get_current_user] = lambda: {"id": "u1"}
    try:
        # Not a UUID, so the route 404s before touching the database; the cache
        # policy must hold on that response too.
        resp = TestClient(server.app).get("/api/payments/not-a-uuid/receipt", headers=_AUTH)
    finally:
        server.app.dependency_overrides.pop(get_current_user, None)
    assert resp.status_code == 404
    assert resp.headers["cache-control"] == "private, no-store"
    _assert_static(resp)
