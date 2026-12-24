"""PYQ v2 PR-5/6 (slice B) — learner PYQ practice attempt assembly.

Selects VERIFIED, actively-projected PYQ questions from ``mock_question_bank`` by
paper / section / topic and assembles them into an ad-hoc attempt through the
generated-attempt blueprint path (``start_attempt_from_blueprint``, migrations
174/175/178/179). No new attempt schema and no new route: the existing
``/study/mocks/attempts/{id}`` answer / submit / result / review flow serves the
practice attempt unchanged, and PR-5/6 slice A already makes that path render the
projected passage + printed option labels from the frozen snapshot.

Trust / correctness posture:
  * only ``reviewer_status in (verified, published, live)`` bank rows,
  * only rows whose PYQ projection is ``sync_status='active'`` (checked bounded
    to the candidate ids, not the whole table),
  * a practice attempt is single-exam — a set is never assembled across exams
    (topic practice REQUIRES ``exam_id``; any pool that still spans exams is
    rejected),
  * paper / section practice preserves the source PYQ **printed order**
    (``pyq_questions.display_order`` → ``question_number`` → ``source_question_ref``),
  * option/stimulus fidelity is frozen at start via ``_question_snapshot`` and
    the generated loader's fail-closed passage read.
"""
from __future__ import annotations

import logging
import math
import threading
import uuid as _uuid
from concurrent.futures import Future
from typing import Any, Callable
from datetime import datetime, timedelta, timezone

from cachetools import TTLCache

from app.core.request_timing import ContextThreadPoolExecutor as ThreadPoolExecutor
from app.core.errors import DatabaseError
from app.exam_intelligence.authored_scope import (
    apply_authored_filters,
    authored_rows_for_exam,
    resolve_exam_scope,
)
from app.study_os import interaction_meta, learner_cache, mock_exposure
from app.study_os.generated_mock_attempt import _load_questions
from app.study_os.mock_engine import _numeric_answer_spec, _question_snapshot
from app.study_os.topic_leaf import resolve_leaf_topic_id
from app.utils.safe import safe_required
from app.common.pagination import IN_CHUNK, chunks, paginate

logger = logging.getLogger("career_copilot.study_os.pyq_practice")

_SELECTABLE = ("verified", "published", "live")
# max ids per IN() filter (PostgREST URL-length ceiling) — the repo-wide bound
# (`exam_intelligence._BATCH`, `essay_builder._BATCH`, `reachability._BATCH`,
# `pyq_papers._BATCH`). An unchunked `.in_()` over a whole exam's projected bank
# (1000+ uuids ~ 40 KB of query string) overflows the request; the read then
# fails and every fail-closed caller below reports it as "no availability" —
# which is how `practice_ready_count` read 0 for EVERY paper on a healthy corpus.
_ID_BATCH = 250
# rows per range page (Supabase `db-max-rows` server-side cap). A bare `.limit(n)`
# does not defeat it, so bulk reads paginate instead of trusting one response.
_PAGE = 1000
_ATTEMPT_TTL = timedelta(hours=24)
_DEFAULT_LIMIT = 100
_MAX_LIMIT = 200
# practice is a learning mode — no negative marking.
_MARKS_PER_CORRECT = 1.0
_MARKS_PER_WRONG = 0.0

# mode -> (blueprint source tag, mock_question_bank filter column).
# The topic column is nominal: topic mode does not filter on it directly, because
# the projected level lives in `topic_id` OR `microtopic_id` depending on whether
# the row has been re-synced under migration 270 (see _topic_target_or_filter).
_MODES: dict[str, tuple[str, str]] = {
    "paper": ("pyq_practice_paper", "pyq_paper_id"),
    "section": ("pyq_practice_section", "section_id"),
    "topic": ("pyq_practice_topic", "topic_id"),
}
# modes whose learner experience must follow the source paper's printed order.
_SOURCE_ORDERED_MODES = frozenset({"paper", "section"})


class PracticeInputError(ValueError):
    """Bad practice request — mapped to HTTP 422 by the endpoint."""


class RollupTargetError(PracticeInputError):
    """A ``topic_rollup`` target that is not a ``level='topic'`` topics row —
    mapped to HTTP 422 ``{code: 'rollup_target_not_topic'}`` by the endpoint."""

    code = "rollup_target_not_topic"


# ``topic_rollup`` (EI-REDESIGN-1 A1): a top-level topic plus every active
# descendant, practised as one set. It is NOT a key of ``_MODES`` — the existing
# paper/section/topic branches never see it — and it reuses topic mode's
# blueprint source tag, so everything keyed on the source (the
# ``mock_generated_blueprints.source`` CHECK in migration 231, persona signals)
# treats a roll-up attempt exactly as a topic attempt.
ROLLUP_MODE = "topic_rollup"
_ROLLUP_SOURCE = _MODES["topic"][0]
# topics.level is topic -> microtopic -> concept; bounds the descendant walk.
_ROLLUP_MAX_DEPTH = 3

# ``interactive_practice`` (IPL-a): the subject launch freezes this marker and the
# learner's presentation mode into the attempt's template. Selection, tier rules
# and exposure are topic mode's; only the frozen record differs.
INTERACTIVE_PRACTICE_RUNTIME = "interactive_practice"
PRESENTATION_MODES: tuple[str, ...] = ("learn", "practise", "timed")
DEFAULT_PRESENTATION_MODE = "practise"

# PRACTICE-1: difficulty bands of authored rows (``metadata.band``: 1 foundation,
# 2 officer, 3 officer + ``stretch``; QR-d, workbench/corpus/qre/REVIEW.md).
# ``None`` is "mixed": no band filter, today's selection. PYQ rows carry no
# band, so a band-filtered set serves authored rows only.
PRACTICE_BANDS: dict[str, int] = {"foundation": 1, "officer": 2, "stretch": 3}
_BAND_NAMES = {v: k for k, v in PRACTICE_BANDS.items()}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _require_uuid(value: str, field: str) -> None:
    try:
        _uuid.UUID(str(value))
    except (ValueError, TypeError, AttributeError):
        raise PracticeInputError(f"{field} must be a valid UUID") from None


def _chunks(items: list, n: int) -> list[list]:
    return [items[i : i + n] for i in range(0, len(items), n)]


def _read_paged(build, *, op: str) -> list[dict] | None:
    """Range-paginate one PostgREST read. ``None`` on read failure — never a
    partial page set, so a caller can distinguish "empty" from "could not read".

    ``build(from_n, to_n)`` must return the query for the inclusive row slice and
    MUST carry a stable ``.order(...)`` so successive pages partition the result.
    """
    walk = paginate(
        lambda a, b: safe_required(
            lambda: build(a, b).execute(), op=op, log=logger, allow_empty=True
        ),
        page_size=_PAGE,
        operation=op,
    )
    return walk.rows if walk.complete else None


#: PERF-SUBJ-1 (PS-d): the most chunk reads the readiness probe runs at once.
_PROBE_WORKERS = 8


def _run_reads(reads: list[Callable[[], Any]], executor: ThreadPoolExecutor | None) -> list[Any]:
    """Run ``reads`` (each builds its own query) and return their results in
    ``reads`` order, so a merge over them is deterministic whatever order they
    finish in. Sequential without an ``executor``. Any exception propagates."""
    if executor is None or len(reads) < 2:
        return [read() for read in reads]
    return _gather([executor.submit(read) for read in reads])


def _gather(futures: list[Future]) -> list[Any]:
    """Results of ``futures`` in order; the first failure raises once every
    future has finished, so no read is left running behind a failed probe."""
    results: list[Any] = []
    error: BaseException | None = None
    for fut in futures:
        try:
            results.append(fut.result())
        except BaseException as exc:  # noqa: BLE001 — re-raised below, after the rest settle
            error = error or exc
            results.append(None)
    if error is not None:
        raise error
    return results


def exam_authored_scope(sb, exam_id: str | None, *, strict: bool = False):
    """Topic practice's :func:`resolve_exam_scope` for an exam, from the shared
    exam cache (PERF-1: five chained reads that are the same for every learner).

    Only a scope whose every read succeeded is cached. On a failure ``strict``
    raises and otherwise the scope is resolved live, failing closed as before."""
    if not exam_id:
        return resolve_exam_scope(sb, exam_id, include_configured_subjects=True, strict=strict)

    def _load():
        return resolve_exam_scope(sb, exam_id, include_configured_subjects=True, strict=True), True

    try:
        return learner_cache.exam_value(exam_id, "authored_scope", sb, _load)
    except DatabaseError:
        if strict:
            raise
        return resolve_exam_scope(sb, exam_id, include_configured_subjects=True)


def _active_projection_ids(sb, candidate_ids: list[str]) -> frozenset[str]:
    """The subset of ``candidate_ids`` whose PYQ projection is currently active.

    Bounded to the candidate ids (``.in_``) rather than scanning every active
    projection in the table — this is a learner-facing per-click path. Raises on
    read failure (fail-closed): a practice set must never be assembled from a bank
    whose active-projection guard could not be evaluated.

    The id list is chunked at ``_ID_BATCH``. "Bounded to the candidate ids" bounds
    the SCAN, not the URL: the per-click launch path passes ~100 ids, but
    ``practice_ready_counts_by_paper`` / ``practiceable_topic_ids`` pass an entire
    exam's projected bank, which overflows a single request line.
    """
    if not candidate_ids:
        return frozenset()
    found: set[str] = set()
    for part in learner_cache.run_reads(
        *(lambda c=c: _active_projection_chunk(sb, c) for c in _chunks(list(candidate_ids), _ID_BATCH))
    ):
        found.update(part)
    return frozenset(found)


def _active_projection_chunk(sb, chunk: list[str]) -> set[str]:
    """One ``_ID_BATCH`` chunk of :func:`_active_projection_ids`. Raises on failure."""
    rows = safe_required(
        lambda: sb.table("pyq_mock_question_projections")
        .select("mock_question_id")
        .eq("sync_status", "active")
        .in_("mock_question_id", chunk)
        .execute(),
        op="pyq_practice.active_projections",
        log=logger,
        allow_empty=True,
    )
    if rows is None:
        # Fail the WHOLE probe on any chunk failure. A partial union would
        # silently under-report availability instead of surfacing the fault.
        raise RuntimeError("pyq_practice: could not read active PYQ projections")
    return {r["mock_question_id"] for r in rows}


def _printed_order_meta(sb, pyq_question_ids: list[str]) -> dict[str, dict]:
    """Source-order metadata per ``pyq_questions.id`` for printed-order sorting.

    PR-4 did not project the question-level printed order into
    ``mock_question_bank`` (only option/section order), so paper/section practice
    joins back to ``pyq_questions`` for ``display_order`` / ``question_number`` /
    ``source_question_ref``. Fail-closed on read error (paper/section practice
    must not silently fall back to arbitrary id order)."""
    if not pyq_question_ids:
        return {}
    meta: dict[str, dict] = {}
    for chunk in _chunks(list(pyq_question_ids), _ID_BATCH):
        rows = safe_required(
            lambda c=chunk: sb.table("pyq_questions")
            .select("id,display_order,question_number,source_question_ref")
            .in_("id", c)
            .execute(),
            op="pyq_practice.printed_order",
            log=logger,
            allow_empty=True,
        )
        if rows is None:
            raise RuntimeError("pyq_practice: could not read source PYQ printed order")
        meta.update({r["id"]: r for r in rows})
    return meta


def _num(v) -> tuple[int, float]:
    """Sort helper: numeric-first, NULLs/non-numeric last, deterministically."""
    if isinstance(v, bool):  # bool is an int subclass — treat as non-numeric
        return (1, 0.0)
    if isinstance(v, (int, float)):
        return (0, float(v))
    try:
        return (0, float(v))
    except (TypeError, ValueError):
        return (1, 0.0)


def _topic_target_or_filter(target_id: str) -> str:
    """PostgREST OR group for a single topic-mode target, level-agnostic.

    ``mock_question_bank`` carries the projected level in TWO shapes that coexist
    indefinitely (migration 270 re-splits a row only when it is re-synced):

      * pre-270  — the primary tag's topic id is flattened into ``topic_id``
                   whatever its level; ``microtopic_id`` is NULL.
      * post-270 — a microtopic tag writes ``microtopic_id`` = the tag and
                   ``topic_id`` = the tag's PARENT; a top-level tag still writes
                   ``topic_id`` = the tag with ``microtopic_id`` NULL.

    So a locked microtopic target matches ``topic_id`` on unsynced rows and
    ``microtopic_id`` on re-synced ones. This group is deliberately a SUPERSET —
    it cannot express "``topic_id`` = target AND ``microtopic_id`` IS NULL"
    without a nested ``and()`` group — and ``_row_matches_topic_target`` narrows
    it in Python, the same filter-then-re-check posture this module already uses
    for ``valid_until``.
    """
    return f"topic_id.eq.{target_id},microtopic_id.eq.{target_id}"


