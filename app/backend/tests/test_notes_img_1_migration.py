"""NOTES-IMG-1 — static contract of migration 365 (no database needed).

365 creates one private storage bucket and nothing else: no table, no column,
and no storage.objects policy, so only the service role reads or writes it.
"""
from __future__ import annotations

from pathlib import Path

from app.content import topic_note_validator as vtn

_MIGRATIONS = Path(__file__).resolve().parents[2] / "supabase" / "migrations"
(_PATH,) = _MIGRATIONS.glob("365_*.sql")
SQL = _PATH.read_text(encoding="utf-8")
_CODE = "\n".join(line.split("--", 1)[0] for line in SQL.splitlines())
_FLAT = " ".join(_CODE.lower().split())


def test_file_name_and_single_transaction():
    assert _PATH.name == "365_notes_img_1_topic_note_media_bucket.sql"
    assert _CODE.strip().startswith("BEGIN;") and _CODE.strip().endswith("COMMIT;")


def test_bucket_is_private_webp_only_and_capped_at_the_full_rendition_limit():
    assert "insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)" in _FLAT
    assert (f"values ('{vtn.MEDIA_BUCKET}', '{vtn.MEDIA_BUCKET}', false, {vtn.IMAGE_FULL_MAX_BYTES}, "
            "array['image/webp'])") in _FLAT
    # Re-running it can only close the bucket, never open it.
    assert "on conflict (id) do update set public = false" in _FLAT
    assert "true" not in _FLAT


def test_nothing_else_is_created_and_no_policy_opens_the_bucket():
    for forbidden in ("create policy", "alter policy", "create table", "add column", "grant ",
                      "storage.objects", "delete ", "drop "):
        assert forbidden not in _FLAT, forbidden
