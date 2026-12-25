"""JOURNEY-1 — "My preparation": the big picture across every tracked exam.

Read-only and derived at read time; nothing here writes and no state is
stored. It composes what already exists rather than rebuilding it:

    syllabus     ``roadmap`` (universe, states, pct_covered / pct_mastered)
    exam date    ``learner_target.resolve`` (official, learner's own or estimate)
    verdict      ``cutoff_compare.verdict`` (CUT-1)
    trend        ``mock_trend_mode.trend_items`` (TREND-1)
    phases       ``plan_timeline._build_phase_bands`` (the planner's bands)
    readiness    ``exam_availability.build_availability`` (GATE-1)
    overlap      ``shared_core`` (regulatory) + a generic topic overlap

FORMULAS (locked, JOURNEY-1)
    Pace         pct_time = days(start → today) / days(start → exam day) × 100,
                 start = the active plan's start date when the plan is for this
                 exam, else the learner's first dated activity on the exam.
                 diff = pct_covered − pct_time. Ahead: diff > +5. Behind:
                 diff < −5. On pace otherwise (±5 inclusive).
    Projection   rate = units first studied in the last 28 days / 4 (per week).
                 finish = today + ceil(remaining units / rate × 7) days.
                 "Not enough data yet" with under 14 days since the first
                 activity, or a zero rate. A finish after the target date, or
                 more than 24 months away, is ``too_slow``: no date is given,
                 only the units a week needed to finish by the target
                 (JOURNEY-2, D4). Units are the roadmap's countable
                 units (``roadmap.macro_units``).
    Revision     A topic's revision count = the number of practice / revision
                 days after its first-study day, each at least
                 ``REVISION_GAP_DAYS`` after the previously counted day (the
                 first-study day is day zero and is never a revision).
                 Sources: completed ``revision_items``, ``user_topic_mastery_audit``
                 rows (topic practice and mock answers) and completed
                 ``study_tasks``. Topics are the roadmap's macro topics; an event
                 on a descendant counts for its macro.
                 Subject round = min(count over its studied topics) + 1
                 (round 1 = "First reading"). Exam round = min over subjects.

Days are India days (Asia/Kolkata).

FAILURE
    Every section fails soft: a failed read gives ``{"available": False}`` for
    that section only and the rest still renders.
"""
from __future__ import annotations

import logging
import math
import threading
from datetime import date, datetime, timedelta, timezone
from typing import Any, Callable, Iterable, Mapping
from zoneinfo import ZoneInfo

from cachetools import TTLCache

from app.study_os import cutoff_compare, exam_availability, learner_target, roadmap, shared_core
from app.study_os import roadmap_thresholds as T
from app.study_os.mock_trend_mode import MODE_FULL, trend_items
from app.study_os.plan_timeline import _build_phase_bands

logger = logging.getLogger("career_copilot.study_os.journey")

IST = ZoneInfo("Asia/Kolkata")

PACE_BAND_POINTS = 5.0
PROJECTION_WINDOW_DAYS = 28
MIN_ACTIVITY_DAYS = 14
PROJECTION_MAX_YEARS = 2
NEGLECTED_AFTER_DAYS = 21
CLASH_WITHIN_DAYS = 21
MOCK_GAP_DAYS = 14
MAX_ACTIONS = 3
SHARED_TOPIC_NAMES = 12
# study_tasks statuses that are still to do (api/canonical.py TASK_STATES).
OPEN_TASK_STATES = ("planned", "in_progress", "rescheduled", "carried_forward")

AHEAD = "ahead"
ON_PACE = "on_pace"
BEHIND = "behind"
PACE_LABELS = {AHEAD: "Ahead", ON_PACE: "On pace", BEHIND: "Behind"}

CACHE_TTL_SECONDS = 300
_cache: TTLCache = TTLCache(maxsize=2048, ttl=CACHE_TTL_SECONDS)
_cache_lock = threading.Lock()

UNAVAILABLE: dict[str, Any] = {"available": False}


def clear_cache() -> None:
    with _cache_lock:
        _cache.clear()


def clear_user_cache(user_id: str) -> None:
    with _cache_lock:
        for key in [k for k in _cache if k[0] == str(user_id)]:
            _cache.pop(key, None)


