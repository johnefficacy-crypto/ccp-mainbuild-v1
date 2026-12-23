"""Trap-awareness drill — server-built quiz over the option-analytics rollups.

Builds a short MCQ run from verified ``pyq_questions`` whose options
carry known ``pyq_option_patterns`` annotations (``common_trap``,
``elimination_pattern``, ``repeated_value``). Falls back to recently
verified questions when not enough annotated ones exist, so the drill
still works on freshly seeded exams.

Delivery and grading (TRAP-1): the drill runs as an ``interactive_practice``
attempt (``start_trap_drill_practice``). No answer key leaves this module;
``trap_insights`` are frozen privately into the attempt and revealed by the
check route, which also writes ``user_trap_drill_attempts`` with the
server's verdict (``record_checked_answer``).

Adaptive ranking: when ``user_id`` is supplied, the builder consults
``user_trap_drill_attempts`` and reorders the candidate pool so that
questions the user has previously missed (``is_correct=false`` within
the last ADAPTIVE_HISTORY_DAYS) bubble to the top and questions the
user has answered correctly very recently are pushed to the bottom.
This is the only behaviour change keyed on the user — anonymous calls
get the same shuffle as before.
"""
from __future__ import annotations

import logging
import random
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

from app.common.pagination import in_chunks

logger = logging.getLogger("career_copilot.exam_intelligence.trap_drill")

# How far back the adaptive ranker looks when deciding whether the user
# has missed (or aced) a candidate question. Long enough that the
# ranker has signal, short enough that improvements aren't penalised
# forever.
ADAPTIVE_HISTORY_DAYS = 90

_PATTERN_DISPLAY = {
    "common_trap": "Commonly-chosen wrong answer.",
    "elimination_pattern": "Structural elimination marker.",
    "repeated_value": "This option keeps reappearing in past papers.",
}

# Markers to a friendlier name used inside ``trap_insights[*].note``.
_MARKER_DISPLAY = {
    "all_of_the_above": "All of the above",
    "none_of_the_above": "None of the above",
    "both_x_and_y": "Both X and Y",
    "neither_x_nor_y": "Neither X nor Y",
    "subset_only": "Multi-item combination only",
    "single_only": "Single-item only (e.g. \"1 only\")",
}


def _safe(call: Callable[[], Any], default: Any = None) -> Any:
    try:
        return call()
    except Exception as exc:  # noqa: BLE001
        logger.warning("trap_drill read failed: %s", exc)
        return default


def _option_pattern_note(pattern_type: str, metadata: dict[str, Any] | None) -> str:
    md = metadata or {}
    base = _PATTERN_DISPLAY.get(pattern_type, "Notable option pattern.")
    if pattern_type == "elimination_pattern":
        marker = md.get("marker")
        if marker:
            display = _MARKER_DISPLAY.get(marker, marker.replace("_", " "))
            return f"{base} ({display})"
    if pattern_type in ("common_trap", "repeated_value"):
        occ = md.get("occurrence_count")
        if isinstance(occ, int) and occ >= 2:
            return f"{base} Reused ×{occ} across PYQs."
    return base


def _shape_question(
    q_row: dict[str, Any],
    options_for_q: list[dict[str, Any]],
    patterns_for_q: list[dict[str, Any]],
    paper_year: int | None,
) -> dict[str, Any]:
    # TRAP-1: no answer key leaves this module. Grading happens on the
    # practice runtime's check route against the frozen bank snapshot.
    options_payload: list[dict[str, Any]] = []
    for o in sorted(
        options_for_q,
        key=lambda x: (x.get("option_label") or "", x.get("id") or ""),
    ):
        oid = o.get("id")
        if not oid:
            continue
        options_payload.append(
            {
                "id": oid,
                "label": o.get("option_label"),
                "text": o.get("option_text") or "",
            }
        )

    trap_insights: list[dict[str, Any]] = []
    for p in patterns_for_q:
        oid = p.get("option_id")
        if not oid:
            continue
        trap_insights.append(
            {
                "option_id": oid,
                "pattern_type": p.get("pattern_type"),
                "note": _option_pattern_note(
                    p.get("pattern_type") or "", p.get("metadata")
                ),
            }
        )

    return {
        "id": q_row.get("id"),
        "question_text": q_row.get("question_text") or "",
        "year": paper_year,
        "options": options_payload,
        "trap_insights": trap_insights,
    }


