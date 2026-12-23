"""AI chat API — Supabase-backed.

Supersedes the in-memory placeholder at /ai/{guidance,chat,history}. All
messages are durable so the weekly-review service, KPI pipeline, and
copyright/abuse moderation can read them.

AI-1: chat replies come from a real model through
``app.ai.copilot_adapter``. The scripted replies remain as the fallback
(``model: "scripted-v1"``) when no key is set, the call fails or times out, or
the global daily cap (``AI_DAILY_MSG_CAP``) is reached; a fallback reply is
not counted against the learner's daily quota. The response shape is
unchanged. ``/guidance`` is still deterministic.
"""
from __future__ import annotations

import logging
import os
from datetime import date, datetime, timezone
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.core.rate_limit import limit_user
from app.core.auth import get_current_user
from app.ai import copilot_adapter
from app.db.supabase_client import get_supabase_admin
from app.eligibility.education_taxonomy import canonical_level, level_rank
from app.eligibility.runner import get_all_eligibility_results
from app.payments import entitlement, plan_limits
from app.payments.gate import subscriptions_enabled

logger = logging.getLogger("career_copilot.api.ai")


router = APIRouter(prefix="/ai", tags=["ai"])


INTENTS = {"study", "strategy", "wellbeing", "exam_policy", "other"}

SCRIPTED_REPLIES = [
    "Got it. Based on your last 7 days, the highest-leverage move is closing one Quant topic — pick the weakest and run a 60-minute drill.",
    "Your focus streak is solid. Keep the morning slot sacred and add one full-length mock this weekend.",
    "Don't overthink the GA gap. Use a single curated source and a 30-minute daily slot — that's enough to recover by Friday.",
    "If RBI Grade B is on your list, prioritise ESI + F&M reading; objective is volume, not speed.",
    "Consistency over intensity. A 75-minute day for 5 days beats a 6-hour Sunday binge.",
]


BUSY_NOTE = "The copilot is busy right now — try again tomorrow."
_DEFAULT_DAILY_CAP = 2000
_MAX_VERDICTS = 8
_AGE_BANDS = ((18, "under 18"), (21, "18-20"), (24, "21-23"), (27, "24-26"), (30, "27-29"),
              (33, "30-32"), (36, "33-35"), (41, "36-40"))


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _is_uuid(v: Any) -> bool:
    try:
        UUID(str(v))
        return True
    except (TypeError, ValueError, AttributeError):
        return False


def _shape_conv(row: dict) -> dict:
    return {
        "id": row.get("id"),
        "title": row.get("title"),
        "topic": row.get("topic"),
        "exam_slug": row.get("exam_slug"),
        "intent": row.get("intent"),
        "message_count": row.get("message_count") or 0,
        "last_message_at": row.get("last_message_at"),
        "is_archived": bool(row.get("is_archived")),
        "created_at": row.get("created_at"),
        "updated_at": row.get("updated_at"),
    }


def _shape_msg(row: dict) -> dict:
    return {
        "id": row.get("id"),
        "conversation_id": row.get("conversation_id"),
        "role": row.get("role"),
        "content": row.get("content"),
        "model": row.get("model"),
        "confidence": float(row["confidence"]) if row.get("confidence") is not None else None,
        "is_flagged": bool(row.get("is_flagged")),
        "flag_reason": row.get("flag_reason"),
        "prompt_id": row.get("prompt_id"),
        "metadata": row.get("metadata") or {},
        "created_at": row.get("created_at"),
    }


def _bump_counts(sb, conv_id: str, increment: int = 2) -> None:
    row = (
        sb.table("ai_conversations")
        .select("message_count")
        .eq("id", conv_id)
        .limit(1)
        .execute()
        .data
    )
    if not row:
        return
    sb.table("ai_conversations").update(
        {
            "message_count": (row[0].get("message_count") or 0) + increment,
            "last_message_at": _now_iso(),
            "updated_at": _now_iso(),
        }
    ).eq("id", conv_id).execute()


