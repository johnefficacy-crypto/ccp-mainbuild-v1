"""PYQ paper inventory + difficulty heatmap (Phase 12).

Surfaces only PYQ papers whose ``trust_status='verified'`` and questions
whose ``reviewer_status='verified'``. The heatmap counts verified
questions by (subject, observed_difficulty) so admins/aspirants can see
where prep weight should sit.
"""
from __future__ import annotations

import logging
from typing import Any, Callable
from app.common.pagination import chunks, paginate
from app.exam_intelligence import pyq_learner

logger = logging.getLogger("career_copilot.exam_intelligence.pyq_papers")

_DIFFICULTY_BUCKETS = ("easy", "medium", "hard", "unknown")

_PAGE = 1000   # rows per pagination page (matches coverage.py / score_snapshots.py)
_BATCH = 250   # max ids per IN() filter (PostgREST URL-length ceiling)


def _safe(call: Callable[[], Any], default: Any = None) -> Any:
    try:
        return call()
    except Exception as exc:  # noqa: BLE001
        logger.warning("pyq_papers read failed: %s", exc)
        return default


def _chunks(items: list[Any], n: int) -> list[list[Any]]:
    return chunks(items, n)


def _paginate(build_query: Callable[[int, int], Any]) -> list[dict[str, Any]]:
    """Fetch every row for *build_query* via deterministic range pagination.

    ``build_query(from_n, to_n)`` returns the rows for the inclusive
    ``[from_n, to_n]`` slice and MUST carry a stable ``.order(...)`` key so the
    server-side row cap (Supabase ``db-max-rows``) can never sample an
    arbitrary, non-overlapping subset between successive pages — the defect
    that made this module's counts and breakdowns disagree with each other.
    Stops at the first short page or on a read failure (partial result — same
    graceful-degradation contract as ``_safe``).
    """
    return paginate(
        lambda a, b: _safe(lambda: build_query(a, b), default=None),
        page_size=_PAGE,
        table="pyq_papers",
    ).rows


def _normalize_difficulty(value: Any) -> str:
    """Bucket a stored ``observed_difficulty`` for the read-side heatmap.

    The canonical write set is easy/medium/hard — enforced at every writer
    (``admin_exam_intel_cms.py``, ``pyq_bulk_import.py``, both admin
    dropdowns). Nothing can write the aliases below any more.

    They are kept deliberately, as read-side tolerance for rows written
    before that enforcement landed: the corpus still holds at least one
    ``medium_high`` and may hold ``very_hard``. Dropping the aliases would
    not make those rows canonical, it would move them into ``unknown`` and
    lose the operator's stated judgement for no gain — this heatmap
    describes the PYQ corpus as reviewed, not the projected practice bank.

    Note the aliases do NOT agree with migration 239's projection, which
    coerces every non-canonical value to ``medium``. That disagreement is
    the reason the write set was narrowed; it is not resolvable here
    without editing the projection, which is inside the content hash.
    Delete this whole alias block once the corpus holds no non-canonical
    value and ``pyq_questions.observed_difficulty`` carries a CHECK.
    """
    if not value:
        return "unknown"
    text = str(value).strip().lower()
    if text in _DIFFICULTY_BUCKETS:
        return text
    if text in ("e", "easy_low", "easy_mid"):
        return "easy"
    if text in ("m", "moderate", "medium_high"):
        return "medium"
    if text in ("h", "tough", "very_hard"):
        return "hard"
    return "unknown"


def verified_pyq_papers(supabase: Any, exam_id: str) -> list[dict[str, Any]]:
    """Return the learner paper set for ``exam_id``, newest first.

    The set is ``pyq_learner.load_learner_paper_set`` — verified, not thematic
    or retired, with at least one verified question — the same one the PYQ
    Explorer counts, so the "Past papers" list and the explorer agree.
    ``subject_name`` is the most common primary-tag subject among the paper's
    questions (``None`` when none resolves). Degrades to ``[]`` on a read
    failure.
    """
    if not exam_id:
        return []
    try:
        papers, questions = pyq_learner.load_learner_paper_set(supabase, exam_id)
        if not papers:
            return []
        phases = pyq_learner.load_phase_meta(supabase, papers)
        question_topic = pyq_learner.load_primary_topics(supabase, [q["id"] for q in questions])
        topics = pyq_learner.load_topics(supabase, question_topic.values())
        subject_names = pyq_learner.load_subject_names(
            supabase, [t.get("subject_id") for t in topics.values()]
        )
        _, subject_by_q = pyq_learner.build_subject_rows(question_topic, topics, subject_names)
        paper_subject = pyq_learner.dominant_subject_by_paper(questions, subject_by_q)
    except Exception as exc:  # noqa: BLE001
        logger.warning("pyq_papers read failed: %s", exc)
        return []

    out = [
        _paper_entry(
            r,
            phases.get(r.get("exam_phase_id") or "") or {},
            subject_names.get(paper_subject.get(r.get("id")) or ""),
        )
        for r in papers
    ]
    return _newest_first(out)


