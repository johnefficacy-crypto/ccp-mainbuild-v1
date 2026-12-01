"""Learner-facing PYQ read model (EI-REDESIGN-1).

One definition of each thing the aspirant PYQ surfaces count, shared by
``/pyq-summary``, ``/pyqs`` and the Competition "Past papers" list so the three
can no longer disagree:

* **Learner paper set (L1)** — ``trust_status='verified'``, not thematic or
  retired, and carrying at least one verified question.
* **Phase groups (L2)** — keyed on ``(phase_order, stream_id)``. ``exam_phases``
  is per cycle, so grouping on the row id (or on ``phase_slug``, which is
  year-suffixed) yields one bar per cycle.
* **Subject / topic of a question (L3)** — the topic of its single verified
  primary tag. A question with primary tags on two different topics is excluded
  from every count, matching ``coverage.verified_pyq_topic_counts``.
* **Topic roll-up (L4)** — a microtopic rolls up to ``topics.parent_topic_id``.

Every read here is ordered, range-paginated and checked against the server's
exact count. A failed or truncated read RAISES (``IncompleteReadError``): each
caller owns its own fail-closed posture (the API handlers return empty
payloads; ``verified_pyq_papers`` degrades to ``[]``).
"""
from __future__ import annotations

from typing import Any, Callable, Iterable

from app.common.pagination import chunks, paginate

_PAGE = 1000   # rows per pagination page (matches the rest of the package)
_BATCH = 250   # max ids per IN() filter (PostgREST URL-length ceiling)

_PAPER_SELECT = (
    "id, exam_id, exam_cycle_id, exam_phase_id, year, paper_date, shift, "
    "paper_code, source_url, source_type, trust_status, metadata"
)


class IncompleteReadError(RuntimeError):
    """A paginated read came back short of the server's own exact count."""


def _paginate(build_query: Callable[[int, int], Any], *, table: str) -> list[dict[str, Any]]:
    """Every row of a range-paginated read, or raise.

    ``build_query(from_n, to_n)`` returns the PostgREST RESPONSE (not ``.data``)
    of a query that asked for ``count="exact"``, so the walk can be checked
    against the server's match total. A walk that failed part-way, or collected
    fewer rows than the server counted, raises instead of returning a prefix —
    a learner count built on a truncated read would be silently wrong.
    """
    walk = paginate(build_query, page_size=_PAGE, table=table, operation="pyq_learner")
    rows = walk.verified_rows(table=table, operation="pyq_learner")
    if rows is None:
        raise IncompleteReadError(f"pyq_learner: incomplete read of {table}")
    return rows


def _read_in(
    supabase: Any, table: str, select: str, column: str, ids: Iterable[Any],
    *, extra: Callable[[Any], Any] | None = None,
) -> list[dict[str, Any]]:
    """``select`` from ``table`` where ``column`` IN ``ids`` — batched + paged."""
    rows: list[dict[str, Any]] = []
    unique = [i for i in dict.fromkeys(ids) if i]
    for chunk in chunks(unique, _BATCH):
        def _page(from_n: int, to_n: int, c: list[Any] = chunk) -> Any:
            q = supabase.table(table).select(select, count="exact").in_(column, c)
            if extra is not None:
                q = extra(q)
            return q.order("id").range(from_n, to_n).execute()
        rows.extend(_paginate(_page, table=table))
    return rows


# ── L1: learner paper set ────────────────────────────────────────────────────


