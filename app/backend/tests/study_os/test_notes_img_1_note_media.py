"""NOTES-IMG-1 — learner read of a note image.

Pins: the note payload carries the image block without its storage path or
source URL; GET /api/study/topics/{id}/note/media/{card}/{key} signs the two
renditions of a verified, active note on the caller's topic and nothing else
(same gate as the page: coverage, planner-ready exam, D7); the TTL is capped;
storage failures map to 502; nothing is written.
"""
from __future__ import annotations

import json
from typing import Any

import pytest

from app.study_os import topic_note_media, topic_notes
from tests.persona_questions import _stub
from tests.persona_questions._stub import SBStub
from tests.study_os.test_notes_3_topic_page import FIXTURE, UNKNOWN, _card
from tests.study_os.test_syl1_roadmap import M, M2, MI, OUT, _client, _seed

CODE = "fin-tvm-annuities"
KEY = "rbi-building"
ASSET = f"notes/{CODE}/{KEY}.webp"


def _image(**over) -> dict:
    block = {
        "type": "image", "key": KEY, "asset": ASSET,
        "alt": "Front of the Reserve Bank of India central office",
        "caption": "The central office in Mumbai, where the policy rate is announced.",
        "credit": "Reserve Bank of India", "source_url": "https://www.rbi.org.in/",
        "licence": "GODL-India", "width": 1280, "height": 853, "kind": "photo",
    }
    block.update(over)
    return block


def _body(block: dict | None = None, *, nested: bool = False) -> dict:
    body = json.loads(FIXTURE.read_text(encoding="utf-8"))
    block = block or _image()
    if nested:
        block = {"type": "subsection", "title": "Where", "blocks": [block]}
    body["sections"][0]["blocks"].append(block)
    return body


class _Bucket:
    def __init__(self, storage: "_Storage", name: str) -> None:
        self.storage, self.name = storage, name

    def create_signed_url(self, path: str, ttl: int) -> Any:
        self.storage.signed.append((self.name, path, ttl))
        if self.storage.fail == "raise":
            raise RuntimeError("storage down")
        if self.storage.fail == "empty":
            return {}
        return {"signedURL": f"https://storage.example/{self.name}/{path}?token=t&ttl={ttl}"}


class _Storage:
    def __init__(self, fail: str | None = None) -> None:
        self.signed: list[tuple[str, str, int]] = []
        self.fail = fail

    def from_(self, name: str) -> _Bucket:
        return _Bucket(self, name)


def _sb(cards: list[dict] | None = None, fail: str | None = None) -> SBStub:
    cards = cards if cards is not None else [_card("card-a", CODE, topic=M, micro=MI, body=_body())]
    sb = SBStub(_seed(content_cards=cards))
    sb.storage = _Storage(fail)
    return sb


def _get(sb: SBStub, tid: str = M, code: str = CODE, key: str = KEY):
    return _client(sb).get(f"/api/study/topics/{tid}/note/media/{code}/{key}")


# ─── payload ────────────────────────────────────────────────────────────────

def test_note_payload_has_the_image_block_without_path_or_source_url():
    sb = _sb()
    res = _client(sb).get(f"/api/study/topics/{M}/note")
    assert res.status_code == 200, res.text
    [note] = res.json()["notes"]
    [block] = [b for s in note["sections"] for b in s["blocks"] if b["type"] == "image"]
    assert block == {
        "type": "image", "key": KEY, "alt": _image()["alt"], "caption": _image()["caption"],
        "credit": "Reserve Bank of India", "licence": "GODL-India",
        "width": 1280, "height": 853, "kind": "photo",
    }
    assert "notes/" not in res.text and "rbi.org.in" not in res.text and "topic-note-media" not in res.text
    assert sb.storage.signed == []  # reading the page signs nothing


def test_image_block_fields_are_an_allowlist():
    assert topic_notes.BLOCK_FIELDS["image"] == (
        ("key", "alt", "caption", "credit", "licence", "width", "height", "kind"), {})


# ─── signed read ────────────────────────────────────────────────────────────