# ─── pure helpers ───────────────────────────────────────────────────────────


def india_day(value: Any) -> date | None:
    """The India calendar day of a timestamp (or a plain date string)."""
    if isinstance(value, datetime):
        ts = value if value.tzinfo else value.replace(tzinfo=timezone.utc)
        return ts.astimezone(IST).date()
    if isinstance(value, date):
        return value
    if not value:
        return None
    text = str(value)
    if len(text) == 10:
        try:
            return date.fromisoformat(text)
        except ValueError:
            return None
    ts = roadmap._parse_ts(text)
    return ts.astimezone(IST).date() if ts else None


def pace_label(pct_covered: float, pct_time: float) -> str:
    diff = pct_covered - pct_time
    if diff > PACE_BAND_POINTS:
        return AHEAD
    if diff < -PACE_BAND_POINTS:
        return BEHIND
    return ON_PACE


def time_used_pct(start: date, exam_day: date, today: date) -> float | None:
    total = (exam_day - start).days
    if total <= 0:
        return None
    used = min(max((today - start).days, 0), total)
    return round(100.0 * used / total, 1)


def project_finish(
    *,
    first_study_days: Iterable[date],
    total_units: int,
    covered_units: int,
    first_activity: date | None,
    today: date,
    exam_day: date | None,
) -> dict[str, Any]:
    """Projected syllabus finish at the last 28 days' pace. A finish after the
    target or beyond PROJECTION_MAX_YEARS is never given as a date."""
    empty = {"finish_date": None, "after_exam": False, "per_week": None, "needed_per_week": None}
    remaining = max(total_units - covered_units, 0)
    if total_units and remaining == 0:
        return {"status": "done", **empty}
    since = today - timedelta(days=PROJECTION_WINDOW_DAYS)
    recent = sum(1 for d in first_study_days if since < d <= today)
    per_week = recent / (PROJECTION_WINDOW_DAYS / 7)
    if first_activity is None or (today - first_activity).days < MIN_ACTIVITY_DAYS or per_week <= 0:
        return {"status": "not_enough_data", **empty}
    finish = today + timedelta(days=math.ceil(remaining / per_week * 7))
    after_exam = bool(exam_day and finish > exam_day)
    too_slow = after_exam or finish > learner_target.add_years(today, PROJECTION_MAX_YEARS)
    needed = None
    if after_exam:
        # Under a week to go, the whole remainder is this week's.
        needed = math.ceil(remaining / max((exam_day - today).days / 7, 1))
    return {
        "status": "too_slow" if too_slow else "projected",
        "finish_date": None if too_slow else finish.isoformat(),
        "after_exam": after_exam,
        "per_week": round(per_week, 1),
        "needed_per_week": needed,
    }


def revision_count(first_studied: date | None, event_days: Iterable[date]) -> int:
    """Revision days after ``first_studied``, each ≥ REVISION_GAP_DAYS after the
    previously counted day. Anything on or before the first-study day is not a
    revision."""
    if first_studied is None:
        return 0
    count = 0
    anchor = first_studied
    for day in sorted({d for d in event_days if d and d > first_studied}):
        if (day - anchor).days >= T.REVISION_GAP_DAYS:
            count += 1
            anchor = day
    return count


def subject_round(counts: Iterable[int]) -> int | None:
    """Round N when every studied topic has a revision count ≥ N−1. ``None``
    when nothing in the subject is studied yet."""
    counts = list(counts)
    return min(counts) + 1 if counts else None


def exam_round(rounds: Iterable[int | None]) -> int | None:
    """Minimum over subjects; a subject not started yet holds the exam at
    round 1. ``None`` when no subject has anything studied."""
    rounds = list(rounds)
    if not any(r is not None for r in rounds):
        return None
    return min(r if r is not None else 1 for r in rounds)


def round_label(n: int | None) -> str:
    if n is None:
        return "Not started"
    return "First reading" if n <= 1 else f"Revision round {n - 1}"