def _row_matches_topic_target(row: dict, target_id: str) -> bool:
    """Exact-level topic match for one bank row, correct under BOTH row shapes.

    A row that carries a ``microtopic_id`` is a post-270 split row: it belongs to
    that microtopic and to no other level, so it matches only when the target IS
    that microtopic. A row without one is self-describing at whatever level its
    ``topic_id`` names (post-270 top-level, or either level pre-270), so it
    matches its own id.

    Level is PRESERVED, not widened: a top-level target keeps matching its own
    rows and does NOT sweep in its children's. That is the pre-270 behaviour —
    `exam_topic_coverage` locks a topic AT one level, `subjects.py` buckets and
    scores mastery per locked id, and the runtime policy launches practice
    against exactly one locked id — so a top-level lock has never served its
    children's questions, and post-270 (where those children's rows now carry
    the parent in ``topic_id``) is where a naive ``topic_id = target`` would
    start silently doing so.
    """
    return _row_level_id(row) == str(target_id)


def _row_level_id(row: dict) -> str | None:
    """The single coverage-lock id a bank row belongs to, under either shape.

    ``microtopic_id`` when the row carries one (post-270 split row), else its
    ``topic_id``. Never both — a row is practised at exactly one level. This is
    the IPL-p leaf rule; see :func:`app.study_os.topic_leaf.resolve_leaf_topic_id`.
    """
    return resolve_leaf_topic_id(row)


# Authored rows (REG-CORPUS-02) join TOPIC mode only: they carry no paper or
# section, so paper/section practice and the per-paper ready counts stay PYQ-only.
# MCQ and integer (IMP-NUM-2). An integer row is served only with a valid
# ``numeric_answer`` spec (:func:`_authored_servable`); the freeze aborts on an
# MCQ without options/correct option or an integer without a spec.
_AUTHORED_QUESTION_TYPES = ("mcq", "integer")
_AUTHORED_SELECT = (
    "id,pyq_question_id,pyq_paper_id,section_id,topic_id,microtopic_id,"
    "exam_id,reviewer_status,valid_until,pyq_year,source_kind,metadata,"
    "question_type,numeric_answer"
)


# The count path (``authored_topic_counts``) reads only what the eligibility,
# tier and validity rule needs: the authored predicate (source_kind,
# pyq_question_id, exam_id), the practised level (topic_id / microtopic_id),
# status, validity and the tier (``metadata.exam_tier`` only, never the whole
# metadata blob). Reshaped back to ``metadata: {exam_tier}`` after the read.
_AUTHORED_COUNT_SELECT = (
    "id,pyq_question_id,topic_id,microtopic_id,exam_id,reviewer_status,"
    "valid_until,source_kind,question_type,numeric_answer,"
    "exam_tier:metadata->exam_tier"
)


# PERF-SUBJ-1: the readiness probe's authored read. Everything topic-mode
# selection and the freeze predicate read off an authored row, and nothing else:
# the authored predicate and level (as above), the readiness facts
# (question_type, numeric_answer, correct_option_id) and the three metadata keys
# selection orders and caps by (exam_tier, stimulus_group, variant_family), as
# JSON paths rather than the whole metadata blob. Reshaped back into
# ``metadata`` by :func:`_metadata_from_aliases`.
_METADATA_ALIASES = ("exam_tier", "stimulus_group", "variant_family", "band")
_PRACTICEABLE_AUTHORED_SELECT = (
    "id,pyq_question_id,topic_id,microtopic_id,exam_id,reviewer_status,"
    "valid_until,pyq_year,source_kind,question_type,numeric_answer,correct_option_id,"
    + ",".join(f"{k}:metadata->{k}" for k in _METADATA_ALIASES)
)


#: Topics per probe authored read: small enough that a chunk is usually one
#: page (~40 authored rows a topic), so the chunks run side by side instead of
#: paging one after another. Paging still covers a larger chunk.
_AUTHORED_PROBE_TOPIC_BATCH = 20


def _pgrst_in_list(values: list[str]) -> str:
    """``("a","b")``: a PostgREST ``in`` list for a filter string, every value
    double-quoted with ``\\`` and ``"`` escaped, so no value can end the list."""
    return "(" + ",".join(
        '"' + str(v).replace("\\", "\\\\").replace('"', '\\"') + '"' for v in values
    ) + ")"


def _metadata_from_aliases(row: dict) -> dict:
    """A copy of ``row`` with the aliased metadata keys folded back into
    ``metadata``. A row that already carries a ``metadata`` object (a client
    that returns whole rows) keeps it; JSON null and an absent key read the
    same to every consumer (``meta.get(k)``), so absent keys are left out."""
    out = {k: v for k, v in row.items() if k not in _METADATA_ALIASES}
    if not isinstance(row.get("metadata"), dict):
        out["metadata"] = {k: row[k] for k in _METADATA_ALIASES if row.get(k) is not None}
    return out


def _authored_bank_query(sb, now_iso: str, select: str = _AUTHORED_SELECT, count: str | None = None):
    q = (
        sb.table("mock_question_bank")
        .select(select, count=count)
        .in_("reviewer_status", list(_SELECTABLE))
        .in_("question_type", list(_AUTHORED_QUESTION_TYPES))
    )
    return apply_authored_filters(q).or_(f"valid_until.is.null,valid_until.gt.{now_iso}")


def _authored_unexpired(rows: list[dict], now_iso: str) -> list[dict]:
    return [r for r in rows if not r.get("valid_until") or str(r["valid_until"]) > now_iso]


def _numeric_spec_ok(spec: Any) -> bool:
    """A frozen integer spec the grader can mark correct: finite value and
    tolerance (``_numeric_answer_spec`` output, or ``None``)."""
    return (
        isinstance(spec, dict)
        and math.isfinite(spec.get("value", math.nan))
        and math.isfinite(spec.get("tolerance", math.nan))
    )


def _authored_servable(row: dict) -> bool:
    """IMP-NUM-2: an integer row is served only with a valid ``numeric_answer``;
    every other row (MCQ, or a row read without ``question_type``) passes."""
    if (row.get("question_type") or "mcq") != "integer":
        return True
    return _numeric_spec_ok(_numeric_answer_spec(row))


def _drop_unservable(rows: list[dict], *, exam_id: str | None) -> list[dict]:
    kept = [r for r in rows if _authored_servable(r)]
    if len(kept) != len(rows):
        logger.warning(
            "pyq_practice: skipped %d authored integer row(s) without a valid "
            "numeric_answer (exam=%s; e.g. %s)",
            len(rows) - len(kept), exam_id,
            [r.get("id") for r in rows if not _authored_servable(r)][:5],
        )
    return kept


def _authored_rows_for_targets(
    sb, *, exam_id: str | None, target_ids: list[str], now_iso: str,
    same_tier_only: bool = True, count_only: bool = False,
    select: str = _AUTHORED_SELECT, executor: ThreadPoolExecutor | None = None,
    on_fetched: Callable[[list[dict]], None] | None = None, strict: bool = False,
) -> list[dict]:
    """Authored rows eligible for ``exam_id`` whose practised level is one of
    ``target_ids``. Empty (and no bank read) for an exam with no topic-exam key
    and no body-agnostic section. Topic practice serves the exam's own tier
    (``metadata.exam_tier``) unless ``same_tier_only`` is False.

    ``count_only`` (``authored_topic_counts``) selects the narrow
    :data:`_AUTHORED_COUNT_SELECT` projection and range-pages every chunk read
    to exhaustion, so a chunk past PostgREST ``max_rows`` is never truncated.
    The rows it returns carry no question payload: count them, never serve them.
    The launch read (``count_only=False``) is unchanged.

    ``select`` / ``executor`` (PERF-SUBJ-1, readiness probe only): a narrower
    projection (:data:`_PRACTICEABLE_AUTHORED_SELECT`, reshaped back into
    ``metadata``), a pool the chunk reads run on concurrently, and
    ``on_fetched``, called with the raw bank rows before the eligibility
    filter so follow-up reads can start early. ``strict`` raises on a failed
    scope/eligibility read instead of reading it as "no authored rows", so the
    probe can tell a failure from an empty pool (the rows are the same either
    way). Launch passes none of them and reads exactly as before."""
    ids = [str(t) for t in dict.fromkeys(target_ids) if t]
    if not ids:
        return []

    def _read(chunk: list[str], col: str) -> list[dict] | None:
        if not count_only:
            return safe_required(
                lambda: _authored_bank_query(sb, now_iso).in_(col, chunk).execute(),
                op="pyq_practice.authored_rows",
                log=logger,
                allow_empty=True,
            )
        rows = _read_paged(
            lambda f, t: _authored_bank_query(sb, now_iso, _AUTHORED_COUNT_SELECT)
            .in_(col, chunk)
            .order("id")
            .range(f, t),
            op="pyq_practice.authored_counts",
        )
        if rows is None:
            return None
        return [
            {**{k: v for k, v in r.items() if k != "exam_tier"},
             "metadata": {"exam_tier": r.get("exam_tier")}}
            for r in rows
        ]

    def _read_for_probe(chunk: list[str]) -> list[dict] | None:
        # The probe reads a whole exam's topics at once, so each chunk is
        # range-paged to the server's exact total (one unpaged read would stop
        # at `db-max-rows` and judge a truncated pool), and both level columns
        # come in one read: an OR of two IN lists, values quoted so no id can
        # break the filter string. Same rows as the per-column union below.
        listed = _pgrst_in_list(chunk)
        rows = _read_paged_exact(
            lambda f, t: _authored_bank_query(sb, now_iso, select, count="exact")
            .or_(f"topic_id.in.{listed},microtopic_id.in.{listed}")
            .order("id")
            .range(f, t),
            op="pyq_practice.authored_rows",
        )
        return None if rows is None else [_metadata_from_aliases(r) for r in rows]

    def _fetch() -> list[dict]:
        found: dict[str, dict] = {}
        # A target sits in `topic_id` or `microtopic_id` (see
        # _topic_target_or_filter); read each column per chunk and union by id.
        if select == _AUTHORED_SELECT:
            reads = [
                (lambda c=chunk, k=col: _read(c, k))
                for chunk in _chunks(ids, _ID_BATCH)
                for col in ("topic_id", "microtopic_id")
            ]
        else:
            reads = [(lambda c=chunk: _read_for_probe(c)) for chunk in _chunks(ids, _AUTHORED_PROBE_TOPIC_BATCH)]
        for rows in _run_reads(reads, executor):
            if rows is None:
                raise RuntimeError("pyq_practice: could not read authored rows")
            found.update({r["id"]: r for r in rows if r.get("id")})
        fetched = list(found.values())
        if on_fetched is not None:
            on_fetched(fetched)
        return fetched

    wanted = set(ids)
    rows = [
        r
        for r in _authored_unexpired(
            authored_rows_for_exam(
                sb, exam_id, _fetch, same_tier_only=same_tier_only,
                # REG-CORPUS-05: topic practice also serves the exam's configured
                # shared subjects (authored_scope.EXAM_AGNOSTIC_SUBJECTS).
                include_configured_subjects=True, strict=strict,
                scope=exam_authored_scope(sb, exam_id, strict=strict),
            ),
            now_iso
        )
        if (_row_level_id(r) or "") in wanted
    ]
    return _drop_unservable(rows, exam_id=exam_id)


def authored_topic_counts(
    sb, *, exam_id: str | None, topic_ids: list[str], same_tier_only: bool = True,
) -> dict[str, int]:
    """``{topic_id: n}``: authored rows a topic-practice launch would serve for
    each of ``topic_ids`` in ``exam_id`` (CAT-ENG-3, CE3-b).

    Uses the launch's own read (:func:`_authored_rows_for_targets`): the same
    selectable statuses, question types (MCQ, and integer with a valid
    ``numeric_answer``), validity, topic-exam key / body-agnostic
    eligibility, and tier rule (``same_tier_only`` defaults to the launch's
    default, the exam's own tier), over a narrow column projection, range-paged
    to exhaustion per chunk. Batched reads for all ids, never one per topic. A topic absent from the result has 0. Fails closed: any failure is
    logged and yields ``{}`` (every count 0), like the ``strict=False`` topic
    read. The launch cap (``limit``) is not applied: this is the pool size.
    """
    ids = [str(t) for t in topic_ids if t]
    if not exam_id or not ids:
        return {}
    try:
        rows = _authored_rows_for_targets(
            sb, exam_id=exam_id, target_ids=ids, now_iso=_now_iso(),
            same_tier_only=same_tier_only, count_only=True,
        )
    except Exception:  # a count must never break the topic list
        logger.warning("pyq_practice: authored topic counts read failed (exam=%s)", exam_id, exc_info=True)
        return {}
    counts: dict[str, int] = {}
    for r in rows:
        lid = _row_level_id(r)
        if lid:
            counts[str(lid)] = counts.get(str(lid), 0) + 1
    return counts


