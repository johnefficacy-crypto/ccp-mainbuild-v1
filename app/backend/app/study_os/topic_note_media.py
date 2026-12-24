"""NOTES-IMG-1 — photos and maps inside topic notes, for the learner runtime.

A ``ccp.topic_note/v1`` ``image`` block names a file in the private
``topic-note-media`` bucket (migration 365; written only by the service role).
The note payload (:mod:`topic_notes`) carries the block without its storage
path. The bytes are read the way MEDIA-1 reads stimulus media: an
authenticated, gated route mints a short-lived signed URL per request, and the
file is never public.

Gate, applied on every request (:func:`get_note_image`):

* the topic is in the caller's plan universe for their target exam (the topic
  page's own gate, :func:`roadmap.load_topic_inputs`);
* the card is a verified, active ``topic_note`` on that topic or a descendant
  (:func:`topic_notes.eligible_note`, decision D7);
* the stored body holds an ``image`` block with that key, whose ``asset`` is the
  path the validator requires for that card and key.

No storage path is ever accepted from the client.
"""
from __future__ import annotations

import logging
from typing import Any

from app.content import topic_note_validator as vtn
from app.study_os import roadmap as R
from app.study_os import topic_notes
from app.study_os.stimulus_media import (
    MEDIA_URL_MAX_TTL_SECONDS,
    MediaReadError,
    MediaStorageError,
)

logger = logging.getLogger(__name__)

__all__ = ["MediaReadError", "MediaStorageError", "find_image", "get_note_image"]


def find_image(body: Any, card_code: str, key: str) -> dict | None:
    """The ``image`` block ``key`` of a stored note body, if it is well formed."""
    if not isinstance(body, dict):
        return None
    for block in vtn.image_blocks(body):
        if block.get("key") == key:
            if block.get("asset") != vtn.image_asset_path(card_code, key):
                return None
            return block
    return None


def _sign(supabase: Any, path: str, ttl: int) -> str:
    try:
        signed = supabase.storage.from_(vtn.MEDIA_BUCKET).create_signed_url(path, ttl)
    except Exception as exc:  # noqa: BLE001
        logger.exception("topic_note_media: create_signed_url failed")
        raise MediaStorageError("Storage error") from exc
    signed = signed if isinstance(signed, dict) else {}
    url = signed.get("signed_url") or signed.get("signedUrl") or signed.get("signedURL") or ""
    if not url:
        raise MediaStorageError("Storage did not return a signed URL")
    return url


def get_note_image(
    supabase: Any,
    user_id: str,
    exam_id: str,
    topic_id: str,
    card_code: str,
    key: str,
    *,
    ttl_seconds: int,
) -> dict:
    """``{thumb_url, full_url, expires_in}`` for one image of one note.

    ``LookupError`` (404) when the topic is outside the caller's plan, the card
    is not a verified active note there, or it has no such image.
    ``MediaReadError`` (503) on a failed read; ``MediaStorageError`` (502) when
    storage does not sign.
    """
    try:
        inputs = R.load_topic_inputs(supabase, user_id, exam_id, topic_id)
    except R.RoadmapReadError as exc:
        raise MediaReadError("topic read failed") from exc
    if inputs is None:
        raise LookupError("media not found")
    try:
        card = topic_notes.eligible_note(supabase, R.subtree_ids(inputs.nodes, topic_id), card_code)
    except Exception as exc:  # noqa: BLE001
        logger.exception("topic_note_media: note read failed")
        raise MediaReadError("note read failed") from exc
    block = find_image(card.get("body"), card_code, key) if card else None
    if block is None:
        raise LookupError("media not found")
    ttl = max(60, min(int(ttl_seconds), MEDIA_URL_MAX_TTL_SECONDS))
    asset = block["asset"]
    return {
        "thumb_url": _sign(supabase, vtn.image_thumb_path(asset), ttl),
        "full_url": _sign(supabase, asset, ttl),
        "expires_in": ttl,
    }
