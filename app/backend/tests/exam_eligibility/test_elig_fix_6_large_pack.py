"""ELIG-FIX-6: a committed pack with hundreds of rules can be opened and
reviewed. All its rule ids used to go into one GET, past the gateway's URL
limit, so the review page answered 500 for national-kvs-nvs-teachers (646)."""
from __future__ import annotations

import copy
from uuid import uuid4

import pytest

from app.eligibility import runner
from app.exam_eligibility.packs import importer
from tests.exam_eligibility.test_pack_importer import _BASE, _committed, _review, ctx  # noqa: F401
from tests.persona_questions._stub import SBStub, _Query

_RULES = "exam_cycle_stream_eligibility"
_GATEWAY_MAX_IDS = 200


@pytest.fixture
def gateway(monkeypatch):
    """Record the size of every ``.in_()`` and refuse one too long for a URL."""
    calls: list[tuple[str, str, int]] = []
    real = _Query.in_

    def in_(self, key, vals):
        vals = list(vals)
        calls.append((self.name, key, len(vals)))
        if len(vals) > _GATEWAY_MAX_IDS:
            raise RuntimeError("414 Request-URI Too Large")
        return real(self, key, vals)

    monkeypatch.setattr(_Query, "in_", in_)
    return calls


def _large_import(ctx, cycle_rules: int) -> str:  # noqa: F811
    """A committed import whose commit report lists ``cycle_rules`` cycle rules."""
    import_id = _committed(ctx)
    db = ctx.sb.db
    listed = next(i for i in db[importer.TABLE] if str(i["id"]) == import_id)["report"]["commit"]["rules"]
    template = next(r for r in db[_RULES] if r["rule_type"] == "attempts_max")
    have = sum(1 for e in listed if e["layer"] == "cycle")
    for n in range(cycle_rules - have):
        row = {**copy.deepcopy(template), "id": str(uuid4())}
        db[_RULES].append(row)
        listed.append({"id": row["id"], "key": f"bulk-{n}", "layer": "cycle"})
    return import_id


def test_650_rule_ids_are_read_in_seven_queries_and_all_rows_return(ctx, gateway):  # noqa: F811
    import_id = _large_import(ctx, 650)
    imp = next(i for i in ctx.sb.db[importer.TABLE] if str(i["id"]) == import_id)
    gateway.clear()
    live = importer._live_rules(ctx.sb, imp)
    assert [n for table, key, n in gateway if (table, key) == (_RULES, "id")] == [100] * 6 + [50]
    expected = {e["key"]: str(e["id"]) for e in imp["report"]["commit"]["rules"]}
    assert {key: str(row["id"]) for key, row in live.items()} == expected


def test_the_review_page_opens_for_a_large_pack(ctx, gateway):  # noqa: F811
    import_id = _large_import(ctx, 650)
    r = ctx.client.get(f"{_BASE}/{import_id}")
    assert r.status_code == 200, r.text
    assert all(rule["rule_id"] and rule["reviewer_status"] == "draft" for rule in r.json()["rules"])


def test_review_verifies_every_rule_of_a_large_pack(ctx, gateway):  # noqa: F811
    import_id = _large_import(ctx, 650)
    ctx.flag = True
    r = _review(ctx, import_id, "single_operator")
    assert r.status_code == 200, r.text
    assert r.json()["review"]["ok"] is True, r.json()["review"]["steps"][-1]
    assert {row["reviewer_status"] for row in ctx.sb.db[_RULES]} == {"verified"}


def test_the_aspirant_criteria_read_batches_post_ids(gateway):
    posts = [f"post-{i}" for i in range(650)]
    sb = SBStub({
        "certification_criteria": [
            {"post_id": p, "certification_name": "CCC", "required": True} for p in posts],
        "certifications": [{"name": "CCC", "issuing_body": "NIELIT"}],
    })
    rows = runner._load_certification_criteria(sb, posts)
    assert [r["post_id"] for r in rows] == posts
    assert {r["certifications"]["issuer"] for r in rows} == {"NIELIT"}
    assert [n for table, _, n in gateway if table == "certification_criteria"] == [100] * 6 + [50]
