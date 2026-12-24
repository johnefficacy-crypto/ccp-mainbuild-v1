"""NOTES-IMG-1 — the ``image`` block of ccp.topic_note/v1: schema and validator.

Pins: the block is additive (the stored fixture still passes), every required
field is required, ``asset`` is a storage path of one fixed shape and never a
URL, it must be the path of this card and this key, and image keys share the
figure / svg key space.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import pytest

from app.content import topic_note_validator as vtn

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "topic_note" / "fin-tvm-annuities.json"
TODAY = dt.date(2026, 12, 1)
REQUIRED = ("key", "asset", "alt", "caption", "credit", "width", "height", "kind")


def image(**over) -> dict:
    block = {
        "type": "image", "key": "rbi-building", "asset": "notes/fin-tvm-annuities/rbi-building.webp",
        "alt": "Front of the Reserve Bank of India central office",
        "caption": "The central office in Mumbai, where the policy rate is announced.",
        "credit": "Reserve Bank of India", "source_url": "https://www.rbi.org.in/",
        "licence": "GODL-India", "width": 1280, "height": 853, "kind": "photo",
    }
    block.update(over)
    return block


@pytest.fixture
def note() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def with_image(note: dict, block: dict, section: int = 3) -> dict:
    note["sections"][section]["blocks"].append(block)
    return note


def errs(rep) -> str:
    return "\n".join(rep.errors)


def test_schema_id_is_unchanged_and_notes_without_images_stay_valid(note):
    assert vtn.SCHEMA_ID == "ccp.topic_note/v1" and vtn.load_schema()["title"] == vtn.SCHEMA_ID
    rep = vtn.validate_note(note, today=TODAY)
    assert rep.ok, errs(rep)
    assert rep.info["image_assets"] == []


def test_valid_image_block_passes(note):
    rep = vtn.validate_note(with_image(note, image()), today=TODAY)
    assert rep.ok, errs(rep)
    assert rep.info["image_assets"] == ["notes/fin-tvm-annuities/rbi-building.webp"]


def test_optional_fields_may_be_left_out_and_map_is_a_kind(note):
    block = image(kind="map")
    del block["source_url"], block["licence"]
    assert vtn.validate_note(with_image(note, block), today=TODAY).ok


def test_image_is_a_leaf_block_allowed_inside_a_subsection(note):
    sub = {"type": "subsection", "title": "Where it sits", "blocks": [image()]}
    rep = vtn.validate_note(with_image(note, sub), today=TODAY)
    assert rep.ok, errs(rep)
    assert rep.info["image_assets"] == ["notes/fin-tvm-annuities/rbi-building.webp"]


@pytest.mark.parametrize("field", REQUIRED)
def test_each_required_field_is_required(note, field):
    block = image()
    del block[field]
    out = errs(vtn.validate_note(with_image(note, block), today=TODAY))
    assert f"'{field}' is a required property" in out


@pytest.mark.parametrize("field", ("alt", "caption", "credit"))
def test_alt_caption_and_credit_cannot_be_empty(note, field):
    assert not vtn.validate_note(with_image(note, image(**{field: ""})), today=TODAY).ok


@pytest.mark.parametrize("asset", [
    "https://asi.nic.in/images/konark.jpg",          # an external URL, never
    "//asi.nic.in/images/konark.webp",
    "notes/fin-tvm-annuities/rbi-building.jpg",      # not WebP
    "notes/fin-tvm-annuities/rbi-building.thumb.webp",  # the thumbnail is derived, not named
    "notes/fin-tvm-annuities/../other/rbi-building.webp",
    "/notes/fin-tvm-annuities/rbi-building.webp",
    "media/fin-tvm-annuities/rbi-building.webp",
    "notes/fin-tvm-annuities/RBI.webp",
    "notes/fin-tvm-annuities/rbi-building.webp?x=1",
])
def test_bad_asset_path_fails(note, asset):
    out = errs(vtn.validate_note(with_image(note, image(asset=asset)), today=TODAY))
    assert "asset" in out and "does not match" in out


@pytest.mark.parametrize("asset", [
    "notes/some-other-card/rbi-building.webp",   # another note's file
    "notes/fin-tvm-annuities/another-key.webp",  # another block's file
])
def test_asset_must_be_this_cards_and_this_keys_path(note, asset):
    out = errs(vtn.validate_note(with_image(note, image(asset=asset)), today=TODAY))
    assert "asset must be 'notes/fin-tvm-annuities/rbi-building.webp'" in out


def test_source_url_must_be_https_and_kind_is_photo_or_map(note):
    assert not vtn.validate_note(with_image(note, image(source_url="http://rbi.org.in/")), today=TODAY).ok
    note2 = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert not vtn.validate_note(with_image(note2, image(kind="chart")), today=TODAY).ok


def test_full_rendition_is_at_most_1280_wide_and_no_extra_field_is_accepted(note):
    assert not vtn.validate_note(with_image(note, image(width=1600)), today=TODAY).ok
    note2 = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert not vtn.validate_note(with_image(note2, image(url="https://x.example/a.webp")), today=TODAY).ok


def test_image_key_shares_the_figure_key_space(note):
    block = image(key="repo-rate", asset="notes/fin-tvm-annuities/repo-rate.webp")
    assert "duplicate key 'repo-rate'" in errs(vtn.validate_note(with_image(note, block), today=TODAY))


def test_caption_counts_towards_the_note_length(note):
    before = vtn.note_word_count(note)
    assert vtn.note_word_count(with_image(note, image())) == before + vtn.word_count(image()["caption"])


def test_thumbnail_path_and_limits():
    assert vtn.image_asset_path("gs1-art-konark", "wheel") == "notes/gs1-art-konark/wheel.webp"
    assert vtn.image_thumb_path("notes/gs1-art-konark/wheel.webp") == "notes/gs1-art-konark/wheel.thumb.webp"
    assert (vtn.MEDIA_BUCKET, vtn.IMAGE_FULL_MAX_BYTES, vtn.IMAGE_THUMB_MAX_BYTES) == (
        "topic-note-media", 300 * 1024, 60 * 1024)
    assert (vtn.IMAGE_FULL_MAX_WIDTH, vtn.IMAGE_THUMB_MAX_WIDTH) == (1280, 480)