def _adaptive_history(
    sb: Any, user_id: str, question_ids: list[str]
) -> tuple[set[str], set[str]]:
    """Return ``(missed_qids, recent_correct_qids)`` for the user.

    Only looks at the last ``ADAPTIVE_HISTORY_DAYS``. ``missed_qids``
    is "the user got this question wrong at least once". ``recent_
    correct_qids`` is "the user got this right within the last 30 days"
    — used to push easy wins to the back of the queue so drills feel
    less repetitive.
    """
    if not user_id or not question_ids:
        return set(), set()
    cutoff = (
        datetime.now(timezone.utc) - timedelta(days=ADAPTIVE_HISTORY_DAYS)
    ).isoformat()
    rows = _safe(
        lambda: (
            in_chunks(question_ids, lambda batch: (
                sb.table("user_trap_drill_attempts")
                .select("question_id, is_correct, attempted_at")
                .eq("user_id", user_id)
                .in_("question_id", batch)
                .gte("attempted_at", cutoff)
                .limit(20000)
                .execute()
                .data
            ))
        ),
        default=[],
    ) or []
    missed: set[str] = set()
    recent_correct: set[str] = set()
    recent_cutoff = (
        datetime.now(timezone.utc) - timedelta(days=30)
    ).isoformat()
    for r in rows:
        qid = r.get("question_id")
        if not qid:
            continue
        if r.get("is_correct") is False:
            missed.add(qid)
        elif r.get("is_correct") is True and (r.get("attempted_at") or "") >= recent_cutoff:
            recent_correct.add(qid)
    # Don't double-count: if the user has both missed and recently aced
    # a question, treat it as missed (re-drill until consistently right).
    recent_correct.difference_update(missed)
    return missed, recent_correct