def load_learner_paper_set(
    supabase: Any, exam_id: str
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return ``(papers, questions)`` for the learner paper set of ``exam_id``.

    ``papers`` are the verified, structurally-real papers that carry at least
    one verified question. ``questions`` are those papers' verified questions as
    ``{id, pyq_paper_id}`` rows, so a caller that only needs counts does not
    read the table twice.
    """
    if not exam_id:
        return [], []
    # Imported lazily: pyq_practice imports this package (authored_scope), so a
    # module-level import here is circular whenever pyq_practice loads first.
    from app.study_os.pyq_practice import is_paper_practiceable  # noqa: PLC0415

    papers = _paginate(
        lambda from_n, to_n: (
            supabase.table("pyq_papers")
            .select(_PAPER_SELECT, count="exact")
            .eq("exam_id", exam_id)
            .eq("trust_status", "verified")
            .order("id")
            .range(from_n, to_n)
            .execute()
        ),
        table="pyq_papers",
    )
    papers = [
        p for p in papers
        if p.get("id")
        and p.get("trust_status", "verified") == "verified"  # defense in depth
        and is_paper_practiceable(p.get("metadata"))
    ]
    if not papers:
        return [], []
    questions = _read_in(
        supabase, "pyq_questions", "id, pyq_paper_id, reviewer_status", "pyq_paper_id",
        [p["id"] for p in papers],
        extra=lambda q: q.eq("reviewer_status", "verified"),
    )
    questions = [
        {"id": q["id"], "pyq_paper_id": q.get("pyq_paper_id")}
        for q in questions
        if q.get("id") and q.get("reviewer_status", "verified") == "verified"
    ]
    with_questions = {q["pyq_paper_id"] for q in questions}
    papers = [p for p in papers if p["id"] in with_questions]
    return papers, questions


def recall_basis(papers: list[dict[str, Any]]) -> str | None:
    """``'memory_based'`` / ``'official'`` when every paper agrees, else ``'mixed'``.

    ``None`` for an empty set. Any source type other than the two named ones
    (coaching, community, aggregator, unknown, NULL) makes the set ``'mixed'``:
    it is not official, so the learner disclosure must still show.
    """
    if not papers:
        return None
    kinds = {str(p.get("source_type") or "").strip().lower() for p in papers}
    if kinds == {"memory_based"}:
        return "memory_based"
    if kinds == {"official"}:
        return "official"
    return "mixed"


def years_available(papers: list[dict[str, Any]]) -> list[int]:
    """Distinct non-NULL years of the paper set, ascending."""
    return sorted({p["year"] for p in papers if p.get("year") is not None})


# ── L2: phase groups ─────────────────────────────────────────────────────────


def load_phase_meta(supabase: Any, papers: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """``exam_phases`` rows (with stream name) for the papers' phases, by id."""
    phase_rows = _read_in(
        supabase, "exam_phases",
        "id, phase_slug, phase_name, phase_order, stream_id", "id",
        [p.get("exam_phase_id") for p in papers],
    )
    stream_rows = _read_in(
        supabase, "exam_streams", "id, name", "id",
        [r.get("stream_id") for r in phase_rows],
    )
    stream_names = {s["id"]: s.get("name") for s in stream_rows if s.get("id")}
    return {
        r["id"]: {**r, "stream_name": stream_names.get(r.get("stream_id"))}
        for r in phase_rows
        if r.get("id")
    }


def phase_group_key(phase: dict[str, Any] | None) -> str | None:
    """Stable string key for a phase row's ``(phase_order, stream_id)`` group."""
    if not phase:
        return None
    order = phase.get("phase_order")
    return f"{'' if order is None else order}:{phase.get('stream_id') or ''}"


def group_phases(
    papers: list[dict[str, Any]], phase_meta: dict[str, dict[str, Any]]
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """Group the paper set's phases on ``(phase_order, stream_id)``.

    Returns ``(groups, key_by_paper_id)``. Each group is
    ``{phase_key, phase_name, phase_order, stream_id}`` sorted by ``phase_order``.
    ``phase_name`` is the group's most common spelling; the stream name is
    appended only when the paper set spans more than one distinct non-NULL
    stream. Papers with no resolvable phase belong to no group.
    """
    key_by_paper: dict[str, str] = {}
    members: dict[str, list[dict[str, Any]]] = {}
    for p in papers:
        phase = phase_meta.get(p.get("exam_phase_id") or "")
        key = phase_group_key(phase)
        if key is None:
            continue
        key_by_paper[p["id"]] = key
        members.setdefault(key, []).append(phase)

    streams = {ph.get("stream_id") for rows in members.values() for ph in rows if ph.get("stream_id")}
    show_stream = len(streams) > 1

    groups: list[dict[str, Any]] = []
    for key, rows in members.items():
        names: dict[str, int] = {}
        for ph in rows:
            name = (ph.get("phase_name") or "").strip()
            if name:
                names[name] = names.get(name, 0) + 1
        label = min(names, key=lambda n: (-names[n], n)) if names else None
        first = rows[0]
        if label and show_stream and first.get("stream_id") and first.get("stream_name"):
            label = f"{label} — {first['stream_name']}"
        groups.append(
            {
                "phase_key": key,
                "phase_name": label,
                "phase_order": first.get("phase_order"),
                "stream_id": first.get("stream_id"),
            }
        )
    groups.sort(
        key=lambda g: (
            g["phase_order"] is None, g["phase_order"] or 0,
            g["phase_name"] or "", g["phase_key"],
        )
    )
    return groups, key_by_paper


# ── L3: one primary topic per question ───────────────────────────────────────


def single_primary_topics(tags: Iterable[dict[str, Any]]) -> dict[str, str]:
    """``{question_id: topic_id}`` from verified primary tags.

    A question whose primary tags name two or more different topics is
    ambiguous and is left out entirely (the ``coverage.py`` contract).
    """
    by_q: dict[str, set[str]] = {}
    for t in tags:
        if t.get("tag_role") != "primary":
            continue
        if t.get("reviewer_status", "verified") != "verified":
            continue
        qid, tid = t.get("question_id"), t.get("topic_id")
        if qid and tid:
            by_q.setdefault(qid, set()).add(tid)
    return {qid: next(iter(tids)) for qid, tids in by_q.items() if len(tids) == 1}


def load_primary_topics(supabase: Any, question_ids: Iterable[str]) -> dict[str, str]:
    """Read verified primary tags for ``question_ids`` and apply the L3 rule."""
    tags = _read_in(
        supabase, "pyq_question_topic_tags",
        "id, question_id, topic_id, tag_role, reviewer_status", "question_id",
        question_ids,
        extra=lambda q: q.eq("reviewer_status", "verified").eq("tag_role", "primary"),
    )
    return single_primary_topics(tags)


def load_topics(supabase: Any, topic_ids: Iterable[str]) -> dict[str, dict[str, Any]]:
    """Topic rows by id, including each requested topic's parent row."""
    select = "id, name, subject_id, parent_topic_id, level"
    rows = _read_in(supabase, "topics", select, "id", topic_ids)
    out = {r["id"]: r for r in rows if r.get("id")}
    missing_parents = {
        r.get("parent_topic_id") for r in out.values()
        if r.get("parent_topic_id") and r.get("parent_topic_id") not in out
    }
    if missing_parents:
        for r in _read_in(supabase, "topics", select, "id", missing_parents):
            if r.get("id"):
                out[r["id"]] = r
    return out


def load_subject_names(supabase: Any, subject_ids: Iterable[str]) -> dict[str, str]:
    rows = _read_in(supabase, "subjects", "id, name", "id", subject_ids)
    return {r["id"]: r.get("name") for r in rows if r.get("id")}


# ── L4: topic roll-up ────────────────────────────────────────────────────────


def _by_count_then_name(row: dict[str, Any], name_key: str) -> tuple:
    return (-row["questions"], str(row.get(name_key) or "").lower(), str(row.get("topic_id") or row.get("subject_id")))


def build_subject_rows(
    question_topic: dict[str, str],
    topics: dict[str, dict[str, Any]],
    subject_names: dict[str, str],
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """``(by_subject, subject_by_question)``. No bucket for unmapped questions."""
    subject_by_q: dict[str, str] = {}
    counts: dict[str, int] = {}
    for qid, tid in question_topic.items():
        sid = (topics.get(tid) or {}).get("subject_id")
        if not sid or not subject_names.get(sid):
            continue
        subject_by_q[qid] = sid
        counts[sid] = counts.get(sid, 0) + 1
    rows = [
        {"subject_id": sid, "subject_name": subject_names[sid], "questions": n}
        for sid, n in counts.items()
    ]
    rows.sort(key=lambda r: _by_count_then_name(r, "subject_name"))
    return rows, subject_by_q


def build_topic_rows(
    question_topic: dict[str, str],
    subject_by_question: dict[str, str],
    topics: dict[str, dict[str, Any]],
    year_by_question: dict[str, Any],
    *,
    practiceable: set[str] | frozenset[str] = frozenset(),
    practiceable_rollup: set[str] | frozenset[str] = frozenset(),
) -> list[dict[str, Any]]:
    """``by_topic[]`` — one row per roll-up parent, with its tagged microtopics.

    ``practiceable`` holds ids launchable in level-preserving ``topic`` mode;
    ``practiceable_rollup`` holds parent ids launchable in ``topic_rollup`` mode.
    A parent row that has microtopics launches as a roll-up; a parent without
    any, and every microtopic row, launches as plain ``topic``.
    """
    subject_totals: dict[str, int] = {}
    for sid in subject_by_question.values():
        subject_totals[sid] = subject_totals.get(sid, 0) + 1

    parents: dict[str, dict[str, Any]] = {}
    for qid, tid in question_topic.items():
        sid = subject_by_question.get(qid)
        topic = topics.get(tid)
        if not sid or not topic:
            continue
        parent_id = topic.get("parent_topic_id") or tid
        parent = topics.get(parent_id)
        if not parent:  # parent row unreadable: the tagged topic stands alone
            parent_id, parent = tid, topic
        key = f"{parent_id}:{sid}"
        row = parents.setdefault(
            key,
            {"topic": parent, "subject_id": sid, "questions": 0, "years": set(), "micro": {}},
        )
        year = year_by_question.get(qid)
        row["questions"] += 1
        if year is not None:
            row["years"].add(year)
        if tid != parent_id:
            micro = row["micro"].setdefault(tid, {"topic": topic, "questions": 0, "years": set()})
            micro["questions"] += 1
            if year is not None:
                micro["years"].add(year)

    out: list[dict[str, Any]] = []
    for row in parents.values():
        parent = row["topic"]
        micro_rows = [
            {
                "topic_id": mid,
                "topic_name": m["topic"].get("name"),
                "questions": m["questions"],
                "years": sorted(m["years"]),
                "practice_enabled": mid in practiceable,
                "practice_mode": "topic",
            }
            for mid, m in row["micro"].items()
        ]
        micro_rows.sort(key=lambda r: _by_count_then_name(r, "topic_name"))
        # topic_rollup only accepts a level='topic' target.
        rollup = bool(micro_rows) and (parent.get("level") or "topic") == "topic"
        total = subject_totals.get(row["subject_id"], 0)
        out.append(
            {
                "topic_id": parent["id"],
                "topic_name": parent.get("name"),
                "subject_id": row["subject_id"],
                "questions": row["questions"],
                "share_of_subject_pct": round(100.0 * row["questions"] / total, 1) if total else 0.0,
                "years": sorted(row["years"]),
                "practice_enabled": (
                    parent["id"] in practiceable_rollup if rollup else parent["id"] in practiceable
                ),
                "practice_mode": "topic_rollup" if rollup else "topic",
                "microtopics": micro_rows,
            }
        )
    out.sort(key=lambda r: _by_count_then_name(r, "topic_name"))
    return out


def dominant_subject_by_paper(
    questions: list[dict[str, Any]], subject_by_question: dict[str, str]
) -> dict[str, str]:
    """``{paper_id: subject_id}`` — the most common subject among a paper's
    questions (ties broken by subject id, so the result is deterministic)."""
    tally: dict[str, dict[str, int]] = {}
    for q in questions:
        sid = subject_by_question.get(q["id"])
        pid = q.get("pyq_paper_id")
        if sid and pid:
            tally.setdefault(pid, {})
            tally[pid][sid] = tally[pid].get(sid, 0) + 1
    return {pid: min(t, key=lambda s: (-t[s], s)) for pid, t in tally.items()}
