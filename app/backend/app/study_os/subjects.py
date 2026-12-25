"""Study OS — Subject progress service.

Production-grade replacement for the in-memory placeholder /subjects
endpoint. Computes per-subject progress + weak-topic count + trend
directly from locked exam_topic_coverage + user_topic_mastery rows.

Verified-only contract: only ``reviewer_status='locked'`` coverage rows
flow through. Subjects without any locked topics for the user's target
exam never appear.
"""
from __future__ import annotations

import logging
from typing import Any, Callable

from app.study_os.planner import (  # type: ignore  # private helpers reused intentionally
    _load_locked_coverage,
    load_scoped_coverage,
    _load_user_signals,
    resolve_target_exam_or_none,
)
from app.exam_intelligence.coverage import verified_pyq_topic_counts, verified_pyq_topic_counts_agg
from app.study_os import learner_cache
from app.study_os import paper_groups as PG
from app.study_os.roadmap import _read_all as _roadmap_read_all
from app.study_os.roadmap import active_plan_exam_ids
from app.current_affairs.bundles import resolve_eligible_bundle
from app.study_os.pyq_practice import (
    PRACTICE_BANDS,
    exam_authored_scope,
    practiceable_topic_bands,
    practiceable_topic_ids,
)
from app.study_os.subject_runtime_policy import (
    CURRENT_AFFAIRS_VIRTUAL_SUBJECT_ID,
    InventoryContext,
    resolve_subject_modes,
    weakest_first,
)
from app.study_os.writing_practice.subject_launch import available_writing_subject_ids

logger = logging.getLogger("career_copilot.study_os.subjects")


def _subject_practice(
    bucket: dict[str, Any],
    *,
    eng_available: bool,
    pyq_topic_ids: set[str],
    mastery: dict[str, float],
    error_topics: set[str],
) -> dict[str, Any]:
    """Practice readiness for one subject card (Subject Practice Hub). server_launch
    modes go through POST /api/study/subjects/{id}/practice/start; client_route
    modes are existing surfaces the hub links to.

    The runtime modes are resolved by the server-owned ``SubjectRuntimePolicy``
    registry: the subject's family (from canonical ``subject_group``/``slug``) selects a
    policy whose inventory resolver emits the eligible modes from the signal context.
    There is no English/PYQ branching here — a vertical adds a mode by registering it
    in the policy, not by editing this function."""
    available_topics = tuple(
        t for t in bucket["topic_ids"] if t and str(t) in pyq_topic_ids
    )
    ctx = InventoryContext(
        eng_available=eng_available,
        available_topic_ids=available_topics,
        mastery=mastery,
        error_topics=frozenset(error_topics),
    )
    modes = resolve_subject_modes(
        slug=bucket.get("subject_slug"),
        subject_group=bucket.get("subject_group"),
        ctx=ctx,
    )
    available = any(m["route_type"] == "server_launch" for m in modes)
    return {"available": available, "modes": modes if available else []}


def _safe(call: Callable[[], Any], default: Any = None) -> Any:
    try:
        return call()
    except Exception as exc:  # noqa: BLE001
        logger.warning("study_os.subjects supabase call failed: %s", exc)
        return default


def _classify_trend(this_avg: float | None, prev_avg: float | None) -> str:
    """``up``/``down``/``flat`` from this-week vs last-week average mastery."""
    if this_avg is None or prev_avg is None:
        return "flat"
    delta = this_avg - prev_avg
    if delta >= 2:
        return "up"
    if delta <= -2:
        return "down"
    return "flat"


def _pyq_counts(supabase: Any, exam_id: str) -> dict[str, int]:
    """Verified primary PYQ tags per topic: one aggregate call, cached with the
    exam's structure. Falls back to the row-by-row count of the same contract
    when the aggregate is unavailable, then to ``{}``."""

    def _load() -> tuple[dict[str, int], bool]:
        counts = _safe(lambda: verified_pyq_topic_counts_agg(supabase, exam_id))
        if counts is None:
            counts = _safe(lambda: verified_pyq_topic_counts(supabase, exam_id))
        return (counts or {}), counts is not None

    return learner_cache.exam_value(exam_id, "pyq_counts", supabase, _load)