def _paper_entry(row: dict[str, Any], phase: dict[str, Any], subject_name: Any) -> dict[str, Any]:
    """One ``pyq_papers`` entry of the summary payload."""
    return {
        "id": row.get("id"),
        "year": row.get("year"),
        "paper_date": row.get("paper_date"),
        "shift": row.get("shift"),
        "paper_code": row.get("paper_code"),
        "source_url": row.get("source_url"),
        "source_type": row.get("source_type"),
        "phase_id": row.get("exam_phase_id"),
        "phase_name": phase.get("phase_name"),
        "phase_slug": phase.get("phase_slug"),
        "subject_name": subject_name,
    }


def _newest_first(papers: list[dict[str, Any]]) -> list[dict[str, Any]]:
    papers.sort(key=lambda p: (p.get("year") or 0, p.get("paper_date") or "", str(p.get("id"))), reverse=True)
    return papers


def difficulty_heatmap(supabase: Any, exam_id: str) -> dict[str, Any]:
    """Subject × difficulty count grid built from verified PYQ questions.

    Returns::

        {
          "buckets": ["easy", "medium", "hard", "unknown"],
          "rows": [
            {"subject_id": "...", "subject_name": "Quant",
             "counts": {"easy": 12, "medium": 33, "hard": 8, "unknown": 4},
             "total": 57},
            ...
          ],
          "verified_question_count": 412
        }

    ``verified_question_count`` is the true total of every verified question on
    the exam's verified papers. ``rows`` breaks those down by subject using each
    question's verified **primary** tag, so a verified question with no verified
    primary tag pointing at an active subject is counted in
    ``verified_question_count`` but legitimately excluded from ``rows``.
    Therefore ``sum(row["total"] for row in rows) <= verified_question_count``;
    the two are equal only when every verified question carries such a tag. Both
    are now built from fully range-paginated reads, so the old failure mode —
    the count reflecting one arbitrary truncated sample while ``rows`` reflected
    a different, non-overlapping one — can no longer occur.
    """
    if not exam_id:
        return {"buckets": list(_DIFFICULTY_BUCKETS), "rows": [], "verified_question_count": 0}

    paper_rows = _paginate(
        lambda from_n, to_n: (
            supabase.table("pyq_papers")
            .select("id")
            .eq("exam_id", exam_id)
            .eq("trust_status", "verified")
            .order("id")
            .range(from_n, to_n)
            .execute()
            .data
        )
    )
    paper_ids = [r["id"] for r in paper_rows if r.get("id")]
    if not paper_ids:
        return {"buckets": list(_DIFFICULTY_BUCKETS), "rows": [], "verified_question_count": 0}

    question_rows: list[dict[str, Any]] = []
    for chunk in _chunks(paper_ids, _BATCH):
        question_rows.extend(
            _paginate(
                lambda from_n, to_n, c=chunk: (
                    supabase.table("pyq_questions")
                    .select("id, pyq_paper_id, observed_difficulty, reviewer_status")
                    .in_("pyq_paper_id", c)
                    .eq("reviewer_status", "verified")
                    .order("id")
                    .range(from_n, to_n)
                    .execute()
                    .data
                )
            )
        )
    if not question_rows:
        return {"buckets": list(_DIFFICULTY_BUCKETS), "rows": [], "verified_question_count": 0}

    question_ids = [r["id"] for r in question_rows if r.get("id")]
    difficulty_by_qid = {
        r["id"]: _normalize_difficulty(r.get("observed_difficulty"))
        for r in question_rows
    }

    tag_rows: list[dict[str, Any]] = []
    for chunk in _chunks(question_ids, _BATCH):
        tag_rows.extend(
            _paginate(
                lambda from_n, to_n, c=chunk: (
                    supabase.table("pyq_question_topic_tags")
                    .select("question_id, topic_id, tag_role, reviewer_status")
                    .in_("question_id", c)
                    .eq("reviewer_status", "verified")
                    .eq("tag_role", "primary")
                    .order("id")
                    .range(from_n, to_n)
                    .execute()
                    .data
                )
            )
        )

    # Each question may have multiple primary tags; we keep the first to
    # avoid double-counting subjects against a single question.
    primary_topic_by_qid: dict[str, str] = {}
    for tag in tag_rows:
        qid = tag.get("question_id")
        tid = tag.get("topic_id")
        if not qid or not tid or qid in primary_topic_by_qid:
            continue
        primary_topic_by_qid[qid] = tid

    topic_ids = list(set(primary_topic_by_qid.values()))
    subject_by_topic: dict[str, str] = {}
    if topic_ids:
        topic_rows: list[dict[str, Any]] = []
        for chunk in _chunks(topic_ids, _BATCH):
            topic_rows.extend(
                _paginate(
                    lambda from_n, to_n, c=chunk: (
                        supabase.table("topics")
                        .select("id, subject_id, is_active")
                        .in_("id", c)
                        .order("id")
                        .range(from_n, to_n)
                        .execute()
                        .data
                    )
                )
            )
        subject_by_topic = {
            t["id"]: t["subject_id"]
            for t in topic_rows
            if t.get("id") and t.get("subject_id") and t.get("is_active") is not False
        }

    subject_ids = list(set(subject_by_topic.values()))
    subjects_by_id: dict[str, dict[str, Any]] = {}
    if subject_ids:
        subj_rows: list[dict[str, Any]] = []
        for chunk in _chunks(subject_ids, _BATCH):
            subj_rows.extend(
                _paginate(
                    lambda from_n, to_n, c=chunk: (
                        supabase.table("subjects")
                        .select("id, name, slug, is_active")
                        .in_("id", c)
                        .order("id")
                        .range(from_n, to_n)
                        .execute()
                        .data
                    )
                )
            )
        subjects_by_id = {
            s["id"]: s
            for s in subj_rows
            if s.get("id") and s.get("is_active") is not False
        }

    counts: dict[str, dict[str, int]] = {}
    for qid, difficulty in difficulty_by_qid.items():
        topic_id = primary_topic_by_qid.get(qid)
        subject_id = subject_by_topic.get(topic_id) if topic_id else None
        if not subject_id or subject_id not in subjects_by_id:
            continue
        bucket = counts.setdefault(subject_id, {b: 0 for b in _DIFFICULTY_BUCKETS})
        bucket[difficulty] = bucket.get(difficulty, 0) + 1

    rows: list[dict[str, Any]] = []
    for subject_id, bucket in counts.items():
        subject = subjects_by_id.get(subject_id) or {}
        total = sum(bucket.values())
        rows.append(
            {
                "subject_id": subject_id,
                "subject_name": subject.get("name"),
                "subject_slug": subject.get("slug"),
                "counts": bucket,
                "total": total,
            }
        )
    rows.sort(key=lambda r: r.get("total") or 0, reverse=True)

    return {
        "buckets": list(_DIFFICULTY_BUCKETS),
        "rows": rows,
        "verified_question_count": len(difficulty_by_qid),
    }


