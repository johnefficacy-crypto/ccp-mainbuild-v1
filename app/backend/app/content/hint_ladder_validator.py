"""Validate ccp.hint_ladder/v1 bodies — the single implementation (IPL-6, P9).

A hint ladder is a ``content_cards`` row with ``content_type='hint_ladder'``,
``card_subtype='ladder'`` and ``body_schema='ccp.hint_ladder/v1'`` (migration
347). Its body is::

    {"hints": [{"text": "...", "cost": 1}, ...]}

* 1-4 hints, in the order they are revealed;
* ``text``: a non-empty string of at most 280 characters (after trimming);
* ``cost``: an integer in {1, 2, 3} (not a bool);
* no other keys at either level.

Pure: no Supabase, no network. A writer (Content Studio create / update, a
loader) must refuse a body this rejects. The learner reader
(``study_os.hint_ladders``) re-validates before serving, so a malformed body
that reached the table is never shown.
"""
from __future__ import annotations

from typing import Any

SCHEMA_ID = "ccp.hint_ladder/v1"
CONTENT_TYPE = "hint_ladder"
CARD_SUBTYPE = "ladder"

MIN_HINTS = 1
MAX_HINTS = 4
MAX_TEXT_CHARS = 280
COSTS = frozenset({1, 2, 3})

_BODY_KEYS = frozenset({"hints"})
_HINT_KEYS = frozenset({"text", "cost"})


def validate_hint_ladder(body: Any) -> list[str]:
    """Every problem with ``body``; an empty list means it is valid."""
    if not isinstance(body, dict):
        return ["body must be an object"]
    errors: list[str] = []
    extra = set(body) - _BODY_KEYS
    if extra:
        errors.append(f"unknown body key(s): {sorted(extra)}")
    hints = body.get("hints")
    if not isinstance(hints, list):
        return errors + ["hints must be a list"]
    if not (MIN_HINTS <= len(hints) <= MAX_HINTS):
        errors.append(f"hints must have {MIN_HINTS}-{MAX_HINTS} items, got {len(hints)}")
    for i, h in enumerate(hints):
        where = f"hints[{i}]"
        if not isinstance(h, dict):
            errors.append(f"{where} must be an object")
            continue
        extra = set(h) - _HINT_KEYS
        if extra:
            errors.append(f"{where}: unknown key(s): {sorted(extra)}")
        text = h.get("text")
        if not isinstance(text, str) or not text.strip():
            errors.append(f"{where}.text must be a non-empty string")
        elif len(text.strip()) > MAX_TEXT_CHARS:
            errors.append(f"{where}.text must be at most {MAX_TEXT_CHARS} characters")
        cost = h.get("cost")
        if isinstance(cost, bool) or not isinstance(cost, int) or cost not in COSTS:
            errors.append(f"{where}.cost must be one of {sorted(COSTS)}")
    return errors


def is_valid_hint_ladder(body: Any) -> bool:
    return not validate_hint_ladder(body)


def ladder_hints(body: Any) -> list[dict] | None:
    """The hints of a valid body as ``[{"text", "cost"}]`` (text trimmed), or
    None when the body is invalid."""
    if validate_hint_ladder(body):
        return None
    return [{"text": h["text"].strip(), "cost": h["cost"]} for h in body["hints"]]