def _pyq_set_anchors(sb, rows: list[dict]) -> dict[str, tuple[int, str]]:
    """Sort anchors that keep a PYQ stimulus set contiguous (IPL-3, IPL-c).

    A PYQ row's set is the lineage ``pyq_stimulus_id`` of its first stimulus in
    display order: the rule :func:`stimulus_set_key` freezes. Only a set with
    two or more rows in ``rows`` gets an anchor: every member sorts at the
    set's newest year and its lowest row id, so the set lands where its first
    member would have and stays together. A row in no shared set gets no
    anchor and keeps its exact pre-IPL-3 position relative to other such rows.
    Fail-closed on a read failure, like the freeze that reads the same table.
    """
    pyq_ids = [str(r["id"]) for r in rows if r.get("pyq_question_id")]
    if len(pyq_ids) < 2:
        return {}
    return _anchors_from_first_stimuli(_pyq_first_stimuli(sb, pyq_ids), rows)


def _pyq_first_stimuli(sb, pyq_ids: list[str], *, executor: ThreadPoolExecutor | None = None) -> dict[str, str]:
    """``bank row id -> pyq_stimulus_id`` of its first lineage stimulus in
    display order. Raises on a read failure."""
    reads = [(lambda c=c: _pyq_stimuli_chunk(sb, c)) for c in _chunks(pyq_ids, _ID_BATCH)]
    parts = _run_reads(reads, executor) if executor else learner_cache.run_reads(*reads)
    return _first_stimuli([st for part in parts for st in part])


def _pyq_stimuli_chunk(sb, chunk: list[str]) -> list[dict]:
    """One ``_ID_BATCH`` chunk of :func:`_pyq_first_stimuli`'s read. Raises on failure."""
    page = safe_required(
        lambda: sb.table("mock_question_stimuli")
        .select("id,mock_question_id,pyq_stimulus_id,display_order")
        .in_("mock_question_id", chunk)
        .execute(),
        op="pyq_practice.set_anchors",
        log=logger,
        allow_empty=True,
    )
    if page is None:
        raise RuntimeError("pyq_practice: could not read PYQ stimuli to order stimulus sets")
    return page


def _first_stimuli(stimuli: list[dict]) -> dict[str, str]:
    """``bank row id -> pyq_stimulus_id`` of its first lineage stimulus."""
    first: dict[str, tuple] = {}
    for st in stimuli:
        if not st.get("pyq_stimulus_id"):
            continue
        qid = str(st.get("mock_question_id"))
        rank = (st.get("display_order") is None, _num(st.get("display_order")), str(st.get("id")))
        if qid not in first or rank < first[qid][0]:
            first[qid] = (rank, str(st["pyq_stimulus_id"]))
    return {qid: sid for qid, (_rank, sid) in first.items()}


def _anchors_from_first_stimuli(first: dict[str, str], rows: list[dict]) -> dict[str, tuple[int, str]]:
    """Anchors for the PYQ sets among ``rows`` (see :func:`_pyq_set_anchors`)."""
    members: dict[str, list[dict]] = {}
    by_id = {str(r["id"]): r for r in rows if r.get("pyq_question_id")}
    for qid, sid in first.items():
        if qid in by_id:
            members.setdefault(sid, []).append(by_id[qid])
    anchors: dict[str, tuple[int, str]] = {}
    for group in members.values():
        if len(group) < 2:
            continue
        anchor = (
            max(int(r.get("pyq_year") or 0) for r in group),
            min(str(r["id"]) for r in group),
        )
        for r in group:
            anchors[str(r["id"])] = anchor
    return anchors


def _authored_rounds(rows: list[dict]) -> dict[str, tuple[int, str]]:
    """``{row_id: (round, family_key)}`` for the authored rows among ``rows``
    (VARIANT-SEL-1, VS-a..d). Computed once per pool, like ``anchors``.

    A row's family is ``metadata.variant_family`` (QA-REF-1), else its
    ``metadata.stimulus_group``, else its own id. A case set
    (``stimulus_group``) is one unit at round 0 under its group key, so it stays
    contiguous. Standalone rows are grouped by family and sorted by id; the
    member at index k gets round k. Sorting by ``(round, family_key, id)``
    therefore serves every family's first member, then every second member, and
    so on: number-swapped siblings are spread apart, nothing is dropped, and a
    cap takes one member per family before any second member. A row with no
    family is a family of one keyed by its id (round 0), so a pool with no
    families keeps exactly the pre-interleave order. PYQ rows get no entry."""
    out: dict[str, tuple[int, str]] = {}
    families: dict[str, list[str]] = {}
    for r in rows:
        if r.get("pyq_question_id"):
            continue
        rid = str(r.get("id"))
        group = _authored_group(r)
        if group:
            out[rid] = (0, group)
            continue
        meta = r.get("metadata") if isinstance(r.get("metadata"), dict) else {}
        family = meta.get("variant_family")
        families.setdefault(str(family) if family else rid, []).append(rid)
    for family, members in families.items():
        for k, rid in enumerate(sorted(members)):
            out[rid] = (k, family)
    return out


def _topic_order_key(
    r: dict,
    anchors: dict[str, tuple[int, str]] | None = None,
    rounds: dict[str, tuple[int, str]] | None = None,
) -> tuple:
    """Topic-mode order: PYQ rows first, newest year then id (the pre-authored
    order, unchanged), with a shared-stimulus PYQ set kept contiguous at its
    anchor (:func:`_pyq_set_anchors`); then authored rows.

    Authored rows sort by ``(round, family_key, id)`` from :func:`_authored_rounds`
    (VARIANT-SEL-1): variant siblings are interleaved round-robin across
    families, and a case set (``metadata.stimulus_group``) stays contiguous at
    round 0. ``rounds=None`` gives the pre-interleave key exactly: each case set
    contiguous, then id."""
    if r.get("pyq_question_id"):
        rid = str(r.get("id"))
        anchor = (anchors or {}).get(rid)
        year, lead = anchor if anchor else (r.get("pyq_year") or 0, rid)
        return (0, -year, "", lead, rid)
    rid = str(r.get("id"))
    meta = r.get("metadata") if isinstance(r.get("metadata"), dict) else {}
    group = meta.get("stimulus_group")
    rank = (rounds or {}).get(rid)
    if rank is not None:
        return (1, rank[0], rank[1], rid)
    return (1, 0, str(group) if group else rid, rid)


def _authored_group(r: dict) -> str | None:
    """``metadata.stimulus_group`` of an authored row; PYQ rows never group here."""
    if r.get("pyq_question_id"):
        return None
    meta = r.get("metadata") if isinstance(r.get("metadata"), dict) else {}
    group = meta.get("stimulus_group")
    return str(group) if group else None


def _row_band(r: dict) -> str | None:
    """A row's difficulty band name (:data:`PRACTICE_BANDS`), or None: every
    PYQ row, and an authored row with no or an unknown ``metadata.band``."""
    if r.get("pyq_question_id"):
        return None
    meta = r.get("metadata") if isinstance(r.get("metadata"), dict) else {}
    raw = meta.get("band")
    try:
        return _BAND_NAMES.get(int(raw)) if raw is not None and not isinstance(raw, bool) else None
    except (TypeError, ValueError):
        return None


def _validate_band(band: str | None) -> None:
    if band is not None and band not in PRACTICE_BANDS:
        raise PracticeInputError(f"unknown band: {band!r}")


def _cap_topic_rows(
    rows: list[dict], limit: int, anchors: dict[str, tuple[int, str]] | None = None,
) -> list[dict]:
    """Cap topic-ordered rows at ``limit`` without splitting a set (IPL-4).

    A set is either an authored case set (rows sharing ``metadata.stimulus_group``)
    or a PYQ stimulus set (rows sharing an anchor from :func:`_pyq_set_anchors`).
    Both are contiguous after :func:`_topic_order_key`. A set is taken whole or
    not at all: one that would cross the cap is skipped and later rows keep
    filling the slots. If the very first set is larger than the cap on its own,
    it is served whole rather than serving nothing. Rows in no set are capped
    exactly as before, so a pool with no sets gives the same rows."""
    out: list[dict] = []
    i = 0
    while i < len(rows) and len(out) < limit:
        unit = _set_unit(rows[i], anchors)
        j = i + 1
        if unit:
            while j < len(rows) and _set_unit(rows[j], anchors) == unit:
                j += 1
        if len(out) + (j - i) <= limit or (i == 0 and unit):
            out.extend(rows[i:j])
        i = j
    return out


def _set_unit(r: dict, anchors: dict[str, tuple[int, str]] | None) -> tuple | None:
    """The set a row belongs to for capping, or None for a standalone row."""
    group = _authored_group(r)
    if group:
        return ("authored", group)
    anchor = (anchors or {}).get(str(r.get("id")))
    return ("pyq", anchor) if anchor else None


def _topic_units(pool: list[dict], anchors: dict[str, tuple[int, str]]) -> list[list[dict]]:
    """Split topic-ordered rows into the units the learner sees together: a
    contiguous PYQ stimulus set (shared anchor), a contiguous authored case set
    (``metadata.stimulus_group``), or a single row."""
    def _unit_key(r: dict) -> tuple:
        rid = str(r.get("id"))
        if r.get("pyq_question_id"):
            anchor = anchors.get(rid)
            return ("pyq", anchor) if anchor else ("row", rid)
        group = _authored_group(r)
        return ("authored", group) if group else ("row", rid)

    units: list[list[dict]] = []
    last = None
    for r in pool:
        key = _unit_key(r)
        if units and key == last and key[0] != "row":
            units[-1].append(r)
        else:
            units.append([r])
        last = key
    return units


def _cooldown_topic_pool(
    pool: list[dict], anchors: dict[str, tuple[int, str]], seen: dict, now: datetime,
) -> list[dict]:
    """EXPO-1 on a topic-ordered pool (IPL-l, recommended sets only).

    Same windows and fallback as the mock rung (``mock_exposure``): a unit whose
    every question is still cooling is held back behind every fresh unit, and
    the held-back units refill oldest answer first (wrong before correct on a
    tie, then id). The cap that follows keeps the set's size, so cooling rows
    are dropped only while fresh rows can fill the slots. A stimulus or case set
    moves as one unit and is never split.
    """
    fresh: list[list[dict]] = []
    cooling: list[tuple[tuple, list[dict]]] = []
    for unit in _topic_units(pool, anchors):
        entries = [seen.get(str(r["id"])) for r in unit]
        if all(mock_exposure.is_cooling(e, now) for e in entries):
            key = max(mock_exposure.refill_key(e, str(r["id"])) for e, r in zip(entries, unit))
            cooling.append((key, unit))
        else:
            fresh.append(unit)
    cooling.sort(key=lambda kv: kv[0])
    return [r for unit in fresh for r in unit] + [r for _, unit in cooling for r in unit]


