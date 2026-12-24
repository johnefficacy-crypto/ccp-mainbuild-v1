"""Which authored ``mock_question_bank`` rows an exam's learners may be served (REG-CORPUS-02/04).

An authored row (``source_kind='authored'``, no ``pyq_question_id``) is written
once and serves every exam whose syllabus covers its topic. It therefore keeps
``exam_id`` NULL, and exam eligibility comes from the topic, not the row:

    row eligible for exam E  ⇔  row.source_kind = 'authored'
                               AND row.pyq_question_id IS NULL
                               AND row.exam_id IS NULL
                               AND topic(row) is eligible for E

    topic T eligible for E   ⇔  T.metadata HAS 'exams':  key(E) ∈ T.metadata.exams     (keyed)
                                T.metadata has no 'exams': T.subject ∈ BODY_AGNOSTIC_SUBJECTS
                                                           AND E's phase sections include
                                                           T.subject                      (body-agnostic)

``topic(row)`` is the row's PRIMARY topic — the single level id the row is
practised at (``microtopic_id`` when set, else ``topic_id``; see
``pyq_practice._row_level_id``). ``key(E)`` comes from :data:`EXAM_TOPIC_KEYS`,
the ONE place an exam slug is mapped to a topic-exam key. A keyed topic is
never widened by the body-agnostic rule: it serves only the exams it names.
An exam with no key and no body-agnostic section gets NO authored rows — never
all of them — and its pool read is not even issued.

Body-agnostic subjects (REG-CORPUS-04) are the shared Quant / Reasoning /
English / static GK trees: their topics carry no ``metadata.exams`` key by
design (migration 305) because every banking, SSC and regulator exam sits the
same syllabus. Which of them an exam examines comes from two sources:

* its own ``exam_phase_sections`` — every subject a section draws from, the
  primary AND any secondary subject of ``exam_phase_section_subjects``
  (PATTERN-DATA-1-FIX2; an unmapped section counts its own ``subject_id``) —
  used everywhere (topic practice, readiness, generated mocks, diagnostics);
* :data:`EXAM_AGNOSTIC_SUBJECTS` (REG-CORPUS-05) — an explicit per-exam list,
  UNIONed in for TOPIC PRACTICE ONLY (``include_configured_subjects``). Most
  live exams have no sections for the shared subjects yet (operator check
  2026-09-26: only SSC CGL and RBI Grade B do), so without it SEBI, IFSCA,
  PFRDA and NABARD learners could not practise Quant or GK at all. Generated
  mocks keep reading sections only: a mock's shape is the exam's authored
  pattern, never this list. No ``exam_phase_sections`` rows are implied.

Tier (REG-CORPUS-04). An authored row may carry ``metadata.exam_tier``
(``foundation`` | ``officer``). :data:`EXAM_TIERS` maps an exam slug to its
tier in one place. Tier never affects eligibility; topic practice asks for
same-tier rows by default (``same_tier_only``) and may include the other tier.
A row with no tier, or an exam with no tier, is never tier-filtered.
The generated-mock pool (TIER-1) of an exam whose tier has a fallback tier in
:data:`TIER_FALLBACK` (officer → foundation, one way) also reads the fallback
tier's rows, tagged with :data:`OTHER_TIER_KEY` (``tag_other_tier``):
selection draws same-tier rows first and fills a short section from the
tagged rows. A foundation exam's generated mocks stay tier-strict.

No new table and no junction: ``topics.metadata.exams`` is already the
catalogue's exam tag (``workbench/catalogs/topic_catalog_regulatory.json``).

Read failures (PATTERN-DATA-1-FIX2). Every read here takes ``strict``:

* ``strict=True`` — the generated-mock pool (selection, readiness, the
  pattern-pack check, all through ``diagnostics.authored_pool_rows``): a failed
  read RAISES ``DatabaseError``. A silently empty scope is a silently empty
  pool, which reads as "this exam has no authored questions".
* ``strict=False`` (default) — topic practice: a failed read is logged and
  fails closed (no authored rows from that read), so PYQ practice and the
  keyed path keep working while one read is down.

Either way an exam with no topic-exam key and no body-agnostic section gets
``[]`` with no pool read: that is "no rows", not a failure.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Callable, Iterable

from app.db.utils import execute_or_raise

logger = logging.getLogger("career_copilot.exam_intelligence.authored_scope")

#: exam slug -> the key carried in ``topics.metadata.exams``. Explicit, never
#: derived from the slug's shape: a new exam is opted in by adding a line here.
EXAM_TOPIC_KEYS: dict[str, str] = {
    "sebi-grade-a": "sebi",
    "pfrda-grade-a": "pfrda",
    "ifsca-grade-a": "ifsca",
    # SCOPE-BANK-1 (K2): the 7 banking exams draw the Banking and Financial
    # Awareness topics, which carry "bank" next to "ifsca" (OPS-SCOPE-BANK-1).
    "ibps-po": "bank",
    "national-ibps-clerk": "bank",
    "national-ibps-rrb-office-assistant": "bank",
    "national-ibps-rrb-officer-scale-i-ii-iii": "bank",
    "national-rbi-assistant": "bank",
    "national-sbi-clerk-junior-associate": "bank",
    "sbi-po": "bank",
    # SCOPE-RBIB-1 (G1): Phase I General Awareness draws the same topics, once
    # the section maps the two subjects. No Computer Knowledge (G2): it is
    # unkeyed, and no RBI Grade B section maps it.
    "rbi-grade-b": "bank",
}

#: Subjects whose topics are shared across exam bodies and carry no
#: ``metadata.exams`` key. Only these can be served through the body-agnostic
#: rule; an unkeyed topic of any other subject stays invisible to every exam.
BODY_AGNOSTIC_SUBJECTS: frozenset[str] = frozenset({
    "quantitative-aptitude",
    "general-intelligence-reasoning",
    "english-language",
    "general-knowledge",
    # SCOPE-BANK-1 (K1): shared like QRE/GK; which exams draw it is still decided
    # by the sections that map it (never by EXAM_AGNOSTIC_SUBJECTS).
    "computer-knowledge",
    # SCOPE-UPSC-1 (U2): subjects created by CAT-WAVES-1 (2026-12-15). Their
    # topics carry no metadata.exams key, so before this no exam drew them.
    # Which exams draw them is still decided by the sections that map them.
    "teaching-research-aptitude",      # UGC NET Paper I
    "mathematics-senior-secondary",    # NDA Mathematics
    "child-development-pedagogy",      # CTET
    "environmental-studies",           # CTET
    "civil-engineering",               # SSC JE / RRB JE
    "electrical-engineering",          # SSC JE / RRB JE
    "mechanical-engineering",          # SSC JE / RRB JE
})

#: SCOPE-UPSC-1 (U1): UPSC CSE's Prelims subjects, shared by every exam that
#: sits the CSE Prelims paper (IFoS) or a paper on the same syllabus (CAPF AC).
UPSC_PRELIMS_SUBJECTS: frozenset[str] = frozenset({"upsc-cse-prelims-gs", "upsc-csat"})

#: exam slug -> (source exam slug, subject slugs). The exam's generated-mock
#: base pool also reads the source exam's own rows (``exam_id`` = source; its
#: PYQ projections and exam-scoped authored rows) on those subjects only, as if
#: they were its own. Explicit per slug, like EXAM_TOPIC_KEYS; no other exam
#: reads another exam's rows, and the source exam's own pool is unchanged.
SHARED_POOL_SOURCES: dict[str, tuple[str, frozenset[str]]] = {
    "national-upsc-indian-forest-service": ("upsc-cse", UPSC_PRELIMS_SUBJECTS),
    "national-upsc-capf-assistant-commandant": ("upsc-cse", UPSC_PRELIMS_SUBJECTS),
}

EXAM_TIER_VALUES = ("foundation", "officer")

#: exam slug -> authored-content tier. Explicit, like EXAM_TOPIC_KEYS: an exam
#: missing here is never tier-filtered. Keyed by LIVE ``exams.slug`` values
#: (operator-verified 2026-09-26, REG-CORPUS-05); a slug that does not exist
#: live is dead config, so none is listed speculatively.
EXAM_TIERS: dict[str, str] = {
    # foundation — SSC, IBPS/SBI Clerk, RRB, RBI Assistant
    "national-ssc-combined-graduate-level-cgl": "foundation",
    "national-ssc-combined-higher-secondary-level-chsl": "foundation",
    "national-ssc-multi-tasking-staff-mts-havaldar": "foundation",
    "national-ssc-cpo-delhi-police-capf-sub-inspector": "foundation",
    "national-ssc-gd-constable": "foundation",
    "national-ibps-clerk": "foundation",
    "national-sbi-clerk-junior-associate": "foundation",
    "national-ibps-rrb-office-assistant": "foundation",
    "national-rrb-group-d-level-1": "foundation",
    "national-rbi-assistant": "foundation",
    "rrb-ntpc": "foundation",
    # officer — IBPS/SBI PO, RRB officers, RBI, regulators, NABARD, LIC
    "ibps-po": "officer",
    "sbi-po": "officer",
    "national-ibps-rrb-officer-scale-i-ii-iii": "officer",
    "rbi-grade-b": "officer",
    "sebi-grade-a": "officer",
    "ifsca-grade-a": "officer",
    "pfrda-grade-a": "officer",
    "national-nabard-grade-a": "officer",
    "national-lic-aao-ado": "officer",
}

#: The shared QRE + static GK subjects (a subset of BODY_AGNOSTIC_SUBJECTS).
QRE_GK_SUBJECTS: frozenset[str] = frozenset({
    "english-language",
    "general-intelligence-reasoning",
    "quantitative-aptitude",
    "general-knowledge",
})

#: exam slug -> body-agnostic subject slugs its learners may PRACTISE by topic,
#: in addition to whatever its exam_phase_sections examine. Topic practice only
#: (see module docstring). Explicit so it can be diffed against EXAM_TIERS by
#: tests/study_os/test_authored_scope_config.py; upsc-cse is deliberately absent
#: and no sandbox exam may appear.
EXAM_AGNOSTIC_SUBJECTS: dict[str, frozenset[str]] = {
    "national-ssc-combined-graduate-level-cgl": QRE_GK_SUBJECTS,
    "national-ssc-combined-higher-secondary-level-chsl": QRE_GK_SUBJECTS,
    "national-ssc-multi-tasking-staff-mts-havaldar": QRE_GK_SUBJECTS,
    "national-ssc-cpo-delhi-police-capf-sub-inspector": QRE_GK_SUBJECTS,
    "national-ssc-gd-constable": QRE_GK_SUBJECTS,
    "national-ibps-clerk": QRE_GK_SUBJECTS,
    "national-sbi-clerk-junior-associate": QRE_GK_SUBJECTS,
    "national-ibps-rrb-office-assistant": QRE_GK_SUBJECTS,
    "national-rrb-group-d-level-1": QRE_GK_SUBJECTS,
    "national-rbi-assistant": QRE_GK_SUBJECTS,
    "rrb-ntpc": QRE_GK_SUBJECTS,
    "ibps-po": QRE_GK_SUBJECTS,
    "sbi-po": QRE_GK_SUBJECTS,
    "national-ibps-rrb-officer-scale-i-ii-iii": QRE_GK_SUBJECTS,
    "rbi-grade-b": QRE_GK_SUBJECTS,
    "sebi-grade-a": QRE_GK_SUBJECTS,
    "ifsca-grade-a": QRE_GK_SUBJECTS,
    "pfrda-grade-a": QRE_GK_SUBJECTS,
    "national-nabard-grade-a": QRE_GK_SUBJECTS,
    "national-lic-aao-ado": QRE_GK_SUBJECTS,
}

_SANDBOX_MARK = "sandbox"

AUTHORED_SOURCE_KIND = "authored"

_ID_BATCH = 250  # repo-wide IN() bound (PostgREST URL length)


@dataclass(frozen=True)
class ExamAuthoredScope:
    """What an exam may be served from the authored bank."""

    key: str | None
    agnostic_subject_ids: frozenset[str]
    tier: str | None

    @property
    def empty(self) -> bool:
        return self.key is None and not self.agnostic_subject_ids


def _norm_slug(slug: str | None) -> str:
    return str(slug or "").strip().lower()


def topic_key_for_exam_slug(slug: str | None) -> str | None:
    """The topic-exam key for an exam slug, or ``None`` when it has none."""
    if not slug:
        return None
    return EXAM_TOPIC_KEYS.get(_norm_slug(slug))


def exam_tier_for_slug(slug: str | None) -> str | None:
    """The authored-content tier for an exam slug, or ``None``."""
    if not slug:
        return None
    return EXAM_TIERS.get(_norm_slug(slug))


def _scope_read(operation: str, call: Callable[[], Any], *, strict: bool, default: Any, context: Any) -> Any:
    """Run one scope read. ``strict``: a failure raises ``DatabaseError``
    (``execute_or_raise``). Otherwise it is logged and yields ``default``
    (fail closed). See the module docstring."""
    if strict:
        return execute_or_raise(f"authored_scope.{operation}", call)
    try:
        return call()
    except Exception:  # noqa: BLE001 — authored inclusion is additive; never break the PYQ pool
        logger.warning("authored_scope: %s read failed (%s)", operation, context, exc_info=True)
        return default


def _exam_slug(sb: Any, exam_id: str | None, *, strict: bool = False) -> str | None:
    if not exam_id:
        return None
    rows = _scope_read(
        "exam slug",
        lambda: sb.table("exams").select("id,slug").eq("id", exam_id).limit(1).execute().data or [],
        strict=strict, default=[], context=f"exam={exam_id}",
    )
    return rows[0].get("slug") if rows else None


def shared_pool_source(sb: Any, exam_id: str | None, *, strict: bool = False) -> tuple[str, list[str]] | None:
    """``(source_exam_id, subject_ids)`` whose rows the exam's base pool also
    reads (:data:`SHARED_POOL_SOURCES`), or ``None`` — for every exam not
    listed, and when the source exam or none of its subjects exists. A failed
    read raises when ``strict``, else yields ``None`` (fail closed)."""
    slug = _exam_slug(sb, exam_id, strict=strict)
    entry = SHARED_POOL_SOURCES.get(_norm_slug(slug)) if slug else None
    if not entry:
        return None
    source_slug, subject_slugs = entry

    def read() -> tuple[str, list[str]] | None:
        src = sb.table("exams").select("id,slug").eq("slug", source_slug).limit(1).execute().data or []
        if not src or not src[0].get("id") or str(src[0]["id"]) == str(exam_id):
            return None
        subs = sb.table("subjects").select("id,slug").in_("slug", sorted(subject_slugs)).execute().data or []
        ids = sorted(str(r["id"]) for r in subs if r.get("id") and _norm_slug(r.get("slug")) in subject_slugs)
        return (str(src[0]["id"]), ids) if ids else None

    return _scope_read("shared pool source", read, strict=strict, default=None, context=f"exam={exam_id}")


def configured_agnostic_subjects(slug: str | None) -> frozenset[str]:
    """Body-agnostic subject slugs :data:`EXAM_AGNOSTIC_SUBJECTS` grants the
    exam for topic practice. Never any for a sandbox exam, and never a subject
    outside BODY_AGNOSTIC_SUBJECTS."""
    s = _norm_slug(slug)
    if not s or _SANDBOX_MARK in s:
        return frozenset()
    return frozenset(EXAM_AGNOSTIC_SUBJECTS.get(s, frozenset())) & BODY_AGNOSTIC_SUBJECTS


def agnostic_config_drift() -> dict[str, list[str]]:
    """Exams in one config map but not the other (REG-CORPUS-05 drift guard)."""
    tiers, agnostic = set(EXAM_TIERS), set(EXAM_AGNOSTIC_SUBJECTS)
    return {
        "agnostic_without_tier": sorted(agnostic - tiers),
        "tier_without_agnostic": sorted(tiers - agnostic),
    }


def log_agnostic_config_drift(log: logging.Logger = logger) -> list[str]:
    """Startup check: warn for every exam granted body-agnostic eligibility by
    config but given no tier (its learners would get both tiers unfiltered).
    Returns the offending slugs."""
    drift = agnostic_config_drift()
    for slug in drift["agnostic_without_tier"]:
        log.warning("authored_scope: exam %s has body-agnostic eligibility but no EXAM_TIERS entry", slug)
    for slug in drift["tier_without_agnostic"]:
        log.warning("authored_scope: exam %s has a tier but no EXAM_AGNOSTIC_SUBJECTS entry", slug)
    return drift["agnostic_without_tier"]


_WARNED_UNTIERED: set[str] = set()


def resolve_exam_topic_key(sb: Any, exam_id: str | None) -> str | None:
    """Read the exam's slug and map it. ``None`` on no exam, unknown slug, or a
    failed read — the caller then serves no keyed authored rows (fail closed)."""
    return topic_key_for_exam_slug(_exam_slug(sb, exam_id))


def _chunked_in(sb: Any, table: str, cols: str, col: str, ids: list[str]) -> list[dict]:
    out: list[dict] = []
    for i in range(0, len(ids), _ID_BATCH):
        out.extend(sb.table(table).select(cols).in_(col, ids[i : i + _ID_BATCH]).execute().data or [])
    return out


def configured_subject_ids(sb: Any, slug: str | None, *, strict: bool = False) -> frozenset[str]:
    """Subject ids for :func:`configured_agnostic_subjects`. A failed read
    grants nothing, or raises when ``strict``."""
    slugs = sorted(configured_agnostic_subjects(slug))
    if not slugs:
        return frozenset()
    rows = _scope_read(
        "configured subjects",
        lambda: sb.table("subjects").select("id,slug").in_("slug", slugs).execute().data or [],
        strict=strict, default=[], context=f"exam={slug}",
    )
    return frozenset(str(r["id"]) for r in rows if r.get("id") and _norm_slug(r.get("slug")) in slugs)


def agnostic_subject_ids_for_exam(sb: Any, exam_id: str | None, *, strict: bool = False) -> frozenset[str]:
    """Body-agnostic subjects the exam's phase sections examine: every subject
    a section draws from — primary and secondary, ``section_subject_ids`` (one
    mapping read for all the exam's sections) — not only its ``subject_id``.

    A failed read (exam phases, sections, the mapping, subjects) yields the
    empty set (no body-agnostic rows; the keyed path is unaffected), or raises
    when ``strict``."""
    if not exam_id:
        return frozenset()

    def read() -> frozenset[str]:
        # Lazy: diagnostics imports this module.
        from app.exam_intelligence.diagnostics import section_subject_ids

        phases = sb.table("exam_phases").select("id").eq("exam_id", exam_id).execute().data or []
        phase_ids = sorted({str(p["id"]) for p in phases if p.get("id")})
        if not phase_ids:
            return frozenset()
        sections = _chunked_in(sb, "exam_phase_sections", "id,exam_phase_id,subject_id", "exam_phase_id", phase_ids)
        mapped = section_subject_ids(
            sb, [{"section_id": s["id"], "subject_id": s.get("subject_id")} for s in sections if s.get("id")]
        )
        subject_ids = sorted({str(x) for ids in mapped.values() for x in ids if x})
        if not subject_ids:
            return frozenset()
        subjects = _chunked_in(sb, "subjects", "id,slug", "id", subject_ids)
        return frozenset(
            str(s["id"]) for s in subjects
            if s.get("id") and _norm_slug(s.get("slug")) in BODY_AGNOSTIC_SUBJECTS
        )

    return _scope_read("section subjects", read, strict=strict, default=frozenset(), context=f"exam={exam_id}")


def resolve_exam_scope(
    sb: Any, exam_id: str | None, *, include_configured_subjects: bool = False, strict: bool = False
) -> ExamAuthoredScope:
    """Key, body-agnostic subjects and tier for ``exam_id``. Empty on no exam,
    or on a failed slug read unless ``strict`` (which raises).

    Body-agnostic subjects are the exam's phase-section subjects, UNIONed with
    :data:`EXAM_AGNOSTIC_SUBJECTS` when ``include_configured_subjects`` (topic
    practice only)."""
    slug = _exam_slug(sb, exam_id, strict=strict)
    if not slug:
        return ExamAuthoredScope(None, frozenset(), None)
    agnostic = agnostic_subject_ids_for_exam(sb, exam_id, strict=strict)
    if include_configured_subjects:
        agnostic = agnostic | configured_subject_ids(sb, slug, strict=strict)
    tier = exam_tier_for_slug(slug)
    if agnostic and tier is None and _norm_slug(slug) not in _WARNED_UNTIERED:
        _WARNED_UNTIERED.add(_norm_slug(slug))
        logger.warning("authored_scope: exam %s serves body-agnostic rows but has no tier", slug)
    return ExamAuthoredScope(key=topic_key_for_exam_slug(slug), agnostic_subject_ids=agnostic, tier=tier)


def topic_carries_key(topic_metadata: Any, key: str) -> bool:
    """True when ``metadata.exams`` is a list containing ``key``."""
    if not key or not isinstance(topic_metadata, dict):
        return False
    exams = topic_metadata.get("exams")
    return isinstance(exams, list) and key in exams


def topic_is_eligible(topic: dict, scope: ExamAuthoredScope) -> bool:
    """The topic half of the eligibility rule (module docstring)."""
    meta = topic.get("metadata")
    if isinstance(meta, dict) and "exams" in meta:
        return bool(scope.key) and topic_carries_key(meta, scope.key)
    return str(topic.get("subject_id") or "") in scope.agnostic_subject_ids


def eligible_topic_ids(
    sb: Any,
    key: "str | ExamAuthoredScope | None",
    topic_ids: Iterable[str],
    *,
    strict: bool = False,
) -> set[str]:
    """The subset of ``topic_ids`` eligible under ``key`` (a bare topic-exam
    key, keyed rule only) or a full :class:`ExamAuthoredScope`.

    A failed topics read yields no eligible topics (and so no authored rows),
    never an unfiltered set — or raises when ``strict``.
    """
    scope = key if isinstance(key, ExamAuthoredScope) else ExamAuthoredScope(key, frozenset(), None)
    ids = sorted({str(t) for t in topic_ids if t})
    if scope.empty or not ids:
        return set()
    rows = _scope_read(
        "topics",
        lambda: _chunked_in(sb, "topics", "id,metadata,subject_id", "id", ids),
        strict=strict, default=[], context=f"{len(ids)} topics",
    )
    return {str(r["id"]) for r in rows if r.get("id") and topic_is_eligible(r, scope)}


def row_topic_id(row: dict) -> str | None:
    """A bank row's primary (practised-level) topic: ``microtopic_id`` else ``topic_id``."""
    tid = row.get("microtopic_id") or row.get("topic_id")
    return str(tid) if tid else None


def row_exam_tier(row: dict) -> str | None:
    meta = row.get("metadata") if isinstance(row.get("metadata"), dict) else {}
    tier = meta.get("exam_tier")
    return tier if tier in EXAM_TIER_VALUES else None


#: Key set to True on a pool row of the exam's fallback tier
#: (``authored_rows_for_exam(tag_other_tier=True)``, TIER-1).
OTHER_TIER_KEY = "other_tier"

#: exam tier -> the tier whose authored rows may fill a short generated-mock
#: section (TIER-1). One way: an officer section may be filled with foundation
#: rows; a foundation exam never draws officer rows.
TIER_FALLBACK: dict[str, str] = {"officer": "foundation"}


def is_other_tier_row(row: dict) -> bool:
    """True for a pool row tagged other-tier by ``tag_other_tier``."""
    return bool(row.get(OTHER_TIER_KEY))


def apply_authored_filters(q: Any) -> Any:
    """Narrow a ``mock_question_bank`` query to multi-exam authored rows."""
    return (
        q.eq("source_kind", AUTHORED_SOURCE_KIND)
        .is_("pyq_question_id", None)
        .is_("exam_id", None)
    )


def authored_rows_for_exam(
    sb: Any,
    exam_id: str | None,
    fetch: Callable[[], list[dict]],
    *,
    same_tier_only: bool = False,
    tag_other_tier: bool = False,
    include_configured_subjects: bool = False,
    strict: bool = False,
    scope: ExamAuthoredScope | None = None,
) -> list[dict]:
    """Authored rows eligible for ``exam_id``, from a caller-built read.

    ``fetch()`` runs the caller's pool read (its own status / type / validity
    filters plus :func:`apply_authored_filters`) and must select ``topic_id``
    and ``microtopic_id`` (and ``metadata`` when ``same_tier_only``). It is not
    called at all when the exam has no key and no body-agnostic section. Rows
    are re-checked here against the authored predicate so a stub or a partial
    filter can never widen the result.

    ``same_tier_only`` drops rows whose ``metadata.exam_tier`` differs from the
    exam's tier; untiered rows, and every row for an untiered exam, are kept.

    ``tag_other_tier`` (TIER-1, generated-mock pool; ignored with
    ``same_tier_only``) keeps the rows of the exam's fallback tier
    (:data:`TIER_FALLBACK`) and returns each one as a copy with
    :data:`OTHER_TIER_KEY` set to True; any other tier's rows are dropped, as
    with ``same_tier_only``. Same-tier rows, untiered rows and every row of an
    untiered exam are returned untagged.

    ``include_configured_subjects`` adds :data:`EXAM_AGNOSTIC_SUBJECTS` to the
    exam's section subjects — topic practice passes True; generated mocks and
    diagnostics do not.

    ``strict`` (the generated-mock pool): any failed read — the scope reads,
    ``fetch()``, the topics read — raises ``DatabaseError`` instead of
    returning ``[]``. Otherwise (topic practice) each fails closed.

    ``scope``: the exam's already-resolved scope (it must have been resolved
    with the same ``include_configured_subjects``); ``None`` reads it here.
    """
    if scope is None:
        scope = resolve_exam_scope(
            sb, exam_id, include_configured_subjects=include_configured_subjects, strict=strict
        )
    if scope.empty:
        return []
    rows = _scope_read(
        "authored pool", lambda: fetch() or [], strict=strict, default=[], context=f"exam={exam_id}"
    )
    rows = [
        r for r in rows
        if r.get("source_kind") == AUTHORED_SOURCE_KIND
        and not r.get("pyq_question_id")
        and not r.get("exam_id")
    ]
    if scope.tier and (same_tier_only or tag_other_tier):
        keep = {None, scope.tier}
        if tag_other_tier and not same_tier_only and TIER_FALLBACK.get(scope.tier):
            keep.add(TIER_FALLBACK[scope.tier])
        rows = [r for r in rows if row_exam_tier(r) in keep]
    if not rows:
        return []
    allowed = eligible_topic_ids(sb, scope, (row_topic_id(r) for r in rows), strict=strict)
    rows = [r for r in rows if row_topic_id(r) in allowed]
    if tag_other_tier and not same_tier_only and scope.tier:
        rows = [
            {**r, OTHER_TIER_KEY: True} if row_exam_tier(r) not in (None, scope.tier) else r
            for r in rows
        ]  # only fallback-tier rows remain other than same-tier / untiered
    return rows
