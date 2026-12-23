"""Exam Intelligence read API (PR5).

User-visible, authenticated, deterministic. Every response is built from
**verified-only** rows (``reviewer_status='verified'``). No AI. No
unreviewed claims. Returns empty payloads cleanly when nothing is
verified yet, so the frontend can render a neutral "not connected yet"
state.
"""
from __future__ import annotations

import logging
import re
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field

from app.analytics.events import record as record_event
from app.core.rate_limit import limit_user
from app.core.auth import get_current_user
from app.db.supabase_client import get_supabase_admin
from app.payments import plan_limits
from app.exam_intelligence.lookup import filter_exams_by_query, list_active_exams
from app.exam_intelligence import pyq_learner
from app.study_os.pyq_practice import (
    PracticeInputError,
    practiceable_rollup_topic_ids,
    practiceable_topic_ids,
)
from app.exam_intelligence.option_insights import option_insights
from app.exam_intelligence.reachability import (
    BANDS as REACHABILITY_BANDS,
    exam_reachability,
    paper_composition,
)
from app.exam_intelligence.subject_composition import (
    CSAT_SERIES_BY_EXAM_SLUG,
    subject_composition_series,
)
from app.exam_intelligence.status import exam_intelligence_summary, server_timing_header
from app.exam_intelligence.trap_drill import (
    build_trap_drill,
    drill_streak,
    start_trap_drill_practice,
)
from app.common.pagination import chunks, paginate

logger = logging.getLogger("career_copilot.api.exam_intelligence")

router = APIRouter(prefix="/exam-intelligence", tags=["exam-intelligence"])

_PAGE = 1000   # rows per pagination page (matches the exam_intelligence package)
_BATCH = 250   # max ids per IN() filter (PostgREST URL-length ceiling)


def _chunks(items: list[Any], n: int) -> list[list[Any]]:
    return chunks(items, n)


def _paginate_all(build_query: Any) -> list[dict[str, Any]]:
    """Range-paginate a PostgREST read so the server-side row cap (Supabase
    ``db-max-rows``) can't silently truncate a bulk read to an arbitrary sample.

    ``build_query(from_n, to_n)`` returns the rows for the inclusive
    ``[from_n, to_n]`` slice and MUST carry a stable ``.order(...)`` key so
    successive pages partition the result deterministically. Exceptions
    propagate to the caller's error handler (``get_exam_pyq_summary`` fails
    closed to empty arrays) rather than returning a silently truncated — and
    therefore internally inconsistent — page set.

    The walk itself is :func:`app.common.pagination.paginate`. This copy used
    to stop on a page shorter than ``_PAGE``, which returns page one whenever
    the server's cap is below it.
    """
    return paginate(build_query, page_size=_PAGE, table="exam_intelligence").rows


def _pyq_paper_set_label(metadata: Any) -> str | None:
    """Human-safe set label for a PYQ paper card (e.g. ``"Set B"``).

    Derived from operator-reviewed metadata only (``set_code`` /
    ``paper_set``). Returns ``None`` for single-set papers that carry no set
    identity, so the learner card renders no set pill. Never surfaces the raw
    metadata blob (which may hold internal notes) — only the normalized label.
    """
    meta = metadata if isinstance(metadata, dict) else {}
    set_code = str(meta.get("set_code") or "").strip()
    if set_code:
        return f"Set {set_code.upper()}"
    paper_set = str(meta.get("paper_set") or "").strip()
    if paper_set:
        # "SET-B" / "SET_B" / "SET B" → "Set B".
        token = re.sub(r"(?i)^set[\s_-]*", "", paper_set).strip()
        return f"Set {token.upper()}" if token else paper_set
    return None


