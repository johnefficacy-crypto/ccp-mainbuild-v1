"""EI-VC-5 — the competition pack routes with status keys (stage, commit, review).

Against the in-memory ``CompPackSB`` of the EI-VC-3 route tests. Stage lints
``cutoffs_not_published_phases`` against the cycle's own phases; commit carries
the status keys into metadata; a cycle_summary with only ``cutoffs_status``
(no values, no evidence) is submitted and published. The SQL is proved by
``test_ei_vc_5_migration_integration.py``.
"""
from __future__ import annotations

import json

from tests.exam_intelligence.test_comp_pack_importer import _BASE, _extract, _stage, ctx  # noqa: F401 — ctx: fixture
from tests.exam_intelligence.test_ei_vc_5_status_keys import _vc5_pack

REASON = "Checked every value against the synthetic notice."


def _pack_bytes(pack: dict) -> bytes:
    return json.dumps(pack).encode()


def test_stage_checks_not_published_phases_against_the_cycle(ctx):
    bad = _vc5_pack(edit=lambda p: p["metrics"][1].update(cutoffs_not_published_phases=["mains"]))
    r = _stage(ctx, _pack_bytes(bad))
    assert r.status_code == 422, r.text
    errors = r.json()["detail"]["report"]["errors"]
    assert [e["code"] for e in errors] == ["invalid_metric"] and "['mains']" in errors[0]["message"]
    assert ctx.sb.db["competition_pack_imports"] == [] and ctx.sb.db["document_assets"] == []


def test_commit_and_review_carry_the_status_keys(ctx):
    r = _stage(ctx, _pack_bytes(_vc5_pack()))
    assert r.status_code == 200, r.text
    assert r.json()["report"]["lint"]["warnings"] == []
    import_id = r.json()["import_id"]
    _extract(ctx, import_id)
    assert ctx.client.get(f"{_BASE}/{import_id}").json()["status"] == "ready"
    r = ctx.client.post(f"{_BASE}/{import_id}/commit")
    assert r.status_code == 200, r.text

    rows = {m["metadata"]["pack_key"]: m for m in ctx.sb.db["exam_competition_metrics"]}
    assert rows["cycle_summary:-:-"]["metadata"]["vacancy_basis"] == "advertised"
    status_row = rows["cycle_summary:-:technical"]
    assert status_row["vacancy_total"] is None and status_row["source_page"] is None
    assert {k: status_row["metadata"].get(k) for k in ("cutoffs_status", "cutoffs_not_published_phases")} == {
        "cutoffs_status": "not_published", "cutoffs_not_published_phases": ["prelims"]}
    assert not [e for e in ctx.sb.db["exam_competition_metric_evidence"] if e["metric_id"] == status_row["id"]]

    for mode in ("submit", "publish"):
        body = ctx.client.post(f"{_BASE}/{import_id}/review", json={"mode": mode, "reason": REASON}).json()
        assert body["review"]["ok"] is True, body
    assert status_row["reviewer_status"] == "reviewed"
