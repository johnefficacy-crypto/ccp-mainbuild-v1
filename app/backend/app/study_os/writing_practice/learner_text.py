"""Learner-text system prompts (EWP-SW-3, decision IPL-k option 1).

Learner-authored text (an Essay Builder block) enters EWP through one governed
system prompt per exercise type. Such a prompt is an ordinary
``writing_prompts`` row marked ``metadata.source = 'learner_text'``, with an
active GLOBAL ``writing_prompt_targets`` row, verified and activated through
the existing Content Studio lifecycle (``cms_activate_writing_prompt``,
migration 226). The unit answer *is* the learner's text. No schema change:
``writing_sessions.prompt_id`` stays NOT NULL and the birth RPC is unchanged.

Two rules live here so every reader applies them the same way:

* ``resolve_learner_text_prompt_id`` — the ONLY way a learner-text session
  finds its prompt. Verified + active + English subject + runtime-ready +
  DEFAULT-DENY applicability (global target, no exam context), smallest id.
* ``is_learner_text`` — planner, subject launch and planner-task generation
  EXCLUDE these prompts. A learner-text prompt asks the learner to bring their
  own text; launched from a planner task it would show an empty prompt.

Pure resolution only. Session creation stays in the single birth path
(``app.api.writing_practice.create_learning_session``).
"""
from __future__ import annotations

import logging
from typing import Any

from app.study_os.writing_practice import applicability
from app.study_os.writing_practice.subject_launch import runtime_ready_types

logger = logging.getLogger("career_copilot.study_os.writing_practice.learner_text")

LEARNER_TEXT_SOURCE = "learner_text"
# SW3-a: the one exercise type learner text may launch into today.
LEARNER_TEXT_LAUNCH_TYPES: tuple[str, ...] = ("sentence_construction",)
# SW3-a: the sentence_construction learner-text prompt accepts 15–80 words.
SENTENCE_MIN_WORDS = 15
SENTENCE_MAX_WORDS = 80


def is_learner_text(row: dict | None) -> bool:
    """True when a writing_prompts row is a learner-text system prompt."""
    meta = (row or {}).get("metadata")
    return isinstance(meta, dict) and meta.get("source") == LEARNER_TEXT_SOURCE


def _english_subject_id(supabase: Any) -> str | None:
    rows = (
        supabase.table("subjects").select("id").eq("slug", "english-language").execute()
    ).data or []
    return str(rows[0]["id"]) if rows and rows[0].get("id") else None


def resolve_learner_text_prompt_id(supabase: Any, exercise_type: str) -> str | None:
    """The launchable learner-text prompt for ``exercise_type``, or None.

    Fail-closed: an unsupported type, no English subject, a type that is not
    runtime-ready, or no applicable prompt all return None.
    """
    if exercise_type not in LEARNER_TEXT_LAUNCH_TYPES:
        return None
    if exercise_type not in set(runtime_ready_types(supabase)):
        return None
    subject_id = _english_subject_id(supabase)
    if not subject_id:
        return None
    rows = (
        supabase.table("writing_prompts")
        .select("id,exercise_type,subject_id,metadata")
        .eq("reviewer_status", "verified")
        .eq("is_active", True)
        .eq("subject_id", subject_id)
        .eq("exercise_type", exercise_type)
        .execute()
    ).data or []
    ids = [str(r["id"]) for r in rows if is_learner_text(r)]
    if not ids:
        return None
    try:
        eligible = applicability.resolve_applicable_prompt_ids(
            supabase, ids, exam_id=None, exam_phase_id=None
        )
    except Exception:  # noqa: BLE001 — fail closed
        logger.warning("learner-text applicability resolve failed", exc_info=True)
        return None
    surviving = sorted(pid for pid in ids if pid in eligible)
    return surviving[0] if surviving else None
