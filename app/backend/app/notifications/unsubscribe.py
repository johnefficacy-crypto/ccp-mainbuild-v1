"""EMAIL-1: signed unsubscribe tokens and the headers/footer they go into.

A token is ``<payload>.<signature>``, both base64url without padding:

    payload   = JSON {"u": <user id>, "s": "all", "iat": <unix seconds>}
    signature = HMAC-SHA256(EMAIL_UNSUB_SECRET, payload)

It names the user by Supabase user id only, never by email address, and is
honoured for ``TOKEN_TTL_DAYS`` after it was issued. Using it needs no login:
holding the link is the proof, as with any one-click unsubscribe.

With ``EMAIL_UNSUB_SECRET`` unset no token can be made or checked, and the
dispatcher sends no notification email (it never sends one without a working
unsubscribe link).
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import json
import os
import time
from typing import Any
from urllib.parse import quote

TOKEN_TTL_DAYS = 180
SCOPE_ALL = "all"
_SCOPES = frozenset({SCOPE_ALL})
# Small allowance for clock drift between the process that issued a token
# and the one checking it.
_FUTURE_SKEW_SECONDS = 300

UNSUBSCRIBE_PATH = "/api/notifications/unsubscribe"
PREFERENCES_PATH = "/app/notifications/preferences"


class InvalidToken(ValueError):
    """The token is malformed, tampered with, expired, or of an unknown scope."""


def _secret() -> bytes:
    return os.environ.get("EMAIL_UNSUB_SECRET", "").strip().encode()


def is_configured() -> bool:
    return bool(_secret())


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _sign(secret: bytes, payload_b64: str) -> str:
    return _b64(hmac.new(secret, payload_b64.encode("ascii"), hashlib.sha256).digest())


def make_token(user_id: str, *, scope: str = SCOPE_ALL, now: float | None = None) -> str:
    secret = _secret()
    if not secret:
        raise RuntimeError("EMAIL_UNSUB_SECRET is not set")
    if not user_id:
        raise ValueError("user_id is required")
    if scope not in _SCOPES:
        raise ValueError(f"unknown scope {scope!r}")
    iat = int(now if now is not None else time.time())
    payload = json.dumps({"u": str(user_id), "s": scope, "iat": iat}, separators=(",", ":"))
    payload_b64 = _b64(payload.encode())
    return f"{payload_b64}.{_sign(secret, payload_b64)}"


def verify_token(token: str | None, *, now: float | None = None) -> dict[str, Any]:
    """Return ``{"user_id", "scope", "iat"}`` or raise ``InvalidToken``.

    Raises ``RuntimeError`` when the secret is unset: that is a server
    configuration fault, not a bad link.
    """
    secret = _secret()
    if not secret:
        raise RuntimeError("EMAIL_UNSUB_SECRET is not set")
    if not token or not isinstance(token, str) or len(token) > 512 or token.count(".") != 1:
        raise InvalidToken("malformed")
    payload_b64, sig = token.split(".")
    if not payload_b64 or not sig:
        raise InvalidToken("malformed")
    if not hmac.compare_digest(_sign(secret, payload_b64), sig):
        raise InvalidToken("bad signature")
    try:
        data = json.loads(_unb64(payload_b64))
    except (binascii.Error, ValueError, UnicodeDecodeError) as exc:
        raise InvalidToken("malformed") from exc
    if not isinstance(data, dict):
        raise InvalidToken("malformed")
    user_id, scope, iat = data.get("u"), data.get("s"), data.get("iat")
    if not isinstance(user_id, str) or not user_id or scope not in _SCOPES:
        raise InvalidToken("malformed")
    if not isinstance(iat, int) or isinstance(iat, bool):
        raise InvalidToken("malformed")
    current = now if now is not None else time.time()
    if iat > current + _FUTURE_SKEW_SECONDS:
        raise InvalidToken("issued in the future")
    if current - iat > TOKEN_TTL_DAYS * 86400:
        raise InvalidToken("expired")
    return {"user_id": user_id, "scope": scope, "iat": iat}


# ─── Links, headers and footer for one notification email ──────────────────


def _api_base_url() -> str:
    """Public base URL of this API. PUBLIC_API_URL, else Render's own URL."""
    return (
        os.environ.get("PUBLIC_API_URL", "").strip()
        or os.environ.get("RENDER_EXTERNAL_URL", "").strip()
    ).rstrip("/")


def _app_base_url() -> str:
    return os.environ.get("PUBLIC_APP_URL", "").strip().rstrip("/")


def unsubscribe_url(token: str) -> str | None:
    base = _api_base_url()
    if not base.startswith("https://"):
        return None
    return f"{base}{UNSUBSCRIBE_PATH}?t={quote(token, safe='')}"


def notification_email_extras(user_id: str) -> dict[str, Any] | None:
    """Footer and headers for a notification email to ``user_id``.

    ``None`` means no working unsubscribe link can be made (secret or public
    API URL missing), so the email must not be sent.
    """
    if not is_configured():
        return None
    url = unsubscribe_url(make_token(user_id))
    if not url:
        return None

    from app.core.config import get_settings  # late import: avoids a cycle at startup

    settings = get_settings()

    legal_email = (settings.LEGAL_EMAIL or "").strip()
    targets = [f"<{url}>"]
    if legal_email:
        targets.append(f"<mailto:{legal_email}?subject=unsubscribe>")
    headers = {
        "List-Unsubscribe": ", ".join(targets),
        "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
    }

    app_base = _app_base_url()
    manage = f"{app_base}{PREFERENCES_PATH}" if app_base else None
    lines = [
        "",
        "—",
        "You're getting this because email alerts are on for your Career Copilot account.",
    ]
    if manage:
        lines.append(f"Manage email alerts: {manage}")
    lines.append(f"Unsubscribe from all emails: {url}")
    sender = ", ".join(p for p in ((settings.LEGAL_NAME or "").strip(), (settings.LEGAL_CITY or "").strip()) if p)
    if sender:
        lines.append(f"Career Copilot · {sender}")
    return {"headers": headers, "footer": "\n".join(lines), "url": url}
