"""SEO-1: API gzip — large JSON is compressed, small JSON and the excluded
cases are not, streaming still works, and the SEC-HDR-1 headers still apply."""
from __future__ import annotations

import gzip
import importlib
import io
import json
import zipfile

import pytest
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, Response, StreamingResponse
from fastapi.testclient import TestClient

from app.core.compression import SelectiveGZipMiddleware
from app.core.security_headers import SecurityHeadersMiddleware

_GZIP = {"Accept-Encoding": "gzip"}
_IDENTITY = {"Accept-Encoding": "identity"}
_BIG = {"rows": [{"id": i, "name": f"row-{i}", "note": "x" * 40} for i in range(200)]}
_RECEIPT = "<html><body>" + "<p>receipt line</p>" * 200 + "</body></html>"


def _zip_bytes() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("data.json", json.dumps(_BIG))
        zf.writestr("notes.txt", "n" * 5000)
    return buf.getvalue()


_ZIP = _zip_bytes()


@pytest.fixture
def client():
    app = FastAPI()
    app.add_middleware(SelectiveGZipMiddleware, minimum_size=1024)
    app.add_middleware(SecurityHeadersMiddleware)

    @app.get("/big")
    def _big():
        return _BIG

    @app.get("/small")
    def _small():
        return {"ok": True}

    @app.get("/api/payments/{payment_id}/receipt")
    def _receipt(payment_id: str):
        return HTMLResponse(_RECEIPT)

    @app.get("/export.zip")
    def _export():
        return Response(_ZIP, media_type="application/zip")

    @app.get("/export-stream.zip")
    def _export_stream():
        chunks = [_ZIP[i:i + 512] for i in range(0, len(_ZIP), 512)]
        return StreamingResponse(iter(chunks), media_type="application/zip")

    @app.get("/pre-encoded")
    def _pre_encoded():
        return Response(
            gzip.compress(json.dumps(_BIG).encode()),
            media_type="application/json",
            headers={"Content-Encoding": "gzip"},
        )

    @app.get("/events")
    def _events():
        return StreamingResponse(iter([b"data: a\n\n" * 200, b"data: b\n\n"]), media_type="text/event-stream")

    @app.get("/stream-text")
    def _stream_text():
        return StreamingResponse(iter([b"line\n" * 400, b"tail\n" * 400]), media_type="text/plain")

    # httpx would transparently decode gzip; these tests read the raw wire bytes.
    return TestClient(app)


def _raw(client, path, headers):
    with client.stream("GET", path, headers=headers) as resp:
        body = b"".join(resp.iter_raw())
    return resp, body


def test_large_json_is_gzipped_when_the_client_accepts_it(client):
    resp, body = _raw(client, "/big", _GZIP)
    plain = json.dumps(_BIG, separators=(",", ":")).encode()
    assert resp.headers["content-encoding"] == "gzip"
    assert "accept-encoding" in resp.headers["vary"].lower()
    assert int(resp.headers["content-length"]) == len(body) < len(plain) / 2
    assert json.loads(gzip.decompress(body)) == _BIG


def test_large_json_is_plain_without_accept_encoding_gzip(client):
    resp, body = _raw(client, "/big", _IDENTITY)
    assert "content-encoding" not in resp.headers
    assert json.loads(body) == _BIG


def test_small_json_is_not_gzipped(client):
    resp, body = _raw(client, "/small", _GZIP)
    assert "content-encoding" not in resp.headers
    assert json.loads(body) == {"ok": True}


def test_receipt_html_is_never_compressed_and_keeps_its_cache_policy(client):
    resp, body = _raw(client, "/api/payments/abc/receipt", _GZIP)
    assert "content-encoding" not in resp.headers
    assert body.decode() == _RECEIPT
    assert resp.headers["cache-control"] == "private, no-store"


@pytest.mark.parametrize("path", ["/export.zip", "/export-stream.zip"])
def test_zip_downloads_are_not_double_compressed(client, path):
    resp, body = _raw(client, path, _GZIP)
    assert "content-encoding" not in resp.headers
    assert body == _ZIP
    assert zipfile.ZipFile(io.BytesIO(body)).namelist() == ["data.json", "notes.txt"]


def test_a_response_that_set_content_encoding_is_left_alone(client):
    resp, body = _raw(client, "/pre-encoded", _GZIP)
    assert resp.headers["content-encoding"] == "gzip"
    # One layer of gzip, not two.
    assert json.loads(gzip.decompress(body)) == _BIG


def test_event_stream_is_not_compressed(client):
    resp, body = _raw(client, "/events", _GZIP)
    assert "content-encoding" not in resp.headers
    assert body == b"data: a\n\n" * 200 + b"data: b\n\n"


def test_a_compressible_stream_is_gzipped_and_arrives_whole(client):
    resp, body = _raw(client, "/stream-text", _GZIP)
    assert resp.headers["content-encoding"] == "gzip"
    assert "content-length" not in resp.headers
    assert gzip.decompress(body) == b"line\n" * 400 + b"tail\n" * 400


def test_streams_are_unchanged_without_gzip(client):
    _, body = _raw(client, "/stream-text", _IDENTITY)
    assert body == b"line\n" * 400 + b"tail\n" * 400


def test_security_headers_apply_to_compressed_responses(client):
    resp, _ = _raw(client, "/big", {**_GZIP, "Authorization": "Bearer t", "X-Forwarded-Proto": "https"})
    assert resp.headers["content-encoding"] == "gzip"
    assert resp.headers["x-content-type-options"] == "nosniff"
    assert resp.headers["x-frame-options"] == "DENY"
    assert resp.headers["cache-control"] == "no-store"
    assert "strict-transport-security" in resp.headers


# ── the real app ──────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def server():
    return importlib.import_module("server")


def test_registered_innermost_with_the_locked_threshold(server):
    from fastapi.middleware.cors import CORSMiddleware

    from app.core.request_timing import ServerTimingMiddleware

    stack = server.app.user_middleware
    assert [m.cls for m in stack] == [
        SecurityHeadersMiddleware, ServerTimingMiddleware, CORSMiddleware, SelectiveGZipMiddleware,
    ]
    assert stack[-1].kwargs == {"minimum_size": 1024}


def test_real_app_gzips_a_large_json_response(server):
    # The OpenAPI document is the one large JSON body that needs no database.
    client = TestClient(server.app)
    resp, body = _raw(client, "/openapi.json", _GZIP)
    assert resp.status_code == 200
    assert resp.headers["content-encoding"] == "gzip"
    assert resp.headers["x-content-type-options"] == "nosniff"
    assert "paths" in json.loads(gzip.decompress(body))


def test_real_app_leaves_small_json_and_cors_alone(server):
    client = TestClient(server.app)
    origin = server.cors_origins[0]
    resp, body = _raw(client, "/api/health", {**_GZIP, "Origin": origin})
    assert "content-encoding" not in resp.headers
    assert resp.headers["access-control-allow-origin"] == origin
    assert json.loads(body)["status"] == "ok"


def test_real_receipt_route_is_not_compressed(server):
    from app.core.auth import get_current_user

    server.app.dependency_overrides[get_current_user] = lambda: {"id": "u1"}
    try:
        resp, _ = _raw(TestClient(server.app), "/api/payments/not-a-uuid/receipt", {**_GZIP, "Authorization": "Bearer t"})
    finally:
        server.app.dependency_overrides.pop(get_current_user, None)
    assert "content-encoding" not in resp.headers
    assert resp.headers["cache-control"] == "private, no-store"