def select_practice_rows(
    sb, *, mode: str, exam_id: str | None, target_id: str, limit: int,
    include_other_tier: bool = False,
    seen: dict | None = None,
    now: datetime | None = None,
    band: str | None = None,
) -> list[dict]:
    """Resolve the projected-PYQ bank rows for a practice request.

    Returns bank rows (not just ids), ordered by the source printed order for
    paper/section modes and newest-year-first for topic mode, capped to ``limit``.

    ``seen`` (``mock_exposure.load_seen_set``) applies the EXPO-1 cooldown to
    topic mode before the cap (:func:`_cooldown_topic_pool`); the chosen rows
    keep topic order. ``None`` (every learner-picked launch) leaves the
    selection exactly as before. Paper/section modes refuse it.

    ``band`` (PRACTICE-1, topic mode only) keeps the pool's rows of that
    :data:`PRACTICE_BANDS` band before ordering and the cap; ``None`` (mixed)
    leaves the selection exactly as before.
    """
    _validate_band(band)
    if band is not None and mode != "topic":
        raise PracticeInputError("band applies only to topic practice")
    if seen is not None and mode != "topic":
        raise PracticeInputError("exposure cooldown applies only to topic practice")
    if mode not in _MODES:
        raise PracticeInputError(f"unknown practice mode: {mode!r}")
    _, filter_col = _MODES[mode]
    now_iso = _now_iso()
    q = (
        sb.table("mock_question_bank")
        .select(
            "id,pyq_question_id,pyq_paper_id,section_id,topic_id,microtopic_id,"
            "exam_id,reviewer_status,valid_until,pyq_year"
        )
        .in_("reviewer_status", list(_SELECTABLE))
    )
    if mode == "topic":
        # Level-aware: match the target against EITHER level column, then narrow
        # to the exact level in Python (see _row_matches_topic_target).
        # `start_pyq_practice` already UUID-validates target_id, but this function
        # is callable on its own and the value is interpolated into a PostgREST
        # filter STRING rather than passed as an encoded parameter — so re-assert
        # it here, where the interpolation happens.
        _require_uuid(target_id, "target_id")
        q = q.or_(_topic_target_or_filter(target_id))
    else:
        q = q.eq(filter_col, target_id)
    q = q.not_.is_("pyq_question_id", "null")
    if exam_id:
        q = q.eq("exam_id", exam_id)
    q = q.or_(f"valid_until.is.null,valid_until.gt.{now_iso}")

    def _pyq_pool() -> list[dict]:
        res = safe_required(
            lambda: q.execute(),
            op="pyq_practice.select_rows",
            log=logger,
            allow_empty=True,
        )
        if res is None:
            raise RuntimeError("pyq_practice: could not read the practice question pool")
        candidates = [
            r for r in res
            if r.get("pyq_question_id")
            and (not r.get("valid_until") or str(r["valid_until"]) > now_iso)
            and (mode != "topic" or _row_matches_topic_target(r, target_id))
        ]
        if not candidates:
            return []
        active = _active_projection_ids(sb, [r["id"] for r in candidates])
        return [r for r in candidates if r["id"] in active]

    if mode != "topic":
        pool = _pyq_pool()
    else:
        # REG-CORPUS-02: multi-exam authored rows join the topic pool when the
        # exam has a topic-exam key and the target topic carries it. An unkeyed
        # exam (every non-regulatory exam) adds nothing and reads no bank rows.
        pyq, authored = learner_cache.run_reads(
            _pyq_pool,
            lambda: _authored_rows_for_targets(
                sb, exam_id=exam_id, target_ids=[target_id], now_iso=now_iso,
                same_tier_only=not include_other_tier,
            ),
        )
        pool = pyq + authored
        if band is not None:
            pool = [r for r in pool if _row_band(r) == band]
    if not pool:
        return []

    if mode in _SOURCE_ORDERED_MODES:
        meta = _printed_order_meta(sb, [r["pyq_question_id"] for r in pool if r.get("pyq_question_id")])

        def _key(r: dict) -> tuple:
            m = meta.get(r.get("pyq_question_id"), {})
            do = m.get("display_order")
            qn = m.get("question_number")
            sr = m.get("source_question_ref")
            return (
                do is None, _num(do),
                qn is None, _num(qn),
                str(sr) if sr is not None else "",
                str(r.get("id")),
            )
        pool.sort(key=_key)
    else:  # topic: newest PYQ year first, then id; authored rows after PYQ,
        # variant siblings interleaved round-robin across families and each
        # case set contiguous (VARIANT-SEL-1). The rank is computed once for
        # the pool, so the cooldown re-sort after the cap keeps the interleave.
        anchors = _pyq_set_anchors(sb, pool)
        rounds = _authored_rounds(pool)
        pool.sort(key=lambda r: _topic_order_key(r, anchors, rounds))
        if seen is not None:
            cooled = _cooldown_topic_pool(pool, anchors, seen, now or datetime.now(timezone.utc))
            return sorted(
                _cap_topic_rows(cooled, limit, anchors),
                key=lambda r: _topic_order_key(r, anchors, rounds),
            )
        return _cap_topic_rows(pool, limit, anchors)
    return pool[:limit]


def _snap_servable(snap: dict) -> bool:
    """The freeze predicate. An MCQ snapshot needs options AND a
    ``correct_option_id``. IMP-NUM-2: an AUTHORED integer snapshot needs a valid
    frozen ``numeric_answer`` instead; a PYQ integer row stays unservable (PYQ
    numerical projection is not in scope)."""
    if snap.get("question_type") == "integer":
        return not snap.get("pyq_question_id") and _numeric_spec_ok(snap.get("numeric_answer"))
    return bool(snap.get("options") and snap.get("correct_option_id"))


def _snapshot_ready(q: dict | None) -> bool:
    """A bank row is launch-ready iff its frozen snapshot passes
    :func:`_snap_servable` — the SAME predicate ``_build_practice_payload`` aborts
    the whole attempt on. Reusing the real ``_question_snapshot`` builder keeps the
    availability probe from drifting away from the freeze contract."""
    if q is None:
        return False
    snap = _question_snapshot(q, marks_per_correct=_MARKS_PER_CORRECT, marks_per_wrong=_MARKS_PER_WRONG)
    return _snap_servable(snap)


# ── PERF-SUBJ-1: the narrow readiness probe ─────────────────────────────────
#
# ``_snap_servable(_question_snapshot(q))`` reads five things off a loaded row:
# ``question_type``, ``pyq_question_id``, ``numeric_answer`` (integer rows),
# ``correct_option_id`` and whether ``options`` is non-empty. Stimuli, the
# PYQ metadata records (sequence / interaction) and the paper source type are
# frozen into the snapshot but never decide servability. The probe therefore
# reads those bank columns and the option ids, and nothing else.

#: The bank columns :func:`_snap_servable` depends on.
_PROBE_FACTS = ("id", "pyq_question_id", "question_type", "correct_option_id", "numeric_answer")
_PROBE_SELECT = ",".join(_PROBE_FACTS)


def _probe_verdict(row: dict | None, option_count: int) -> bool:
    """:func:`_snapshot_ready` from the probe's facts: the same predicate over
    the same snapshot fields ``_question_snapshot`` would freeze."""
    if row is None:
        return False
    qtype = row["question_type"]
    return _snap_servable({
        "question_type": qtype,
        "pyq_question_id": row.get("pyq_question_id"),
        "numeric_answer": _numeric_answer_spec(row) if qtype == "integer" else None,
        "options": [True] * option_count,
        "correct_option_id": row.get("correct_option_id"),
    })


def _probe_bank_chunk(sb, chunk: list[str]) -> list[dict]:
    rows = safe_required(
        lambda: sb.table("mock_question_bank").select(_PROBE_SELECT).in_("id", chunk).execute(),
        op="pyq_practice.readiness_probe.bank",
        log=logger,
        allow_empty=True,
    )
    if rows is None:
        raise RuntimeError("pyq_practice: readiness probe could not read bank rows")
    return rows


def _read_paged_exact(build, *, op: str) -> list[dict] | None:
    """:func:`_read_paged` for a query selected with ``count="exact"``: the walk
    stops once it holds the server's own total (no trailing empty page), and
    rows short of that total read as a failure. ``None`` on any failure."""
    def fetch(f: int, t: int) -> Any:
        try:
            res = build(f, t).execute()
        except Exception as exc:  # noqa: BLE001 — reported as a failed read
            logger.warning("db_op_failed op=%s err=%r", op, exc)
            return None
        return res if getattr(res, "data", None) is not None else None

    walk = paginate(fetch, page_size=_PAGE, operation=op)
    return None if walk.truncated else walk.rows


def _probe_option_chunk(sb, chunk: list[str]) -> dict[str, int]:
    """``question_id -> option count`` for one chunk. Range-paged with an exact
    count; anything short of the server's own total raises (fail closed)."""
    rows = _read_paged_exact(
        lambda f, t: sb.table("mock_question_options")
        .select("id,question_id", count="exact")
        .in_("question_id", chunk)
        .order("question_id")
        .order("id")
        .range(f, t),
        op="pyq_practice.readiness_probe.options",
    )
    if rows is None:
        raise RuntimeError("pyq_practice: readiness probe could not read options")
    counts: dict[str, int] = {}
    for o in rows:
        counts[o["question_id"]] = counts.get(o["question_id"], 0) + 1
    return counts


def _submit_option_reads(sb, ids: list[str], executor: ThreadPoolExecutor | None) -> list:
    """Start the option reads for ``ids`` (futures, or finished results without
    an executor) so they can overlap other reads; collect with
    :func:`_collect_option_counts`."""
    chunks = _chunks(ids, _ID_BATCH)
    if executor is None:
        return [_probe_option_chunk(sb, c) for c in chunks]
    return [executor.submit(_probe_option_chunk, sb, c) for c in chunks]


def _collect_option_counts(started: list) -> dict[str, int]:
    futures = [f for f in started if isinstance(f, Future)]
    done = _gather(futures) if futures else [f for f in started if not isinstance(f, Future)]
    counts: dict[str, int] = {}
    for part in done:
        counts.update(part)
    return counts


def _readiness_probe(
    sb, ids: list[str], *, rows: dict[str, dict] | None = None,
    option_counts: dict[str, int] | None = None,
    executor: ThreadPoolExecutor | None = None,
) -> dict[str, bool]:
    """``{id: snapshot-ready}`` for every id in ``ids``, equal to
    ``_snapshot_ready(_load_questions(sb, ids).get(id))`` without the full load:
    narrow bank columns (:data:`_PROBE_FACTS`) and option ids only, in
    ``_ID_BATCH`` chunks, never ``select=*``.

    ``rows`` are bank rows the caller already read; one is used only when it
    carries every probe column, any other id is read here. ``option_counts``
    are option counts the caller already read for EVERY id in ``ids`` (absent
    = none); without them the options are read here. Chunk reads run on
    ``executor`` when given. Any failed read raises: the caller fails closed."""
    want = [str(i) for i in dict.fromkeys(ids) if i]
    if not want:
        return {}
    facts: dict[str, dict] = {}
    for qid in want:
        row = (rows or {}).get(qid)
        if row is not None and all(k in row for k in _PROBE_FACTS):
            facts[qid] = row
    missing = [qid for qid in want if qid not in facts]
    started = [] if option_counts is not None else _submit_option_reads(sb, want, executor)
    bank_reads = [(lambda c=c: _probe_bank_chunk(sb, c)) for c in _chunks(missing, _ID_BATCH)]
    try:
        for part in _run_reads(bank_reads, executor):
            facts.update({str(r["id"]): r for r in part if r.get("id")})
    except Exception:
        _settle(*started)
        raise
    counts = option_counts if option_counts is not None else _collect_option_counts(started)
    return {qid: _probe_verdict(facts.get(qid), counts.get(qid, 0)) for qid in want}


# ── PERF-SUBJ-1: practiceable_topic_ids cache ────────────────────────────────
_PRACTICEABLE_TTL_SECONDS = 300
_PRACTICEABLE_CACHE: TTLCache = TTLCache(maxsize=512, ttl=_PRACTICEABLE_TTL_SECONDS)
_PRACTICEABLE_LOCK = threading.Lock()


def clear_practiceable_cache() -> None:
    """Drop every cached :func:`practiceable_topic_ids` result (tests)."""
    with _PRACTICEABLE_LOCK:
        _PRACTICEABLE_CACHE.clear()


