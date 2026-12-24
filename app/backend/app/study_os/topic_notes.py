"""Topic notes for one topic page (NOTES-3, decisions N4-i / N4-g / D7).

``notes_for_topic(supabase, topic_ids, heat, today)`` returns the learner DTOs
of every eligible ``topic_note`` card attached to any of ``topic_ids`` (the page
topic plus its descendants), through ``topic_id`` or ``microtopic_id``.

Gate (D7): ``content_type='topic_note'``, ``reviewer_status='verified'`` and
``is_active=true`` — filtered in the query. Pending, rejected or inactive cards
are never read.

DTO: built key-by-key from :data:`NOTE_FIELDS`, :data:`SECTION_FIELDS` and the
per-block allowlists in :data:`BLOCK_FIELDS` (the ``ccp.topic_note/v1`` block
shapes). ``provenance``, ``source_refs``, ``mcq_angles.question_refs``, figure
``revised_at`` and every reviewer / governance column never leave this module.
Figures carry ``stale: true`` when ``stale_by`` is before ``today`` (server
clock, never the browser's).

Order (N4-g): sections by ``heat`` — the target exam's verified primary PYQ
count for the section's ``topic_ref.microtopic_id``, else its
``topic_ref.topic_id`` — highest first; ties and untagged sections keep authored
order, untagged after tagged. Cards by the heat of their microtopic (else
topic), then ``card_code``. Read-only: no insert, update or upsert.
"""
from __future__ import annotations

import datetime as dt
from typing import Any, Iterable

from app.study_os import learner_cache

_CARDS = "content_cards"
_CONTENT_TYPE = "topic_note"
_CARD_COLUMNS = "id,card_code,topic_id,microtopic_id,name,body"
_IN_CHUNK = 100

NOTE_FIELDS = (
    "card_id",
    "card_code",
    "title",
    "one_line",
    "est_minutes",
    "exams",
    "remember",
    "sections",
)
SECTION_FIELDS = ("key", "title", "blocks", "heat")
REMEMBER_FIELDS = ("key", "prompt", "answer", "section_key")

# Per block type: the scalar keys kept, and the list keys with their item keys.
# ``None`` as item keys means a list of plain strings (or rows of strings).
BLOCK_FIELDS: dict[str, tuple[tuple[str, ...], dict[str, tuple[str, ...] | None]]] = {
    "paragraph": (("text",), {}),
    "bullets": ((), {"items": ("label", "text")}),
    "key_terms": ((), {"items": ("term", "definition")}),
    "table": (("caption",), {"columns": None, "rows": None}),
    "formula": (("label", "latex"), {"where": ("symbol", "meaning")}),
    "worked_example": (("prompt", "answer"), {"steps": None}),
    "mcq_angles": ((), {"items": ("angle",)}),
    "confusion_pair": (("difference", "test", "common_error"), {}),
    "figures": ((), {"items": ("key", "claim", "value", "unit", "as_of", "stale_by", "institution")}),
    "flow": (("caption",), {"steps": ("label", "detail")}),
    "faq": ((), {"items": ("q", "a")}),
    "svg_figure": (("key", "svg", "alt", "caption"), {}),
    # NOTES-IMG-1: ``asset`` (the storage path), ``source_url`` and nothing else
    # about the file leave this module; the bytes are read through
    # ``topic_note_media`` with a short-lived signed URL.
    "image": (("key", "alt", "caption", "credit", "licence", "width", "height", "kind"), {}),
    "subsection": (("title",), {}),
}
_TERM_DEF = ("term", "definition")


def _rows(res: Any) -> list[dict]:
    return [r for r in (getattr(res, "data", None) or []) if isinstance(r, dict)]


def _chunks(items: list[str]) -> Iterable[list[str]]:
    for i in range(0, len(items), _IN_CHUNK):
        yield items[i : i + _IN_CHUNK]


def _eligible_cards(supabase: Any, topic_ids: list[str]) -> list[dict]:
    """Verified, active topic_note cards on any of ``topic_ids`` (D7 in the query)."""

    def _read(column: str, chunk: list[str]) -> list[dict]:
        return _rows(
            supabase.table(_CARDS)
            .select(_CARD_COLUMNS)
            .in_(column, chunk)
            .eq("content_type", _CONTENT_TYPE)
            .eq("reviewer_status", "verified")
            .eq("is_active", True)
            .execute()
        )

    found: dict[str, dict] = {}
    for rows in learner_cache.run_reads(*(
        lambda column=column, chunk=chunk: _read(column, chunk)
        for column in ("topic_id", "microtopic_id")
        for chunk in _chunks(topic_ids)
    )):
        for row in rows:
            if row.get("id"):
                found.setdefault(str(row["id"]), row)
    return list(found.values())


def eligible_note(supabase: Any, topic_ids: Iterable[str], card_code: str) -> dict | None:
    """The verified, active note ``card_code`` on any of ``topic_ids`` (the same
    D7 gate as :func:`notes_for_topic`), with its stored body; else ``None``."""
    ids = sorted({str(t) for t in topic_ids if t})
    for card in _eligible_cards(supabase, ids) if ids else []:
        if card.get("card_code") == card_code:
            return card
    return None


