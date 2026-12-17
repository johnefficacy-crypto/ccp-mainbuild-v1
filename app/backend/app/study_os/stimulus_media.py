"""MEDIA-1 — image, chart and diagram stimuli for the learner runtime.

A media stimulus (``pyq_stimuli.stimulus_type`` in image/chart/diagram,
migration 233) reaches a learner in three steps, each owned here:

* **Freeze** (:func:`attach` then :func:`frozen`): at attempt start, a stimulus
  whose source row passes :func:`_servable` gets a ``stimulus_media`` reference
  ``{asset_id, locator, alt_text, kind}`` frozen into its question snapshot.
  References only, never a URL (MD-b).
* **Serve** (:func:`public_stimuli`): every learner payload passes its stimuli
  through this view, which drops ``stimulus_media`` and exposes
  ``media: {ref, alt_text, kind}``. ``ref`` is the stimulus's own id inside the
  snapshot; it resolves only within the attempt that froze it.
* **Sign** (:func:`signed_media`): the owner-scoped route re-checks the source
  row live and mints a short-lived signed URL (MD-c).

The gate (MD-a), applied at freeze and again at sign time:

* the ``pyq_stimuli`` row is ``reviewer_status='verified'``, a media type, and
  has ``alt_text``;
* its ``document_asset_id`` names an ``admin_exam_intelligence`` ``image`` asset
  that is not failed or archived (the scope rule of migration 233's guard);
* the asset is a whole image file: a raster image mime and an empty
  ``asset_locator``. A locator names a page or region inside a larger asset;
  cropping is not built, so serving the uncropped file could show more than
  the stimulus. Those rows freeze nothing.

Anything that fails the gate renders exactly as before this module existed.
"""
from __future__ import annotations

import logging
from typing import Any, Iterable

from app.utils.safe import safe_required

logger = logging.getLogger(__name__)

MEDIA_STIMULUS_TYPES = frozenset({"image", "chart", "diagram"})
#: Raster image files only. SVG is left out: no upload path of the allowed
#: scope accepts it, so nothing vouches for its content.
SERVABLE_MIME_TYPES = frozenset({"image/png", "image/jpeg", "image/webp"})
ASSET_SCOPE = "admin_exam_intelligence"
ASSET_KIND = "image"
_UNUSABLE_ASSET_STATUSES = frozenset({"failed", "archived"})

#: Private key on a frozen stimulus. Never leaves the backend.
SNAPSHOT_KEY = "stimulus_media"
#: A media URL never outlives ten minutes (MD-b).
MEDIA_URL_MAX_TTL_SECONDS = 600

_ID_BATCH = 250
_STIMULUS_COLUMNS = "id,stimulus_type,reviewer_status,document_asset_id,asset_locator,alt_text"
_ASSET_COLUMNS = "id,scope,status,document_kind,mime_type,storage_bucket,storage_path"


class MediaReadError(RuntimeError):
    """The live re-check could not be read (HTTP 503)."""


class MediaStorageError(RuntimeError):
    """Storage refused or returned no signed URL (HTTP 502)."""


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _servable(stimulus: dict | None, asset: dict | None) -> bool:
    """The MD-a gate over one live ``pyq_stimuli`` row and its asset row."""
    if not isinstance(stimulus, dict) or not isinstance(asset, dict):
        return False
    if stimulus.get("reviewer_status") != "verified":
        return False
    if stimulus.get("stimulus_type") not in MEDIA_STIMULUS_TYPES:
        return False
    if not _text(stimulus.get("alt_text")):
        return False
    if stimulus.get("asset_locator"):
        return False
    if not stimulus.get("document_asset_id") or str(stimulus["document_asset_id"]) != str(asset.get("id")):
        return False
    if asset.get("scope") != ASSET_SCOPE or asset.get("document_kind") != ASSET_KIND:
        return False
    if asset.get("status") in _UNUSABLE_ASSET_STATUSES:
        return False
    if _text(asset.get("mime_type")).lower() not in SERVABLE_MIME_TYPES:
        return False
    return bool(asset.get("storage_bucket") and asset.get("storage_path"))


def _read_in(sb: Any, table: str, columns: str, ids: list[str], *, op: str) -> dict[str, dict]:
    """``{id: row}`` for ``ids``; raises ``MediaReadError`` on any failed chunk."""
    out: dict[str, dict] = {}
    for i in range(0, len(ids), _ID_BATCH):
        chunk = ids[i : i + _ID_BATCH]
        rows = safe_required(
            lambda c=chunk: sb.table(table).select(columns).in_("id", c).execute(),
            op=op, log=logger, allow_empty=True,
        )
        if rows is None:
            raise MediaReadError(f"{table} read failed")
        for row in rows:
            if isinstance(row, dict) and row.get("id"):
                out[str(row["id"])] = row
    return out


def _servable_rows(sb: Any, pyq_stimulus_ids: Iterable[Any]) -> dict[str, tuple[dict, dict]]:
    """``{pyq_stimulus_id: (stimulus_row, asset_row)}`` for ids passing MD-a."""
    ids = [str(i) for i in dict.fromkeys(pyq_stimulus_ids) if i]
    if not ids:
        return {}
    stimuli = _read_in(sb, "pyq_stimuli", _STIMULUS_COLUMNS, ids, op="stimulus_media.read_stimuli")
    asset_ids = [
        str(s["document_asset_id"]) for s in stimuli.values() if s.get("document_asset_id")
    ]
    assets = (
        _read_in(sb, "document_assets", _ASSET_COLUMNS, list(dict.fromkeys(asset_ids)),
                 op="stimulus_media.read_assets")
        if asset_ids else {}
    )
    out: dict[str, tuple[dict, dict]] = {}
    for sid, stimulus in stimuli.items():
        asset = assets.get(str(stimulus.get("document_asset_id")))
        if _servable(stimulus, asset):
            out[sid] = (stimulus, asset)
    return out