def practice_ready_counts_by_paper(
    sb, exam_id: str, *, paper_ids: "list[str] | frozenset[str] | None" = None
) -> dict[str, int]:
    """Per-paper count of practice-launch-ready projected PYQ rows for an exam.

    Mirrors the launch predicate END-TO-END so the learner PYQ summary's
    ``practice_ready_count`` reflects what ``start_pyq_practice`` would actually
    assemble: ``reviewer_status in (verified, published, live)`` + ``pyq_question_id``
    present + unexpired + ``sync_status='active'`` projection **and** the same
    ``_snapshot_ready`` freeze gate the launch aborts on (options + a
    ``correct_option_id`` in the frozen snapshot) — so a paper is never advertised
    ready if it would 500 at freeze.

    ``paper_ids`` constrains the count to a caller-supplied verified paper set, so
    a stale/active projected bank row on a pending/unverified paper cannot inflate
    a verified-only summary. Best-effort: returns ``{}`` on any read failure so the
    learner surface degrades to zero rather than erroring."""
    if not exam_id:
        return {}
    allowed = None if paper_ids is None else frozenset(paper_ids)
    if allowed is not None and not allowed:
        return {}
    now_iso = _now_iso()

    def _bank_page(from_n: int, to_n: int, papers: list | None):
        q = (
            sb.table("mock_question_bank")
            .select("id,pyq_paper_id,valid_until")
            .eq("exam_id", exam_id)
            .in_("reviewer_status", list(_SELECTABLE))
            .not_.is_("pyq_question_id", "null")
            .or_(f"valid_until.is.null,valid_until.gt.{now_iso}")
        )
        if papers is not None:
            q = q.in_("pyq_paper_id", papers)
        # Stable key so successive pages partition the exam's bank deterministically.
        return q.order("id").range(from_n, to_n)

    try:
        # Range-paginated rather than one `.limit(50000)`: a bare limit does not
        # defeat Supabase's `db-max-rows` cap, so a >1000-row exam was silently
        # truncated to an arbitrary page and undercounted.
        res: list[dict] | None = []
        for papers in [None] if allowed is None else chunks(list(allowed), IN_CHUNK):
            part = _read_paged(
                lambda a, b, p=papers: _bank_page(a, b, p), op="pyq_practice.ready_by_paper"
            )
            if part is None:
                res = None
                break
            res.extend(part)
    except Exception:  # noqa: BLE001 — fail-closed to empty
        logger.warning("practice_ready_counts_by_paper: bank read failed", exc_info=True)
        return {}
    if res is None:
        logger.warning("practice_ready_counts_by_paper: bank read failed (no data)")
        return {}
    candidates = [
        r
        for r in (res or [])
        if r.get("id") and r.get("pyq_paper_id") and (allowed is None or r["pyq_paper_id"] in allowed)
    ]
    if not candidates:
        return {}
    try:
        active = _active_projection_ids(sb, [r["id"] for r in candidates])
    except Exception:  # noqa: BLE001 — unresolved projection guard => no availability
        logger.warning("practice_ready_counts_by_paper: active-projection probe failed", exc_info=True)
        return {}
    active_ids = [r["id"] for r in candidates if r["id"] in active]
    if not active_ids:
        return {}
    # Apply the SAME freeze-readiness gate the launch enforces, so a bad snapshot
    # (missing options / correct_option_id) is not counted as practice-ready.
    try:
        loaded = _load_questions(sb, active_ids)
    except Exception:  # noqa: BLE001 — fail-closed: unresolved freeze => not ready
        logger.warning("practice_ready_counts_by_paper: candidate load failed", exc_info=True)
        return {}
    counts: dict[str, int] = {}
    for qid in active_ids:
        row = loaded.get(qid)
        if row and _snapshot_ready(row):
            pid = row.get("pyq_paper_id")
            if pid and (allowed is None or pid in allowed):
                counts[pid] = counts.get(pid, 0) + 1
    return counts


def practiceable_topic_ids(
    sb, *, exam_id: str | None, topic_ids: list[str], limit: int = _DEFAULT_LIMIT
) -> set[str]:
    """Topic ids (subset of ``topic_ids``) whose topic-mode practice would actually
    START — not just avoid the empty-pool 409, but survive the freeze.

    Batched availability probe for the subjects readiness surface. It mirrors the
    topic-mode selection EXACTLY (verified/published/live + actively-projected +
    unexpired ``mock_question_bank`` rows for ``exam_id``, newest PYQ year first,
    capped at ``limit``) AND then applies the same per-row freeze readiness
    (`_snapshot_ready`) that ``_build_practice_payload`` enforces. A topic is
    returned only when EVERY selected row is snapshot-ready — because the launch
    aborts (500) if any selected row lacks options/``correct_option_id``, a topic
    with a malformed row must not advertise a ``topic_pyq`` mode (it would fail the
    click instead of showing the calm "no verified practice set yet" state).
    Fail-closed: any read/load error yields no availability, never a false positive.

    PERF-SUBJ-1: readiness comes from the narrow :func:`_readiness_probe`, the
    chunk reads run concurrently (at most :data:`_PROBE_WORKERS`), and a
    successful result is cached per process for 300 s on
    ``(exam_id, topic ids, limit)``. A result reached through any failed read is
    never cached."""
    return set(_practiceable_entry(sb, exam_id=exam_id, topic_ids=topic_ids, limit=limit)[0])


def practiceable_topic_bands(
    sb, *, exam_id: str | None, topic_ids: list[str], limit: int = _DEFAULT_LIMIT
) -> dict[str, tuple[str, ...]]:
    """``{topic_id: bands}`` for the practiceable topics of :func:`practiceable_topic_ids`
    (PRACTICE-1): the :data:`PRACTICE_BANDS` whose band-filtered topic set would
    start (rows exist and every selected row passes the same freeze readiness).
    A practiceable topic with no ready band maps to ``()``. Same probe, same
    cache entry: a call with the same arguments as the subjects hub's
    readiness probe is served from its cache. Never counts."""
    return dict(_practiceable_entry(sb, exam_id=exam_id, topic_ids=topic_ids, limit=limit)[1])


def _practiceable_entry(
    sb, *, exam_id: str | None, topic_ids: list[str], limit: int,
) -> tuple[frozenset[str], dict[str, tuple[str, ...]]]:
    ids = [str(t) for t in dict.fromkeys(topic_ids) if t]
    if not ids or not exam_id:
        return frozenset(), {}
    limit = max(1, min(int(limit or _DEFAULT_LIMIT), _MAX_LIMIT))
    key = (str(exam_id), frozenset(ids), limit)
    with _PRACTICEABLE_LOCK:
        cached = _PRACTICEABLE_CACHE.get(key)
    if cached is not None:
        return cached
    with ThreadPoolExecutor(max_workers=_PROBE_WORKERS, thread_name_prefix="practiceable") as ex:
        result, bands, complete = _practiceable_uncached(sb, exam_id=str(exam_id), ids=ids, limit=limit, executor=ex)
    entry = (frozenset(result), {t: tuple(b) for t, b in bands.items()})
    if complete:
        with _PRACTICEABLE_LOCK:
            _PRACTICEABLE_CACHE[key] = entry
    return entry


def _practiceable_uncached(
    sb, *, exam_id: str, ids: list[str], limit: int, executor: ThreadPoolExecutor,
) -> tuple[set[str], dict[str, list[str]], bool]:
    """:func:`practiceable_topic_ids` without the cache: ``(topics, bands, complete)``,
    where ``complete`` is False when any read failed (the result is then the
    fail-closed one and must not be cached).

    Reads, in dependency order, each chunked and run on ``executor``:
      1. the exam's PYQ pool and the authored pool, together;
      2. as soon as the PYQ pool is in: active projections, PYQ stimuli (set
         anchors) and PYQ option counts for the PYQ rows at a wanted level;
         as soon as the authored pool is in: its option counts;
      3. selection (unchanged), then the verdict over the selected rows.
    ``bands`` (PRACTICE-1) maps each practiceable topic to the bands whose
    band-filtered selection is ready too; those slices join the same one
    readiness probe, so it adds no read.
    Readiness is a pure function of a row, so probing every candidate row
    before selection judges each selected row exactly as probing after it."""
    now_iso = _now_iso()
    wanted = set(ids)
    # Range-paginated for the same reason as `practice_ready_counts_by_paper`:
    # `.limit(50000)` does not defeat the server-side `db-max-rows` cap. The
    # probe facts ride on this read (narrow columns, never select=*).
    pyq_read = executor.submit(
        _read_paged_exact,
        lambda f, t: sb.table("mock_question_bank")
        .select(
            "id,topic_id,microtopic_id,valid_until,pyq_year,"
            "pyq_question_id,question_type,correct_option_id,numeric_answer",
            count="exact",
        )
        .in_("reviewer_status", list(_SELECTABLE))
        .eq("exam_id", exam_id)
        .not_.is_("pyq_question_id", "null")
        .or_(f"valid_until.is.null,valid_until.gt.{now_iso}")
        .order("id")
        .range(f, t),
        op="pyq_practice.practiceable_topics",
    )
    # REG-CORPUS-02: the same authored rows topic-mode launch would add
    # (select_practice_rows), so readiness never advertises what launch lacks.
    # Option counts for the authored rows start the moment the bank read
    # returns, overlapping the eligibility read; a row the filter then drops
    # is simply never consulted.
    authored_option_reads: list = []
    authored_read = executor.submit(
        _authored_rows_for_targets, sb, exam_id=exam_id, target_ids=ids, now_iso=now_iso,
        select=_PRACTICEABLE_AUTHORED_SELECT, executor=executor, strict=True,
        on_fetched=lambda rows: authored_option_reads.extend(
            _submit_option_reads(sb, [str(r["id"]) for r in rows if r.get("id")], executor)
        ),
    )
    res = pyq_read.result()
    if res is None:
        _settle(authored_read)
        _settle(*authored_option_reads)
        return set(), {}, False
    # Narrow to the requested locks HERE rather than in the query. A locked target
    # can sit in `topic_id` or in `microtopic_id` depending on whether its row has
    # been re-synced under migration 270, so a server-side predicate would need
    # both columns listed — and this probe is called with EVERY locked coverage id
    # for the exam (hundreds on UPSC), which would put two id lists of that size
    # into one request URL. The read is already exam-scoped, so the bounded
    # whole-exam read + this filter is the cheaper and more robust shape.
    #
    # Level is preserved, not widened: post-270 a child microtopic's row carries
    # its PARENT in topic_id, and a locked parent must not inherit it (see
    # `_row_matches_topic_target`).
    candidates = [
        r for r in res
        if (not r.get("valid_until") or str(r["valid_until"]) > now_iso)
        and (_row_level_id(r) or "") in wanted
    ]
    cand_ids = [str(r["id"]) for r in candidates]
    projection_reads = [executor.submit(_active_projection_chunk, sb, c) for c in _chunks(cand_ids, _ID_BATCH)]
    stimulus_read = (
        executor.submit(_pyq_first_stimuli, sb, cand_ids, executor=executor)
        if len(cand_ids) >= 2 else None
    )
    option_reads = _submit_option_reads(sb, cand_ids, executor)

    complete = True
    try:
        authored = authored_read.result()
    except Exception:  # noqa: BLE001 — fail-closed: an unreadable authored pool adds nothing
        logger.warning("practiceable_topic_ids: authored pool read failed", exc_info=True)
        authored, complete = [], False
    option_reads += authored_option_reads

    try:
        active: set[str] = set()
        for part in _gather(projection_reads):
            active.update(str(x) for x in part)
    except Exception:  # noqa: BLE001 — fail-closed: unresolved projection guard => no availability
        logger.warning("practiceable_topic_ids: active-projection probe failed", exc_info=True)
        _settle(stimulus_read, *option_reads)
        return set(), {}, False
    pool = [r for r in candidates if str(r["id"]) in active] + authored
    if not pool:
        _settle(stimulus_read, *option_reads)
        return set(), {}, complete

    by_topic: dict[str, list[dict]] = {}
    for r in pool:
        by_topic.setdefault(str(_row_level_id(r)), []).append(r)
    # IPL-5: order and cap with the same PYQ set anchors launch uses, so a set
    # straddling the cap is judged exactly as launch would serve it. One
    # stimulus read for every topic; each topic's anchors come from its own
    # rows, as launch computes them from its own pool.
    pyq_ids = [str(r["id"]) for r in pool if r.get("pyq_question_id")]
    first_stimuli: dict[str, str] = {}
    try:
        first_stimuli = stimulus_read.result() if stimulus_read is not None else {}
    except Exception:  # noqa: BLE001 — fail-closed, like launch's ordering read
        if len(pyq_ids) >= 2:
            logger.warning("practiceable_topic_ids: stimulus read failed", exc_info=True)
            _settle(*option_reads)
            return set(), {}, False
        complete = False  # unused by this pool, but the read did fail
    selected_by_topic: dict[str, list[str]] = {}
    band_slices: dict[str, dict[str, list[str]]] = {}
    selected_ids: list[str] = []
    for tid, rows in by_topic.items():
        anchors = _anchors_from_first_stimuli(first_stimuli, rows)
        rounds = _authored_rounds(rows)
        rows.sort(key=lambda r, a=anchors, rk=rounds: _topic_order_key(r, a, rk))
        chosen = [str(r["id"]) for r in _cap_topic_rows(rows, limit, anchors)]
        selected_by_topic[tid] = chosen
        selected_ids.extend(chosen)
        # PRACTICE-1: the slice a band-filtered launch would select (filter,
        # then the same order and cap), judged by the same probe below.
        for name in PRACTICE_BANDS:
            in_band = [r for r in rows if _row_band(r) == name]
            if in_band:
                picked = [str(r["id"]) for r in _cap_topic_rows(in_band, limit, anchors)]
                band_slices.setdefault(tid, {})[name] = picked
                selected_ids.extend(picked)
    selected_ids = list(dict.fromkeys(selected_ids))

    # Option counts were read for every candidate row, so the probe judges
    # exactly the selected slice from them (a row lacking a probe column is
    # re-read by the probe rather than judged on a missing fact).
    try:
        counts = _collect_option_counts(option_reads)
        ready = _readiness_probe(
            sb, selected_ids, rows={str(r["id"]): r for r in pool}, option_counts=counts, executor=executor,
        )
    except Exception:  # noqa: BLE001 — fail-closed: any probe read failure => no availability
        logger.warning("practiceable_topic_ids: readiness probe failed", exc_info=True)
        return set(), {}, False
    topics = {
        tid
        for tid, chosen in selected_by_topic.items()
        if chosen and all(ready.get(qid) for qid in chosen)
    }
    bands = {
        tid: [
            name for name, picked in band_slices.get(tid, {}).items()
            if picked and all(ready.get(qid) for qid in picked)
        ]
        for tid in topics
    }
    return topics, bands, complete