def _pick(src: dict, keys: Iterable[str]) -> dict:
    return {k: src[k] for k in keys if k in src and src[k] is not None}


def _is_stale(stale_by: Any, today: dt.date) -> bool:
    try:
        return dt.date.fromisoformat(str(stale_by)) < today
    except (TypeError, ValueError):
        return False


def _block(block: Any, today: dt.date) -> dict | None:
    if not isinstance(block, dict):
        return None
    btype = block.get("type")
    spec = BLOCK_FIELDS.get(btype)
    if spec is None:
        # Unknown type: passed through as type-only so the client skips it.
        return {"type": btype} if isinstance(btype, str) else None
    scalars, lists = spec
    out: dict[str, Any] = {"type": btype, **_pick(block, scalars)}
    for key, item_keys in lists.items():
        items = block.get(key)
        if not isinstance(items, list):
            continue
        if item_keys is None:
            out[key] = [list(i) if isinstance(i, list) else i for i in items]
        else:
            out[key] = [_pick(i, item_keys) for i in items if isinstance(i, dict)]
    if btype == "figures":
        for item in out.get("items", []):
            item["stale"] = _is_stale(item.get("stale_by"), today)
    elif btype == "confusion_pair":
        for side in ("a", "b"):
            if isinstance(block.get(side), dict):
                out[side] = _pick(block[side], _TERM_DEF)
    elif btype == "subsection":
        out["blocks"] = [
            b for b in (_block(c, today) for c in block.get("blocks") or []) if b is not None
        ]
    return out


def _ref_id(ref: Any, key: str) -> str | None:
    return str(ref[key]) if isinstance(ref, dict) and ref.get(key) else None


def section_heat(section: dict, heat: dict[str, int]) -> int | None:
    """N4-g: PYQ count for the section's microtopic, else its topic; ``None`` untagged."""
    ref = section.get("topic_ref")
    for key in ("microtopic_id", "topic_id"):
        tid = _ref_id(ref, key)
        if tid:
            return int(heat.get(tid, 0))
    return None


def order_sections(sections: list[dict], heat: dict[str, int]) -> list[tuple[dict, int | None]]:
    """Tagged sections by heat desc (stable), then untagged in authored order."""
    scored = [(s, section_heat(s, heat)) for s in sections]
    tagged = [p for p in scored if p[1] is not None]
    untagged = [p for p in scored if p[1] is None]
    tagged.sort(key=lambda p: -p[1])  # sort() is stable: ties keep authored order
    return tagged + untagged


def _card_heat(card: dict, heat: dict[str, int]) -> int:
    tid = card.get("microtopic_id") or card.get("topic_id")
    return int(heat.get(str(tid), 0)) if tid else 0


def _dto(card: dict, heat: dict[str, int], today: dt.date) -> dict:
    body = card.get("body") if isinstance(card.get("body"), dict) else {}
    sections = [s for s in body.get("sections") or [] if isinstance(s, dict)]
    section_dtos = []
    for section, h in order_sections(sections, heat):
        values = {
            "key": section.get("key"),
            "title": section.get("title"),
            "blocks": [
                b for b in (_block(x, today) for x in section.get("blocks") or []) if b is not None
            ],
            "heat": h,
        }
        section_dtos.append({k: values[k] for k in SECTION_FIELDS})
    values = {
        "card_id": card.get("id"),
        "card_code": card.get("card_code"),
        "title": body.get("title") or card.get("name"),
        "one_line": body.get("one_line"),
        "est_minutes": body.get("est_minutes"),
        "exams": [e for e in body.get("exams") or [] if isinstance(e, str)],
        "remember": [
            _pick(r, REMEMBER_FIELDS) for r in body.get("remember") or [] if isinstance(r, dict)
        ],
        "sections": section_dtos,
    }
    return {k: values[k] for k in NOTE_FIELDS}


def notes_for_topic(
    supabase: Any,
    topic_ids: Iterable[str],
    heat: dict[str, int],
    today: dt.date,
) -> list[dict]:
    """Learner DTOs of the eligible notes on ``topic_ids``, in N4-g order."""
    return note_dtos(eligible_cards(supabase, topic_ids), heat, today)


def eligible_cards(supabase: Any, topic_ids: Iterable[str]) -> list[dict]:
    """The cards behind :func:`notes_for_topic`, unordered (the D7 gate)."""
    ids = sorted({str(t) for t in topic_ids if t})
    return _eligible_cards(supabase, ids) if ids else []


def note_dtos(cards: list[dict], heat: dict[str, int], today: dt.date) -> list[dict]:
    """Learner DTOs of ``cards`` in N4-g order. Pure."""
    cards = list(cards)
    cards.sort(key=lambda c: (-_card_heat(c, heat), str(c.get("card_code") or "")))
    return [_dto(c, heat, today) for c in cards]
