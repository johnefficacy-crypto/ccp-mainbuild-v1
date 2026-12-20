"""ALERT-1: alert emails link to the recruitment detail route, not /app/exams/<id>."""
from app.notifications.dispatcher import _render_email


def test_email_url_opens_the_recruitment(monkeypatch):
    monkeypatch.setenv("PUBLIC_APP_URL", "https://app.example.test/")
    alert = {
        "alert_type": "new_match",
        "recruitment_id": "rid-1",
        "recruitment": {"name": "CGL 2026", "organization": {"name": "SSC"}},
    }
    _subject, body = _render_email(alert)
    assert "https://app.example.test/app/eligibility/recruitments/rid-1" in body
    assert "/app/exams/" not in body
