"""OBS-1: production error monitoring through Sentry, off unless configured.

``init_sentry()`` is a no-op when ``SENTRY_DSN`` is unset or blank: nothing is
imported and nothing is sent, so dev, test and CI behave exactly as before.

When a DSN is set, every event passes ``before_send``. That function keeps
only technical error data and the Supabase user id:

* no request body, cookies, query string or ``Authorization`` header;
* no request headers apart from a short technical allow-list;
* any key matching ``phone|email|otp|token|password|secret|dob|date_of_birth|name``
  (case-insensitive, anywhere it is nested) is replaced with ``[Filtered]``;
* email addresses, phone numbers and bearer/JWT tokens in messages are
  redacted;
* the user is reduced to ``{"id": <supabase user id>}``;
* 4xx ``HTTPException``s are dropped — they are expected answers, not errors.

Stack-frame local variables are never attached, and log records are neither
sent as events nor kept as breadcrumbs (log shipping is out of scope).

Errors are sampled at 100%. Performance tracing samples at
``SENTRY_TRACES_SAMPLE_RATE`` (default 0.05).
"""
from __future__ import annotations

import logging
import os
import re
from typing import Any
from urllib.parse import urlsplit, urlunsplit

logger = logging.getLogger(__name__)

FILTERED = "[Filtered]"
DEFAULT_TRACES_SAMPLE_RATE = 0.05
DEFAULT_ENVIRONMENT = "production"

PII_KEY_RE = re.compile(r"phone|email|otp|token|password|secret|dob|date_of_birth|name", re.IGNORECASE)

# Request headers worth keeping: none of them identify the learner.
SAFE_HEADERS = frozenset({"user-agent", "content-type", "content-length", "accept"})

# Sentry's own technical contexts. Their keys (browser "name", os "name",
# runtime "name", ...) describe the platform, not the learner.
SAFE_CONTEXTS = frozenset({"runtime", "os", "device", "browser", "trace", "app", "culture", "response"})

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_JWT_RE = re.compile(r"\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+")
_BEARER_RE = re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]+")
# Indian mobile numbers, with or without +91 / 0, optionally split 5-5.
_PHONE_RE = re.compile(r"(?<!\d)(?:\+?91[\s-]?|0)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")

_initialized = False


def _redact_text(value: Any) -> Any:
    if not isinstance(value, str) or not value:
        return value
    value = _JWT_RE.sub(FILTERED, value)
    value = _BEARER_RE.sub(f"Bearer {FILTERED}", value)
    value = _EMAIL_RE.sub(FILTERED, value)
    value = _PHONE_RE.sub(FILTERED, value)
    return value


def scrub_value(value: Any) -> Any:
    """Recursively filter PII keys and redact PII-looking strings."""
    if isinstance(value, dict):
        out: dict = {}
        for key, inner in value.items():
            if isinstance(key, str) and PII_KEY_RE.search(key):
                out[key] = FILTERED
            else:
                out[key] = scrub_value(inner)
        return out
    if isinstance(value, (list, tuple)):
        return [scrub_value(v) for v in value]
    return _redact_text(value)


def _strip_query(url: Any) -> Any:
    if not isinstance(url, str) or not url:
        return url
    try:
        parts = urlsplit(url)
    except ValueError:
        return url.split("?", 1)[0].split("#", 1)[0]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))


def _scrub_request(request: Any) -> dict:
    if not isinstance(request, dict):
        return {}
    out: dict = {}
    if "method" in request:
        out["method"] = request["method"]
    if "url" in request:
        out["url"] = _strip_query(request["url"])
    headers = request.get("headers")
    if isinstance(headers, dict):
        out["headers"] = {k: v for k, v in headers.items() if str(k).lower() in SAFE_HEADERS}
    # body (data), cookies, query_string and env are dropped on purpose.
    return out