# ───────────────────────────── Guidance ─────────────────────────────


@router.get("/guidance")
def guidance(user: dict = Depends(get_current_user)) -> dict:
    """Deterministic personalised next-actions panel.

    Reads recent focus + task signals so the call is real even without an
    LLM. If reads fail the response is still useful (generic guidance) —
    the UI never blocks on this.
    """
    sb = get_supabase_admin()
    name = user.get("name") or "aspirant"

    next_actions: list[dict] = []
    warnings: list[str] = []
    try:
        focus_recent = (
            sb.table("study_sessions")
            .select("started_at,duration_minutes,subject_id")
            .eq("user_id", user["id"])
            .order("started_at", desc=True)
            .limit(7)
            .execute()
            .data
            or []
        )
        if not focus_recent:
            next_actions.append({"label": "Start with a 25-minute focus block", "type": "focus"})
        else:
            total = sum(int(s.get("duration_minutes") or 0) for s in focus_recent)
            if total < 90:
                warnings.append("Focus minutes are low this week — pick one weak subject and run a single sprint today.")
            next_actions.append({"label": "Take a 25-min focus block", "type": "focus"})
    except Exception:
        next_actions.append({"label": "Take a 25-min focus block", "type": "focus"})

    try:
        open_mistakes = (
            sb.table("mistake_entries")
            .select("id", count="exact")
            .eq("user_id", user["id"])
            .eq("status", "open")
            .execute()
        )
        cnt = getattr(open_mistakes, "count", None) or 0
        if cnt:
            next_actions.append({"label": f"Drill {min(cnt, 5)} open mistakes", "type": "review"})
    except Exception:
        pass

    next_actions.append({"label": "Close one weak topic today", "type": "study"})

    return {
        "greeting": f"Hey {name} — your plan is ready.",
        "next_actions": next_actions,
        "warnings": warnings,
    }


# ───────────────────────────── Conversations ─────────────────────────────


class ConvUpsert(BaseModel):
    title: str = Field(default="New conversation", max_length=120)
    topic: str | None = None
    exam_slug: str | None = None
    intent: str = "study"


@router.get("/conversations")
def list_conversations(user: dict = Depends(get_current_user), limit: int = Query(default=50, ge=1, le=200)) -> dict:
    sb = get_supabase_admin()
    rows = (
        sb.table("ai_conversations")
        .select("*")
        .eq("user_id", user["id"])
        .eq("is_archived", False)
        .order("updated_at", desc=True)
        .limit(limit)
        .execute()
        .data
        or []
    )
    return {"conversations": [_shape_conv(r) for r in rows]}


@router.post("/conversations", dependencies=[Depends(limit_user("learner.write"))])
def create_conversation(body: ConvUpsert, user: dict = Depends(get_current_user)) -> dict:
    if body.intent not in INTENTS:
        raise HTTPException(status_code=400, detail=f"intent must be one of {sorted(INTENTS)}")
    sb = get_supabase_admin()
    payload = body.model_dump()
    payload["user_id"] = user["id"]
    row = sb.table("ai_conversations").insert(payload).execute().data
    if not row:
        raise HTTPException(status_code=500, detail="Failed to create conversation")
    return _shape_conv(row[0])


# ───────────────────────────── Chat ─────────────────────────────