def locked_topic_ids_for_subject(
    supabase: Any, user_id: str | None, exam_id: str | None, subject_id: str | None
) -> set[str]:
    """Topic ids under ``subject_id`` in the user's SCOPED locked coverage.

    The server-side scope gate for subject topic-practice launches: a ``topic_pyq``
    launch on ``/api/study/subjects/{subject_id}/practice/start`` must target a
    topic that actually belongs to the PATH subject in the caller's resolved exam.
    The browser-supplied ``topic_id`` is never trusted to match the path subject —
    a caller could otherwise POST a Quant topic id to the English subject's launch
    path. Mismatches are rejected upstream (422).

    Elective scoping applies here too: reading the exam-wide set would let a user
    launch topic practice on an optional paper they did NOT choose, even though
    every other surface hides it. ``user_id`` is a required positional, so a
    caller that forgets it raises rather than silently reverting to exam-wide."""
    if not exam_id or not subject_id:
        return set()
    coverage = load_scoped_coverage(supabase, user_id, exam_id) or []
    return {
        str(c.get("topic_id"))
        for c in coverage
        if c.get("topic_id") and str(c.get("subject_id")) == str(subject_id)
    }


def _coverage_for_practice(supabase: Any, user_id: str | None, exam_id: str) -> list[dict[str, Any]]:
    """Scoped coverage, with the exam's authored scope read alongside it into
    the exam cache: the readiness probe and the launch need both (PERF-1)."""
    coverage, _ = learner_cache.run_reads(
        lambda: load_scoped_coverage(supabase, user_id, exam_id),
        lambda: _safe(lambda: exam_authored_scope(supabase, exam_id)),
    )
    return coverage or []


def resolve_subject_family(
    supabase: Any, user_id: str | None, exam_id: str | None, subject_id: str | None
) -> tuple[str | None, bool]:
    """Resolve the SubjectRuntimePolicy family for a PATH subject from the user's
    SCOPED locked coverage (canonical ``subject_group`` → ``slug``).

    Returns ``(family, known)``:
      * ``known=True``  → the subject is a real, locked subject IN THIS USER'S SCOPE;
        ``family`` is its family (``None`` = a legitimately ungoverned/generic subject).
      * ``known=False`` → no target exam, no subject_id, the subject is not in the
        user's scoped coverage, OR the coverage read failed. The launch gate must FAIL
        CLOSED here — a ``None`` family must never be conflated with "generic subject",
        or a mode could be forced onto an unresolved/non-covered subject.

    Scoped rather than exam-wide: an unchosen optional paper is not in the user's
    practice scope, so its subject resolves ``known=False`` and the launch is
    refused at the gate. ``user_id`` is a required positional for the same
    fail-loud reason as :func:`locked_topic_ids_for_subject`.
    """
    from app.study_os.subject_runtime_policy import (
        FAMILY_GENERAL_AWARENESS,
        family_for_subject,
    )

    if not exam_id or not subject_id:
        return None, False
    # The reserved GA current-affairs subject is bundle-driven — it has no locked
    # coverage row. Resolve it to the GA family directly so the launch gate passes; the
    # weekly-bundle resolution inside the handler is the real availability authority.
    if str(subject_id) == CURRENT_AFFAIRS_VIRTUAL_SUBJECT_ID:
        return FAMILY_GENERAL_AWARENESS, True
    coverage = _coverage_for_practice(supabase, user_id, exam_id)
    row = next(
        (c for c in coverage if str(c.get("subject_id")) == str(subject_id)), None
    )
    if not row:
        return None, False
    family = family_for_subject(
        slug=row.get("subject_slug"), subject_group=row.get("subject_group")
    )
    return family, True


