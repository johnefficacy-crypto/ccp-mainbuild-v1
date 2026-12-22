"""SEC-HDR-1: security and cache headers on every API response.

Locked decisions (2026-12-20):

  * ``X-Content-Type-Options: nosniff``, ``Referrer-Policy: no-referrer`` and
    ``X-Frame-Options: DENY`` on every response;
  * ``Strict-Transport-Security`` only when the request arrived over HTTPS.
    Render terminates TLS, so that is read from ``X-Forwarded-Proto``;
  * no Content-Security-Policy: the API serves JSON, not documents;
  * ``Cache-Control: no-store`` on JSON responses to requests that carry an
    ``Authorization`` header, so a shared cache or the browser's disk cache
    never keeps one user's data;
  * the HTML receipt (``/payments/{id}/receipt``) is always
    ``Cache-Control: private, no-store``.

A header a route set itself is kept, except on the receipt, whose cache policy
is fixed here. CORS is separate and untouched.

Pure ASGI (not ``BaseHTTPMiddleware``) so streamed responses pass through
unbuffered.
"""
from __future__ import annotations

import re

from starlette.datastructures import Headers, MutableHeaders

HSTS_VALUE = "max-age=31536000; includeSubDomains"

STATIC_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
}

_RECEIPT_PATH = re.compile(r"/payments/[^/]+/receipt/?$")


def _is_https(scope, request_headers: Headers) -> bool:
    forwarded = request_headers.get("x-forwarded-proto")
    if forwarded:
        # A proxy chain appends; the first value is the client-facing hop.
        return forwarded.split(",")[0].strip().lower() == "https"
    return scope.get("scheme") == "https"


class SecurityHeadersMiddleware:
    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_headers = Headers(scope=scope)
        https = _is_https(scope, request_headers)
        authed = "authorization" in request_headers
        receipt = bool(_RECEIPT_PATH.search(scope.get("path", "")))

        async def send_with_headers(message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                for name, value in STATIC_HEADERS.items():
                    headers.setdefault(name, value)
                if https:
                    headers.setdefault("Strict-Transport-Security", HSTS_VALUE)
                if receipt:
                    headers["Cache-Control"] = "private, no-store"
                elif authed and headers.get("content-type", "").startswith("application/json"):
                    headers.setdefault("Cache-Control", "no-store")
            await send(message)

        await self.app(scope, receive, send_with_headers)