def _settle(*started: Any) -> None:
    """Wait out reads a fail-closed return abandons, swallowing their errors,
    so none outlives the probe's executor."""
    for f in started:
        if isinstance(f, Future):
            try:
                f.result()
            except Exception:  # noqa: BLE001
                pass


def rollup_target_sets(sb, parent_ids: list[str]) -> dict[str, list[str]]:
    """``{parent_id: [parent_id, *active descendant ids]}`` for roll-up practice.

    Only ids that are ``level='topic'`` topics rows appear as keys; anything else
    (unknown id, microtopic, concept) is absent. Descendants are found through
    ``topics.parent_topic_id``, recursively, ``is_active`` rows only — an inactive
    row is dropped together with everything beneath it. Raises ``RuntimeError``
    when a read fails (never a partial tree).
    """
    ids = [str(t) for t in dict.fromkeys(parent_ids) if t]
    if not ids:
        return {}
    roots: list[str] = []
    for chunk in _chunks(ids, _ID_BATCH):
        rows = _read_paged_exact(
            lambda f, t, c=chunk: sb.table("topics")
            .select("id,level", count="exact")
            .in_("id", c)
            .order("id")
            .range(f, t),
            op="pyq_practice.rollup_roots",
        )
        if rows is None:
            raise RuntimeError("pyq_practice: could not read roll-up target topics")
        roots.extend(str(r["id"]) for r in rows if r.get("id") and r.get("level") == "topic")

    # root_of[id] = the roll-up parent that id belongs to. Top-level topics have
    # no parent, so no id can be reached from two roots.
    root_of: dict[str, str] = {r: r for r in roots}
    sets: dict[str, list[str]] = {r: [r] for r in roots}
    frontier = list(roots)
    for _ in range(_ROLLUP_MAX_DEPTH - 1):
        if not frontier:
            break
        children: list[dict] = []
        for chunk in _chunks(frontier, _ID_BATCH):
            rows = _read_paged_exact(
                lambda f, t, c=chunk: sb.table("topics")
                .select("id,parent_topic_id,is_active", count="exact")
                .in_("parent_topic_id", c)
                .eq("is_active", True)
                .order("id")
                .range(f, t),
                op="pyq_practice.rollup_descendants",
            )
            if rows is None:
                raise RuntimeError("pyq_practice: could not read roll-up descendant topics")
            children.extend(rows)
        frontier = []
        for row in children:
            cid = str(row.get("id") or "")
            root = root_of.get(str(row.get("parent_topic_id") or ""))
            if not cid or not root or cid in root_of or row.get("is_active") is False:
                continue
            root_of[cid] = root
            sets[root].append(cid)
            frontier.append(cid)
    return sets


def _target_set_pool(
    sb, *, exam_id: str, target_ids: list[str], include_other_tier: bool = False,
) -> list[dict]:
    """Unordered, uncapped topic-mode pool for a SET of practised levels: the
    projected PYQ rows whose own level id (:func:`_row_level_id`) is one of
    ``target_ids``, actively projected and unexpired, plus the authored rows
    topic mode serves for them, de-duplicated by bank id. Shared by
    ``topic_rollup`` and the PRACTICE-1 whole-section set."""
    wanted = set(target_ids)
    now_iso = _now_iso()

    def _read(chunk: list[str], col: str) -> list[dict] | None:
        return _read_paged_exact(
            lambda f, t: sb.table("mock_question_bank")
            .select(
                "id,pyq_question_id,pyq_paper_id,section_id,topic_id,microtopic_id,"
                "exam_id,reviewer_status,valid_until,pyq_year",
                count="exact",
            )
            .in_("reviewer_status", list(_SELECTABLE))
            .in_(col, chunk)
            .not_.is_("pyq_question_id", "null")
            .eq("exam_id", exam_id)
            .or_(f"valid_until.is.null,valid_until.gt.{now_iso}")
            .order("id")
            .range(f, t),
            op="pyq_practice.select_rollup_rows",
        )

    def _pyq_pool() -> list[dict]:
        found: dict[str, dict] = {}
        # A target sits in `topic_id` or `microtopic_id` (see
        # _topic_target_or_filter); read each column per chunk and union by id.
        for rows in learner_cache.run_reads(*(
            lambda c=chunk, k=col: _read(c, k)
            for chunk in _chunks(target_ids, _ID_BATCH)
            for col in ("topic_id", "microtopic_id")
        )):
            if rows is None:
                raise RuntimeError("pyq_practice: could not read the practice question pool")
            found.update({r["id"]: r for r in rows if r.get("id")})
        # The superset read above matches a column; the level rule narrows it. A
        # re-synced child row carries its parent in `topic_id`, and is kept here only
        # because its own level id (the microtopic) is in the target set.
        candidates = [
            r for r in found.values()
            if r.get("pyq_question_id")
            and (not r.get("valid_until") or str(r["valid_until"]) > now_iso)
            and (_row_level_id(r) or "") in wanted
        ]
        if not candidates:
            return []
        active = _active_projection_ids(sb, [r["id"] for r in candidates])
        return [r for r in candidates if r["id"] in active]

    pool, authored = learner_cache.run_reads(
        _pyq_pool,
        lambda: _authored_rows_for_targets(
            sb, exam_id=exam_id, target_ids=target_ids, now_iso=now_iso,
            same_tier_only=not include_other_tier,
        ),
    )
    seen = {r["id"] for r in pool}
    for r in authored:
        if r["id"] not in seen:
            seen.add(r["id"])
            pool.append(r)
    return pool


def select_rollup_practice_rows(
    sb, *, exam_id: str, target_id: str, limit: int, include_other_tier: bool = False,
) -> list[dict]:
    """Bank rows for ``topic_rollup`` practice: a top-level topic and all of its
    active descendants, as one set.

    Composes topic mode rather than widening it. Each id of the target set is
    matched with the SAME level-preserving rule topic mode uses
    (:func:`_row_level_id`, i.e. :func:`_row_matches_topic_target` per id); the
    per-id results are unioned, de-duplicated by bank id, then ordered and capped
    exactly as topic mode does. Authored rows join through
    :func:`_authored_rows_for_targets` over the full target set, with topic
    mode's ``same_tier_only`` semantics. Raises :class:`RollupTargetError` when
    the target is not a ``level='topic'`` row.
    """
    _require_uuid(target_id, "target_id")
    target_ids = rollup_target_sets(sb, [target_id]).get(str(target_id))
    if not target_ids:
        raise RollupTargetError("topic_rollup target_id must be a top-level topic")
    pool = _target_set_pool(
        sb, exam_id=exam_id, target_ids=target_ids, include_other_tier=include_other_tier,
    )
    if not pool:
        return []
    anchors = _pyq_set_anchors(sb, pool)
    rounds = _authored_rounds(pool)
    pool.sort(key=lambda r: _topic_order_key(r, anchors, rounds))
    return _cap_topic_rows(pool, limit, anchors)


def select_subject_practice_rows(
    sb, *, exam_id: str, topic_ids: list[str], limit: int,
    include_other_tier: bool = False, band: str | None = None,
    topic_cap: int = _DEFAULT_LIMIT,
) -> list[dict]:
    """Bank rows for a whole-section set (PRACTICE-1): up to ``limit`` rows
    spread across ``topic_ids`` (the caller's order is the round order).

    Each topic's rows are filtered to ``band`` (``None`` = mixed), ordered and
    capped at ``topic_cap`` exactly as a topic launch selects them, so a topic
    contributes only from the slice :func:`practiceable_topic_ids` judged
    ready. The set then takes one unit (a row, or a whole stimulus / case
    set) from each topic in turn; a unit that would cross ``limit`` is
    skipped, never split. One pool read for every topic, no read per row."""
    queues = [
        q for q in topic_unit_queues(
            sb, exam_id=exam_id, topic_ids=topic_ids, include_other_tier=include_other_tier,
            band=band, topic_cap=topic_cap,
        ).values() if q
    ]
    out: list[dict] = []
    while len(out) < limit and any(queues):
        for q in queues:
            if not q or len(out) >= limit:
                continue
            unit = q.pop(0)
            if not out or len(out) + len(unit) <= limit:
                out.extend(unit)
    return out


def topic_unit_queues(
    sb, *, exam_id: str, topic_ids: list[str], include_other_tier: bool = False,
    band: str | None = None, topic_cap: int = _DEFAULT_LIMIT,
) -> dict[str, list[list[dict]]]:
    """Per topic, in the caller's order: the units a topic launch would serve
    (a row, or a whole stimulus / case set), ordered and capped at
    ``topic_cap`` exactly as :func:`select_subject_practice_rows` takes them.
    Topics with nothing to serve are absent. One pool read for every topic,
    no read per row; shared by the whole-section set, the ENG-HUB-1 topic
    sets and the English Daily mix."""
    _require_uuid(exam_id, "exam_id")
    _validate_band(band)
    ids = [str(t) for t in dict.fromkeys(topic_ids) if t]
    for tid in ids:
        _require_uuid(tid, "topic_id")
    if not ids:
        return {}
    pool = _target_set_pool(sb, exam_id=exam_id, target_ids=ids, include_other_tier=include_other_tier)
    if band is not None:
        pool = [r for r in pool if _row_band(r) == band]
    if not pool:
        return {}
    anchors = _pyq_set_anchors(sb, pool)
    by_topic: dict[str, list[dict]] = {}
    for r in pool:
        by_topic.setdefault(str(_row_level_id(r)), []).append(r)
    out: dict[str, list[list[dict]]] = {}
    for tid in ids:
        rows = by_topic.get(tid)
        if not rows:
            continue
        rounds = _authored_rounds(rows)
        rows.sort(key=lambda r, rk=rounds: _topic_order_key(r, anchors, rk))
        out[tid] = _topic_units(_cap_topic_rows(rows, topic_cap, anchors), anchors)
    return out


def practiceable_rollup_topic_ids(
    sb, *, exam_id: str | None, parent_ids: list[str], limit: int = _DEFAULT_LIMIT
) -> set[str]:
    """Parent ids (subset of ``parent_ids``) whose ``topic_rollup`` practice has
    something to launch: at least one id of the parent's target set is
    practiceable in topic mode.

    Computed by expanding each parent to its target set, asking the unchanged
    :func:`practiceable_topic_ids` about every expanded id, and mapping back.
    Ids that are not ``level='topic'`` rows are never returned. Fail-closed: a
    read failure yields no availability.
    """
    if not exam_id:
        return set()
    try:
        # The tree is the exam's, not the learner's, and readiness over it is
        # already cached for as long (PERF-1). Launch expands it live.
        sets = learner_cache.exam_value(
            exam_id, ("rollup", *parent_ids), sb, lambda: (rollup_target_sets(sb, parent_ids), True)
        )
    except Exception:  # noqa: BLE001 — fail-closed: an unreadable tree => no availability
        logger.warning("practiceable_rollup_topic_ids: topic tree read failed", exc_info=True)
        return set()
    expanded = [tid for ids in sets.values() for tid in ids]
    if not expanded:
        return set()
    ready = practiceable_topic_ids(sb, exam_id=exam_id, topic_ids=expanded, limit=limit)
    return {parent for parent, ids in sets.items() if any(tid in ready for tid in ids)}


def _resolve_exam_phase(sb, mode: str, target_id: str, rows: list[dict]) -> str | None:
    """Best-effort exam-phase for the blueprint (nullable on the attempt path)."""
    if mode == "section":
        res = safe_required(
            lambda: sb.table("exam_phase_sections").select("exam_phase_id").eq("id", target_id).limit(1).execute(),
            op="pyq_practice.section_phase",
            log=logger,
            allow_empty=True,
        )
        if res:
            return res[0].get("exam_phase_id")
        return None
    section_ids = sorted({r.get("section_id") for r in rows if r.get("section_id")})
    if not section_ids:
        return None
    res = safe_required(
        lambda: sb.table("exam_phase_sections").select("exam_phase_id").in_("id", section_ids).execute(),
        op="pyq_practice.rows_phase",
        log=logger,
        allow_empty=True,
    )
    phases = {r.get("exam_phase_id") for r in (res or []) if r.get("exam_phase_id")}
    return next(iter(phases)) if len(phases) == 1 else None