class ChatBody(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: str | None = None
    intent: str = "study"
    prompt_id: str | None = None


@router.post("/chat", dependencies=[Depends(limit_user("ai.chat"))])
def chat(body: ChatBody, user: dict = Depends(get_current_user)) -> dict:
    # PLAN-GATE-1: each message sent counts against the daily AI quota (free 5,
    # Pro 50). A request that fails below is not counted.
    with plan_limits.reserved(user, plan_limits.AI_MSG):
        return _chat(body, user)


def _daily_cap() -> int:
    try:
        return max(0, int(os.getenv("AI_DAILY_MSG_CAP") or _DEFAULT_DAILY_CAP))
    except ValueError:
        return _DEFAULT_DAILY_CAP


def _cap_reached(sb) -> bool:
    """True when today's (IST) model-answered replies, across all learners,
    have reached ``AI_DAILY_MSG_CAP``. A failed count reads as reached: the
    guard exists to bound spend, so it fails towards the scripted reply."""
    day_start = datetime.now(plan_limits.IST).replace(hour=0, minute=0, second=0, microsecond=0)
    try:
        res = (
            sb.table("ai_messages")
            .select("id", count="exact")
            .eq("role", "assistant")
            .neq("model", copilot_adapter.SCRIPTED_MODEL)
            # UTC with "Z": the stored created_at values are UTC, and an
            # India-time bound ("…T00:00:00+05:30") compares wrongly as text
            # between 18:30 and 24:00 UTC and puts a "+" in the query string.
            .gte("created_at", day_start.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
            .limit(1)
            .execute()
        )
    except Exception as exc:  # noqa: BLE001
        logger.error("ai daily cap count failed: %s", exc)
        return True
    return (getattr(res, "count", None) or 0) >= _daily_cap()


def _age_band(dob: Any) -> str | None:
    """A coarse age band from the date of birth. The date itself never leaves."""
    try:
        born = date.fromisoformat(str(dob)[:10])
    except (TypeError, ValueError):
        return None
    today = datetime.now(plan_limits.IST).date()
    age = today.year - born.year - ((today.month, today.day) < (born.month, born.day))
    if age < 0:
        return None
    return next((label for limit, label in _AGE_BANDS if age < limit), "over 40")


def _safe_rows(query) -> list[dict]:
    try:
        return query.execute().data or []
    except Exception as exc:  # noqa: BLE001 — context is best-effort
        logger.warning("ai context read failed: %s", exc)
        return []


def _verdict(row: dict) -> dict | None:
    post = row.get("posts") or {}
    recruitment = post.get("recruitments") or {}
    name = recruitment.get("name")
    if not name:
        return None
    out: dict[str, Any] = {
        "recruitment": name,
        "post": post.get("post_name"),
        "organisation": (recruitment.get("organizations") or {}).get("name"),
        "year": recruitment.get("year"),
        "verdict": "eligible" if row.get("is_eligible") else "conditional" if row.get("is_conditional") else "not eligible",
    }
    reasons = [str(r)[:200] for r in (row.get("fail_reasons") or []) if isinstance(r, str)][:2]
    if reasons:
        out["reasons"] = reasons
    return {k: v for k, v in out.items() if v not in (None, "")}


def _build_context(sb, user: dict) -> dict[str, Any]:
    """What the model is told about the learner — and nothing else.

    Target exams, category, an age band, education level, the eligibility
    verdicts the engine already computed, and the plan. Never phone, email,
    name or the exact date of birth; only this learner's rows are read.
    """
    uid = user["id"]
    profile = (_safe_rows(
        sb.table("profiles").select("date_of_birth,category,target_exam").eq("id", uid).limit(1)) or [{}])[0]
    prefs = (_safe_rows(
        sb.table("aspirant_preferences").select("target_exams").eq("user_id", uid).limit(1)) or [{}])[0]
    reservation = (_safe_rows(
        sb.table("aspirant_reservations").select("category").eq("user_id", uid).limit(1)) or [{}])[0]
    education = _safe_rows(sb.table("aspirant_education").select("level,is_completed").eq("user_id", uid))

    slugs = [s for s in (prefs.get("target_exams") or []) if isinstance(s, str)][:5]
    exams = _safe_rows(sb.table("exams").select("slug,name").in_("slug", slugs)) if slugs else []
    by_slug = {e.get("slug"): e for e in exams}
    target_exams = [
        {"name": by_slug[s].get("name") or s, "app_path": f"/app/exam-intelligence/exams/{s}"} for s in slugs if s in by_slug
    ]

    levels = [canonical_level(r.get("level")) for r in education if r.get("is_completed") is not False]
    levels = [lv for lv in levels if lv]
    try:
        verdict_rows = get_all_eligibility_results(uid, sb)
    except Exception as exc:  # noqa: BLE001
        logger.warning("ai context eligibility read failed: %s", exc)
        verdict_rows = []
    verdicts = [v for v in (_verdict(r) for r in verdict_rows[:_MAX_VERDICTS]) if v]
    # A reason that quotes the date of birth is dropped: only the band leaves.
    dob = str(profile.get("date_of_birth") or "")[:10]
    if dob:
        for v in verdicts:
            kept = [r for r in v.get("reasons", []) if dob not in r]
            if kept:
                v["reasons"] = kept
            else:
                v.pop("reasons", None)

    ent = entitlement.get_entitlement(uid)
    plan = "trial" if ent.get("is_trial") else ent.get("tier") or "free"
    return copilot_adapter.safe_context({
        "target_exams": target_exams,
        "category": reservation.get("category") or profile.get("category"),
        "age_band": _age_band(profile.get("date_of_birth")),
        "education_level": max(levels, key=level_rank) if levels else None,
        "eligibility": verdicts,
        "plan": plan,
    })


def _release_quota(user: dict) -> None:
    """Give back the unit ``chat`` reserved: a fallback reply is not counted."""
    if subscriptions_enabled() and plan_limits.limit_for(plan_limits.tier_of(user), plan_limits.AI_MSG) is not None:
        plan_limits.release(user, plan_limits.AI_MSG, 1)


def _chat(body: ChatBody, user: dict) -> dict:
    sb = get_supabase_admin()

    # Locate or create the conversation.
    conv_id = body.conversation_id if body.conversation_id and _is_uuid(body.conversation_id) else None
    if conv_id:
        owned = (
            sb.table("ai_conversations")
            .select("id")
            .eq("id", conv_id)
            .eq("user_id", user["id"])
            .limit(1)
            .execute()
            .data
        )
        if not owned:
            raise HTTPException(status_code=404, detail="Conversation not found")
    else:
        intent = body.intent if body.intent in INTENTS else "study"
        title = body.message[:80] + ("…" if len(body.message) > 80 else "")
        created = (
            sb.table("ai_conversations")
            .insert({"user_id": user["id"], "title": title, "intent": intent})
            .execute()
            .data
        )
        if not created:
            raise HTTPException(status_code=500, detail="Failed to start conversation")
        conv_id = created[0]["id"]

    count_row = (
        sb.table("ai_messages")
        .select("id", count="exact")
        .eq("conversation_id", conv_id)
        .execute()
    )
    prior = getattr(count_row, "count", None) or 0

    # The last turns of this conversation only (this learner's own messages).
    history = list(reversed(
        sb.table("ai_messages")
        .select("role,content,created_at")
        .eq("conversation_id", conv_id)
        .eq("user_id", user["id"])
        .order("created_at", desc=True)
        .limit(copilot_adapter.MAX_HISTORY)
        .execute()
        .data
        or []
    )) if prior else []

    # Model reply, or the scripted fallback: no key, global daily cap, or a
    # failed / timed-out call.
    result = None
    if not copilot_adapter.configured():
        fallback = "no_key"
    elif _cap_reached(sb):
        fallback = "daily_cap"
    else:
        result = copilot_adapter.generate_reply(_build_context(sb, user), history, body.message)
        fallback = None if result.ok else result.status

    if fallback is None:
        reply_text, model, confidence = result.text, result.model, None
        metadata: dict[str, Any] = {"llm": result.telemetry()}
    else:
        index = prior % len(SCRIPTED_REPLIES)
        reply_text, model, confidence = SCRIPTED_REPLIES[index], copilot_adapter.SCRIPTED_MODEL, 0.50
        if fallback == "daily_cap":
            reply_text = f"{BUSY_NOTE}\n\n{reply_text}"
        metadata = {"reply_index": index, "fallback_reason": fallback}
        if result is not None:
            metadata["llm"] = result.telemetry()
        _release_quota(user)
    logger.info(
        "ai_chat_reply provider=%s model=%s prompt_version=%s status=%s tokens_in=%s tokens_out=%s "
        "cost_usd=%s latency_ms=%s",
        copilot_adapter.PROVIDER, model, copilot_adapter.PROMPT_VERSION, fallback or "ok",
        getattr(result, "tokens_in", None), getattr(result, "tokens_out", None),
        getattr(result, "cost_usd", None), getattr(result, "latency_ms", None),
    )

    user_msg = (
        sb.table("ai_messages")
        .insert(
            {
                "conversation_id": conv_id,
                "user_id": user["id"],
                "role": "user",
                "content": body.message,
                "prompt_id": body.prompt_id,
            }
        )
        .execute()
        .data
    )
    bot_msg = (
        sb.table("ai_messages")
        .insert(
            {
                "conversation_id": conv_id,
                "user_id": user["id"],
                "role": "assistant",
                "content": reply_text,
                "model": model,
                "confidence": confidence,
                "prompt_id": body.prompt_id,
                "metadata": metadata,
            }
        )
        .execute()
        .data
    )
    _bump_counts(sb, conv_id, increment=2)

    return {
        "conversation_id": conv_id,
        "reply": _shape_msg(bot_msg[0]) if bot_msg else None,
        "user_message": _shape_msg(user_msg[0]) if user_msg else None,
    }


@router.get("/history")
def history(
    conversation_id: str | None = None,
    limit: int = Query(default=50, ge=1, le=500),
    user: dict = Depends(get_current_user),
) -> dict:
    sb = get_supabase_admin()
    q = sb.table("ai_messages").select("*").eq("user_id", user["id"])
    if conversation_id:
        if not _is_uuid(conversation_id):
            raise HTTPException(status_code=400, detail="Invalid conversation_id")
        q = q.eq("conversation_id", conversation_id).order("created_at")
    else:
        q = q.order("created_at", desc=True)
    rows = q.limit(limit).execute().data or []
    if not conversation_id:
        rows = list(reversed(rows))
    return {"items": [_shape_msg(r) for r in rows]}


class FlagBody(BaseModel):
    reason: str = Field(min_length=4, max_length=500)


@router.post("/messages/{message_id}/flag", dependencies=[Depends(limit_user("learner.write"))])
def flag_message(message_id: str, body: FlagBody, user: dict = Depends(get_current_user)) -> dict:
    """Self-report a bad AI response so trust ops can review.

    Writes the flag onto the message AND files a moderation_items row so it
    shows up in the queue we built in PR 095.
    """
    if not _is_uuid(message_id):
        raise HTTPException(status_code=400, detail="Invalid id")
    sb = get_supabase_admin()
    msg = (
        sb.table("ai_messages")
        .select("*")
        .eq("id", message_id)
        .eq("user_id", user["id"])
        .limit(1)
        .execute()
        .data
    )
    if not msg:
        raise HTTPException(status_code=404, detail="Message not found")
    sb.table("ai_messages").update(
        {"is_flagged": True, "flag_reason": body.reason}
    ).eq("id", message_id).execute()
    try:
        sb.table("moderation_items").insert(
            {
                "entity_type": "ai_response",
                "entity_id": message_id,
                "severity": "p2",
                "severity_rubric_version": "v1",
                "reason": body.reason,
                "reason_code": "ai_response_quality",
                "reporter_id": user["id"],
                "reporter_role": user.get("role") or "user",
                "metadata": {"conversation_id": msg[0].get("conversation_id")},
            }
        ).execute()
    except Exception:
        pass
    return {"ok": True, "id": message_id}