@router.get("/exams")
def list_exams(
    q: str | None = Query(
        default=None,
        description=(
            "Free-text catalogue search over exam name, slug, and exam_type. "
            "Separators are flattened, so 'upsc', 'upsc cse', 'upsc-cse', and "
            "'upsccse' all match the exam whose slug is 'upsc-cse'. Omit (or "
            "pass blank) for the full catalogue."
        ),
    ),
    limit: int = Query(100, ge=1, le=200),
    _user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    """Active-exam catalogue for the Exam Intelligence landing page.

    ``q`` filters in-process against the cached full active set rather than
    via a PostgREST ``ilike``: the catalogue is small, already cached by
    :func:`list_active_exams`, and the match has to span three columns in both
    separated and collapsed form — which one ``ilike`` cannot express, and
    which a per-keystroke DB round-trip would not earn. The predicate is
    shared with the frontend's in-page filter so both agree on what matches.

    ``limit`` is accepted for source compatibility only; ``list_active_exams``
    ignores it and always returns the complete active set (see its docstring).

    ``verified_only`` is a MODULE-WIDE contract marker asserting that this
    router never serves unreviewed content. It is **not** a filter on this
    route: ``exams`` carries no ``reviewer_status`` column, and which exams
    appear here is gated by ``exams.is_active`` alone. An exam with
    ``is_active=false`` is absent regardless of what it has published.
    """
    sb = get_supabase_admin()
    try:
        items = list_active_exams(sb, limit=limit)
    except Exception as exc:  # noqa: BLE001
        logger.warning("exam_intelligence list_exams failed: %s", exc)
        items = []
    items = filter_exams_by_query(items, q)
    # Echo the applied query so a caller can tell a real empty result from a
    # silently-dropped parameter — the failure mode this route shipped with.
    return {
        "items": items,
        "count": len(items),
        "verified_only": True,
        "query": (q or "").strip() or None,
    }


@router.get("/exams/{slug}")
def get_exam_summary(
    slug: str,
    response: Response,
    _user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    # `_user` is the auth gate only: the summary is the same for every caller,
    # which is what lets exam_intelligence_summary cache it per exam.
    sb = get_supabase_admin()
    timings: dict[str, Any] = {}
    try:
        return exam_intelligence_summary(sb, slug, timings=timings)
    except Exception as exc:  # noqa: BLE001
        logger.exception("exam_intelligence summary failed for %s", slug)
        return {
            "exam": None,
            "available": False,
            "verified_syllabus_mentions": 0,
            "competition_series": [],
            "cutoff_series": {},
            "vacancy_series": {"total": [], "by_category": {}},
            "pyq_papers": [],
            "difficulty_heatmap": {"buckets": ["easy", "medium", "hard", "unknown"], "rows": [], "verified_question_count": 0},
            "verified_only": True,
            "error": str(exc)[:200],
        }
    finally:
        header = server_timing_header(timings)
        if header:
            response.headers["Server-Timing"] = header


@router.get("/exams/{slug}/booklist")
def get_exam_booklist(
    slug: str,
    _user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    """Verified subjectwise booklist for an exam.

    Reads ``exam_subject_resources`` (verified-only), groups rows by
    subject ordered by ``subjects.name``, then ``priority_order`` within
    each subject.  When a row has a ``marketplace_resource_id`` it is
    echoed back so the frontend can link directly to the marketplace asset.
    Returns ``subjects=[]`` cleanly when nothing is verified yet.
    """
    sb = get_supabase_admin()
    try:
        exam_rows = (
            sb.table("exams").select("id, slug").eq("slug", slug).limit(1).execute().data
            or []
        )
        exam_row = exam_rows[0] if exam_rows else None
    except Exception as exc:  # noqa: BLE001
        logger.warning("booklist exam lookup failed for %s: %s", slug, exc)
        exam_row = None

    if not exam_row or not exam_row.get("id"):
        return {"exam_id": None, "verified_only": True, "subjects": []}

    exam_id = exam_row["id"]
    try:
        rows = (
            sb.table("exam_subject_resources")
            .select(
                "id, subject_id, topic_id, resource_type, title, author, "
                "provider, url, marketplace_resource_id, priority_order, "
                "recommended_for, subjects(id, name, slug)"
            )
            .eq("exam_id", exam_id)
            .eq("reviewer_status", "verified")
            .order("priority_order")
            .execute()
            .data
            or []
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("booklist query failed for %s", slug)
        return {
            "exam_id": exam_id,
            "verified_only": True,
            "subjects": [],
            "error": str(exc)[:200],
        }

    # Group by subject, preserving subject order by name then priority_order.
    seen: dict[str, dict] = {}
    order: list[str] = []
    for row in rows:
        subj = row.get("subjects") or {}
        sid = row.get("subject_id") or subj.get("id") or ""
        if sid not in seen:
            seen[sid] = {
                "subject_id": sid,
                "subject_name": subj.get("name") or "",
                "subject_slug": subj.get("slug") or "",
                "resources": [],
            }
            order.append(sid)
        seen[sid]["resources"].append({
            "id": row.get("id"),
            "resource_type": row.get("resource_type"),
            "title": row.get("title"),
            "author": row.get("author"),
            "provider": row.get("provider"),
            "url": row.get("url"),
            "marketplace_resource_id": row.get("marketplace_resource_id"),
            "priority_order": row.get("priority_order"),
            "recommended_for": row.get("recommended_for"),
            "topic_id": row.get("topic_id"),
        })

    subjects = sorted(
        [seen[sid] for sid in order],
        key=lambda s: s["subject_name"].lower(),
    )
    return {"exam_id": exam_id, "verified_only": True, "subjects": subjects}


@router.get("/exams/{slug}/option-insights")
def get_option_insights(
    slug: str,
    topic_id: str | None = Query(None),
    limit: int = Query(8, ge=1, le=50),
    _user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    """Aspirant-facing trap-awareness + elimination-heuristic tips.

    Reads the materialised option-analytics rollups for the exam (the
    admin recompute populates them). Returns clean, UI-shaped tips with
    server-rendered human-readable lines, so the frontend stays dumb.
    Returns gracefully empty payloads when no rollup data exists yet.
    """
    sb = get_supabase_admin()
    exam_row = None
    try:
        rows = (
            sb.table("exams").select("id, slug").eq("slug", slug).limit(1).execute().data
            or []
        )
        exam_row = rows[0] if rows else None
    except Exception as exc:  # noqa: BLE001
        logger.warning("option_insights exam lookup failed for %s: %s", slug, exc)
    if not exam_row or not exam_row.get("id"):
        return {
            "exam_id": None,
            "topic_id": topic_id,
            "verified_only": True,
            "has_data": False,
            "recurring_distractors": [],
            "elimination_tips": [],
        }
    try:
        return option_insights(sb, exam_row["id"], topic_id=topic_id, limit=limit)
    except Exception as exc:  # noqa: BLE001
        logger.exception("option_insights compute failed for %s", slug)
        return {
            "exam_id": exam_row["id"],
            "topic_id": topic_id,
            "verified_only": True,
            "has_data": False,
            "recurring_distractors": [],
            "elimination_tips": [],
            "error": str(exc)[:200],
        }


@router.get("/exams/{slug}/pyqs")
def list_exam_pyqs(
    slug: str,
    year: int | None = Query(None, ge=1980, le=2100),
    phase: str | None = Query(None),
    phase_key: str | None = Query(None, max_length=80),
    subject_id: str | None = Query(None),
    topic_id: str | None = Query(None),
    difficulty: str | None = Query(None, pattern="^(easy|medium|hard|unknown)$"),
    source_type: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    _user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    """Browsable PYQ explorer — verified questions only, paginated.

    Reads the same learner paper set as ``/pyq-summary`` (``pyq_learner``), so a
    filter here returns the count the summary shows for it.

    Filters (all optional, combinable): ``year``; ``phase_key`` (a ``by_phase``
    group key from the summary) or ``phase`` (a raw ``phase_slug``);
    ``subject_id`` (subject of the question's single primary tag);
    ``topic_id`` (a tag on that topic, or a primary tag on one of its
    microtopics); ``difficulty`` (``unknown`` matches a NULL difficulty);
    ``source_type``. ``source_type`` is a filter only — it is never returned.
    """
    sb = get_supabase_admin()
    empty = {
        "exam_id": None,
        "items": [],
        "total": 0,
        "page": page,
        "page_size": page_size,
        "verified_only": True,
    }

    # Resolve exam
    try:
        rows = (
            sb.table("exams").select("id, slug").eq("slug", slug).limit(1).execute().data
            or []
        )
        exam_row = rows[0] if rows else None
    except Exception as exc:  # noqa: BLE001
        logger.warning("pyqs exam lookup failed for %s: %s", slug, exc)
        return empty

    if not exam_row or not exam_row.get("id"):
        return empty

    exam_id = exam_row["id"]

    try:
        # 1. Learner paper set (verified, real papers, >=1 verified question),
        # range-paginated. Phase groups are computed over the WHOLE set so a
        # group's label does not change with the other filters.
        all_papers, _ = pyq_learner.load_learner_paper_set(sb, exam_id)
        phase_meta = pyq_learner.load_phase_meta(sb, all_papers)
        phase_groups, group_by_paper = pyq_learner.group_phases(all_papers, phase_meta)
        group_label = {g["phase_key"]: g["phase_name"] for g in phase_groups}

        paper_rows = all_papers
        if year is not None:
            paper_rows = [p for p in paper_rows if p.get("year") == year]
        if source_type is not None:
            paper_rows = [p for p in paper_rows if p.get("source_type") == source_type]
        if phase_key:
            paper_rows = [p for p in paper_rows if group_by_paper.get(p["id"]) == phase_key]
        if phase:
            # phase_slug is not unique within an exam (per-cycle rows, and
            # null-cycle templates), so match every phase row carrying it.
            paper_rows = [
                p for p in paper_rows
                if (phase_meta.get(p.get("exam_phase_id") or "") or {}).get("phase_slug") == phase
            ]

        paper_ids = [p["id"] for p in paper_rows]
        paper_meta = {p["id"]: p for p in paper_rows}

        if not paper_ids:
            return {**empty, "exam_id": exam_id}

        # 2. Get verified questions — batched over paper_ids and range-paginated so
        # the server db-max-rows cap can't truncate the set to an arbitrary sample.
        def _question_page(chunk: list[str], from_n: int, to_n: int) -> list[dict]:
            q = (
                sb.table("pyq_questions")
                .select(
                    "id, pyq_paper_id, question_number, question_text, question_type, "
                    "observed_difficulty, correct_option_id, explanation_text, reviewer_status"
                )
                .in_("pyq_paper_id", chunk)
                .eq("reviewer_status", "verified")
            )
            if difficulty == "unknown":
                # "unknown" is how a NULL difficulty is reported; no row stores
                # the literal string.
                q = q.is_("observed_difficulty", None)
            elif difficulty is not None:
                q = q.eq("observed_difficulty", difficulty)
            return q.order("id").range(from_n, to_n).execute().data

        all_questions: list[dict] = []
        for chunk in _chunks(paper_ids, _BATCH):
            all_questions.extend(
                _paginate_all(lambda f, t, c=chunk: _question_page(c, f, t))
            )

        def _verified_tags(question_ids: list[str]) -> list[dict]:
            # Batched by 250 question ids per IN() (PostgREST URL-length ceiling).
            out: list[dict] = []
            for chunk in _chunks(question_ids, _BATCH):
                out.extend(
                    _paginate_all(
                        lambda f, t, c=chunk: (
                            sb.table("pyq_question_topic_tags")
                            .select("id, question_id, topic_id, tag_role, reviewer_status")
                            .in_("question_id", c)
                            .eq("reviewer_status", "verified")
                            .order("id")
                            .range(f, t)
                            .execute()
                            .data
                        )
                    )
                )
            return out

        # topic/subject filter — needs the tag join.
        if topic_id or subject_id:
            tag_rows = _verified_tags([q["id"] for q in all_questions])
            primary_topic = pyq_learner.single_primary_topics(tag_rows)
            filter_topics = pyq_learner.load_topics(sb, primary_topic.values())
            keep_qids = {q["id"] for q in all_questions}
            if subject_id:
                # Primary-only, like the summary's subject counts.
                keep_qids &= {
                    qid for qid, tid in primary_topic.items()
                    if (filter_topics.get(tid) or {}).get("subject_id") == subject_id
                }
            if topic_id:
                direct = {t["question_id"] for t in tag_rows if t.get("topic_id") == topic_id}
                rolled_up = {
                    qid for qid, tid in primary_topic.items()
                    if (filter_topics.get(tid) or {}).get("parent_topic_id") == topic_id
                }
                keep_qids &= direct | rolled_up
            all_questions = [q for q in all_questions if q["id"] in keep_qids]

        # 3. Deterministic sort: paper year desc, question_number asc
        def _sort_key(q):
            paper = paper_meta.get(q.get("pyq_paper_id") or "", {})
            return (-(paper.get("year") or 0), q.get("question_number") or 0, str(q.get("id")))

        all_questions.sort(key=_sort_key)

        total = len(all_questions)
        offset = (page - 1) * page_size
        page_questions = all_questions[offset : offset + page_size]

        if not page_questions:
            return {**empty, "exam_id": exam_id, "total": total}

        # 4. Fetch options for this page
        page_q_ids = [q["id"] for q in page_questions]
        option_rows = (
            sb.table("pyq_options")
            .select("id, question_id, option_label, option_text, is_correct")
            .in_("question_id", page_q_ids)
            .order("option_label")
            .limit(page_size * 10)
            .execute()
            .data
            or []
        )
        options_by_qid: dict[str, list[dict]] = {}
        for opt in option_rows:
            options_by_qid.setdefault(opt["question_id"], []).append(
                {
                    "id": opt["id"],
                    "label": opt["option_label"],
                    "text": opt["option_text"],
                    "is_correct": opt["is_correct"],
                }
            )

        # 5. Topic tags, topic names and subjects for this page.
        page_tags = _verified_tags(page_q_ids)
        tags_by_qid: dict[str, list[str]] = {}
        for tag in page_tags:
            if tag.get("topic_id"):
                tags_by_qid.setdefault(tag["question_id"], []).append(tag["topic_id"])
        page_primary = pyq_learner.single_primary_topics(page_tags)
        topic_meta = pyq_learner.load_topics(sb, [t["topic_id"] for t in page_tags if t.get("topic_id")])
        subject_meta = pyq_learner.load_subject_names(
            sb, [t.get("subject_id") for t in topic_meta.values()]
        )

        # 6. Shape output
        items = []
        for q in page_questions:
            paper = paper_meta.get(q.get("pyq_paper_id") or "", {})
            raw_phase = phase_meta.get(paper.get("exam_phase_id") or "", {})
            q_phase_key = group_by_paper.get(paper.get("id") or "")
            # {id, name} pairs: an unresolved topic drops its whole pair, so a
            # name can never slide onto a neighbouring id.
            seen_topics: set[str] = set()
            q_topics = []
            for tid in tags_by_qid.get(q["id"], []):
                name = (topic_meta.get(tid) or {}).get("name")
                if name and tid not in seen_topics:
                    seen_topics.add(tid)
                    q_topics.append({"id": tid, "name": name})
            # Subject from the single primary tag only (the summary's rule).
            subj_id = (topic_meta.get(page_primary.get(q["id"]) or "") or {}).get("subject_id")
            subj_name = subject_meta.get(subj_id) if subj_id else None
            items.append(
                {
                    "id": q["id"],
                    "paper_id": q["pyq_paper_id"],
                    "paper_year": paper.get("year"),
                    "paper_date": paper.get("paper_date"),
                    "shift": paper.get("shift"),
                    "phase_id": paper.get("exam_phase_id"),
                    "phase_slug": raw_phase.get("phase_slug"),
                    "phase_key": q_phase_key,
                    "phase_name": group_label.get(q_phase_key) or raw_phase.get("phase_name"),
                    "subject_id": subj_id if subj_name else None,
                    "subject_name": subj_name,
                    "topics": q_topics,
                    "question_number": q.get("question_number"),
                    "question_text": q.get("question_text"),
                    "question_type": q.get("question_type"),
                    "difficulty": q.get("observed_difficulty"),
                    "explanation": q.get("explanation_text"),
                    "options": options_by_qid.get(q["id"], []),
                }
            )

        return {
            "exam_id": exam_id,
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "verified_only": True,
        }

    except Exception as exc:  # noqa: BLE001
        logger.exception("pyqs list failed for %s", slug)
        return {**empty, "exam_id": exam_id, "error": str(exc)[:200]}


# The explorer's Practice buttons launch with this cap (the launcher's maximum),
# so availability is judged over the same slice the launch would freeze.
_TOPIC_PRACTICE_LIMIT = 200


def _topic_practice_availability(
    sb: Any, exam_id: str, topic_ids: list[str]
) -> tuple[set[str], set[str]]:
    """``(practiceable, practiceable_rollup)`` for the explorer's topic rows.

    Best-effort: availability is a convenience on a read endpoint, so a probe
    failure hides the Practice buttons rather than failing the summary.
    """
    try:
        plain = practiceable_topic_ids(
            sb, exam_id=exam_id, topic_ids=topic_ids, limit=_TOPIC_PRACTICE_LIMIT
        )
    except Exception:  # noqa: BLE001
        logger.warning("pyq-summary: topic practice probe failed", exc_info=True)
        plain = set()
    try:
        rollup = practiceable_rollup_topic_ids(
            sb, exam_id=exam_id, parent_ids=topic_ids, limit=_TOPIC_PRACTICE_LIMIT
        )
    except Exception:  # noqa: BLE001
        logger.warning("pyq-summary: roll-up practice probe failed", exc_info=True)
        rollup = set()
    return plain, rollup


@router.get("/exams/{slug}/pyq-summary")
def get_exam_pyq_summary(
    slug: str,
    _user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    """Verified-only PYQ distribution for the subject-first PYQ Explorer.

    Built over the learner paper set (``pyq_learner``): totals, ``by_year``,
    ``by_phase`` (one row per ``(phase_order, stream_id)`` group), ``by_subject``
    and ``by_topic`` (parent topic with its microtopics, the years each
    appeared, and whether topic practice can launch). ``recall_basis`` tells the
    page whether to show the memory-based disclosure. Fails closed to empty
    arrays so a read error never crashes the learner UI.

    Nothing internal is returned: no projection/practice-ready counts, no
    per-paper cards, no difficulty split, and no bucket for questions that lack
    a year, a phase or a primary tag.
    """
    sb = get_supabase_admin()
    empty = {
        "exam_id": None,
        "verified_only": True,
        "totals": {"papers": 0, "questions": 0},
        "years_available": [],
        "recall_basis": None,
        "by_year": [],
        "by_phase": [],
        "by_subject": [],
        "by_topic": [],
    }

    try:
        rows = (
            sb.table("exams").select("id, slug").eq("slug", slug).limit(1).execute().data or []
        )
        exam_row = rows[0] if rows else None
    except Exception as exc:  # noqa: BLE001
        logger.warning("pyq-summary exam lookup failed for %s: %s", slug, exc)
        return empty
    if not exam_row or not exam_row.get("id"):
        return empty
    exam_id = exam_row["id"]

    try:
        papers, questions = pyq_learner.load_learner_paper_set(sb, exam_id)
        if not papers:
            return {**empty, "exam_id": exam_id}
        paper_by_id = {p["id"]: p for p in papers}

        phase_meta = pyq_learner.load_phase_meta(sb, papers)
        phase_groups, group_by_paper = pyq_learner.group_phases(papers, phase_meta)

        question_topic = pyq_learner.load_primary_topics(sb, [q["id"] for q in questions])
        topics = pyq_learner.load_topics(sb, question_topic.values())
        subject_names = pyq_learner.load_subject_names(
            sb, [t.get("subject_id") for t in topics.values()]
        )
        by_subject, subject_by_q = pyq_learner.build_subject_rows(
            question_topic, topics, subject_names
        )

        year_by_q: dict[str, Any] = {}
        year_q: dict[int, int] = {}
        year_p: dict[int, set] = {}
        phase_q: dict[str, int] = {}
        for q in questions:
            pid = q.get("pyq_paper_id")
            paper = paper_by_id.get(pid)
            if not paper:
                continue
            y = paper.get("year")
            year_by_q[q["id"]] = y
            if y is not None:
                year_q[y] = year_q.get(y, 0) + 1
                year_p.setdefault(y, set()).add(pid)
            key = group_by_paper.get(pid)
            if key:
                phase_q[key] = phase_q.get(key, 0) + 1

        by_year = [
            {"year": y, "questions": year_q[y], "papers": len(year_p[y])}
            for y in sorted(year_q, reverse=True)
        ]
        by_phase = [
            {
                "phase_key": g["phase_key"],
                "phase_name": g["phase_name"],
                "questions": phase_q.get(g["phase_key"], 0),
            }
            for g in phase_groups
            if g["phase_name"] and phase_q.get(g["phase_key"])
        ]

        practiceable, practiceable_rollup = _topic_practice_availability(
            sb, exam_id, list(topics)
        )
        by_topic = pyq_learner.build_topic_rows(
            question_topic, subject_by_q, topics, year_by_q,
            practiceable=practiceable, practiceable_rollup=practiceable_rollup,
        )

        return {
            "exam_id": exam_id,
            "verified_only": True,
            "totals": {"papers": len(papers), "questions": len(questions)},
            "years_available": pyq_learner.years_available(papers),
            "recall_basis": pyq_learner.recall_basis(papers),
            "by_year": by_year,
            "by_phase": by_phase,
            "by_subject": by_subject,
            "by_topic": by_topic,
        }
    except Exception as exc:  # noqa: BLE001
        logger.exception("pyq-summary failed for %s", slug)
        return {**empty, "exam_id": exam_id, "error": str(exc)[:200]}


#: Which subject each exam's reachability series is about.
#:
#: The trend is one paper's series, not the exam's. Without this, eligibility
#: alone decided membership — and it stopped separating the papers once CSAT
#: acquired non-uniform observed_difficulty, so three CSAT papers joined the
#: nine Prelims GS-I ones, two of them landing on years the GS-I series already
#: occupied. The chart then drew twelve points at nine x-positions and jumped
#: vertically at 2023 and 2024.
#:
#: The value is a subject id because that is what the reliable discriminators
#: resolve to — the question's section, or its primary tag's topic. NOT
#: section_label: the CSAT papers carry three different spellings of it and two
#: carry NULL.
# Pins one exam's reachability series to a single subject, so the chart plots
# one paper family rather than every eligible paper of the exam.
#
# NOT THE ANSWER TO A CROWDED AXIS. It has one entry and should keep close to
# one: pinning discards every paper outside the subject, so it only earns its
# place where the exam genuinely has one canonical series and the rest are
# different exams wearing the same name. UPSC qualifies — GS Paper I is the
# series, CSAT is a separate qualifying paper that happened to collide on the
# x-axis. NABARD, SEBI, IFSCA and PFRDA do not: their papers are all part of the
# same exam, and choosing one subject would be an editorial claim the data does
# not support, dropping 40 of NABARD's 41 papers to tidy the rendering.
#
# An exam whose axis is crowded because it genuinely has many papers is a layout
# problem — a wider card, horizontal scroll, grouping by phase — and belongs in
# the chart, not here. ReachabilityTrendCard gives each paper its own category
# when a year holds more than one, which is correct but not by itself roomy.
REACHABILITY_SERIES_SUBJECT: dict[str, str] = {
    # UPSC CSE — General Studies Paper I.
    "upsc-cse": "09db7afb-0864-46c9-b900-1510b60c0011",
}


@router.get("/exams/{slug}/reachability")
def get_exam_reachability(
    slug: str,
    phase_id: str | None = Query(
        None,
        description=(
            "Optional NARROWING filter. exam_phases has no unique constraint "
            "and UPSC's GS-I series spans two phase ids, so passing one here "
            "splits a continuous series."
        ),
    ),
    subject_id: str | None = Query(
        None,
        description=(
            "Pins the series to one subject, overriding the per-exam default. "
            "Papers holding a foreign subject are excluded and counted under "
            "excluded.off_subject."
        ),
    ),
    _user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    """Per-paper reachability band counts for the exam's ASSESSED papers.

    Eligibility is computed per paper, never allowlisted: every verified
    question must carry a non-NULL ``observed_difficulty`` and the paper must
    hold more than one distinct band. A paper that is entirely NULL was never
    assessed; a uniform one carries the August 2026 bulk-import default. Both
    are excluded and counted in ``excluded`` so the caller can say which.

    Fails closed to an empty ``papers`` list — the caller renders an empty
    state rather than a chart built on a partial read.
    """
    sb = get_supabase_admin()
    empty = {
        "exam_id": None,
        "exam_slug": slug,
        "verified_only": True,
        "bands": list(REACHABILITY_BANDS),
        "subject_id": None,
        "papers": [],
        "excluded": {
            "not_assessed": 0,
            "uniform": 0,
            "unrecognised": 0,
            "off_subject": 0,
        },
        "papers_considered": 0,
    }
    try:
        rows = (
            sb.table("exams").select("id, slug").eq("slug", slug).limit(1).execute().data or []
        )
        exam_row = rows[0] if rows else None
    except Exception as exc:  # noqa: BLE001
        logger.warning("reachability exam lookup failed for %s: %s", slug, exc)
        return empty
    if not exam_row or not exam_row.get("id"):
        return empty

    payload = exam_reachability(
        sb,
        exam_row["id"],
        phase_id,
        subject_id or REACHABILITY_SERIES_SUBJECT.get(slug),
    )
    payload["exam_slug"] = slug
    for paper in payload.get("papers", []):
        paper["set_label"] = _pyq_paper_set_label(
            {"set_code": paper.pop("set_code", None), "paper_set": paper.pop("paper_set", None)}
        )
    return payload


@router.get("/exams/{slug}/csat-composition")
def get_exam_csat_composition(
    slug: str,
    _user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    """What each CSAT paper of this exam was made of, by topic.

    COMPOSITION, NOT DIFFICULTY. The reachability trend measures how reachable
    a question was from standard preparation, against a rubric written for
    UPSC GS-I; it does not transfer to CSAT, and CSAT's stored
    ``observed_difficulty`` was assigned by keyword rule rather than judged
    against any rubric. Nothing in this payload reports difficulty.

    The series is scoped by the subject of each question's verified PRIMARY tag
    — never by ``exam_phase_id`` (the four papers sit on three phases) and never
    by ``section_label`` (three spellings, two NULLs). Papers that are not
    verified never appear, which is what excludes the rejected 2026 paper
    superseded by another.

    Returns ``papers: []`` for an exam with no CSAT series, so the caller
    renders no section at all rather than an empty one.
    """
    sb = get_supabase_admin()
    subject_ids = CSAT_SERIES_BY_EXAM_SLUG.get(slug, ())
    empty = {
        "exam_id": None,
        "exam_slug": slug,
        "verified_only": True,
        "subject_ids": list(subject_ids),
        "subjects": [],
        "papers": [],
        "topics": [],
        "papers_considered": 0,
    }
    if not subject_ids:
        return empty
    try:
        rows = (
            sb.table("exams").select("id, slug").eq("slug", slug).limit(1).execute().data or []
        )
        exam_row = rows[0] if rows else None
    except Exception as exc:  # noqa: BLE001
        logger.warning("csat composition exam lookup failed for %s: %s", slug, exc)
        return empty
    if not exam_row or not exam_row.get("id"):
        return empty

    payload = subject_composition_series(sb, exam_row["id"], subject_ids)
    payload["exam_slug"] = slug
    for paper in payload.get("papers", []):
        paper["set_label"] = _pyq_paper_set_label(
            {"set_code": paper.pop("set_code", None), "paper_set": paper.pop("paper_set", None)}
        )
    return payload


@router.get("/pyq-papers/{paper_id}/composition")
def get_pyq_paper_composition(
    paper_id: str,
    _user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    """Verified primary-tag topic distribution for one verified paper.

    A different question from reachability, off a different column, with its
    own eligibility: a paper qualifies here when its questions carry primary
    topic tags, whether or not difficulty was ever assessed. ``tag_level`` says
    whether those tags sit at microtopic or top-level topic, because the two
    are not equivalent and must not be presented as if they were.
    """
    sb = get_supabase_admin()
    payload = paper_composition(sb, paper_id)
    payload["set_label"] = _pyq_paper_set_label(
        {"set_code": payload.pop("set_code", None), "paper_set": payload.pop("paper_set", None)}
    )
    if not payload.get("found"):
        raise HTTPException(status_code=404, detail="verified pyq_paper not found")
    return payload


def _trap_drill_exam_id(sb: Any, slug: str) -> str | None:
    try:
        rows = (
            sb.table("exams").select("id, slug").eq("slug", slug).limit(1).execute().data
            or []
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("trap_drill exam lookup failed for %s: %s", slug, exc)
        return None
    return (rows[0] if rows else {}).get("id")


def _trap_drill_summary(exam_id: str | None, topic_id: str | None, seed: int | None) -> dict[str, Any]:
    return {
        "exam_id": exam_id,
        "topic_id": topic_id,
        "verified_only": True,
        "question_count": 0,
        "total_pool_size": 0,
        "trap_annotated_pool_size": 0,
        "drill_seed": seed,
        "adaptive": False,
        "personalised_for_user": False,
    }


@router.get("/exams/{slug}/trap-drill")
def get_trap_drill(
    slug: str,
    topic_id: str | None = Query(None),
    size: int = Query(5, ge=1, le=15),
    seed: int | None = Query(None, ge=1, le=2**31 - 1),
    user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    """Summary of the drill a ``/trap-drill/start`` would launch: pool sizes,
    the pick count and the effective seed. TRAP-1: no questions, options,
    keys or insights — the drill itself is delivered as a practice attempt
    and graded by the check route."""
    sb = get_supabase_admin()
    exam_id = _trap_drill_exam_id(sb, slug)
    if not exam_id:
        return _trap_drill_summary(None, topic_id, seed)
    try:
        drill = build_trap_drill(
            sb,
            exam_id,
            topic_id=topic_id,
            size=size,
            seed=seed,
            user_id=(user or {}).get("id"),
            projected_only=True,
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("trap_drill build failed for %s", slug)
        return {**_trap_drill_summary(exam_id, topic_id, seed), "error": str(exc)[:200]}
    return {
        "exam_id": drill.get("exam_id"),
        "topic_id": drill.get("topic_id"),
        "verified_only": True,
        "question_count": len(drill.get("questions") or []),
        "total_pool_size": drill.get("total_pool_size", 0),
        "trap_annotated_pool_size": drill.get("trap_annotated_pool_size", 0),
        "drill_seed": drill.get("drill_seed"),
        "adaptive": drill.get("adaptive", False),
        "personalised_for_user": drill.get("personalised_for_user", False),
        **({"adaptive_summary": drill["adaptive_summary"]} if "adaptive_summary" in drill else {}),
    }


class TrapDrillStartBody(BaseModel):
    topic_id: UUID | None = None
    size: int = Field(5, ge=1, le=15)
    seed: int | None = Field(None, ge=1, le=2**31 - 1)


@router.post("/exams/{slug}/trap-drill/start", dependencies=[Depends(limit_user("mock.start"))])
def start_trap_drill(
    slug: str,
    body: TrapDrillStartBody,
    user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    """TRAP-1: start the trap drill as an ``interactive_practice`` attempt in
    ``practise`` presentation. Selection is the drill's own (annotated-first,
    adaptive, fallback) over projected questions; open the returned
    ``attempt_id`` through ``/api/study/mocks/attempts`` and check each answer
    on the check route. 409 when no projected question qualifies."""
    user_id = (user or {}).get("id")
    if not user_id:
        raise HTTPException(status_code=401, detail="Not authenticated")
    # PLAN-GATE-1: the drill is interactive practice — it needs practice quota
    # left to start, and each answer counts when it is checked.
    plan_limits.require_remaining(user, plan_limits.PRACTICE_Q)
    sb = get_supabase_admin()
    exam_id = _trap_drill_exam_id(sb, slug)
    if not exam_id:
        raise HTTPException(status_code=404, detail="Unknown exam slug")
    try:
        result = start_trap_drill_practice(
            sb,
            user_id=user_id,
            exam_id=exam_id,
            topic_id=str(body.topic_id) if body.topic_id else None,
            size=body.size,
            seed=body.seed,
        )
    except PracticeInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except RuntimeError:
        logger.exception("trap_drill start failed user=%s exam=%s", user_id, exam_id)
        raise HTTPException(status_code=500, detail="Could not start the trap drill.")
    if result.get("outcome") == "empty_pool":
        raise HTTPException(status_code=409, detail="No trap drill is ready for this exam yet.")
    record_event(sb, user_id, "practice_started", {"kind": "trap_drill"})
    return {
        "attempt_id": result.get("attempt_id"),
        "question_count": result.get("question_count"),
        "expires_at": result.get("expires_at"),
        "exam_id": exam_id,
        "drill_seed": result.get("drill_seed"),
        "total_pool_size": result.get("total_pool_size"),
        "trap_annotated_pool_size": result.get("trap_annotated_pool_size"),
    }


@router.post("/exams/{slug}/trap-drill/attempts", status_code=410)
def post_trap_drill_attempts(slug: str) -> dict[str, Any]:
    """Retired (TRAP-1). Drill answers are graded and recorded by the server
    on the practice check route; a client-reported result is not accepted."""
    raise HTTPException(
        status_code=410,
        detail="Trap drill answers are now checked on the server. Start the drill with /trap-drill/start.",
    )


@router.get("/exams/{slug}/eligibility-rules")
def get_exam_eligibility_rules(
    slug: str,
    _user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    """Verified eligibility rules: baseline + the current verified cycle (ELIG-1)."""
    from app.exam_eligibility.public_rules import public_eligibility_rules

    return public_eligibility_rules(get_supabase_admin(), slug)


@router.get("/exams/{slug}/eligibility/requirements")
def get_exam_eligibility_requirements(
    slug: str,
    stream: str | None = Query(default=None, max_length=120),
    user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    """What this exam asks of the signed-in aspirant (ELIG-UI-1 L1): age window
    and relaxations, qualification paths with the percentage required of them,
    attempts, reserved posts, missing profile inputs and the evaluator's
    verdict for the stream. Verified rules of the governing cycle only."""
    from app.exam_eligibility.requirements import personal_requirements

    out = personal_requirements(get_supabase_admin(), slug, user["id"], stream)
    if out is None:
        raise HTTPException(status_code=404, detail="Exam not found")
    return out


#: The notification viewer's signed URL never outlives ten minutes.
ELIGIBILITY_DOCUMENT_URL_MAX_TTL_SECONDS = 600


@router.get("/eligibility-documents/{document_id}/url")
def get_eligibility_document_url(
    document_id: UUID,
    _user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    """A short-lived signed URL for a notification PDF (ELIG-UI-1 L2).

    Served only for a document that is the source of at least one VERIFIED
    eligibility rule; anything else is 404. The file is never public: the URL
    expires within ten minutes.
    """
    from app.core.config import get_settings
    from app.exam_eligibility.public_rules import linked_document

    sb = get_supabase_admin()
    link = linked_document(sb, str(document_id))
    if link is None:
        raise HTTPException(status_code=404, detail="Document not found")
    try:
        rows = (
            sb.table("document_assets")
            .select("id, title, storage_bucket, storage_path, mime_type, page_count")
            .eq("id", str(document_id)).limit(1).execute().data or []
        )
    except Exception:  # noqa: BLE001
        logger.exception("eligibility document read failed")
        raise HTTPException(status_code=503, detail="Document is unavailable right now")
    if not rows or not rows[0].get("storage_bucket") or not rows[0].get("storage_path"):
        raise HTTPException(status_code=404, detail="Document not found")
    row = rows[0]
    ttl = max(60, min(int(get_settings().LIBRARY_DOWNLOAD_URL_TTL_SECONDS),
                      ELIGIBILITY_DOCUMENT_URL_MAX_TTL_SECONDS))
    try:
        signed = sb.storage.from_(row["storage_bucket"]).create_signed_url(row["storage_path"], ttl)
    except Exception as exc:  # noqa: BLE001
        logger.exception("create_signed_url failed")
        raise HTTPException(status_code=502, detail="Storage error") from exc
    url = signed.get("signed_url") or signed.get("signedUrl") or signed.get("signedURL") or ""
    if not url:
        raise HTTPException(status_code=502, detail="Storage did not return a signed URL")
    return {
        "document_id": str(document_id),
        "title": row.get("title"),
        "page_count": row.get("page_count"),
        "url": url,
        "expires_in": ttl,
        "original_url": link["original_url"],
    }


@router.get("/exams/{slug}/documents")
def get_exam_documents(
    slug: str,
    _user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    """Return verified exam documents grouped by doc_type, deterministic order."""
    sb = get_supabase_admin()
    try:
        rows = (
            sb.table("exams").select("id, slug").eq("slug", slug).limit(1).execute().data
            or []
        )
        exam_row = rows[0] if rows else None
    except Exception as exc:  # noqa: BLE001
        logger.warning("exam_documents exam lookup failed for %s: %s", slug, exc)
        exam_row = None
    if not exam_row or not exam_row.get("id"):
        return {
            "exam_id": None,
            "verified_only": True,
            "groups": {},
            "total": 0,
        }
    try:
        docs = (
            sb.table("exam_documents")
            .select("id, doc_type, title, url, cycle_year, valid_from, valid_until")
            .eq("exam_id", exam_row["id"])
            .in_("reviewer_status", ["reviewed", "locked"])
            .order("doc_type", desc=False)
            .order("cycle_year", desc=True, nullsfirst=False)
            .order("title", desc=False)
            .execute()
            .data
        ) or []
    except Exception as exc:  # noqa: BLE001
        logger.exception("exam_documents fetch failed for %s", slug)
        return {
            "exam_id": exam_row["id"],
            "verified_only": True,
            "groups": {},
            "total": 0,
            "error": str(exc)[:200],
        }
    groups: dict[str, list[dict[str, Any]]] = {}
    for d in docs:
        dt = d["doc_type"]
        groups.setdefault(dt, []).append(d)
    return {
        "exam_id": exam_row["id"],
        "verified_only": True,
        "groups": groups,
        "total": len(docs),
    }


@router.get("/exams/{slug}/trap-drill/streak")
def get_trap_drill_streak(
    slug: str,
    user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    """Return the user's drill streak for this exam.

    Always returns a payload (zeros when there's nothing logged yet)
    so the UI can render a neutral empty state without an extra
    request-shape branch.
    """
    sb = get_supabase_admin()
    exam_row = None
    try:
        rows = (
            sb.table("exams").select("id, slug").eq("slug", slug).limit(1).execute().data
            or []
        )
        exam_row = rows[0] if rows else None
    except Exception as exc:  # noqa: BLE001
        logger.warning("trap_drill streak exam lookup failed for %s: %s", slug, exc)
    user_id = (user or {}).get("id")
    if not user_id or not exam_row or not exam_row.get("id"):
        return {
            "exam_id": exam_row["id"] if exam_row else None,
            "current_streak_days": 0,
            "longest_streak_days": 0,
            "drills_this_week": 0,
            "total_attempts": 0,
            "last_attempt_at": None,
        }
    streak = drill_streak(sb, user_id=user_id, exam_id=exam_row["id"])
    return {"exam_id": exam_row["id"], **streak}