def build_trap_drill(
    sb: Any,
    exam_id: str,
    *,
    topic_id: str | None = None,
    size: int = 5,
    seed: int | None = None,
    user_id: str | None = None,
    projected_only: bool = False,
) -> dict[str, Any]:
    """Return ``size`` verified MCQs primed for a trap-awareness drill.

    ``projected_only`` (TRAP-1): narrow the candidate pool to PYQs with an
    active projected ``mock_question_bank`` twin BEFORE ranking, so the
    annotated-first ranking, adaptive history and fallback run unchanged over
    what the practice runtime can actually serve. Each picked question then
    carries ``bank_row`` (internal; never returned by a route).

    Selection priority:
    1. Verified questions whose options carry ``common_trap`` or
       ``elimination_pattern`` rows (the richest drills).
    2. Then any other verified question on the exam (so the drill
       still works pre-recompute, just without highlighted insights).

    When ``user_id`` is supplied the candidate pool is reordered by
    ``_adaptive_history``: missed-before questions first, recently-aced
    questions last. ``seed`` makes the shuffle deterministic for tests
    and for the deep-link contract.

    The effective seed used to build this drill is returned on the
    payload as ``drill_seed`` so the client can pin it into a deep-link.
    """
    # Pin the seed up-front so the deep-link contract can echo it back
    # even when the caller passes ``None`` and we generate a fresh one.
    effective_seed = (
        seed
        if isinstance(seed, int)
        else random.SystemRandom().randint(1, 2**31 - 1)
    )
    out: dict[str, Any] = {
        "exam_id": exam_id,
        "topic_id": topic_id,
        "verified_only": True,
        "questions": [],
        "total_pool_size": 0,
        "trap_annotated_pool_size": 0,
        "drill_seed": effective_seed,
        "adaptive": bool(user_id),
        "personalised_for_user": bool(user_id),
    }
    if not exam_id or size <= 0:
        return out

    paper_rows = _safe(
        lambda: (
            sb.table("pyq_papers")
            .select("id, year")
            .eq("exam_id", exam_id)
            .limit(5000)
            .execute()
            .data
        ),
        default=[],
    ) or []
    paper_ids = [p["id"] for p in paper_rows if p.get("id")]
    if not paper_ids:
        return out
    year_by_paper = {p["id"]: p.get("year") for p in paper_rows if p.get("id")}

    question_rows = _safe(
        lambda: (
            in_chunks(paper_ids, lambda batch: (
                sb.table("pyq_questions")
                .select("id, pyq_paper_id, question_text, reviewer_status")
                .in_("pyq_paper_id", batch)
                .eq("reviewer_status", "verified")
                .limit(20000)
                .execute()
                .data
            ))
        ),
        default=[],
    ) or []
    question_ids = [q["id"] for q in question_rows if q.get("id")]
    if not question_ids:
        return out

    # Topic-tag scoping (verified tags only) when topic_id is supplied.
    if topic_id:
        tag_rows = _safe(
            lambda: (
                in_chunks(question_ids, lambda batch: (
                    sb.table("pyq_question_topic_tags")
                    .select("question_id")
                    .in_("question_id", batch)
                    .eq("topic_id", topic_id)
                    .eq("reviewer_status", "verified")
                    .limit(20000)
                    .execute()
                    .data
                ))
            ),
            default=[],
        ) or []
        scoped_qids = {r.get("question_id") for r in tag_rows if r.get("question_id")}
        question_ids = [qid for qid in question_ids if qid in scoped_qids]
        if not question_ids:
            return out

    bank_by_pyq: dict[str, dict[str, Any]] = {}
    if projected_only:
        from app.study_os.pyq_practice import projected_bank_rows_for_pyqs

        # Fail-closed: a drill must not be assembled when projection could not
        # be read (raises to the caller).
        bank_by_pyq = projected_bank_rows_for_pyqs(
            sb, exam_id=exam_id, pyq_question_ids=question_ids
        )
        question_ids = [qid for qid in question_ids if qid in bank_by_pyq]
        if not question_ids:
            return out

    option_rows = _safe(
        lambda: (
            in_chunks(question_ids, lambda batch: (
                sb.table("pyq_options")
                .select("id, question_id, option_label, option_text, is_correct")
                .in_("question_id", batch)
                .limit(80000)
                .execute()
                .data
            ))
        ),
        default=[],
    ) or []
    options_by_qid: dict[str, list[dict[str, Any]]] = {}
    options_by_id: dict[str, dict[str, Any]] = {}
    for o in option_rows:
        qid = o.get("question_id")
        if not qid:
            continue
        options_by_qid.setdefault(qid, []).append(o)
        if o.get("id"):
            options_by_id[o["id"]] = o

    pattern_rows: list[dict[str, Any]] = []
    if options_by_id:
        pattern_rows = _safe(
            lambda: (
                in_chunks(options_by_id, lambda batch: (
                    sb.table("pyq_option_patterns")
                    .select("option_id, pattern_type, metadata")
                    .in_("option_id", batch)
                    .in_("pattern_type", ["common_trap", "elimination_pattern", "repeated_value"])
                    .limit(40000)
                    .execute()
                    .data
                ))
            ),
            default=[],
        ) or []
    patterns_by_qid: dict[str, list[dict[str, Any]]] = {}
    for p in pattern_rows:
        opt = options_by_id.get(p.get("option_id"))
        if not opt:
            continue
        patterns_by_qid.setdefault(opt["question_id"], []).append(p)

    # Drop questions that don't actually have at least 2 options + a
    # correct one — half-ingested rows would render an unanswerable
    # drill card.
    def _drillable(qid: str) -> bool:
        opts = options_by_qid.get(qid) or []
        return len(opts) >= 2 and any(o.get("is_correct") for o in opts)

    pool = [q for q in question_rows if q.get("id") in question_ids and _drillable(q["id"])]
    annotated = [q for q in pool if patterns_by_qid.get(q["id"])]
    out["total_pool_size"] = len(pool)
    out["trap_annotated_pool_size"] = len(annotated)
    if not pool:
        return out

    missed_qids: set[str] = set()
    recent_correct_qids: set[str] = set()
    if user_id:
        missed_qids, recent_correct_qids = _adaptive_history(
            sb, user_id, [q["id"] for q in pool]
        )

    rng = random.Random(effective_seed)

    def _rank(q: dict[str, Any]) -> tuple[int, float]:
        """Lower rank = picked sooner. ``rng.random()`` breaks ties."""
        qid = q["id"]
        if qid in missed_qids:
            primary = 0  # show me what I keep getting wrong
        elif qid in recent_correct_qids:
            primary = 2  # I just aced this — push to the back
        else:
            primary = 1
        return (primary, rng.random())

    annotated.sort(key=_rank)
    pick: list[dict[str, Any]] = list(annotated[:size])
    if len(pick) < size:
        remaining = [q for q in pool if q not in pick]
        remaining.sort(key=_rank)
        pick.extend(remaining[: size - len(pick)])

    shaped = []
    for q in pick:
        paper_year = year_by_paper.get(q.get("pyq_paper_id"))
        shaped.append(
            _shape_question(
                q,
                options_by_qid.get(q["id"], []),
                patterns_by_qid.get(q["id"], []),
                paper_year,
            )
        )
        if projected_only:
            shaped[-1]["bank_row"] = bank_by_pyq[q["id"]]
    out["questions"] = shaped
    out["adaptive_summary"] = {
        "missed_before": len([q for q in pick if q["id"] in missed_qids]),
        "recently_correct": len([q for q in pick if q["id"] in recent_correct_qids]),
        "fresh": len(
            [q for q in pick if q["id"] not in missed_qids and q["id"] not in recent_correct_qids]
        ),
    }
    return out


