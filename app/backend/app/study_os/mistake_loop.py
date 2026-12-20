"""REV-LOOP-1: wrong mock / practice answers feed the mistake book and the
revision queue.

``record_attempt_mistakes`` runs after an attempt is scored. Each wrong answer
(``mock_attempt_responses.is_correct is False`` — unanswered rows are ``None``
and are never mistakes) creates or updates ONE ``mistake_entries`` row per
(user, question), and each mistake keeps at most one scheduled
``revision_items`` row.

Idempotent:
  * a re-submit of the same attempt changes nothing (``last_attempt_id``);
  * the same question wrong in another attempt bumps ``seen_count`` /
    ``last_seen_at`` and resets ``next_review_at`` on the existing row;
  * a correct answer never masters a mistake — the learner or the review flow
    does that.

Writes go through the service-role client the caller passes (SEC-FIX-1). The
caller wraps this so it can never fail a submit; inside, one bad row never
stops the rest.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from app.payments.plan_limits import is_practice_attempt

logger = logging.getLogger(__name__)

MAX_WRONG_PER_ATTEMPT = 100
AUTO_KINDS = ("mock", "practice")
QUESTION_TEXT_MAX = 4000
TITLE_MAX = 200


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _uuid_or_none(v: Any) -> str | None:
    try:
        return str(UUID(str(v)))
    except (TypeError, ValueError, AttributeError):
        return None


def _rows(res: Any) -> list[dict]:
    return list(getattr(res, "data", None) or [])


def source_kind_for(template_snapshot: dict | None) -> str:
    """``practice`` for a practice attempt, ``mock`` for everything else (a
    whole PYQ paper is a mock — the same split PLAN-GATE-1 uses)."""
    return "practice" if is_practice_attempt(template_snapshot) else "mock"


def _option_text(snap: dict, option_id: Any) -> str | None:
    if not option_id:
        return None
    for o in snap.get("options") or []:
        if isinstance(o, dict) and o.get("id") == option_id:
            text = o.get("option_text")
            return str(text) if text is not None else None
    return None


def _my_answer(snap: dict, r: dict) -> str | None:
    if r.get("text_answer"):
        return str(r["text_answer"])
    if r.get("numeric_answer") is not None:
        return str(r["numeric_answer"])
    return _option_text(snap, r.get("selected_option_id"))


def _correct_answer(snap: dict) -> str | None:
    spec = snap.get("numeric_answer")
    if isinstance(spec, dict) and spec.get("value") is not None:
        return str(spec["value"])
    return _option_text(snap, snap.get("correct_option_id"))


def _exam_slugs(sb: Any, exam_ids: set[str]) -> dict[str, str]:
    if not exam_ids:
        return {}
    try:
        rows = _rows(sb.table("exams").select("id,slug").in_("id", sorted(exam_ids)).execute())
    except Exception:  # noqa: BLE001 — the exam label is optional
        logger.warning("mistake_loop: exam slug lookup failed", exc_info=True)
        return {}
    return {r["id"]: r.get("slug") for r in rows if r.get("id") and r.get("slug")}


def _schedule_revision(sb: Any, user_id: str, mistake: dict, today: datetime) -> bool:
    """Insert tomorrow's revision item for ``mistake``. SM-2 fields take the
    column defaults (interval 1, ease 2.50, repetitions 0)."""
    stem = " ".join(str(mistake.get("question_text") or "").split())
    row = {
        "user_id": user_id,
        "source_kind": "mistake",
        "source_id": mistake["id"],
        "title": (f"Mistake: {stem}")[:TITLE_MAX],
        "exam_slug": mistake.get("exam_slug"),
        "subject_id": mistake.get("subject_id"),
        "topic_id": mistake.get("topic_id"),
        "scheduled_for": (today + timedelta(days=1)).date().isoformat(),
        "status": "scheduled",
    }
    return bool(_rows(sb.table("revision_items").insert(row).execute()))


def record_attempt_mistakes(sb: Any, user_id: str, attempt: dict | str) -> dict[str, int]:
    """Fan the wrong answers of a scored attempt into the mistake book and the
    revision queue. ``attempt`` is the ``mock_attempts`` row or its id."""
    out = {"created": 0, "updated": 0, "revision_scheduled": 0}
    if not isinstance(attempt, dict):
        found = _rows(
            sb.table("mock_attempts").select("id,user_id,status,template_snapshot")
            .eq("id", attempt).eq("user_id", user_id).limit(1).execute()
        )
        if not found:
            return out
        attempt = found[0]
    if attempt.get("status") != "submitted":
        return out
    attempt_id = attempt["id"]
    kind = source_kind_for(attempt.get("template_snapshot"))

    responses = _rows(
        sb.table("mock_attempt_responses").select("*").eq("attempt_id", attempt_id).execute()
    )
    wrong: list[tuple[str, dict, dict]] = []
    seen: set[str] = set()
    for r in responses:
        if r.get("is_correct") is not False:
            continue  # correct, or unanswered / ungradeable (None)
        qid = _uuid_or_none(r.get("question_id"))
        snap = r.get("question_snapshot") or {}
        if not qid or qid in seen or not str(snap.get("question_text") or "").strip():
            continue
        seen.add(qid)
        wrong.append((qid, r, snap))
        if len(wrong) >= MAX_WRONG_PER_ATTEMPT:
            break
    if not wrong:
        return out

    qids = [q for q, _, _ in wrong]
    existing: dict[str, dict] = {}
    for m in _rows(
        sb.table("mistake_entries").select("*").eq("user_id", user_id)
        .in_("source_kind", list(AUTO_KINDS)).in_("source_id", qids).execute()
    ):
        cur = existing.get(m.get("source_id"))
        # One row per (user, question): prefer the row of this attempt's kind.
        if cur is None or (m.get("source_kind") == kind and cur.get("source_kind") != kind):
            existing[m["source_id"]] = m

    scheduled_for: set[str] = set()   # mistakes with a scheduled revision item
    any_revision: set[str] = set()    # mistakes with any revision item
    if existing:
        for it in _rows(
            sb.table("revision_items").select("source_id,status").eq("user_id", user_id)
            .eq("source_kind", "mistake").in_("source_id", [m["id"] for m in existing.values()]).execute()
        ):
            any_revision.add(it.get("source_id"))
            if it.get("status") == "scheduled":
                scheduled_for.add(it.get("source_id"))

    slugs = _exam_slugs(sb, {e for e in (_uuid_or_none(s.get("exam_id")) for _, _, s in wrong) if e})
    now = _now()
    now_iso = now.isoformat()

    for qid, r, snap in wrong:
        try:
            m = existing.get(qid)
            if m is None:
                inserted = _rows(sb.table("mistake_entries").insert({
                    "user_id": user_id,
                    "source_kind": kind,
                    "source_id": qid,
                    "question_text": str(snap.get("question_text"))[:QUESTION_TEXT_MAX],
                    "correct_answer": _correct_answer(snap),
                    "my_answer": _my_answer(snap, r),
                    "root_cause": "unknown",
                    "exam_slug": slugs.get(_uuid_or_none(snap.get("exam_id")) or ""),
                    "subject_id": _uuid_or_none(snap.get("subject_id")),
                    "topic_id": _uuid_or_none(snap.get("topic_id")),
                    "status": "open",
                    "next_review_at": now_iso,
                    "seen_count": 1,
                    "last_seen_at": now_iso,
                    "last_attempt_id": attempt_id,
                }).execute())
                if not inserted:
                    continue
                out["created"] += 1
                if _schedule_revision(sb, user_id, inserted[0], now):
                    out["revision_scheduled"] += 1
                continue

            archived = m.get("status") == "archived"
            if m.get("last_attempt_id") == attempt_id:
                # Re-submit of the same attempt: nothing new. Only heal a
                # mistake whose revision item was never written.
                if not archived and m["id"] not in any_revision:
                    if _schedule_revision(sb, user_id, m, now):
                        out["revision_scheduled"] += 1
                continue

            patch: dict[str, Any] = {
                "seen_count": int(m.get("seen_count") or 1) + 1,
                "last_seen_at": now_iso,
                "last_attempt_id": attempt_id,
                "next_review_at": now_iso,
                "my_answer": _my_answer(snap, r),
                "updated_at": now_iso,
            }
            if m.get("status") == "mastered":
                # Wrong again: it is not mastered. Archived stays archived —
                # the learner dismissed it.
                patch.update({"status": "open", "mastered_at": None})
            sb.table("mistake_entries").update(patch).eq("id", m["id"]).eq("user_id", user_id).execute()
            out["updated"] += 1
            if not archived and m["id"] not in scheduled_for:
                if _schedule_revision(sb, user_id, m, now):
                    out["revision_scheduled"] += 1
        except Exception:  # noqa: BLE001 — one bad row never stops the rest
            logger.warning(
                "mistake_loop: row failed attempt=%s question=%s", attempt_id, qid, exc_info=True,
            )
    return out
