"""Quant heuristic authority — verified-only reads + review wrapper (GQR-Q7).

Content Studio authors and reviews quant heuristics. Since migration 291 they
are rows in the merged ``content_cards`` table carrying
``content_type='quant_heuristic'``; this module is the read/selection authority
the learner-feedback path uses, plus a thin wrapper over the
``cms_review_content_card`` lifecycle RPC. Every read here filters on
content_type, so a card of another type can never reach the Quant feed.

Domain rule (CLAUDE.md): user-facing reads filter ``reviewer_status='verified'``
CONJUNCTIVELY. A heuristic reaches a learner only when BOTH the heuristic row and
its question link are verified — and the heuristic is active. The reviewed link
must also connect a question whose topic/microtopic is compatible with the
heuristic's governed scope; this prevents a misassigned Quant link from leaking
onto a different subject's question.
"""
from __future__ import annotations

import logging
from typing import Any, Callable

from app.common.pagination import in_chunks
from app.study_os.subject_runtime_policy import FAMILY_QUANT, family_for_subject

logger = logging.getLogger("career_copilot.study_os.quant_heuristics")

_HEURISTICS = "content_cards"
_CONTENT_TYPE = "quant_heuristic"
# Migration 292 merged the three per-subject junctions into one link table.
# Card TYPE is not represented on a link row — it lives on
# content_cards.content_type — so a question that carries both a quant and a
# reasoning card yields BOTH link rows here. The card read below filters on
# content_type, so the other subject's link simply resolves to no card and is
# skipped. The gate is unchanged; only the row count read is slightly wider.
_LINKS = "content_card_links"

# Learner-facing display order for a question's heuristics.
_RELEVANCE_RANK = {"primary": 0, "secondary": 1, "related": 2}

# Fetch the content fields used by the learner projection plus the internal scope
# fields needed to validate that the reviewed link targets a compatible question.
# Governance fields such as reviewer notes/actors, timestamps, and audit/CAS
# metadata never cross this authority boundary. (applicability_rule was dropped
# outright in migration 291 — nothing ever read it.)
_CONTENT_KEYS = (
    "id",
    "name",
    "card_subtype",
    "formula_latex",
    "standard_method",
    "faster_method",
    "worked_example",
    "common_traps",
)
_INTERNAL_SCOPE_KEYS = ("topic_id", "microtopic_id")
_HEURISTIC_FIELDS = ",".join(
    (
        *_CONTENT_KEYS,
        *_INTERNAL_SCOPE_KEYS,
        "topic:topics!content_cards_topic_id_fkey("
        "subject:subjects(slug,subject_group))",
        "microtopic:topics!content_cards_microtopic_id_fkey("
        "parent_topic_id,subject:subjects(slug,subject_group))",
    )
)


def _safe(call: Callable[[], Any], default: Any = None) -> Any:
    try:
        return call()
    except Exception as exc:  # noqa: BLE001
        logger.warning("db_op_failed op=quant_heuristics err=%r", exc)
        return default


def _read(call: Callable[[], Any], strict: bool) -> Any:
    """Run a read either fail-soft (default, mock-review consumer) or strict (the
    standalone Improvement Lab feed, which must distinguish a real read failure
    from a legitimately empty result). Strict lets the exception propagate."""
    return call() if strict else _safe(call, default=None)


def _display_key(h: dict) -> tuple:
    """Stable learner display order: relevance, normalized name, then id."""
    return (
        _RELEVANCE_RANK.get(h.get("relevance"), 99),
        (h.get("name") or "").lower(),
        str(h.get("id") or ""),
    )


def _learner_row(row: dict) -> dict:
    """Defense-in-depth allowlist for the batched learner authority."""
    return {key: row.get(key) for key in _CONTENT_KEYS}


def _canonical_scope_is_quant(heuristic: dict) -> bool:
    """Require every populated scope to resolve to canonical Quant taxonomy.

    Migration 243 guarantees only that at least one scope ID is populated; it does
    not constrain that topic to Quant or ensure a microtopic belongs to the paired
    topic. The embedded topic rows keep this validation inside the one heuristic
    query required by the learner contract.
    """
    scopes: list[dict] = []

    topic_id = heuristic.get("topic_id")
    if topic_id:
        topic = heuristic.get("topic")
        if not isinstance(topic, dict):
            return False
        scopes.append(topic)

    microtopic_id = heuristic.get("microtopic_id")
    if microtopic_id:
        microtopic = heuristic.get("microtopic")
        if not isinstance(microtopic, dict):
            return False
        if topic_id and str(microtopic.get("parent_topic_id") or "") != str(topic_id):
            return False
        scopes.append(microtopic)

    for scope in scopes:
        subject = scope.get("subject")
        if not isinstance(subject, dict):
            return False
        if family_for_subject(
            slug=subject.get("slug"),
            subject_group=subject.get("subject_group"),
        ) != FAMILY_QUANT:
            return False
    return bool(scopes)


def _scope_matches(heuristic: dict, question: Any) -> bool:
    """Fail closed unless every populated heuristic scope dimension matches.

    When both topic and microtopic are stored, both must match. This avoids
    trusting that historical or operator-authored rows always carry a consistent
    parent/child pair, while still supporting topic-only and microtopic-only
    strategies. Topic IDs are canonical, subject-owned rows, so a mismatch also
    blocks a Quant strategy linked to a Reasoning/English question.
    """
    if not isinstance(question, dict) or not _canonical_scope_is_quant(heuristic):
        return False
    heuristic_topic = heuristic.get("topic_id")
    heuristic_microtopic = heuristic.get("microtopic_id")
    if not heuristic_topic and not heuristic_microtopic:
        return False
    if heuristic_topic and str(question.get("topic_id") or "") != str(heuristic_topic):
        return False
    if (
        heuristic_microtopic
        and str(question.get("microtopic_id") or "") != str(heuristic_microtopic)
    ):
        return False
    return True