def clashes(cards: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Pairs of tracked exams whose dates fall within CLASH_WITHIN_DAYS. An
    estimated date is only good to the month, so it never makes a clash."""
    dated = [
        (c, date.fromisoformat(c["exam_date"])) for c in cards
        if c.get("exam_date") and c.get("date_source") != learner_target.ESTIMATE
    ]
    out = []
    for i, (a, da) in enumerate(dated):
        for b, db in dated[i + 1:]:
            gap = abs((da - db).days)
            if gap <= CLASH_WITHIN_DAYS:
                out.append({"exams": [a["name"], b["name"]], "slugs": [a["slug"], b["slug"]], "days_apart": gap})
    return out


def shared_groups(
    topics_by_exam: Mapping[str, Iterable[str]],
    *,
    exam_names: Mapping[str, str],
    states: Mapping[str, str],
    names: Mapping[str, str],
) -> list[dict[str, Any]]:
    """Topics in ≥2 exams' syllabus, grouped by the set of exams they count
    for, with a covered / mastered roll-up. ``states`` is topic_id → roadmap
    state; mastery is shared across exams exactly as the roadmap reads it."""
    part = shared_core.partition_topics(topics_by_exam)
    shared = set(part["shared_core"])
    sets = {str(e): {str(t) for t in ts if t} for e, ts in topics_by_exam.items()}
    grouped: dict[tuple[str, ...], list[str]] = {}
    for tid in sorted(shared):
        key = tuple(sorted(e for e, ts in sets.items() if tid in ts))
        grouped.setdefault(key, []).append(tid)
    out = []
    for key, tids in grouped.items():
        mastered = sum(1 for t in tids if states.get(t) == roadmap.STATE_MASTERED)
        covered = sum(1 for t in tids if states.get(t) in (roadmap.STATE_MASTERED, roadmap.STATE_STUDIED))
        labelled = sorted((names.get(t) or "" for t in tids if names.get(t)), key=str.casefold)
        out.append({
            "exam_ids": list(key),
            "exams": [exam_names.get(e) or "" for e in key],
            "topic_count": len(tids),
            "covered": covered,
            "mastered": mastered,
            "pct_covered": roadmap._pct(covered, len(tids)),
            "pct_mastered": roadmap._pct(mastered, len(tids)),
            "topics": labelled[:SHARED_TOPIC_NAMES],
        })
    out.sort(key=lambda g: (-g["topic_count"], g["exams"]))
    return out


def next_actions(
    *,
    due_revisions: int,
    subjects: list[dict[str, Any]],
    weak_topics: list[dict[str, Any]],
    next_task: dict[str, Any] | None,
    days_since_mock: int | None,
) -> list[dict[str, Any]]:
    """Up to three actions, in the locked priority order."""
    out: list[dict[str, Any]] = []
    if due_revisions > 0:
        out.append({"kind": "due_revision", "count": due_revisions})
    neglected = sorted(
        (s for s in subjects if s.get("neglected")),
        key=lambda s: -(s.get("days_since_touched") or 10**6),
    )
    if neglected:
        s = neglected[0]
        out.append({
            "kind": "neglected_subject", "name": s["name"], "group_key": s["group_key"],
            "days": s.get("days_since_touched"), "started": s.get("round") is not None,
        })
    if weak_topics:
        w = weak_topics[0]
        out.append({"kind": "weak_topics", "count": len(weak_topics), "topic_id": w["topic_id"], "name": w["name"]})
    if next_task:
        out.append({"kind": "next_topic", "topic_id": next_task["topic_id"], "name": next_task["name"]})
    if days_since_mock is None or days_since_mock >= MOCK_GAP_DAYS:
        out.append({"kind": "take_mock", "days": days_since_mock})
    return out[:MAX_ACTIONS]


# ─── derivation over one exam's roadmap ─────────────────────────────────────


def _walk(node: dict[str, Any]) -> Iterable[dict[str, Any]]:
    stack = [node]
    while stack:
        cur = stack.pop()
        yield cur
        stack.extend(cur.get("children") or [])


def topic_events(
    inputs: roadmap.RoadmapInputs, revision_rows: Iterable[dict[str, Any]]
) -> tuple[dict[str, set[date]], dict[str, date]]:
    """``(practice_days, first_seen)`` per topic id.

    ``practice_days`` holds the days that can count as a revision (audit rows,
    completed tasks, completed revision items). ``first_seen`` is the earliest
    dated study signal of any kind, self-marks included.
    """
    days: dict[str, set[date]] = {}
    first: dict[str, date] = {}

    def add(tid: Any, raw: Any, *, practice: bool) -> None:
        day = india_day(raw)
        if not tid or day is None:
            return
        tid = str(tid)
        if practice:
            days.setdefault(tid, set()).add(day)
        if tid not in first or day < first[tid]:
            first[tid] = day

    for r in inputs.audit_rows:
        add(r.get("topic_id"), r.get("at"), practice=True)
    for r in inputs.task_rows:
        add(r.get("topic_id"), r.get("completed_at"), practice=True)
    for r in revision_rows:
        add(r.get("topic_id"), r.get("completed_at"), practice=True)
    for tid, marked_at in inputs.self_marked_at.items():
        add(tid, marked_at, practice=False)
    return days, first


def subject_rows(
    groups: list[dict[str, Any]],
    days: Mapping[str, set[date]],
    first: Mapping[str, date],
    *,
    today: date,
    first_activity: date | None,
) -> list[dict[str, Any]]:
    """One row per roadmap group (paper or subject)."""
    rows = []
    for g in groups:
        counts: list[int] = []
        last: date | None = None
        for macro in g["macros"]:
            ids = [n["topic_id"] for n in _walk(macro)]
            macro_days = set().union(*(days.get(i, set()) for i in ids)) if ids else set()
            firsts = [first[i] for i in ids if i in first]
            if macro_days:
                newest = max(macro_days)
                last = newest if last is None or newest > last else last
            if firsts:
                newest = max(firsts)
                last = newest if last is None or newest > last else last
            if macro["state"] != roadmap.STATE_NOT_STARTED:
                counts.append(revision_count(min(firsts) if firsts else None, macro_days))
        since = (today - last).days if last else None
        if last is not None:
            neglected = since >= NEGLECTED_AFTER_DAYS
        else:
            neglected = bool(first_activity and (today - first_activity).days >= NEGLECTED_AFTER_DAYS)
        rnd = subject_round(counts)
        rollup = g["rollup"]
        rows.append({
            "group_key": g["group_key"],
            "subject_id": g.get("subject_id"),
            "name": g["name"],
            "pct_covered": rollup["pct_covered"],
            "pct_mastered": rollup["pct_mastered"],
            "weak_count": rollup["weak_count"],
            "round": rnd,
            "round_label": round_label(rnd),
            "last_touched": last.isoformat() if last else None,
            "days_since_touched": since,
            "neglected": neglected,
        })
    return rows


def unit_first_days(
    groups: list[dict[str, Any]], first: Mapping[str, date]
) -> tuple[list[date], int, int]:
    """``(first-study day of each studied unit that has one, covered, total)``
    over the roadmap's countable units, each macro counted once."""
    seen: set[str] = set()
    dated: list[date] = []
    covered = total = 0
    for g in groups:
        for macro in g["macros"]:
            if macro["topic_id"] in seen:
                continue
            seen.add(macro["topic_id"])
            c, t = roadmap.macro_units(macro)
            covered += c
            total += t
            macro_first = min(
                (first[n["topic_id"]] for n in _walk(macro) if n["topic_id"] in first), default=None
            )
            if not macro["children"]:
                if macro["state"] != roadmap.STATE_NOT_STARTED and macro_first:
                    dated.append(macro_first)
                continue
            for node in _walk(macro):
                if node is macro or node.get("children") or not node.get("studied"):
                    continue
                day = first.get(node["topic_id"]) or macro_first
                if day:
                    dated.append(day)
    return dated, covered, total


def _states_and_names(groups: list[dict[str, Any]]) -> tuple[dict[str, str], dict[str, str]]:
    states: dict[str, str] = {}
    names: dict[str, str] = {}
    for g in groups:
        for macro in g["macros"]:
            for node in _walk(macro):
                states.setdefault(node["topic_id"], node["state"])
                names.setdefault(node["topic_id"], node.get("name") or "")
    return states, names


# ─── reads ──────────────────────────────────────────────────────────────────


def _rows(call: Callable[[], Any]) -> list[dict[str, Any]]:
    """Rows of one read. Raises on failure so the section fails soft."""
    return list(call().data or [])


def tracked_exams(sb: Any, user_id: str) -> list[dict[str, Any]]:
    """The tracked exams, primary first — the ``/tracked-exams`` ordering."""
    prefs = _rows(lambda: sb.table("aspirant_preferences").select("target_exams")
                  .eq("user_id", user_id).limit(1).execute())
    slugs = [str(s) for s in ((prefs[0].get("target_exams") if prefs else None) or []) if s]
    profile = _rows(lambda: sb.table("profiles").select("target_exam").eq("id", user_id).limit(1).execute())
    primary_id = (profile[0].get("target_exam") if profile else None) or None
    found: dict[str, dict[str, Any]] = {}
    if slugs:
        for r in _rows(lambda: sb.table("exams").select("id,slug,name,is_active").in_("slug", slugs).execute()):
            if r.get("slug"):
                found[r["slug"]] = r
    primary = None
    if primary_id:
        rows = _rows(lambda: sb.table("exams").select("id,slug,name,is_active")
                     .eq("id", primary_id).limit(1).execute())
        primary = rows[0] if rows else None
        if primary and primary.get("slug"):
            found.setdefault(primary["slug"], primary)
    ordered = [primary["slug"]] if primary and primary.get("slug") else []
    ordered += [s for s in slugs if s in found and s not in ordered]
    return [
        {**found[s], "is_primary": bool(primary_id) and str(found[s].get("id")) == str(primary_id)}
        for s in ordered
    ]


def _active_plan(sb: Any, user_id: str) -> dict[str, Any] | None:
    rows = _rows(lambda: sb.table("study_plans").select("id, exam_id, start_date, end_date, created_at")
                 .eq("user_id", user_id).eq("status", "active")
                 .order("created_at", desc=True).limit(1).execute())
    return rows[0] if rows else None


def _mock_rows(sb: Any, user_id: str) -> list[dict[str, Any]]:
    return _rows(lambda: sb.table("mock_attempts")
                 .select("id, submitted_at, score_percentage, total_correct, total_wrong, template_snapshot")
                 .eq("user_id", user_id).eq("status", "submitted")
                 .order("submitted_at", desc=False).limit(100).execute())


def _revision_rows(sb: Any, user_id: str) -> list[dict[str, Any]]:
    return _rows(lambda: sb.table("revision_items")
                 .select("id, topic_id, status, scheduled_for, completed_at")
                 .eq("user_id", user_id).in_("status", ["scheduled", "completed"])
                 .order("id").limit(5000).execute())


def _pending_tasks(sb: Any, user_id: str) -> list[dict[str, Any]]:
    return _rows(lambda: sb.table("study_tasks")
                 .select("id, topic_id, title, status, scheduled_date")
                 .eq("user_id", user_id).in_("status", list(OPEN_TASK_STATES))
                 .order("scheduled_date", desc=False).limit(200).execute())


def _locked_topics(sb: Any, exam_id: str) -> set[str]:
    rows = _rows(lambda: sb.table("exam_topic_coverage").select("topic_id")
                 .eq("exam_id", exam_id).eq("reviewer_status", "locked").limit(5000).execute())
    return {str(r["topic_id"]) for r in rows if r.get("topic_id")}


def _exam_roadmap(sb: Any, user_id: str, exam_id: str, now: datetime) -> dict[str, Any]:
    inputs = roadmap.load_roadmap_inputs(sb, user_id, exam_id)
    groups = roadmap.derive_roadmap(inputs, now=now)
    return {"inputs": inputs, "groups": groups, "rollup": roadmap.exam_rollup(groups)}


def _soft(label: str, fn: Callable[[], Any]) -> Any:
    """Run one section; a failure is that section's ``available: False``."""
    try:
        return fn()
    except Exception:  # noqa: BLE001 — each section fails soft by contract.
        logger.exception("journey section failed: %s", label)
        return dict(UNAVAILABLE)


# ─── sections ───────────────────────────────────────────────────────────────


def _card(
    sb: Any, user_id: str, exam: dict[str, Any], *, today: date, now: datetime,
    roadmaps: dict[str, dict[str, Any]],
    locked_counts: Callable[..., Any], is_planner_ready: Callable[..., Any],
) -> dict[str, Any]:
    exam_id = str(exam["id"])
    card: dict[str, Any] = {
        "exam_id": exam_id, "slug": exam.get("slug"), "name": exam.get("name"),
        "is_primary": bool(exam.get("is_primary")),
        "planner_ready": False, "has_pyqs": False, "has_mocks": False,
        "exam_date": None, "days_left": None, "date_source": None, "learner_date": None,
        "pct_covered": None, "pct_mastered": None, "verdict": None,
    }
    avail = exam_availability.build_availability(
        sb, exam.get("slug") or "", locked_counts=locked_counts, is_planner_ready=is_planner_ready
    )
    card.update({k: bool(avail.get(k)) for k in ("planner_ready", "has_pyqs", "has_mocks")})
    target = None
    try:
        target = learner_target.resolve(sb, user_id, exam_id, today=today)
        card.update({
            "exam_date": target["date"].isoformat() if target["date"] else None,
            "days_left": target["days_left"],
            "date_source": target["date_source"],
            "learner_date": target["learner_date"].isoformat() if target["learner_date"] else None,
        })
    except Exception:  # noqa: BLE001
        logger.exception("journey exam date failed for %s", exam_id)
    if card["planner_ready"]:
        try:
            roadmaps[exam_id] = _exam_roadmap(sb, user_id, exam_id, now)
            card["pct_covered"] = roadmaps[exam_id]["rollup"]["pct_covered"]
            card["pct_mastered"] = roadmaps[exam_id]["rollup"]["pct_mastered"]
        except Exception:  # noqa: BLE001
            logger.exception("journey roadmap failed for %s", exam_id)
    try:
        v = cutoff_compare.verdict(sb, user_id, today=today, exam=exam, target=target)
        card["verdict"] = {"status": v["status"], "label": v["label"]}
        card["_verdict"] = v
    except Exception:  # noqa: BLE001
        logger.exception("journey verdict failed for %s", exam_id)
    return card


def _shared_section(
    sb: Any, user_id: str, cards: list[dict[str, Any]], roadmaps: dict[str, dict[str, Any]]
) -> dict[str, Any]:
    ready = [c for c in cards if c["planner_ready"]]
    if len(ready) < 2:
        return {"available": True, "groups": []}
    topics_by_exam = {c["exam_id"]: _locked_topics(sb, c["exam_id"]) for c in ready}
    # Regulatory exams keep shared_core's own rule: common (stream-less)
    # coverage only. Its fail-closed mastery rule for plan allocation is not
    # used or changed here.
    reg = shared_core.summarize_regulatory_overlap(sb, user_id)
    if reg.get("status") == "unavailable":
        raise RuntimeError(f"shared_core unavailable: {reg.get('reason')}")
    if reg.get("status") == "ok":
        core = set(reg["shared_core"])
        for e in reg["exams"]:
            eid = str(e["id"])
            if eid in topics_by_exam:
                topics_by_exam[eid] = core.intersection(topics_by_exam[eid]) | {
                    str(t) for t in reg["delta_by_exam"].get(e["id"], [])
                }
    states: dict[str, str] = {}
    names: dict[str, str] = {}
    for c in ready:
        rm = roadmaps.get(c["exam_id"])
        if rm is None:
            raise RuntimeError("roadmap unavailable for a tracked exam")
        s, n = _states_and_names(rm["groups"])
        for tid, state in s.items():
            # Mastery is one skill across exams: keep the strongest reading.
            if state == roadmap.STATE_MASTERED or tid not in states:
                states[tid] = state
        names.update({k: v for k, v in n.items() if v})
    groups = shared_groups(
        topics_by_exam, exam_names={c["exam_id"]: c["name"] for c in ready}, states=states, names=names
    )
    return {"available": True, "groups": groups}


def _focus_detail(
    sb: Any, user_id: str, card: dict[str, Any], rm: dict[str, Any] | None, *, today: date
) -> dict[str, Any]:
    exam_id = card["exam_id"]
    exam_day = date.fromisoformat(card["exam_date"]) if card.get("exam_date") else None
    detail: dict[str, Any] = {
        "exam_id": exam_id, "slug": card["slug"], "name": card["name"],
        "target": {k: card.get(k) for k in ("exam_date", "days_left", "date_source", "learner_date")},
    }

    shared: dict[str, Any] = {}

    def ctx() -> dict[str, Any]:
        """Reads every section needs, loaded once; a failure fails them all."""
        if not shared:
            if rm is None:
                raise RuntimeError("no roadmap for the focused exam")
            revisions = _revision_rows(sb, user_id)
            days, first = topic_events(rm["inputs"], [r for r in revisions if r.get("status") == "completed"])
            universe = set(rm["inputs"].nodes)
            in_exam = [d for t, d in first.items() if t in universe]
            first_activity = min(in_exam) if in_exam else None
            plan = _active_plan(sb, user_id)
            plan_for_exam = plan if plan and str(plan.get("exam_id")) == exam_id else None
            start = india_day((plan_for_exam or {}).get("start_date")) or first_activity
            shared.update(
                revisions=revisions, days=days, first=first, first_activity=first_activity,
                plan=plan_for_exam, start=start,
                subjects=subject_rows(rm["groups"], days, first, today=today, first_activity=first_activity),
            )
        return shared

    def pace() -> dict[str, Any]:
        c = ctx()
        dated, covered, total = unit_first_days(rm["groups"], c["first"])
        out: dict[str, Any] = {
            "available": True,
            "date_source": card.get("date_source"),
            "pct_covered": rm["rollup"]["pct_covered"],
            "pct_time": None, "status": None, "label": None,
            "projection": project_finish(
                first_study_days=dated, total_units=total, covered_units=covered,
                first_activity=c["first_activity"], today=today, exam_day=exam_day,
            ),
        }
        if exam_day and c["start"]:
            used = time_used_pct(c["start"], exam_day, today)
            if used is not None:
                status = pace_label(out["pct_covered"], used)
                out.update(pct_time=used, status=status, label=PACE_LABELS[status])
        return out

    def subjects() -> dict[str, Any]:
        return {"available": True, "items": ctx()["subjects"]}

    def mocks() -> list[dict[str, Any]]:
        if "mocks" not in shared:
            shared["mocks"] = _mock_rows(sb, user_id)
        return shared["mocks"]

    def timeline() -> dict[str, Any]:
        c = ctx()
        rnd = exam_round(s["round"] for s in c["subjects"])
        exam_mocks = [
            m for m in mocks() if str((m.get("template_snapshot") or {}).get("exam_id")) == exam_id
        ]
        phases = []
        if c["plan"] and c["start"] and exam_day:
            for band in _build_phase_bands(c["start"], exam_day):
                phases.append({
                    "name": band["name"], "start": band["start"], "end": band["end"],
                    "current": band["start"] <= today.isoformat() < band["end"],
                })
        return {
            "available": True,
            "start": c["start"].isoformat() if c["start"] else None,
            "today": today.isoformat(),
            "exam_date": card.get("exam_date"),
            "date_source": card.get("date_source"),
            "phases": phases,
            "milestones": {
                "mocks_taken": len(exam_mocks),
                "revision_rounds_completed": max((rnd or 1) - 1, 0),
                "round_label": round_label(rnd),
            },
        }

    def verdict() -> dict[str, Any]:
        if "_verdict" not in card:
            raise RuntimeError("verdict unavailable")
        return {"available": True, **card["_verdict"]}

    def trend() -> dict[str, Any]:
        return {"available": True, "mode": MODE_FULL, "items": trend_items(mocks(), MODE_FULL)}

    def actions() -> dict[str, Any]:
        c = ctx()
        due = sum(
            1 for r in c["revisions"]
            if r.get("status") == "scheduled" and (india_day(r.get("scheduled_for")) or today) <= today
        )
        weak = sorted(
            (
                {"topic_id": m["topic_id"], "name": m["name"], "score": m["score"]}
                for g in rm["groups"] for m in g["macros"] if m["weak"]
            ),
            key=lambda w: (w["score"] if w["score"] is not None else 0.0, w["name"] or ""),
        )
        weak = list({w["topic_id"]: w for w in weak}.values())
        states, names = _states_and_names(rm["groups"])
        next_task = None
        if c["plan"]:
            for t in _pending_tasks(sb, user_id):
                tid = str(t.get("topic_id") or "")
                if tid in states and states[tid] == roadmap.STATE_NOT_STARTED:
                    next_task = {"topic_id": tid, "name": names.get(tid) or t.get("title")}
                    break
        mock_days = [d for d in (india_day(m.get("submitted_at")) for m in mocks()) if d]
        since_mock = (today - max(mock_days)).days if mock_days else None
        return {
            "available": True,
            "items": next_actions(
                due_revisions=due, subjects=c["subjects"], weak_topics=weak,
                next_task=next_task, days_since_mock=since_mock,
            ),
        }

    if not card["planner_ready"]:
        # GATE-1: a card, never an error. The syllabus sections have nothing
        # to show yet; the verdict and trend still can.
        detail.update(planner_ready=False)
        for name in ("pace", "timeline", "subjects", "actions"):
            detail[name] = {"available": False, "reason": "syllabus_coming_soon"}
    else:
        detail.update(planner_ready=True)
        detail["pace"] = _soft("pace", pace)
        detail["timeline"] = _soft("timeline", timeline)
        detail["subjects"] = _soft("subjects", subjects)
        detail["actions"] = _soft("actions", actions)
    detail["verdict"] = _soft("verdict", verdict)
    detail["trend"] = _soft("trend", trend)
    return detail


# ─── entry point ────────────────────────────────────────────────────────────


def build_journey(
    sb: Any,
    user_id: str,
    *,
    focus_slug: str | None = None,
    add_exam_tile: bool = False,
    locked_counts: Callable[..., Any],
    is_planner_ready: Callable[..., Any],
    now: datetime | None = None,
) -> dict[str, Any]:
    """The whole page: the strip for every tracked exam plus the focused
    exam's detail. Never raises for a failed section."""
    now = now or datetime.now(timezone.utc)
    today = now.astimezone(IST).date()
    try:
        exams = tracked_exams(sb, user_id)
    except Exception:  # noqa: BLE001
        logger.exception("journey tracked exams failed for %s", user_id)
        return {"generated_at": now.isoformat(), "exams": dict(UNAVAILABLE), "focus": None}

    roadmaps: dict[str, dict[str, Any]] = {}
    cards = [
        _card(sb, user_id, e, today=today, now=now, roadmaps=roadmaps,
              locked_counts=locked_counts, is_planner_ready=is_planner_ready)
        for e in exams
    ]
    focus_card = next((c for c in cards if focus_slug and c["slug"] == focus_slug), None) or (
        cards[0] if cards else None
    )
    focus = (
        _focus_detail(sb, user_id, focus_card, roadmaps.get(focus_card["exam_id"]), today=today)
        if focus_card else None
    )
    shared = _soft("shared", lambda: _shared_section(sb, user_id, cards, roadmaps))
    public_cards = [{k: v for k, v in c.items() if not k.startswith("_")} for c in cards]
    return {
        "generated_at": now.isoformat(),
        "today": today.isoformat(),
        "exams": {"available": True, "items": public_cards, "add_exam_tile": bool(add_exam_tile)},
        "clashes": clashes(public_cards),
        "shared": shared,
        "focus": focus,
        "thresholds": {
            "pace_band_points": PACE_BAND_POINTS,
            "neglected_after_days": NEGLECTED_AFTER_DAYS,
            "revision_gap_days": T.REVISION_GAP_DAYS,
            "clash_within_days": CLASH_WITHIN_DAYS,
        },
    }


def get_journey(sb: Any, user_id: str, *, focus_slug: str | None = None, **kwargs: Any) -> dict[str, Any]:
    """``build_journey`` behind a 5-minute per-user cache."""
    key = (str(user_id), focus_slug or "", bool(kwargs.get("add_exam_tile")))
    with _cache_lock:
        hit = _cache.get(key)
    if hit is not None:
        return hit
    payload = build_journey(sb, user_id, focus_slug=focus_slug, **kwargs)
    # A page whose exam list could not be read is not worth keeping.
    if payload["exams"].get("available"):
        with _cache_lock:
            _cache[key] = payload
    return payload
