"""SCOPE-RBIB-1 — POST /exam-phase-sections/{id}/subjects: add secondary subjects."""
from __future__ import annotations

import pytest

from app.api import admin_exam_intel_cms as cms_api
from app.core.auth import get_current_user
from tests.exam_intelligence.test_cms_sections_competition import _SEC, _client
from tests.exam_intelligence.test_cms_taxonomy import TaxSBStub

URL = f"{_SEC}/sec1/subjects"


def _sb(mapping=None):
    return TaxSBStub({
        "subjects": [{"id": "s-ga", "slug": "general-awareness", "is_active": True},
                     {"id": "s-bank", "slug": "banking", "is_active": True},
                     {"id": "s-fa", "slug": "financial-awareness", "is_active": True},
                     {"id": "s-old", "slug": "retired", "is_active": False}],
        "exam_phase_sections": [{"id": "sec1", "exam_phase_id": "ph1", "subject_id": "s-ga", "section_label": "GA"}],
        "exam_phase_section_subjects": [{"section_id": "sec1", "subject_id": "s-ga", "is_primary": True}]
        if mapping is None else mapping,
        "admin_audit_logs": [],
    })


def _post(sb, url=URL, **payload):
    return _client(sb).post(url, json={"reason": "SCOPE-RBIB-1 test", "payload": payload})


def _map(sb):
    return {(r["subject_id"], r["is_primary"]) for r in sb.db["exam_phase_section_subjects"]}


BOTH = ["banking", "financial-awareness"]


def test_dry_run_is_the_default_and_writes_nothing():
    sb = _sb()
    r = _post(sb, subject_slugs=BOTH)
    assert r.status_code == 200, r.text
    assert r.json()["dry_run"] is True and r.json()["to_add"] == BOTH
    assert _map(sb) == {("s-ga", True)} and not sb.db["admin_audit_logs"]


def test_apply_adds_secondaries_keeps_the_primary_and_audits_once():
    sb = _sb()
    r = _post(sb, subject_slugs=BOTH, dry_run=False)
    assert r.status_code == 200, r.text
    want = {("s-ga", True), ("s-bank", False), ("s-fa", False)}
    assert _map(sb) == want
    (log,) = sb.db["admin_audit_logs"]
    assert log["action"] == "exam_intel.cms.exam_phase_section.subjects_add"
    assert log["new_value"]["added"] == BOTH

    again = _post(sb, subject_slugs=BOTH, dry_run=False).json()
    assert again["to_add"] == [] and again["already_mapped"] == BOTH
    assert _map(sb) == want and len(sb.db["admin_audit_logs"]) == 1


def test_naming_the_primary_never_demotes_it():
    sb = _sb()
    assert _post(sb, subject_slugs=["general-awareness", "banking"], dry_run=False).json()["to_add"] == ["banking"]
    assert ("s-ga", True) in _map(sb)


@pytest.mark.parametrize("payload", [
    {}, {"subject_slugs": []}, {"subject_slugs": "banking"}, {"subject_slugs": [None]},
    {"subject_slugs": ["banking", "nope"], "dry_run": False},
    {"subject_slugs": ["retired"], "dry_run": False},
    {"subject_slugs": ["banking"], "dry_run": "false"},
    {"subject_slugs": ["banking"], "is_primary": True},
])
def test_bad_payload_is_refused_and_writes_nothing(payload):
    sb = _sb()
    assert _post(sb, **payload).status_code == 422
    assert _map(sb) == {("s-ga", True)}


def test_unknown_section_404():
    assert _post(_sb(), url=f"{_SEC}/nope/subjects", subject_slugs=BOTH).status_code == 404


def test_section_without_a_primary_row_is_refused():
    sb = _sb(mapping=[])
    assert _post(sb, subject_slugs=BOTH, dry_run=False).status_code == 409
    assert _map(sb) == set()


def test_needs_the_cms_permission():
    client = _client(_sb())
    client.app.dependency_overrides[get_current_user] = lambda: {"id": "a2", "role": "admin", "permissions": []}
    assert cms_api.PERM_CMS
    r = client.post(URL, json={"reason": "no permission", "payload": {"subject_slugs": BOTH}})
    assert r.status_code == 403