def heuristics_for_questions(
    supabase: Any, question_ids: list[str], *, strict: bool = False
) -> dict[str, list[dict]]:
    """Return verified active heuristics for every requested question id.

    Uses at most ONE link query and ONE heuristic query regardless of how many
    question ids are passed (no N+1). The link query embeds the referenced bank
    question's topic scope, so the gate is conjunctive:

      link verified AND heuristic verified AND heuristic active AND scope match.

    Every requested id is present with at least ``[]``; rows never cross-leak
    between questions or subjects. Only learner content fields plus per-link
    relevance leave this authority, ordered deterministically by relevance, name,
    then id.

    ``strict=False`` (default, the mock-review consumer) is fail-soft: a database
    read failure returns the initialized empty mapping so the primary review
    response stays available. ``strict=True`` (the standalone Improvement Lab
    feed) lets a read failure PROPAGATE, so a strategy-table outage surfaces as an
    error instead of masquerading as "no strategies".
    """
    ids = [q for q in dict.fromkeys(question_ids or []) if q]
    out: dict[str, list[dict]] = {q: [] for q in ids}
    if not ids:
        return out

    link_rows = _read(
        lambda: in_chunks(ids, lambda batch: (
            supabase.table(_LINKS)
            .select(
                "question_id,card_id,relevance,"
                "question:mock_question_bank!inner(topic_id,microtopic_id)"
            )
            .in_("question_id", batch)
            .eq("reviewer_status", "verified")
            .execute()
        )),
        strict,
    )
    links = link_rows or []
    if not links:
        return out

    heuristic_ids = sorted(
        {
            link.get("card_id")
            for link in links
            if isinstance(link, dict) and link.get("card_id")
        }
    )
    if not heuristic_ids:
        return out

    heur_rows = _read(
        lambda: in_chunks(heuristic_ids, lambda batch: (
            supabase.table(_HEURISTICS)
            .select(_HEURISTIC_FIELDS)
            .in_("id", batch)
            .eq("content_type", _CONTENT_TYPE)
            .eq("reviewer_status", "verified")
            .eq("is_active", True)
            .execute()
        )),
        strict,
    )
    heur_by_id = {
        row["id"]: row
        for row in (heur_rows or [])
        if isinstance(row, dict) and row.get("id")
    }

    for link in links:
        if not isinstance(link, dict):
            continue
        question_id = link.get("question_id")
        heuristic = heur_by_id.get(link.get("card_id"))
        if (
            question_id in out
            and heuristic is not None
            and _scope_matches(heuristic, link.get("question"))
        ):
            # Copy per question so the same heuristic may carry different reviewed
            # relevance without shared mutation across output lists.
            out[question_id].append(
                {
                    **_learner_row(heuristic),
                    "relevance": link.get("relevance") or "related",
                }
            )

    for question_id in out:
        out[question_id].sort(key=_display_key)
    return out


def heuristics_for_question(supabase: Any, question_id: str) -> list[dict]:
    """Compatibility wrapper over the batched verified-only authority."""
    if not question_id:
        return []
    return heuristics_for_questions(supabase, [question_id]).get(question_id, [])


def list_verified_heuristics_for_topic(
    supabase: Any, *, topic_id: str | None = None, microtopic_id: str | None = None
) -> list[dict]:
    """Verified + active heuristics scoped to a topic or microtopic.

    At least one of ``topic_id`` / ``microtopic_id`` must be supplied; passing
    neither returns ``[]`` rather than scanning the whole table.
    """
    if not topic_id and not microtopic_id:
        return []
    q = (
        supabase.table(_HEURISTICS)
        .select("*")
        .eq("content_type", _CONTENT_TYPE)
        .eq("reviewer_status", "verified")
        .eq("is_active", True)
    )
    if microtopic_id:
        q = q.eq("microtopic_id", microtopic_id)
    elif topic_id:
        q = q.eq("topic_id", topic_id)
    rows = _safe(lambda: q.execute(), default=None)
    heuristics = getattr(rows, "data", None) or []
    return sorted(
        heuristics,
        key=lambda h: ((h.get("name") or "").lower(), str(h.get("id") or "")),
    )


def review_heuristic(
    supabase: Any,
    *,
    heuristic_id: str,
    expected_status: str,
    expected_updated_at: str,
    new_status: str,
    reviewer_notes: str | None,
    reason: str,
    actor_user_id: str,
    actor_email: str | None,
) -> dict:
    """Transition a heuristic's reviewer_status via the audited lifecycle RPC.

    The RPC (migration 291's ``cms_review_content_card``, carrying forward 246's
    hardened 8-arg shape) owns the transition matrix, dual
    optimistic-concurrency (CAS on BOTH ``expected_status`` and
    ``expected_updated_at`` — the content-revision token, so a reviewer can never
    verify a revision they did not read), the mandatory 8–500 char audit
    ``reason``, and the audit row. This wrapper only marshals params and returns
    the RPC's JSON result. Raises on RPC error (invalid transition, stale expected
    status, stale content token, invalid reason, missing actor) — callers surface
    those as 4xx.
    """
    res = supabase.rpc(
        "cms_review_content_card",
        {
            "p_card_id": heuristic_id,
            "p_expected_status": expected_status,
            "p_expected_updated_at": expected_updated_at,
            "p_new_status": new_status,
            "p_reviewer_notes": reviewer_notes,
            "p_reason": reason,
            "p_actor_user_id": actor_user_id,
            "p_actor_email": actor_email,
        },
    ).execute()
    return getattr(res, "data", None) or {}