def _load_subject_names(sb, subject_ids: list) -> dict[str, str]:
    """``{subject_id: name}`` for the section breakdown labels (D5).

    Display-only READ: a failed read returns ``{}`` (logged) and the sections
    read "General" instead of blocking the launch."""
    ids = sorted({str(i) for i in subject_ids if i})
    out: dict[str, str] = {}
    for chunk in _chunks(ids, _ID_BATCH):
        rows = safe_required(
            lambda c=chunk: sb.table("subjects").select("id,name").in_("id", c).execute(),
            op="pyq_practice.subject_names",
            log=logger,
            allow_empty=True,
        )
        if rows is None:
            logger.warning("subject names unavailable; practice sections read 'General'")
            return {}
        for row in rows:
            if row.get("id") and row.get("name"):
                out[str(row["id"])] = row["name"]
    return out


def stimulus_set_key(q: dict | None) -> str | None:
    """Shared-stimulus set key for one loaded bank row (IPL-c), or ``None``.

    A projected PYQ is keyed on the lineage ``pyq_stimulus_id`` of its first
    stimulus in display order; an authored case-set row on its
    ``metadata.stimulus_group``. The prefix keeps the two id spaces apart. Rows
    with neither carry no key. No table: the key is only frozen into the
    question snapshot so a later shell (IPL-3) can render the set as one.
    """
    if not q:
        return None
    for s in q.get("stimuli") or []:
        sid = s.get("pyq_stimulus_id") if isinstance(s, dict) else None
        if sid:
            return f"pyq_stimulus:{sid}"
    meta = q.get("metadata") if isinstance(q.get("metadata"), dict) else {}
    group = meta.get("stimulus_group")
    return f"stimulus_group:{group}" if group else None


def _freeze_interactive(
    template_snapshot: dict,
    response_rows: list[dict],
    questions_by_id: dict[str, dict],
    *,
    presentation_mode: str,
) -> None:
    """Stamp an ``interactive_practice`` attempt's frozen record in place.

    Adds the runtime marker and presentation mode to the template, and a
    ``stimulus_set_key`` to each question snapshot where one is derivable.
    Grading, timer and review read none of these keys. ``timed`` only records
    the value; the countdown is still owned by ``duration_sec``."""
    if presentation_mode not in PRESENTATION_MODES:
        raise PracticeInputError(f"unknown presentation_mode: {presentation_mode!r}")
    template_snapshot["runtime_mode"] = INTERACTIVE_PRACTICE_RUNTIME
    template_snapshot["presentation_mode"] = presentation_mode
    board_holder: dict[str, str] = {}
    for row in response_rows:
        snap = row["question_snapshot"]
        key = stimulus_set_key(questions_by_id.get(row["question_id"]))
        if key:
            snap["stimulus_set_key"] = key
        # IPL-8 (P1): a board (seating / grid) belongs to the set, so it is
        # frozen once — on the first question of the set, in attempt order, that
        # carries one. A second copy on a later question of the same set is
        # dropped, so the private solution is never duplicated across
        # snapshots; that question renders the set's board through the lead.
        frozen = snap.get("interaction")
        if key and isinstance(frozen, dict) and frozen.get("kind") in interaction_meta.SET_LEVEL_KINDS:
            if key in board_holder:
                snap.pop("interaction")
            else:
                board_holder[key] = row["question_id"]


def _build_practice_payload(
    ids: list[str],
    questions_by_id: dict[str, dict],
    *,
    exam_id: str | None,
    exam_phase_id: str | None,
    source: str,
    mode: str,
    target_id: str,
    duration_sec: int | None = None,
    subject_names: dict[str, str] | None = None,
) -> tuple[dict, list[dict], list[str]]:
    """Freeze the attempt payload. Fail-closed (mirrors generated attempts): every
    selected id must resolve to a usable snapshot (:func:`_snap_servable`) and the frozen set must
    equal the selection exactly — a projected set never persists shrunk.

    D5 (MOCK-FIX-1): each snapshot's section is the question's SUBJECT —
    ``section_name`` the subject name (``subject_names``; "General" when the
    question has no subject or its name is unknown), ``section_index`` the order
    in which that subject first appears in the attempt.

    IPL-4: practice freezes a validated ``metadata.interaction`` record into
    each snapshot, except paper mode, which replays a whole paper as a mock
    (``mock_trend_mode`` counts it as a full mock) and so stays plain."""
    names = subject_names or {}
    freeze_interaction = mode != "paper"
    section_index_of: dict = {}
    response_rows: list[dict] = []
    ordered_ids: list[str] = []
    missing_ids: list[str] = []
    bad_snapshot_ids: list[str] = []
    for qid in ids:
        q = questions_by_id.get(qid)
        if q is None:
            missing_ids.append(qid)
            continue
        subject_id = q.get("subject_id")
        sec_idx = section_index_of.setdefault(subject_id, len(section_index_of))
        snap = _question_snapshot(
            q,
            marks_per_correct=_MARKS_PER_CORRECT,
            marks_per_wrong=_MARKS_PER_WRONG,
            section_index=sec_idx,
            section_name=(names.get(str(subject_id)) if subject_id else None) or "General",
            freeze_interaction=freeze_interaction,
        )
        if not _snap_servable(snap):
            bad_snapshot_ids.append(qid)
        response_rows.append({"question_id": qid, "question_snapshot": snap})
        ordered_ids.append(qid)

    if missing_ids:
        raise RuntimeError(
            f"pyq_practice freeze aborted: {len(missing_ids)} selected question(s) "
            f"failed to load a bank row (e.g. {missing_ids[:5]})"
        )
    if bad_snapshot_ids:
        raise RuntimeError(
            f"pyq_practice freeze aborted: {len(bad_snapshot_ids)} snapshot(s) "
            f"missing options/correct_option_id (MCQ) or a valid numeric_answer "
            f"(integer) (e.g. {bad_snapshot_ids[:5]})"
        )
    if len(response_rows) != len(ids):
        raise RuntimeError(
            f"pyq_practice freeze aborted: frozen response count {len(response_rows)} "
            f"!= selected count {len(ids)}"
        )

    template_snapshot = {
        "source": source,
        "exam_id": exam_id,
        "exam_phase_id": exam_phase_id,
        "generated": True,
        "practice": True,
        "practice_mode": mode,
        "practice_target_id": target_id,
        # shape consumed by mock_engine.get_attempt / scoring (same as start_attempt)
        "question_ids": ordered_ids,
        "sections": [
            {
                "section_index": 0,
                "section_id": None,
                "section_label": "Practice",
                "question_ids": ordered_ids,
                "question_count": len(ordered_ids),
                "marks_per_correct": _MARKS_PER_CORRECT,
                "marks_per_wrong": _MARKS_PER_WRONG,
            }
        ],
        "interface_mode": "simple",
        "allow_switching": True,
        # practice is a learning mode: no negative marking, no section locks.
        "negative_marking": False,
        "marks_per_correct": _MARKS_PER_CORRECT,
        "marks_per_wrong": _MARKS_PER_WRONG,
        "total_questions": len(ordered_ids),
        "section_locks_enabled": False,
    }
    # Timed practice (GQR-R10): a server-owned countdown. mock_engine already honors
    # ``duration_sec`` on the frozen template — it drives attempt expiry and the
    # client-facing ``time_remaining_sec``. Absent/zero → untimed (prior behaviour).
    if duration_sec and duration_sec > 0:
        template_snapshot["duration_sec"] = int(duration_sec)
    return template_snapshot, response_rows, ordered_ids


def start_pyq_practice(
    sb,
    *,
    user_id: str,
    mode: str,
    target_id: str,
    exam_id: str | None = None,
    limit: int = _DEFAULT_LIMIT,
    blueprint_id: str | None = None,
    duration_sec: int | None = None,
    seconds_per_question: int | None = None,
    include_other_tier: bool = False,
    presentation_mode: str | None = None,
    exposure_cooldown: bool = False,
    band: str | None = None,
) -> dict:
    """Assemble and atomically start a PYQ practice attempt.

    Returns ``{outcome:'ready', attempt_id, blueprint_id, question_count,
    expires_at, source, exam_id}`` on success, or ``{outcome:'empty_pool'}`` when
    no eligible projected PYQ matches (endpoint → 409, zero writes). Raises
    ``PracticeInputError`` (→ 422) for bad input, or RuntimeError if the atomic
    RPC write fails (rolled back).

    ``blueprint_id``: pass a deterministic id to make the launch **idempotent** —
    ``start_attempt_from_blueprint`` reuses the existing in-progress attempt for a
    reused blueprint id (unique-violation path, migration 179) instead of starting
    a duplicate. Task-bound launchers (PR-9) derive it from the study task id so a
    double-click / retry returns the same attempt; once that attempt is submitted,
    the same id correctly starts a fresh attempt. Omit for a one-shot attempt.

    ``presentation_mode``: set only by the ``interactive_practice`` launch. When
    given it must be one of :data:`PRESENTATION_MODES` (else
    ``PracticeInputError``), and the attempt is frozen as an interactive one (see
    :func:`_freeze_interactive`). ``None`` leaves the frozen record exactly as
    before.

    ``exposure_cooldown`` (IPL-l): set only by a mixed or recommended launch,
    never by one where the learner picked the topic. It reads the learner's
    seen-set once and applies the EXPO-1 cooldown to topic-mode selection
    (:func:`select_practice_rows`). Any other mode refuses it
    (``PracticeInputError``). ``False`` leaves selection and the frozen record
    exactly as before.

    ``band`` (PRACTICE-1): topic mode only; see :func:`select_practice_rows`.
    ``None`` leaves selection exactly as before.
    """
    if presentation_mode is not None and presentation_mode not in PRESENTATION_MODES:
        raise PracticeInputError(f"unknown presentation_mode: {presentation_mode!r}")
    _validate_band(band)
    if band is not None and mode != "topic":
        raise PracticeInputError("band applies only to topic practice")
    is_rollup = mode == ROLLUP_MODE
    if mode not in _MODES and not is_rollup:
        raise PracticeInputError(f"unknown practice mode: {mode!r}")
    if not target_id:
        raise PracticeInputError("target_id is required")
    _require_uuid(target_id, "target_id")
    if exam_id is not None:
        _require_uuid(exam_id, "exam_id")
    # topic ids are shared across exams — a topic practice set is only well-defined
    # inside one exam, so exam_id is mandatory for topic mode.
    if mode == "topic" and not exam_id:
        raise PracticeInputError("exam_id is required for topic practice")
    if is_rollup and not exam_id:
        raise PracticeInputError("exam_id is required for topic practice")
    if exposure_cooldown and mode != "topic":
        raise PracticeInputError("exposure_cooldown applies only to recommended topic practice")

    source = _ROLLUP_SOURCE if is_rollup else _MODES[mode][0]
    limit = max(1, min(int(limit or _DEFAULT_LIMIT), _MAX_LIMIT))

    if is_rollup:
        rows = select_rollup_practice_rows(
            sb, exam_id=exam_id, target_id=target_id, limit=limit,
            include_other_tier=include_other_tier,
        )
    elif exposure_cooldown:
        rows = select_practice_rows(
            sb, mode=mode, exam_id=exam_id, target_id=target_id, limit=limit,
            include_other_tier=include_other_tier,
            seen=mock_exposure.load_seen_set(sb, user_id),
            **({"band": band} if band is not None else {}),
        )
    else:
        rows = select_practice_rows(
            sb, mode=mode, exam_id=exam_id, target_id=target_id, limit=limit,
            include_other_tier=include_other_tier,
            **({"band": band} if band is not None else {}),
        )
    if not rows:
        return {"outcome": "empty_pool", "question_count": 0}

    return _start_from_rows(
        sb,
        rows=rows,
        user_id=user_id,
        mode=mode,
        target_id=target_id,
        exam_id=exam_id,
        source=source,
        blueprint_id=blueprint_id,
        duration_sec=duration_sec,
        seconds_per_question=seconds_per_question,
        presentation_mode=presentation_mode,
        selector_extra={"exposure_cooldown": True} if exposure_cooldown else None,
    )


