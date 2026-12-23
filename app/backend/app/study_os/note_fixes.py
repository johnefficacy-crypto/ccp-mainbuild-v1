"""Note fixes — which topic-note section explains a question (NOTES-2, decision N4-c).

``notes_for_questions(supabase, question_ids)`` returns, for every requested
question id, up to three :data:`ALLOWED_FIELDS` dicts pointing at the topic note
(and, where known, the section) that teaches it. NOTES-4 renders the top result
as "Read the fix"; nothing calls this reader yet.

Two sources, every result labelled with ``match``:

``"link"``
    A **verified** ``content_card_links`` row from the question to a
    ``topic_note`` card. ``section_key`` is the link's own key; ``section_title``
    is that section's title in the card body.
``"topic"``
    Derive-at-read fallback, used only for a question with no link result:
    a card whose ``microtopic_id`` equals the question's microtopic, otherwise a
    card whose ``topic_id`` equals the question's topic. Inside the card, the
    section whose ``topic_ref.microtopic_id`` equals the question's microtopic is
    chosen; with none, ``section_key`` is ``None`` (a card-level match).

Gate (D7): a card is eligible only when ``content_type='topic_note'``,
``reviewer_status='verified'`` and ``is_active=true``; a link only when its own
``reviewer_status='verified'``. Order: link results, then same-microtopic cards,
then same-topic cards, then ``card_code`` ascending. At most three per question.

Performance: a constant number of batched reads per call (links, questions, then
at most three card reads), whatever the number of question ids. Service-role
reads only; ``body`` and every governance column stay inside this module.
"""
from __future__ import annotations

from typing import Any

from app.common.pagination import in_chunks

_LINKS = "content_card_links"
_CARDS = "content_cards"
_QUESTIONS = "mock_question_bank"
_CONTENT_TYPE = "topic_note"
MAX_RESULTS = 3

# The DTO. Built field-by-field from this allowlist, so ``body``,
# reviewer_status / reviewed_by / reviewer_notes / is_active and every other
# governance column can never leave this module.
ALLOWED_FIELDS = (
    "card_id",
    "card_code",
    "topic_id",
    "microtopic_id",
    "title",
    "section_key",
    "section_title",
    "match",
)

_CARD_COLUMNS = "id,card_code,topic_id,microtopic_id,name,body"

# Order buckets: link, same microtopic, same topic.
_RANK_LINK, _RANK_MICRO, _RANK_TOPIC = 0, 1, 2


def _rows(res: Any) -> list[dict]:
    return [r for r in (getattr(res, "data", None) or []) if isinstance(r, dict)]


def _sections(card: dict) -> list[dict]:
    body = card.get("body")
    secs = body.get("sections") if isinstance(body, dict) else None
    return [s for s in (secs or []) if isinstance(s, dict)]


def _section_title(card: dict, key: str | None) -> str | None:
    if not key:
        return None
    for s in _sections(card):
        if s.get("key") == key:
            return s.get("title")
    return None


def _section_for_micro(card: dict, microtopic_id: Any) -> dict | None:
    if not microtopic_id:
        return None
    for s in _sections(card):
        ref = s.get("topic_ref")
        if isinstance(ref, dict) and str(ref.get("microtopic_id") or "") == str(microtopic_id):
            return s
    return None


def _dto(card: dict, section_key: str | None, section_title: str | None, match: str) -> dict:
    values = {
        "card_id": card.get("id"),
        "card_code": card.get("card_code"),
        "topic_id": card.get("topic_id"),
        "microtopic_id": card.get("microtopic_id"),
        "title": card.get("name"),
        "section_key": section_key,
        "section_title": section_title,
        "match": match,
    }
    return {k: values[k] for k in ALLOWED_FIELDS}


def _eligible_cards(supabase: Any, column: str, values: list[str]) -> list[dict]:
    if not values:
        return []
    return in_chunks(values, lambda batch: _rows(
        supabase.table(_CARDS)
        .select(_CARD_COLUMNS)
        .in_(column, batch)
        .eq("content_type", _CONTENT_TYPE)
        .eq("reviewer_status", "verified")
        .eq("is_active", True)
        .execute()
    ))


def notes_for_questions(supabase: Any, question_ids: list[str]) -> dict[str, list[dict]]:
    """Return ``{question_id: [NoteFix, ...]}`` for every requested id (``[]`` if none)."""
    ids = [str(q) for q in dict.fromkeys(question_ids or []) if q]
    out: dict[str, list[dict]] = {q: [] for q in ids}
    if not ids:
        return out

    # 1. Verified links from these questions (any card type; filtered by card below).
    links = in_chunks(ids, lambda batch: _rows(
        supabase.table(_LINKS)
        .select("question_id,card_id,section_key")
        .in_("question_id", batch)
        .eq("reviewer_status", "verified")
        .execute()
    ))
    link_card_ids = sorted({str(l["card_id"]) for l in links if l.get("card_id")})
    cards_by_id = {str(c["id"]): c for c in _eligible_cards(supabase, "id", link_card_ids) if c.get("id")}

    ranked: dict[str, list[tuple[int, str, str, dict]]] = {q: [] for q in ids}
    for link in links:
        qid = str(link.get("question_id") or "")
        card = cards_by_id.get(str(link.get("card_id") or ""))
        if qid not in ranked or card is None:
            continue  # unknown question, or not a verified active topic_note
        key = link.get("section_key")
        ranked[qid].append((
            _RANK_LINK, str(card.get("card_code") or ""), str(card.get("id")),
            _dto(card, key, _section_title(card, key), "link"),
        ))

    # 2. Topic fallback, only for questions with no link result.
    need = [q for q in ids if not ranked[q]]
    if need:
        questions = {
            str(r["id"]): r
            for r in in_chunks(need, lambda batch: _rows(
                supabase.table(_QUESTIONS)
                .select("id,topic_id,microtopic_id")
                .in_("id", batch)
                .execute()
            ))
            if r.get("id")
        }
        micro_ids = sorted({str(q["microtopic_id"]) for q in questions.values() if q.get("microtopic_id")})
        topic_ids = sorted({str(q["topic_id"]) for q in questions.values() if q.get("topic_id")})
        scoped: dict[str, dict] = {}
        for card in _eligible_cards(supabase, "microtopic_id", micro_ids) + _eligible_cards(
            supabase, "topic_id", topic_ids
        ):
            if card.get("id"):
                scoped[str(card["id"])] = card

        for qid in need:
            q = questions.get(qid)
            if not q:
                continue
            q_micro, q_topic = q.get("microtopic_id"), q.get("topic_id")
            for card in scoped.values():
                if q_micro and str(card.get("microtopic_id") or "") == str(q_micro):
                    rank = _RANK_MICRO
                elif q_topic and str(card.get("topic_id") or "") == str(q_topic):
                    rank = _RANK_TOPIC
                else:
                    continue
                sec = _section_for_micro(card, q_micro)
                ranked[qid].append((
                    rank, str(card.get("card_code") or ""), str(card.get("id")),
                    _dto(card, sec.get("key") if sec else None, sec.get("title") if sec else None, "topic"),
                ))

    for qid, items in ranked.items():
        items.sort(key=lambda t: (t[0], t[1], t[2], t[3]["section_key"] or ""))
        out[qid] = [dto for *_k, dto in items[:MAX_RESULTS]]
    return out