def scrub_breadcrumb(crumb: Any) -> Any:
    if not isinstance(crumb, dict):
        return crumb
    out = dict(crumb)
    if "message" in out:
        out["message"] = _redact_text(out["message"])
    data = out.get("data")
    if isinstance(data, dict):
        data = dict(data)
        for key in ("http.query", "http.fragment", "query", "query_string"):
            data.pop(key, None)
        for key in ("url", "from", "to"):
            if key in data:
                data[key] = _strip_query(data[key])
        out["data"] = scrub_value(data)
    return out


def _scrub_exception(exception: Any) -> Any:
    if not isinstance(exception, dict):
        return exception
    values = exception.get("values")
    if not isinstance(values, list):
        return exception
    cleaned = []
    for item in values:
        if not isinstance(item, dict):
            cleaned.append(item)
            continue
        item = dict(item)
        item["value"] = _redact_text(item.get("value"))
        trace = item.get("stacktrace")
        if isinstance(trace, dict) and isinstance(trace.get("frames"), list):
            frames = []
            for frame in trace["frames"]:
                if isinstance(frame, dict):
                    frame = {k: v for k, v in frame.items() if k != "vars"}
                frames.append(frame)
            item["stacktrace"] = {**trace, "frames": frames}
        cleaned.append(item)
    return {**exception, "values": cleaned}


def _scrub_user(user: Any) -> dict | None:
    if not isinstance(user, dict):
        return None
    user_id = user.get("id")
    if user_id in (None, ""):
        return None
    return {"id": str(user_id)}


def _is_expected_http_error(hint: dict | None) -> bool:
    exc_info = (hint or {}).get("exc_info")
    if not exc_info or len(exc_info) < 2:
        return False
    exc = exc_info[1]
    try:
        from starlette.exceptions import HTTPException as StarletteHTTPException
    except Exception:  # noqa: BLE001
        return False
    if isinstance(exc, StarletteHTTPException):
        return int(getattr(exc, "status_code", 500) or 500) < 500
    return False


def before_send(event: dict, hint: dict | None) -> dict | None:
    """Drop expected 4xx errors and strip everything but technical data."""
    if _is_expected_http_error(hint):
        return None
    if not isinstance(event, dict):
        return event

    event = dict(event)
    # Sentry's annotations of fields it trimmed or filtered; they point at
    # fields this function rewrites or drops anyway.
    event.pop("_meta", None)
    if "request" in event:
        event["request"] = _scrub_request(event["request"])
    user = _scrub_user(event.get("user"))
    if user is None:
        event.pop("user", None)
    else:
        event["user"] = user
    if "exception" in event:
        event["exception"] = _scrub_exception(event["exception"])
    if "message" in event:
        event["message"] = _redact_text(event["message"])
    logentry = event.get("logentry")
    if isinstance(logentry, dict):
        event["logentry"] = {
            **logentry,
            "message": _redact_text(logentry.get("message")),
            "formatted": _redact_text(logentry.get("formatted")),
            "params": scrub_value(logentry.get("params") or []),
        }
    for key in ("extra", "tags"):
        if key in event:
            event[key] = scrub_value(event[key])
    contexts = event.get("contexts")
    if isinstance(contexts, dict):
        event["contexts"] = {
            name: (ctx if name in SAFE_CONTEXTS else scrub_value(ctx)) for name, ctx in contexts.items()
        }
    breadcrumbs = event.get("breadcrumbs")
    if isinstance(breadcrumbs, dict) and isinstance(breadcrumbs.get("values"), list):
        event["breadcrumbs"] = {**breadcrumbs, "values": [scrub_breadcrumb(b) for b in breadcrumbs["values"]]}
    elif isinstance(breadcrumbs, list):
        event["breadcrumbs"] = [scrub_breadcrumb(b) for b in breadcrumbs]
    return event