def _start_from_rows(
    sb,
    *,
    rows: list[dict],
    user_id: str,
    mode: str,
    target_id: str,
    exam_id: str | None,
    source: str,
    blueprint_id: str | None,
    duration_sec: int | None,
    seconds_per_question: int | None,
    presentation_mode: str | None,
    selector_extra: dict | None = None,
    finalize: Any = None,
) -> dict:
    """Freeze ``rows`` (already selected, in order) and start the attempt.

    Shared by :func:`start_pyq_practice` and :func:`start_practice_from_rows`.
    ``finalize(template_snapshot, response_rows)`` runs last, before the RPC,
    so a caller can stamp extra private fields into the frozen record."""
    # Single-exam invariant: never assemble an attempt spanning exams (would
    # contaminate attempt/analytics/mastery metadata under one recorded exam_id).
    pool_exams = {r.get("exam_id") for r in rows if r.get("exam_id")}
    if len(pool_exams) > 1:
        raise PracticeInputError(
            "practice selection spans multiple exams; pass exam_id to disambiguate"
        )
    resolved_exam_id = exam_id or (next(iter(pool_exams)) if pool_exams else None)

    ids = [r["id"] for r in rows]
    # Timed practice (GQR-R10): derive the server-owned countdown from the ACTUAL
    # frozen count × a per-question rate, so the timer matches the assembled set
    # (the projected pool may be smaller than ``limit``). An explicit ``duration_sec``
    # wins if both are passed.
    if duration_sec is None and seconds_per_question and seconds_per_question > 0:
        duration_sec = int(seconds_per_question) * len(ids)
    # _load_questions fails closed if the projected passage read fails.
    exam_phase_id, questions_by_id = learner_cache.run_reads(
        lambda: _resolve_exam_phase(sb, mode, target_id, rows), lambda: _load_questions(sb, ids)
    )
    subject_names = _load_subject_names(
        sb, [q.get("subject_id") for q in questions_by_id.values()]
    )
    template_snapshot, response_rows, ordered_ids = _build_practice_payload(
        ids,
        questions_by_id,
        exam_id=resolved_exam_id,
        exam_phase_id=exam_phase_id,
        source=source,
        mode=mode,
        target_id=target_id,
        duration_sec=duration_sec,
        subject_names=subject_names,
    )
    if presentation_mode is not None:
        _freeze_interactive(
            template_snapshot, response_rows, questions_by_id,
            presentation_mode=presentation_mode,
        )

    if finalize is not None:
        finalize(template_snapshot, response_rows)

    blueprint_for_rpc = {
        "source": source,
        "template_snapshot": template_snapshot,
        "section_snapshot": template_snapshot["sections"],
        "selector_snapshot": {
            "mode": mode, "target_id": target_id, "exam_id": resolved_exam_id,
            **(selector_extra or {}),
        },
        "question_ids": ordered_ids,
        "readiness_snapshot": {"question_count": len(ordered_ids)},
    }
    if blueprint_id:
        # Deterministic id → RPC reuses the in-progress attempt on retry (idempotent).
        blueprint_for_rpc["id"] = blueprint_id
    # ``expires_at`` is the ONE effective attempt deadline, enforced consistently by
    # every runtime path (get_attempt, save_answer, submit, auto-submit/sweeper) via
    # ``_time_remaining_sec``. Timed practice (GQR-R10) makes it the countdown window;
    # untimed practice keeps the long abandonment TTL and hides the clock in the read
    # layer. There is no second, display-only deadline.
    ttl = timedelta(seconds=duration_sec) if duration_sec and duration_sec > 0 else _ATTEMPT_TTL
    expires_at = (datetime.now(timezone.utc) + ttl).isoformat()

    rows_out = safe_required(
        lambda: sb.rpc(
            "start_attempt_from_blueprint",
            {
                "p_user": user_id,
                "p_exam": resolved_exam_id,
                "p_exam_phase": exam_phase_id,
                "p_blueprint": blueprint_for_rpc,
                "p_template_snapshot": template_snapshot,
                "p_response_rows": response_rows,
                "p_expires_at": expires_at,
            },
        ).execute(),
        op="pyq_practice.start_attempt_from_blueprint",
        log=logger,
    )
    if not rows_out:
        raise RuntimeError(
            "pyq_practice: start_attempt_from_blueprint returned no row "
            "(atomic write failed; nothing was persisted)"
        )
    row = rows_out[0]
    return {
        "outcome": "ready",
        "attempt_id": row.get("attempt_id"),
        "blueprint_id": row.get("blueprint_id"),
        "question_count": len(ordered_ids),
        "expires_at": expires_at,
        "source": source,
        "exam_id": resolved_exam_id,
    }


def projected_bank_rows_for_pyqs(sb, *, exam_id: str, pyq_question_ids: list[str]) -> dict[str, dict]:
    """``pyq_questions.id -> mock_question_bank row`` for the PYQs that have a
    launchable projected twin in ``exam_id``: selectable reviewer status,
    unexpired, and an ACTIVE projection. PYQs with none are absent.

    Reads the exam's projected bank once (paged), not one ``.in_`` per PYQ id —
    a drill's candidate list can be the exam's whole verified corpus. Where a
    PYQ has more than one projected row, the lowest bank id wins, so the
    mapping is deterministic. Raises on read failure (fail-closed)."""
    _require_uuid(exam_id, "exam_id")
    wanted = {str(p) for p in pyq_question_ids if p}
    if not wanted:
        return {}
    now_iso = _now_iso()
    rows = _read_paged(
        lambda a, b: sb.table("mock_question_bank")
        .select(
            "id,pyq_question_id,pyq_paper_id,section_id,topic_id,microtopic_id,"
            "exam_id,reviewer_status,valid_until,pyq_year"
        )
        .eq("exam_id", exam_id)
        .in_("reviewer_status", list(_SELECTABLE))
        .not_.is_("pyq_question_id", "null")
        .order("id")
        .range(a, b),
        op="pyq_practice.projected_bank_for_pyqs",
    )
    if rows is None:
        raise RuntimeError("pyq_practice: could not read the projected bank")
    candidates = [
        r for r in rows
        if str(r.get("pyq_question_id")) in wanted
        and (not r.get("valid_until") or str(r["valid_until"]) > now_iso)
    ]
    if not candidates:
        return {}
    active = _active_projection_ids(sb, [r["id"] for r in candidates])
    out: dict[str, dict] = {}
    for r in sorted(candidates, key=lambda r: str(r["id"])):
        if r["id"] in active:
            out.setdefault(str(r["pyq_question_id"]), r)
    return out


def start_practice_from_rows(
    sb,
    *,
    user_id: str,
    rows: list[dict],
    exam_id: str,
    practice_mode: str,
    target_id: str,
    presentation_mode: str,
    blueprint_id: str | None = None,
    finalize: Any = None,
) -> dict:
    """Start an ``interactive_practice`` attempt over an EXPLICIT, ordered list
    of projected bank rows (TRAP-1). The caller owns selection; this freezes
    exactly ``rows`` in the given order, with no re-sorting, capping or
    cooldown. The blueprint source is topic practice's (the migration-231
    CHECK allows no other practice tag); ``practice_mode`` is the free-text
    label frozen into the template. Same fail-closed freeze, idempotency
    (``blueprint_id``) and RPC as :func:`start_pyq_practice`."""
    if presentation_mode not in PRESENTATION_MODES:
        raise PracticeInputError(f"unknown presentation_mode: {presentation_mode!r}")
    _require_uuid(exam_id, "exam_id")
    _require_uuid(target_id, "target_id")
    if not rows:
        return {"outcome": "empty_pool", "question_count": 0}
    if any(r.get("exam_id") and str(r["exam_id"]) != str(exam_id) for r in rows):
        raise PracticeInputError("explicit practice rows span another exam")
    return _start_from_rows(
        sb,
        rows=rows,
        user_id=user_id,
        mode=practice_mode,
        target_id=target_id,
        exam_id=exam_id,
        source=_MODES["topic"][0],
        blueprint_id=blueprint_id,
        duration_sec=None,
        seconds_per_question=None,
        presentation_mode=presentation_mode,
        selector_extra={"explicit": True},
        finalize=finalize,
    )


# ── Paper-practice eligibility + empty-pool diagnosis (PRACTICE-PAPER-01) ────
#
# UPSC CSE Mains optional papers are entirely question_type='descriptive'. The
# mock engine is MCQ-only, so descriptive questions are never projected into
# pyq_mock_question_projections and `start_pyq_practice` correctly finds nothing.
# The 409 is right; a generic 409 after the learner has already picked a paper is
# not. These helpers let the picker hide what cannot launch, and let the launcher
# say WHY when something slips through.

# pyq_papers.metadata shapes that are never paper-practiceable, whatever their
# projection state.
#   thematic: the topic-wise half of the optional corpus. question_number is NULL
#             by design and there is no paper structure to practise.
#   retired:  superseded rows (e.g. a bucket that has been split). Kept for
#             lineage, never offered.
PAPER_PRACTICE_EXCLUDED_CODES = ("thematic_not_paper", "retired_paper")


def paper_practice_exclusion(paper_metadata: Any) -> str | None:
    """Return a stable code when a paper is structurally ineligible, else None.

    Structural means "not a practiceable paper at all", independent of how many
    projected questions it happens to have. Checked before any projection read so
    a thematic collection is never counted, listed or launched.
    """
    meta = paper_metadata if isinstance(paper_metadata, dict) else {}
    if meta.get("corpus_half") == "thematic":
        return "thematic_not_paper"
    if meta.get("retired") is True:
        return "retired_paper"
    return None


def is_paper_practiceable(paper_metadata: Any) -> bool:
    """True when the paper is not structurally excluded. Projection readiness is
    a separate question, answered by ``practice_ready_counts_by_paper``."""
    return paper_practice_exclusion(paper_metadata) is None


# Diagnosis codes returned alongside the 409 detail.
EMPTY_POOL_DEFAULT_CODE = "no_projected_questions"
EMPTY_POOL_DEFAULT_DETAIL = (
    "No verified, projected PYQ questions match this practice selection."
)
_EMPTY_POOL_DETAIL = {
    "thematic_not_paper": (
        "This is a topic-wise collection, not a paper. "
        "Paper practice isn't available."
    ),
    "descriptive_paper": (
        "Descriptive paper — answer-writing practice not available yet."
    ),
    "retired_paper": (
        "This paper has been superseded and is no longer offered for practice."
    ),
}


def diagnose_empty_pool(sb, *, mode: str, target_id: str) -> tuple[str, str]:
    """Explain an empty practice pool as ``(code, detail)``.

    Only paper mode can be diagnosed structurally — section and topic targets are
    not papers, so they fall through to the generic answer. Every read here is
    best-effort: a probe failure must not turn a clean 409 into a 500, so any
    exception degrades to the generic code.
    """
    if mode != "paper" or not target_id:
        return EMPTY_POOL_DEFAULT_CODE, EMPTY_POOL_DEFAULT_DETAIL
    try:
        res = (
            sb.table("pyq_papers")
            .select("id,metadata")
            .eq("id", target_id)
            .limit(1)
            .execute()
        )
        rows = getattr(res, "data", None) or []
    except Exception:  # noqa: BLE001 — a diagnosis probe must never escalate
        logger.warning("diagnose_empty_pool: paper read failed", exc_info=True)
        return EMPTY_POOL_DEFAULT_CODE, EMPTY_POOL_DEFAULT_DETAIL
    if not rows:
        return EMPTY_POOL_DEFAULT_CODE, EMPTY_POOL_DEFAULT_DETAIL

    structural = paper_practice_exclusion(rows[0].get("metadata"))
    if structural:
        return structural, _EMPTY_POOL_DETAIL[structural]

    # Not structurally excluded: is every VERIFIED question on it descriptive?
    # Only verified questions matter — the launcher would never select the rest,
    # so a pending MCQ does not make this a mixed paper from the learner's side.
    try:
        res = (
            sb.table("pyq_questions")
            .select("question_type")
            .eq("pyq_paper_id", target_id)
            .eq("reviewer_status", "verified")
            .limit(_PAGE)
            .execute()
        )
        qrows = getattr(res, "data", None) or []
    except Exception:  # noqa: BLE001
        logger.warning("diagnose_empty_pool: question read failed", exc_info=True)
        return EMPTY_POOL_DEFAULT_CODE, EMPTY_POOL_DEFAULT_DETAIL

    types = {(r.get("question_type") or "").strip().lower() for r in qrows if isinstance(r, dict)}
    types.discard("")
    if types and types == {"descriptive"}:
        return "descriptive_paper", _EMPTY_POOL_DETAIL["descriptive_paper"]

    return EMPTY_POOL_DEFAULT_CODE, EMPTY_POOL_DEFAULT_DETAIL