def test_signs_thumbnail_and_full_rendition_from_the_private_bucket():
    sb = _sb()
    res = _get(sb)
    assert res.status_code == 200, res.text
    out = res.json()
    assert set(out) == {"thumb_url", "full_url", "expires_in"}
    ttl = out["expires_in"]
    assert 60 <= ttl <= 600
    assert sb.storage.signed == [
        ("topic-note-media", f"notes/{CODE}/{KEY}.thumb.webp", ttl),
        ("topic-note-media", ASSET, ttl),
    ]
    assert f"{KEY}.thumb.webp" in out["thumb_url"] and out["full_url"].split("?")[0].endswith(f"{KEY}.webp")


def test_ttl_is_capped_at_ten_minutes():
    from tests.study_os.test_syl1_roadmap import EXAM
    sb = _sb()
    out = topic_note_media.get_note_image(sb, "u-1", EXAM, M, CODE, KEY, ttl_seconds=86400)
    assert out["expires_in"] == 600
    out = topic_note_media.get_note_image(sb, "u-1", EXAM, M, CODE, KEY, ttl_seconds=1)
    assert out["expires_in"] == 60


def test_image_inside_a_subsection_is_served():
    sb = _sb([_card("card-a", CODE, topic=M, micro=MI, body=_body(nested=True))])
    assert _get(sb).status_code == 200


def test_macro_page_serves_an_image_of_a_descendants_note_and_the_micro_page_its_own():
    assert _get(_sb(), M).status_code == 200
    assert _get(_sb(), MI).status_code == 200


# ─── gate ───────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("tid", [UNKNOWN, OUT])
def test_topic_outside_the_callers_coverage_is_404(tid):
    sb = _sb()
    assert _get(sb, tid).status_code == 404
    assert sb.storage.signed == []


def test_note_on_another_topic_is_404():
    sb = _sb()
    assert _get(sb, M2).status_code == 404
    assert sb.storage.signed == []


@pytest.mark.parametrize("over", [
    {"status": "pending"}, {"status": "rejected"}, {"status": "needs_correction"},
    {"active": False}, {"ctype": "concept"},
])
def test_only_a_verified_active_topic_note_serves_media(over):
    sb = _sb([_card("card-a", CODE, topic=M, micro=MI, body=_body(), **over)])
    assert _get(sb).status_code == 404
    assert sb.storage.signed == []


def test_unknown_card_or_key_is_404():
    sb = _sb()
    assert _get(sb, code="no-such-card").status_code == 404
    assert _get(sb, key="no-such-image").status_code == 404
    assert _get(sb, key="repo-rate").status_code == 404  # a figure key, not an image
    assert sb.storage.signed == []


def test_a_stored_asset_that_is_not_this_cards_path_is_never_signed():
    for bad in (f"notes/other-card/{KEY}.webp", "https://asi.nic.in/a.webp", "../secrets/x.webp"):
        sb = _sb([_card("card-a", CODE, topic=M, micro=MI, body=_body(_image(asset=bad)))])
        assert _get(sb).status_code == 404
        assert sb.storage.signed == []


def test_no_target_exam_is_404_and_not_planner_ready_is_409():
    card = _card("card-a", CODE, topic=M, micro=MI, body=_body())
    for extra, status in (({"profiles": [{"id": "u-1", "target_exam": None}]}, 404),
                          ({"exam_topic_coverage": []}, 409)):
        sb = SBStub(_seed(content_cards=[card], **extra))
        sb.storage = _Storage()
        assert _get(sb).status_code == status
        assert sb.storage.signed == []


# ─── failures and writes ────────────────────────────────────────────────────

@pytest.mark.parametrize("fail", ["raise", "empty"])
def test_storage_failure_is_502_without_a_url(fail):
    res = _get(_sb(fail=fail))
    assert res.status_code == 502
    assert "storage.example" not in res.text


def test_reading_media_performs_no_write(monkeypatch):
    def boom(*_a, **_k):
        raise AssertionError("media read must not write")

    for name in ("insert", "update", "upsert", "delete"):
        monkeypatch.setattr(_stub._Query, name, boom)
    assert _get(_sb()).status_code == 200