def _scrub_span(span: Any) -> Any:
    if not isinstance(span, dict):
        return span
    out = dict(span)
    description = out.get("description")
    if isinstance(description, str):
        # "GET https://host/rest/v1/profiles?phone=eq.…" → drop the query.
        out["description"] = _redact_text(re.sub(r"\?\S*", "", description, count=1))
    data = out.get("data")
    if isinstance(data, dict):
        data = dict(data)
        for key in ("http.query", "http.fragment"):
            data.pop(key, None)
        if "url" in data:
            data["url"] = _strip_query(data["url"])
        out["data"] = scrub_value(data)
    return out


def before_send_transaction(event: dict, hint: dict | None) -> dict | None:
    """Performance traces carry URLs too: same rules as errors, plus spans."""
    event = before_send(event, None)
    if not isinstance(event, dict):
        return event
    if isinstance(event.get("transaction"), str):
        event["transaction"] = _strip_query(event["transaction"])
    if isinstance(event.get("spans"), list):
        event["spans"] = [_scrub_span(span) for span in event["spans"]]
    return event


def before_breadcrumb(crumb: dict, hint: dict | None) -> dict | None:
    return scrub_breadcrumb(crumb)


def traces_sample_rate() -> float:
    raw = (os.environ.get("SENTRY_TRACES_SAMPLE_RATE") or "").strip()
    if not raw:
        return DEFAULT_TRACES_SAMPLE_RATE
    try:
        rate = float(raw)
    except ValueError:
        return DEFAULT_TRACES_SAMPLE_RATE
    if rate != rate or rate < 0 or rate > 1:  # NaN or out of range
        return DEFAULT_TRACES_SAMPLE_RATE
    return rate


def release() -> str | None:
    """The deployed git SHA, where the platform provides it."""
    for name in ("SENTRY_RELEASE", "RENDER_GIT_COMMIT", "GIT_COMMIT_SHA"):
        value = (os.environ.get(name) or "").strip()
        if value:
            return value
    return None


def is_enabled() -> bool:
    return _initialized


def init_sentry(dsn: str | None = None, **overrides: Any) -> bool:
    """Start Sentry if a DSN is configured. Returns whether it is on.

    ``overrides`` go straight to ``sentry_sdk.init`` (tests pass a transport).
    """
    global _initialized
    dsn = (dsn if dsn is not None else os.environ.get("SENTRY_DSN") or "").strip()
    if not dsn:
        return False

    import sentry_sdk
    from sentry_sdk.integrations.fastapi import FastApiIntegration
    from sentry_sdk.integrations.logging import LoggingIntegration
    from sentry_sdk.integrations.starlette import StarletteIntegration

    server_errors = set(range(500, 600))
    options: dict[str, Any] = {
        "dsn": dsn,
        "send_default_pii": False,
        "include_local_variables": False,
        "max_request_body_size": "never",
        "sample_rate": 1.0,
        "traces_sample_rate": traces_sample_rate(),
        "environment": (os.environ.get("SENTRY_ENVIRONMENT") or "").strip() or DEFAULT_ENVIRONMENT,
        "release": release(),
        "before_send": before_send,
        "before_send_transaction": before_send_transaction,
        "before_breadcrumb": before_breadcrumb,
        "integrations": [
            StarletteIntegration(failed_request_status_codes=server_errors),
            FastApiIntegration(failed_request_status_codes=server_errors),
            # No log records as events or breadcrumbs: log shipping is out
            # of scope, and log lines can carry learner data.
            LoggingIntegration(level=None, event_level=None),
        ],
    }
    options.update(overrides)
    sentry_sdk.init(**options)
    _initialized = True
    logger.info("Sentry error monitoring on (environment=%s)", options["environment"])
    return True


def set_user_id(user_id: Any) -> None:
    """Tag the current scope with the Supabase user id — nothing else."""
    if not _initialized:
        return
    import sentry_sdk

    sentry_sdk.set_user({"id": str(user_id)} if user_id else None)