def list_subjects(supabase: Any, user_id: str) -> list[dict[str, Any]]:
    """Return per-subject progress for the user's target exam.

    Output rows match the existing frontend contract::

        {
          "subject_id": str | None,
          "subject": str,
          "progress": int (0..100),  # average mastery of locked topics
          "trend": "up" | "down" | "flat",
          "weak_count": int,
          "locked_topics": int,
          "practice": {                     # Subject Practice Hub launch readiness
            "available": bool,              # True iff >=1 server_launch mode
            "modes": [ {"type", "label", "route_type", ...}, ... ],
          },
        }
    """
    if not user_id:
        return []
    target = resolve_target_exam_or_none(supabase, user_id, surface="subject_hub")
    exam_id = target.get("id") if target else None
    if not exam_id:
        return []

    coverage = _coverage_for_practice(supabase, user_id, exam_id)
    if not coverage:
        return []

    # PERF-SUBJ-1 / PERF-1: everything below needs only the coverage, so it is
    # read together. Same calls, same fail-soft defaults.
    # SYL-GROUP-1: ``sections`` is the exam paper each covered topic is shown
    # under, the same rule as the roadmap. A failed paper read degrades to
    # subject grouping rather than hiding the hub.
    all_topic_ids = [c.get("topic_id") for c in coverage if c.get("topic_id")]
    covered_subject_ids = list(dict.fromkeys(c["subject_id"] for c in coverage if c.get("subject_id")))
    pyq_topic_ids, (mastery, error_topics), sections, eng_subject_ids, ca_bundle = learner_cache.run_reads(
        lambda: _safe(
            lambda: practiceable_topic_ids(supabase, exam_id=exam_id, topic_ids=all_topic_ids),
            set(),
        ) or set(),
        lambda: _load_user_signals(supabase, user_id, exam_id),
        lambda: _safe(
            lambda: PG.load_section_info(
                _roadmap_read_all, supabase, (c.get("section_id") for c in coverage)
            ),
            default={},
        ) or {},
        lambda: _safe(
            lambda: available_writing_subject_ids(supabase, covered_subject_ids, exam_id=exam_id),
            default=set(),
        ) or set(),
        lambda: _safe(
            lambda: resolve_eligible_bundle(supabase, exam_id=exam_id, cadence="weekly"),
            default=None,
        ),
    )
    prefix_phase = PG.spans_phases(coverage, sections)

    # Bucket coverage rows by (paper, subject).
    buckets: dict[tuple[str, str], dict[str, Any]] = {}
    for c in coverage:
        sid = c.get("subject_id") or "__no_subject__"
        subject_name = c.get("subject_name") or c.get("subject") or "Other"
        group = PG.group_for(
            c,
            subject_id=c.get("subject_id"),
            subject_name=subject_name,
            sections=sections,
            prefix_phase=prefix_phase,
        )
        bucket = buckets.setdefault(
            (group.key, sid),
            {
                "group": group,
                "subject_id": c.get("subject_id"),
                "subject": c.get("subject_name") or c.get("subject") or "Other",
                # Canonical governed identity → SubjectRuntimePolicy family resolution.
                "subject_slug": c.get("subject_slug"),
                "subject_group": c.get("subject_group"),
                "topic_ids": [],
                "weak_count": 0,
            },
        )
        bucket["topic_ids"].append(c.get("topic_id"))
        # A topic counts as weak if (a) mastery < 50 OR (b) it has logged
        # error patterns — both signals are explicit.
        tid = c.get("topic_id")
        mast = mastery.get(tid)
        if (mast is not None and mast < 50) or tid in error_topics:
            bucket["weak_count"] += 1

    items: list[dict[str, Any]] = []
    for bucket in buckets.values():
        tids = [t for t in bucket["topic_ids"] if t]
        masts = [mastery.get(t) for t in tids if mastery.get(t) is not None]
        avg = round(sum(masts) / len(masts)) if masts else 0
        items.append(
            {
                "subject_id": bucket["subject_id"],
                "subject": bucket["subject"],
                "progress": int(avg),
                # Flat until per-subject weekly snapshots exist to compare with.
                "trend": _classify_trend(avg, None),
                "weak_count": int(bucket["weak_count"]),
                "locked_topics": len(tids),
                "group_key": bucket["group"].key,
                "group_type": bucket["group"].type,
                "group_label": bucket["group"].label,
                "_group_order": bucket["group"].order,
                "practice": _subject_practice(
                    bucket,
                    eng_available=str(bucket["subject_id"]) in eng_subject_ids if bucket.get("subject_id") else False,
                    pyq_topic_ids=pyq_topic_ids,
                    mastery=mastery,
                    error_topics=error_topics,
                ),
            }
        )
    # Bundle-driven GA current-affairs card. GA is never a topic-coverage subject (CA is
    # bundle-driven, not topic-driven), so it can't surface through the coverage buckets
    # above. Emit it as a governed virtual subject WHENEVER the exam has a servable weekly
    # bundle — the launch gate resolves the reserved id to the GA family without coverage,
    # and the policy emitter (not a branch here) supplies the runnable mode.
    if ca_bundle:
        items.append(
            {
                "subject_id": CURRENT_AFFAIRS_VIRTUAL_SUBJECT_ID,
                # Marker so the hub renders a current-affairs card WITHOUT a mastery line
                # (GA never writes user_topic_mastery — a 0% mastery label would be wrong).
                "kind": "current_affairs",
                "subject": "Current Affairs",
                "progress": 0,
                "trend": "flat",
                "weak_count": 0,
                "locked_topics": 0,
                "group_key": f"{PG.GROUP_SUBJECT}:{CURRENT_AFFAIRS_VIRTUAL_SUBJECT_ID}",
                "group_type": PG.GROUP_SUBJECT,
                "group_label": "Current Affairs",
                "_group_order": (2, 0, 0, "current affairs"),
                "practice": _subject_practice(
                    {
                        "topic_ids": [],
                        "subject_slug": "general-awareness",
                        "subject_group": "general-awareness",
                    },
                    eng_available=False,
                    pyq_topic_ids=set(),
                    mastery={},
                    error_topics=set(),
                ),
            }
        )

    # Papers in exam order (subject groups after, Current Affairs last); inside
    # a paper: highest weak_count first, then alphabetical. With no sections
    # every group is a subject, so the old weak-first order is unchanged.
    if any(r["group_type"] == PG.GROUP_SECTION for r in items):
        items.sort(key=lambda r: (r["_group_order"], -r["weak_count"], r["subject"].lower()))
    else:
        items.sort(key=lambda r: (-r["weak_count"], r["subject"].lower()))
    for r in items:
        r.pop("_group_order", None)
    return items