TRAP_DRILL_PRACTICE_MODE = "trap_drill"
TRAP_DRILL_PRESENTATION_MODE = "practise"


def _bank_insights(
    insights: list[dict[str, Any]],
    snap: dict[str, Any],
    index_by_pyq_option_id: Callable[[], dict[str, int]],
) -> list[dict[str, Any]]:
    """Re-key per-option insights from ``pyq_options.id`` to the frozen bank
    option ids the learner sees. By identity (``pyq_option_id``, migration 307)
    first; else by the projection's option_index derivation. An insight that
    resolves to no frozen option is dropped, never shown against the wrong
    option."""
    options = [o for o in (snap.get("options") or []) if isinstance(o, dict)]
    by_pyq = {str(o["pyq_option_id"]): o["id"] for o in options if o.get("pyq_option_id") and o.get("id")}
    by_index = {o.get("option_index"): o["id"] for o in options if o.get("id") and o.get("option_index") is not None}
    out: list[dict[str, Any]] = []
    for ins in insights or []:
        src = str(ins.get("option_id") or "")
        bank_option_id = by_pyq.get(src)
        if bank_option_id is None:
            bank_option_id = by_index.get(index_by_pyq_option_id().get(src))
        if bank_option_id is None:
            continue
        out.append({"option_id": bank_option_id, "pattern_type": ins.get("pattern_type"), "note": ins.get("note")})
    return out