def attach(sb: Any, questions: Iterable[dict]) -> None:
    """Attach a ``stimulus_media`` reference to every loaded stimulus that
    passes MD-a, in place, with one batched read for the whole question set.

    Only projected stimuli are candidates: a row needs a lineage
    ``pyq_stimulus_id`` and a media type. A failed read attaches nothing and is
    logged; it never fails the launch (the stimulus then renders as before).
    """
    candidates = [
        s
        for q in questions
        for s in ((q or {}).get("stimuli") or [])
        if isinstance(s, dict)
        and s.get("pyq_stimulus_id")
        and s.get("stimulus_type") in MEDIA_STIMULUS_TYPES
    ]
    if not candidates:
        return
    try:
        servable = _servable_rows(sb, [s["pyq_stimulus_id"] for s in candidates])
    except Exception:  # noqa: BLE001 - media is additive; the launch must survive
        logger.warning("stimulus_media.attach: read failed; launching without media", exc_info=True)
        return
    for s in candidates:
        pair = servable.get(str(s["pyq_stimulus_id"]))
        if pair is None:
            continue
        stimulus, asset = pair
        s[SNAPSHOT_KEY] = {
            "asset_id": str(asset["id"]),
            "locator": stimulus.get("asset_locator") or {},
            "alt_text": _text(stimulus.get("alt_text")),
            "kind": stimulus["stimulus_type"],
        }


def frozen(stimulus: Any) -> dict | None:
    """The well-formed ``stimulus_media`` reference on a loaded or frozen
    stimulus, or None. The one reader of the private key."""
    media = stimulus.get(SNAPSHOT_KEY) if isinstance(stimulus, dict) else None
    if not isinstance(media, dict):
        return None
    if not media.get("asset_id") or not _text(media.get("alt_text")):
        return None
    if media.get("kind") not in MEDIA_STIMULUS_TYPES:
        return None
    return {
        "asset_id": str(media["asset_id"]),
        "locator": media.get("locator") if isinstance(media.get("locator"), dict) else {},
        "alt_text": _text(media["alt_text"]),
        "kind": media["kind"],
    }


def public_stimuli(stimuli: Any) -> list[dict]:
    """Learner view of a stimuli list: ``stimulus_media`` never leaves; a
    frozen reference becomes ``media: {ref, alt_text, kind}``. A stimulus
    without one is returned as it was."""
    out: list[dict] = []
    for s in stimuli or []:
        if not isinstance(s, dict):
            continue
        view = {k: v for k, v in s.items() if k != SNAPSHOT_KEY}
        media = frozen(s)
        if media is not None and s.get("id"):
            view["media"] = {
                "ref": str(s["id"]),
                "alt_text": media["alt_text"],
                "kind": media["kind"],
            }
        out.append(view)
    return out


def public_snapshot(snap: dict) -> dict:
    """``snap`` with its stimuli in the learner view. Untouched when it holds
    no stimuli, so snapshots without any read exactly as before."""
    if not isinstance(snap, dict) or not snap.get("stimuli"):
        return snap
    return {**snap, "stimuli": public_stimuli(snap["stimuli"])}


def find_frozen(snapshots: Iterable[Any], ref: str) -> dict | None:
    """The frozen stimulus named ``ref`` among an attempt's question
    snapshots, if it froze media. The first match wins: every copy of a ref
    is the same ``mock_question_stimuli`` row."""
    for snap in snapshots:
        for s in ((snap or {}).get("stimuli") or []) if isinstance(snap, dict) else []:
            if isinstance(s, dict) and s.get("id") and str(s["id"]) == str(ref) and frozen(s):
                return s
    return None


def signed_media(sb: Any, stimulus: dict, *, ttl_seconds: int) -> dict:
    """A signed URL for one frozen stimulus, after re-checking MD-a live.

    ``LookupError`` when the source no longer passes the gate (un-verified,
    re-pointed, archived, since the freeze); ``MediaReadError`` when the
    re-check cannot be read; ``MediaStorageError`` when storage fails.
    """
    media = frozen(stimulus)
    sid = stimulus.get("pyq_stimulus_id") if isinstance(stimulus, dict) else None
    if media is None or not sid:
        raise LookupError("media not found")
    pair = _servable_rows(sb, [sid]).get(str(sid))
    if pair is None or str(pair[1]["id"]) != media["asset_id"]:
        raise LookupError("media not found")
    asset = pair[1]
    ttl = max(60, min(int(ttl_seconds), MEDIA_URL_MAX_TTL_SECONDS))
    try:
        signed = sb.storage.from_(asset["storage_bucket"]).create_signed_url(asset["storage_path"], ttl)
    except Exception as exc:  # noqa: BLE001
        logger.exception("stimulus_media: create_signed_url failed")
        raise MediaStorageError("Storage error") from exc
    signed = signed if isinstance(signed, dict) else {}
    url = signed.get("signed_url") or signed.get("signedUrl") or signed.get("signedURL") or ""
    if not url:
        raise MediaStorageError("Storage did not return a signed URL")
    return {"url": url, "expires_in": ttl, "alt_text": media["alt_text"]}