# ── EI-PERF-1: one-call aggregates (migration 325) ──────────────────────────
# Same sets and rules as the two helpers above, computed in Postgres so the
# summary makes one call per section instead of paging every verified
# question and tag. Tests compare old and new on a shared fixture.


def _empty_heatmap() -> dict[str, Any]:
    return {"buckets": list(_DIFFICULTY_BUCKETS), "rows": [], "verified_question_count": 0}


def verified_pyq_papers_agg(supabase: Any, exam_id: str) -> list[dict[str, Any]] | None:
    """``verified_pyq_papers(...)`` in one call. ``None`` when the read failed,
    so a caller can tell a failed read from an exam with no papers."""
    if not exam_id:
        return []
    from app.study_os.pyq_practice import is_paper_practiceable  # noqa: PLC0415 - see pyq_learner

    rows = _safe(
        lambda: supabase.rpc("exam_intel_learner_paper_rows", {"p_exam_id": exam_id}).execute().data,
        default=None,
    )
    if not isinstance(rows, list):
        return None
    out = [
        _paper_entry(r, r, r.get("subject_name"))
        for r in rows
        if isinstance(r, dict) and r.get("id") and is_paper_practiceable(r.get("metadata"))
    ]
    return _newest_first(out)


def difficulty_heatmap_agg(supabase: Any, exam_id: str) -> dict[str, Any] | None:
    """``difficulty_heatmap(...)`` in one call. ``None`` when the read failed.

    Postgres returns (subject, raw ``observed_difficulty``) counts; bucketing
    stays here in ``_normalize_difficulty`` so the alias list has one home.
    """
    if not exam_id:
        return _empty_heatmap()
    value = _safe(
        lambda: supabase.rpc("exam_intel_difficulty_cells", {"p_exam_id": exam_id}).execute().data,
        default=None,
    )
    if not isinstance(value, dict):
        return None
    verified_count = int(value.get("verified_question_count") or 0)
    if not verified_count:
        return _empty_heatmap()

    subjects: dict[str, dict[str, Any]] = {}
    for cell in value.get("cells") or []:
        sid = cell.get("subject_id")
        if not sid:
            continue
        entry = subjects.setdefault(sid, {
            "subject_id": sid,
            "subject_name": cell.get("subject_name"),
            "subject_slug": cell.get("subject_slug"),
            "counts": {b: 0 for b in _DIFFICULTY_BUCKETS},
            "_first": (int(cell.get("first_chunk") or 0), str(cell.get("first_question_id") or "")),
        })
        bucket = _normalize_difficulty(cell.get("observed_difficulty"))
        entry["counts"][bucket] += int(cell.get("n") or 0)

    # The Python helper met subjects in question order and kept that order for
    # equal totals; ``_first`` is where each subject was first met.
    ordered = sorted(subjects.values(), key=lambda e: e["_first"])
    rows = [
        {
            "subject_id": e["subject_id"],
            "subject_name": e["subject_name"],
            "subject_slug": e["subject_slug"],
            "counts": e["counts"],
            "total": sum(e["counts"].values()),
        }
        for e in ordered
    ]
    rows.sort(key=lambda r: r.get("total") or 0, reverse=True)
    return {"buckets": list(_DIFFICULTY_BUCKETS), "rows": rows, "verified_question_count": verified_count}
