"""ANALYTICS-1 — first-party product analytics (funnel, retention, OTP health)."""
from app.analytics.events import CLIENT_EVENTS, EVENTS, clean_props, record

__all__ = ["CLIENT_EVENTS", "EVENTS", "clean_props", "record"]