def _sort_topic_nodes(nodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Default order: by locked exam_priority_score desc, then name asc.

    A node with no locked coverage (priority absent) or a flagged 0-evidence
    rollup node sinks below real, scored leaves — the raw fields stay intact
    so a caller can re-sort differently. Rollup/uncovered nodes are ordered by
    name among themselves.
    """
    def _key(n: dict[str, Any]) -> tuple:
        cov = n.get("coverage")
        # Rollup/header contamination and uncovered topics never outrank a real
        # scored leaf: treat their priority as below any real 0..100 score.
        if n.get("is_rollup_zero_evidence") or not cov or cov.get("exam_priority_score") is None:
            return (1, 0.0, (n.get("name") or "").lower())
        return (0, -float(cov["exam_priority_score"]), (n.get("name") or "").lower())

    return sorted(nodes, key=_key)


def subject_topic_tree(
    supabase: Any,
    user_id: str,
    subject_id: str,
    *,
    exam_id: str | None = None,
) -> dict[str, Any] | None:
    """Topic → microtopic tree for one subject, GATED to the user's plan (SYL-1 L6).

    Read-only. Only topics with a LOCKED ``exam_topic_coverage`` row for an exam
    on the user's ACTIVE study plans are returned (elective scoping via
    ``load_scoped_coverage``), plus the ancestors needed to render their path.
    A ``topics`` row with no such coverage — e.g. a pending syllabus ingest —
    never appears. No active plan ⇒ an empty ``topics`` list. An explicit
    ``exam_id`` narrows the gate to that exam and only if it is on an active
    plan; it can never widen it.

    Coverage priority (``exam_priority_score``, ``is_high_yield``) comes from
    the priority exam: the explicit ``exam_id``, else the target exam when it is
    on an active plan, else the first plan exam. ``evidence_count`` is the
    verified-primary PYQ tag count for the topic (0 when none).

    0-evidence rollup nodes are FLAGGED (``is_rollup_zero_evidence``) and sunk
    in the default order — the same guard PR #1030 applied to Score Snapshots.

    Returns ``None`` when ``subject_id`` does not exist (the route maps that to
    404). A real subject with nothing in scope returns an empty ``topics`` list.

    User-specific mastery (``user_topic_mastery``) is intentionally NOT joined
    here — this endpoint is structure + coverage priority only.
    """
    if not subject_id:
        return None

    # Four independent reads (PERF-1). A failed plan read raises (the route
    # answers 500) rather than falling open to the whole taxonomy.
    subject_rows, plan_exams, target, all_topic_rows = learner_cache.run_reads(
        lambda: _safe(
            lambda: (
                supabase.table("subjects")
                .select("id, name, slug, subject_group")
                .eq("id", subject_id)
                .limit(1)
                .execute()
                .data
            ),
            default=None,
        ),
        lambda: active_plan_exam_ids(supabase, user_id),
        lambda: None if exam_id else resolve_target_exam_or_none(
            supabase, user_id, surface="subject_tree"
        ),
        lambda: _safe(
            lambda: (
                supabase.table("topics")
                .select("id, name, slug, level, parent_topic_id, is_active")
                .eq("subject_id", subject_id)
                .in_("level", ["topic", "microtopic"])
                .limit(5000)
                .execute()
                .data
            ),
            default=[],
        ) or [],
    )
    if not subject_rows:
        # Distinguish "no such subject" (404) from "subject exists, no topics"
        # (200 empty). A None default above means the read itself failed — treat
        # as not-found rather than fabricating an empty success.
        return None
    subject = subject_rows[0]

    # GATE — exams on the user's active plans.
    if exam_id:
        gate_exams = sorted({str(exam_id)} & plan_exams)
    else:
        gate_exams = sorted(plan_exams)
    priority_exam: str | None = None
    if gate_exams:
        if not exam_id:
            target_id = str(target.get("id")) if target and target.get("id") else None
            priority_exam = target_id if target_id in gate_exams else gate_exams[0]
        else:
            priority_exam = gate_exams[0]

    def _empty() -> dict[str, Any]:
        return {
            "subject_id": subject.get("id"),
            "subject": subject.get("name") or subject.get("slug"),
            "subject_group": subject.get("subject_group"),
            "exam_id": priority_exam,
            "trust_status": "locked",
            "topics": [],
        }

    if not gate_exams:
        return _empty()

    # COVERAGE — locked, user-scoped, this subject only. ``in_scope`` is the
    # gate (any plan exam); ``coverage_by_topic`` the priority exam's rows.
    in_scope: set[str] = set()
    coverage_by_topic: dict[str, dict[str, Any]] = {}
    evidence_by_topic, *coverages = learner_cache.run_reads(
        lambda: _pyq_counts(supabase, priority_exam),
        *(lambda e=e: load_scoped_coverage(supabase, user_id, e) or [] for e in gate_exams),
    )
    for gate_exam, coverage in zip(gate_exams, coverages):
        for c in coverage:
            tid = c.get("topic_id")
            if not tid or str(c.get("subject_id")) != str(subject_id):
                continue
            in_scope.add(str(tid))
            if gate_exam == priority_exam:
                coverage_by_topic[tid] = c
    if not in_scope:
        return _empty()

    # STRUCTURE — macro + microtopic rows under the subject, from topics, kept
    # only when in scope or an ancestor of an in-scope topic.
    topic_rows = [t for t in all_topic_rows if t.get("is_active") is not False]
    by_id = {str(t["id"]): t for t in topic_rows if t.get("id")}
    keep: set[str] = set()
    for tid in in_scope:
        cur: str | None = tid
        while cur and cur in by_id and cur not in keep:
            keep.add(cur)
            parent = by_id[cur].get("parent_topic_id")
            cur = str(parent) if parent else None
    topic_rows = [t for t in topic_rows if str(t.get("id")) in keep]


    def _node(t: dict[str, Any]) -> dict[str, Any]:
        tid = t.get("id")
        cov = coverage_by_topic.get(tid)
        evidence = int(evidence_by_topic.get(tid, 0))
        # PR #1030 definition: a locked-coverage row with zero verified primary
        # tags is a rollup/header node, not a real leaf. A macro parent with no
        # locked coverage is just structure (not flagged) — the flag requires an
        # actual locked coverage row present with 0 evidence.
        is_rollup = bool(cov) and evidence == 0
        return {
            "topic_id": tid,
            "name": t.get("name") or t.get("slug"),
            "slug": t.get("slug"),
            "level": t.get("level"),
            "parent_topic_id": t.get("parent_topic_id"),
            "evidence_count": evidence,
            "is_rollup_zero_evidence": is_rollup,
            "coverage": (
                {
                    "exam_priority_score": _cov_num(cov.get("coverage_priority")),
                    "is_high_yield": bool(cov.get("is_high_yield")),
                }
                if cov
                else None
            ),
            "children": [],
        }

    nodes_by_id = {t.get("id"): _node(t) for t in topic_rows if t.get("id")}

    # Nest microtopics under their macro parent; keep any orphan (parent not in
    # this subject's set) at the top level so no topic is dropped.
    roots: list[dict[str, Any]] = []
    for t in topic_rows:
        node = nodes_by_id.get(t.get("id"))
        if node is None:
            continue
        parent_id = t.get("parent_topic_id")
        if t.get("level") == "microtopic" and parent_id in nodes_by_id:
            nodes_by_id[parent_id]["children"].append(node)
        else:
            roots.append(node)

    for node in nodes_by_id.values():
        if node["children"]:
            node["children"] = _sort_topic_nodes(node["children"])

    return {
        "subject_id": subject.get("id"),
        "subject": subject.get("name") or subject.get("slug"),
        "subject_group": subject.get("subject_group"),
        "exam_id": priority_exam,
        "trust_status": "locked",
        "topics": _sort_topic_nodes(roots),
    }


def _cov_num(value: Any) -> float | None:
    try:
        return None if value is None else float(value)
    except (TypeError, ValueError):
        return None


def declined_elective_subject_ids(
    supabase: Any, user_id: str | None, exam_id: str | None
) -> set[str]:
    """Subjects the user is NOT studying because they chose a different optional.

    PLAN-BUG-02 F5. Surfaces that derive their subject list by grouping
    persisted ``study_tasks`` rows — "Subjects across the cycle" and "This week
    by subject" — cannot get elective scoping from the tasks themselves: a task
    written before the user picked an optional paper, or carried forward from an
    earlier cycle, keeps that subject alive long after every other surface has
    dropped it. That is what put History Paper-1/2 on a PSIR-only user's page.

    The set is EXCLUSION-shaped on purpose. The obvious implementation — keep
    only subjects that appear in the user's scoped coverage — is wrong: it also
    deletes subjects that have no locked coverage at all, which are a legitimate
    ``trust_status='preview'`` / ``source='weakness_map'`` case the plan-by-
    subject contract has always supported. A declined optional is specifically a
    subject that IS covered for this exam but is NOT in this user's scope, so
    that difference is exactly what this computes.

    Returns an empty set when nothing can be excluded — no exam, no elective
    sections, or a read that came back empty. Filtering on an unknown scope must
    never blank a surface; briefly showing a paper the user did not choose is
    far better than erasing the week they did.
    """
    if not exam_id:
        return set()
    scoped = load_scoped_coverage(supabase, user_id, exam_id) or []
    if not scoped:
        return set()
    exam_wide = _load_locked_coverage(supabase, exam_id) or []
    scoped_ids = {str(c["subject_id"]) for c in scoped if c.get("subject_id")}
    exam_wide_ids = {str(c["subject_id"]) for c in exam_wide if c.get("subject_id")}
    return exam_wide_ids - scoped_ids


def in_scope_subject(subject_id: Any, declined_ids: set[str] | None) -> bool:
    """Whether a task-derived subject bucket belongs on a scoped surface.

    Only an explicitly declined optional is dropped. A bucket with no
    ``subject_id`` is kept — unclassified work ("General") has no subject
    identity to test, and dropping it would silently delete hours the user
    actually logged, the same fail-safe rule ``load_scoped_coverage`` applies to
    a coverage row with no ``section_id``.
    """
    if not declined_ids:
        return True
    if not subject_id:
        return True
    return str(subject_id) not in declined_ids


# Topics marked "Suggested" on the Practice page (PRACTICE-1 L3).
SUGGESTED_TOPICS = 3


def subject_practice_availability(
    supabase: Any, user_id: str | None, exam_id: str | None, subject_id: str | None
) -> dict[str, Any] | None:
    """Practice availability for one subject's topics (PRACTICE-1 L4).

    ``None`` when the subject is not in the user's scoped locked coverage for
    ``exam_id``. Otherwise::

        {
          "topics": [{"topic_id", "practicable": bool, "bands": [..], "mastery": int|None}],
          "section": {"practicable": bool, "bands": [..]},
          "suggested": [topic_id, ...],   # up to 3, weakest practicable first
          "order": [topic_id, ...],       # every practicable topic, weakest first
        }

    Readiness is :func:`practiceable_topic_ids` over the SAME id set the
    subjects hub probes (the exam's whole scoped coverage), so a page opened
    after the hub is served from the PERF-SUBJ-1 cache; bands ride on the same
    probe. One mastery read. No counts: the client learns only whether a topic
    starts and which difficulty bands it can serve."""
    if not exam_id or not subject_id:
        return None
    coverage = _coverage_for_practice(supabase, user_id, exam_id)
    mine = [
        str(c.get("topic_id")) for c in coverage
        if c.get("topic_id") and str(c.get("subject_id")) == str(subject_id)
    ]
    if not mine:
        return None
    all_topic_ids = [c.get("topic_id") for c in coverage if c.get("topic_id")]

    def _readiness() -> tuple[set[str], dict[str, tuple[str, ...]]]:
        # One probe: the bands come from the entry the first call cached.
        ready = _safe(
            lambda: practiceable_topic_ids(supabase, exam_id=exam_id, topic_ids=all_topic_ids),
            set(),
        ) or set()
        bands = _safe(
            lambda: practiceable_topic_bands(supabase, exam_id=exam_id, topic_ids=all_topic_ids),
            {},
        ) or {}
        return ready, bands

    (ready, bands), (mastery, error_topics) = learner_cache.run_reads(
        _readiness, lambda: _load_user_signals(supabase, user_id, exam_id)
    )
    mine = list(dict.fromkeys(mine))
    practicable = [t for t in mine if t in ready]
    order = [str(t) for t in weakest_first(practicable, mastery, error_topics)]
    band_order = list(PRACTICE_BANDS)

    def _bands(tid: str) -> list[str]:
        have = set(bands.get(tid) or ())
        return [b for b in band_order if b in have]

    section_bands = {b for t in practicable for b in _bands(t)}
    return {
        "topics": [
            {
                "topic_id": t,
                "practicable": t in ready,
                "bands": _bands(t) if t in ready else [],
                "mastery": int(round(mastery[t])) if mastery.get(t) is not None else None,
            }
            for t in mine
        ],
        "section": {
            "practicable": bool(practicable),
            "bands": [b for b in band_order if b in section_bands],
        },
        "suggested": order[:SUGGESTED_TOPICS],
        "order": order,
    }
