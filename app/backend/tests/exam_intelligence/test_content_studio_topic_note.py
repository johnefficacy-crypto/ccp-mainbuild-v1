"""NOTES-1 — topic_note in the Content Studio content-cards API.

* ``topic_note`` is a known card type with the one subtype ``note``.
* The detail read (admin only) returns ``body`` and ``body_schema``.
* The Library list never returns them: it projects an explicit column list.

The shared CSSBStub ignores select projections, so the list test uses a
subclass that applies them, the way PostgREST does.
"""
from __future__ import annotations

from app.api import content_studio as cs
from tests.exam_intelligence.test_content_studio_quant_heuristics import (
    CSSBStub, _CSQuery, _client, _seed,
)

_BASE = "/api/admin/content-studio"
_NOTE = "00000000-0000-0000-0000-0000000000e1"
_BODY = {"schema": "ccp.topic_note/v1", "card_code": "fin-tvm-annuities", "sections": []}


class _ProjectingQuery(_CSQuery):
    def select(self, *args, **kwargs):
        cols = args[0] if args else "*"
        self._cols = None if cols.strip() == "*" else [c.strip() for c in cols.split(",")]
        return super().select(*args, **kwargs)

    def execute(self):
        res = super().execute()
        cols = getattr(self, "_cols", None)
        if cols and isinstance(res.data, list):
            res.data = [{k: v for k, v in r.items() if k in cols} for r in res.data]
        return res


class _ProjectingSB(CSSBStub):
    def table(self, name):
        return _ProjectingQuery(name, self.db)


def _note_seed():
    seed = _seed()
    seed["content_cards"].append({
        "id": _NOTE, "content_type": "topic_note", "card_subtype": "note",
        "topic_id": seed["topics"][0]["id"], "microtopic_id": None,
        "card_code": "fin-tvm-annuities", "name": "Time value of money: annuities",
        "body": _BODY, "body_schema": "ccp.topic_note/v1",
        "reviewer_status": "pending", "is_active": False,
        "created_at": "2026-12-11T00:00:00Z", "updated_at": "2026-12-11T00:00:00Z",
    })
    return seed


def test_topic_note_is_a_known_card_type_with_subtype_note():
    assert cs._CARD_TYPES["topic_note"] == frozenset({"note"})
    r = _client(_ProjectingSB(_note_seed())).get(
        f"{_BASE}/content-cards?content_type=topic_note&card_subtype=approach")
    assert r.status_code == 422


def test_list_returns_topic_notes_without_body():
    r = _client(_ProjectingSB(_note_seed())).get(f"{_BASE}/content-cards?content_type=topic_note")
    assert r.status_code == 200, r.text
    [item] = r.json()["items"]
    assert item["id"] == _NOTE and item["card_subtype"] == "note"
    assert "body" not in item and "body_schema" not in item


def test_list_column_projection_excludes_body_envelope():
    cols = {c.strip() for c in cs._CARD_LIST_COLUMNS.split(",")}
    assert "body" not in cols and "body_schema" not in cols
    assert {"id", "content_type", "card_code", "name", "reviewer_status", "is_active", "updated_at"} <= cols


def test_detail_returns_body_and_body_schema():
    r = _client(_ProjectingSB(_note_seed())).get(f"{_BASE}/content-cards/{_NOTE}")
    assert r.status_code == 200, r.text
    assert r.json()["body"] == _BODY
    assert r.json()["body_schema"] == "ccp.topic_note/v1"


def test_detail_of_other_card_types_has_null_body():
    sb = _ProjectingSB(_note_seed())
    heur_id = sb.db["content_cards"][0]["id"]
    r = _client(sb).get(f"{_BASE}/content-cards/{heur_id}")
    assert r.status_code == 200, r.text
    assert r.json()["body"] is None and r.json()["body_schema"] is None


def test_detail_denied_without_content_permission():
    r = _client(_ProjectingSB(_note_seed()), permissions=["some.other"]).get(
        f"{_BASE}/content-cards/{_NOTE}")
    assert r.status_code == 403
