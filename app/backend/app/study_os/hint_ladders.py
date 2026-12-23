"""Hint ladders for practice questions — the learner reader (IPL-6, P9).

A hint ladder is a reviewed ``content_cards`` row (``content_type =
'hint_ladder'``, migration 347) linked to a ``mock_question_bank`` question
through ``content_card_links``. A learner sees a ladder only when the gate is
conjunctive: link verified AND card verified AND card active AND the body
passes ``hint_ladder_validator``. Pending, rejected or inactive content never
leaves this module (CLAUDE.md verified-only reads).

At most one ladder per question: when several qualify, the first by link
relevance (primary, secondary, related), then card_code, then card id.

Two reads at most, regardless of how many question ids are passed.
"""
from __future__ import annotations

from typing import Any

from app.common.pagination import in_chunks
from app.content.hint_ladder_validator import CONTENT_TYPE, SCHEMA_ID, ladder_hints

_CARDS = "content_cards"
_LINKS = "content_card_links"
_RELEVANCE_ORDER = {"primary": 0, "secondary": 1, "related": 2}


def ladders_for_questions(supabase: Any, question_ids: list[str]) -> dict[str, list[dict]]:
    """``{question_id: [{"text", "cost"}, ...]}`` for every question that has a
    servable ladder. Questions without one are absent. A read failure
    propagates: callers decide whether to fail soft."""
    ids = [q for q in dict.fromkeys(question_ids or []) if q]
    if not ids:
        return {}
    links = (
        in_chunks(ids, lambda batch: (
            supabase.table(_LINKS)
            .select("question_id,card_id,relevance")
            .in_("question_id", batch)
            .eq("reviewer_status", "verified")
            .execute()
            .data
        ))
        or []
    )
    card_ids = sorted({lk.get("card_id") for lk in links if isinstance(lk, dict) and lk.get("card_id")})
    if not card_ids:
        return {}
    cards = (
        in_chunks(card_ids, lambda batch: (
            supabase.table(_CARDS)
            .select("id,card_code,body,body_schema")
            .in_("id", batch)
            .eq("content_type", CONTENT_TYPE)
            .eq("reviewer_status", "verified")
            .eq("is_active", True)
            .execute()
            .data
        ))
        or []
    )
    servable: dict[str, tuple[str, list[dict]]] = {}
    for c in cards:
        if not isinstance(c, dict) or c.get("body_schema") != SCHEMA_ID:
            continue
        hints = ladder_hints(c.get("body"))
        if hints:
            servable[c["id"]] = (str(c.get("card_code") or ""), hints)

    chosen: dict[str, tuple[tuple, list[dict]]] = {}
    for lk in links:
        if not isinstance(lk, dict):
            continue
        qid, cid = lk.get("question_id"), lk.get("card_id")
        if qid not in ids or cid not in servable:
            continue
        code, hints = servable[cid]
        key = (_RELEVANCE_ORDER.get(lk.get("relevance"), 3), code, str(cid))
        if qid not in chosen or key < chosen[qid][0]:
            chosen[qid] = (key, hints)
    return {qid: hints for qid, (_key, hints) in chosen.items()}


def ladder_for_question(supabase: Any, question_id: str) -> list[dict] | None:
    return ladders_for_questions(supabase, [question_id]).get(question_id)