def trap_drill_blueprint_id(user_id: str, exam_id: str, topic_id: str | None, size: int, seed: int) -> str:
    """Deterministic blueprint id: a retry or deep-link with the same seed
    reuses the in-progress attempt (``start_attempt_from_blueprint``); once
    that attempt is submitted the same id starts a fresh one."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"trap_drill:{user_id}:{exam_id}:{topic_id or ''}:{size}:{seed}"))


def start_trap_drill_practice(
    sb: Any,
    *,
    user_id: str,
    exam_id: str,
    topic_id: str | None = None,
    size: int = 5,
    seed: int | None = None,
) -> dict[str, Any]:
    """TRAP-1: run the drill's own selection over projected questions and start
    it as an ``interactive_practice`` attempt in ``practise`` presentation.

    The template freezes ``trap_drill: true`` plus the drill's seed and topic
    scope; each question snapshot freezes its ``trap_insights`` (re-keyed to
    bank option ids) PRIVATELY — ``get_attempt`` never returns them, the check
    and review blocks do. Returns ``{outcome: 'empty_pool'}`` when no projected
    question qualifies."""
    from app.study_os.pyq_explanations import _option_index_by_pyq_option_id
    from app.study_os.pyq_practice import start_practice_from_rows

    drill = build_trap_drill(
        sb, exam_id, topic_id=topic_id, size=size, seed=seed,
        user_id=user_id, projected_only=True,
    )
    summary = {
        "drill_seed": drill.get("drill_seed"),
        "total_pool_size": drill.get("total_pool_size", 0),
        "trap_annotated_pool_size": drill.get("trap_annotated_pool_size", 0),
        "adaptive_summary": drill.get("adaptive_summary"),
    }
    picks = drill.get("questions") or []
    if not picks:
        return {"outcome": "empty_pool", "question_count": 0, **summary}

    insights_by_bank_id = {str(q["bank_row"]["id"]): q.get("trap_insights") or [] for q in picks}
    pyq_ids = [q["id"] for q in picks]
    fallback: dict[str, dict[str, int]] = {}

    def index_lookup() -> dict[str, int]:
        if "v" not in fallback:
            fallback["v"] = _option_index_by_pyq_option_id(sb, pyq_ids)
        return fallback["v"]

    def finalize(template: dict[str, Any], response_rows: list[dict[str, Any]]) -> None:
        template["trap_drill"] = True
        template["trap_drill_seed"] = drill.get("drill_seed")
        template["trap_drill_topic_id"] = topic_id
        for rr in response_rows:
            snap = rr["question_snapshot"]
            snap["trap_insights"] = _bank_insights(
                insights_by_bank_id.get(str(rr["question_id"])) or [], snap, index_lookup
            )

    started = start_practice_from_rows(
        sb,
        user_id=user_id,
        rows=[q["bank_row"] for q in picks],
        exam_id=exam_id,
        practice_mode=TRAP_DRILL_PRACTICE_MODE,
        target_id=topic_id or exam_id,
        presentation_mode=TRAP_DRILL_PRESENTATION_MODE,
        blueprint_id=trap_drill_blueprint_id(user_id, exam_id, topic_id, size, int(drill["drill_seed"])),
        finalize=finalize,
    )
    return {**started, **summary}


def record_checked_answer(
    sb: Any,
    *,
    user_id: str,
    attempt_id: str,
    template: dict[str, Any],
    row: dict[str, Any],
    snap: dict[str, Any],
    is_correct: bool | None,
) -> bool:
    """TRAP-1 (TRAP-c): on a check of a ``trap_drill`` attempt, write the
    question's ``user_trap_drill_attempts`` row with the SERVER's verdict.

    ``drill_seed`` carries the practice ``attempt_id`` — the drill session key
    the shadow and persona signals group by — so no migration is needed.
    Idempotent: a row for (user, PYQ, attempt) already present writes nothing.
    An answer IPL-6 marks ``assisted`` (a hint before the check) writes nothing:
    ``attempt_evidence.mastery_counted_responses`` leaves it out, as it does for
    mock evidence. Returns whether a row was written. The shadow runs behind
    its own flag."""
    exam_id = template.get("exam_id")
    pyq_id = snap.get("pyq_question_id")
    if not user_id or not exam_id or not pyq_id or not isinstance(is_correct, bool):
        return False
    # IPL-6 overlap: an answer given after a hint (``assisted``, IPL-g) is not
    # mastery evidence (IPL-f). This table feeds the trap mastery shadow, so
    # the same rule the mock evidence builders apply decides here: an
    # excluded row writes no drill row and runs no shadow.
    from app.study_os.attempt_evidence import mastery_counted_responses

    if not mastery_counted_responses({"template_snapshot": template}, [row]):
        return False
    existing = (
        sb.table("user_trap_drill_attempts")
        .select("id")
        .eq("user_id", user_id)
        .eq("question_id", pyq_id)
        .eq("drill_seed", str(attempt_id))
        .limit(1)
        .execute()
        .data
    ) or []
    if existing:
        return False
    selected = row.get("selected_option_id")
    option = next(
        (o for o in (snap.get("options") or []) if isinstance(o, dict) and o.get("id") == selected),
        None,
    )
    sb.table("user_trap_drill_attempts").insert(
        {
            "user_id": user_id,
            "exam_id": exam_id,
            "topic_id": template.get("trap_drill_topic_id") or None,
            "question_id": pyq_id,
            "option_id": (option or {}).get("pyq_option_id"),
            "is_correct": is_correct,
            "drill_seed": str(attempt_id),
        }
    ).execute()

    from app.study_os import trap_drill_shadow

    if trap_drill_shadow.is_enabled():
        try:
            trap_drill_shadow.record_trap_drill_shadow(
                sb, user_id=user_id, exam_id=exam_id, drill_seed=str(attempt_id)
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("trap_drill shadow record failed: %s", exc)
    return True


def drill_streak(sb: Any, *, user_id: str, exam_id: str | None = None) -> dict[str, Any]:
    """Compute the user's drill streak from ``user_trap_drill_attempts``.

    A "streak day" is any calendar day (UTC) on which the user logged
    at least one drill attempt. ``current_streak_days`` counts back
    from today, breaking on the first gap. ``longest_streak_days``
    walks the entire history. ``drills_this_week`` is a 7-day rolling
    count of distinct attempt-days, not attempts — keeps it from
    inflating off long drills.
    """
    if not user_id:
        return {
            "current_streak_days": 0,
            "longest_streak_days": 0,
            "drills_this_week": 0,
            "total_attempts": 0,
            "last_attempt_at": None,
        }
    q = (
        sb.table("user_trap_drill_attempts")
        .select("attempted_at, exam_id")
        .eq("user_id", user_id)
    )
    if exam_id:
        q = q.eq("exam_id", exam_id)
    rows = _safe(
        lambda: q.order("attempted_at", desc=True).limit(20000).execute().data,
        default=[],
    ) or []
    if not rows:
        return {
            "current_streak_days": 0,
            "longest_streak_days": 0,
            "drills_this_week": 0,
            "total_attempts": 0,
            "last_attempt_at": None,
        }
    # Distinct UTC dates the user logged something on.
    days: set[str] = set()
    last_attempt_at = rows[0].get("attempted_at")
    for r in rows:
        ts = r.get("attempted_at")
        if not ts:
            continue
        # ISO timestamp slice → 'YYYY-MM-DD'.
        days.add(ts[:10])
    today = datetime.now(timezone.utc).date()
    seven_days_ago = today - timedelta(days=6)
    drills_this_week = sum(
        1
        for d in days
        if seven_days_ago.isoformat() <= d <= today.isoformat()
    )
    # Current streak: walk back from today (or yesterday if no attempt
    # today) until we hit a missing day.
    current_streak = 0
    cursor = today
    if cursor.isoformat() not in days:
        cursor = cursor - timedelta(days=1)
    while cursor.isoformat() in days:
        current_streak += 1
        cursor = cursor - timedelta(days=1)
    # Longest streak: walk sorted days, count consecutive runs.
    sorted_days = sorted(days)
    longest = 0
    run = 0
    prev: datetime | None = None
    for d in sorted_days:
        dt = datetime.fromisoformat(d).date()
        if prev is not None and (dt - prev).days == 1:
            run += 1
        else:
            run = 1
        if run > longest:
            longest = run
        prev = dt
    return {
        "current_streak_days": current_streak,
        "longest_streak_days": longest,
        "drills_this_week": drills_this_week,
        "total_attempts": len(rows),
        "last_attempt_at": last_attempt_at,
    }
