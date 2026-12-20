"""SEO-1: gzip for API responses, with the cases that must not be compressed.

Starlette's ``GZipMiddleware`` already leaves alone a response under
``minimum_size``, one that set ``Content-Encoding`` itself, and
``text/event-stream``. This adds two guards on top of it:

  * paths that are never compressed — the HTML receipt
    (``/payments/{id}/receipt``), which keeps its exact bytes and its
    ``private, no-store`` policy from SEC-HDR-1;
  * content types that are already compressed (zip, gzip, PDF, images, audio,
    video, octet-stream downloads), so an export or a file is never
    double-compressed.

Everything else — JSON above the threshold — is compressed when the client
sends ``Accept-Encoding: gzip``. A streamed response that is compressible is
gzipped chunk by chunk without buffering.
"""
from __future__ import annotations

import re

from starlette.datastructures import Headers
from starlette.middleware.gzip import GZipMiddleware, GZipResponder
from starlette.types import Message, Receive, Scope, Send

_EXCLUDED_PATHS = re.compile(r"/payments/[^/]+/receipt/?$")

_ALREADY_COMPRESSED = (
    "application/zip",
    "application/gzip",
    "application/x-gzip",
    "application/x-zip-compressed",
    "application/pdf",
    "application/octet-stream",
    "image/",
    "audio/",
    "video/",
)


class SelectiveGZipMiddleware(GZipMiddleware):
    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or _EXCLUDED_PATHS.search(scope.get("path", "")):
            await self.app(scope, receive, send)
            return
        if "gzip" not in Headers(scope=scope).get("Accept-Encoding", ""):
            await super().__call__(scope, receive, send)
            return

        inner = self.app

        async def app_with_bypass(scope: Scope, receive: Receive, gzip_send: Send) -> None:
            # Decide per response: an already-compressed body goes straight to
            # the real ``send``; anything else goes through the gzip responder.
            target = gzip_send

            async def choose(message: Message) -> None:
                nonlocal target
                if message["type"] == "http.response.start":
                    content_type = Headers(raw=message["headers"]).get("content-type", "").lower()
                    target = send if content_type.startswith(_ALREADY_COMPRESSED) else gzip_send
                await target(message)

            await inner(scope, receive, choose)

        responder = GZipResponder(app_with_bypass, self.minimum_size, compresslevel=self.compresslevel)
        await responder(scope, receive, send)
