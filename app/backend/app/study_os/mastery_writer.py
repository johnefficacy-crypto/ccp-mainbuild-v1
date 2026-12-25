from __future__ import annotations

import logging
import os
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Literal
from uuid import uuid4

from app.db.utils import execute_or_raise
from app.study_os import learner_cache
from app.study_os.attempt_classification_readiness import check_classification_readiness
from app.study_os.attempt_evidence import load_mock_attempt_evidence
from app.study_os.mastery_engine import derive_from_analytics
from app.study_os.mastery_engine.mastery_delta import derive_mastery_deltas_from_totals
from app.study_os.mastery_engine.schemas import DerivedAttemptAnalytics
from app.study_os.response_shape import ANSWER_COLUMNS, response_answered

logger = logging.getLogger("career_copilot.study_os.mastery_writer")

FlagState = Literal["off", "shadow", "live"]


class MasteryClassificationNotReady(Exception):
    """Classifications are not yet fully populated for this attempt.

    Raised by process_attempt_sync when mock_attempt_response_classification
    is missing rows relative to mock_attempt_responses.  The caller is
    responsible for rescheduling the mastery retry job.
    """

# Per-attempt mastery delta cap, in mastery units (0..1). 0.15 unit == 15 db.
_CAP_UNIT = Decimal("0.15")

# Trust weight applied to mastery deltas by source. Manual self-reports carry
# ~30% of the influence of a platform-scored attempt at the same accuracy, so
# they can still nudge mastery without dominating it. See
# docs/architecture/mock_trust_model.md for the rationale.
TRUST_WEIGHT: dict[str, Decimal] = {
    "platform_verified": Decimal("1.0"),
    "admin_verified": Decimal("1.0"),
    "self_reported": Decimal("0.3"),
}


def _weighted_delta(base_delta: Decimal, trust_level: str) -> Decimal:
    """Scale a capped mastery delta by the source trust weight."""
    return base_delta * TRUST_WEIGHT.get(trust_level, Decimal("0.3"))


# ── Sample-size gate (MASTERY-GATE-01) ────────────────────────────────────
#
# Live evidence from the 23 shadow-mode attempts: attempt df35b2a8 answered ONE
# question (correct) out of 75 and produced an average proposed_delta_db of
# +14.40 against the ±15 cap; fade04bf answered 1 of 10 and produced +9.60. The
# cap and the [0,100] clamp both work — the defect is that a one-observation
# sample is allowed to reach the cap at all. ``weight_volume`` in
# derive_mastery_deltas caps the volume discount at 1.0 but has no floor, so a
# single hard PYQ (weight 1.5 × 1.2 = 1.8) already carries 36% of full volume.
#
# Both floors REFUSE rather than discount. A one-question sample weighted at
# 0.2 still moves mastery for no reason and makes the stored number harder to
# reason about later; zero observations of sufficient weight means zero change.
#
# Both floors drop deltas; neither suppresses error patterns. CORR-1: the
# attempt floor ALSO applies to correction drafts, enforced inside
# mastery_engine.correction_tasks (MIN_ANSWERED_FOR_CORRECTIONS, pinned equal
# to MIN_ANSWERED_QUESTIONS_PER_ATTEMPT) — a 4-question attempt is too thin to
# open a correction. An error is evidence at n=1 — a rate estimate is not — and
# ``error_signal`` is a flat 10.0 in the planner's _score_topic, wider than the
# current top-eight score spread, so suppressing error patterns on a short
# attempt would move the plan further than the mastery gate it rode in on.
#
# Starting values, not derived constants — tune here, not at the call sites.
MIN_ANSWERED_QUESTIONS_PER_ATTEMPT = 5
MIN_ANSWERED_QUESTIONS_PER_TOPIC = 2

# Observable refusal signal, mirroring ``correction_metrics``: tests read it and
# ops can scrape it. A refusal is never silent — it is also logged with the
# attempt id, user id and answered count.
mastery_gate_metrics: Counter = Counter()

# ── Job outcome (SPINE-1) ─────────────────────────────────────────────────────
#
# Every mastery_retry run that finishes records ONE outcome object on its
# mock_attempt_jobs row (``outcome`` jsonb, migration 332), so "why did this
# attempt write nothing?" is answerable from the row instead of from logs:
#
#   {result: "written" | "refused",
#    reason: null | "empty_attempt" | "attempt_floor" | "no_topics" | "topic_floor",
#    answered, topics_written, topics_below_floor, flag_state}
#
# ``answered`` is the raw count of responses with a selected option (what the
# user did), ``topics_written`` the number of topic deltas that survived both
# floors, ``topics_below_floor`` the topic ids the topic floor refused (also
# listed on a "written" outcome when some siblings were skipped).
OUTCOME_WRITTEN = "written"
OUTCOME_REFUSED = "refused"
REASON_EMPTY_ATTEMPT = "empty_attempt"
REASON_ATTEMPT_FLOOR = "attempt_floor"
REASON_NO_TOPICS = "no_topics"
REASON_TOPIC_FLOOR = "topic_floor"

# SPINE-2: a mock review's source tag (audit reason, outcome source) and trust.
REVIEW_SOURCE = "mock_review"
REVIEW_TRUST_LEVEL = "self_reported"


def _answered_question_count(analytics: DerivedAttemptAnalytics) -> int:
    """How many questions in this attempt the user actually answered.

    ``attempted`` is set by the evidence loader from
    ``response_shape.response_answered`` (ANS-SHAPE-1) and is the single source of truth for answered-ness (DEFECT-001).
    Never re-derive it from ``is_correct`` or any other proxy.
    """
    return sum(1 for q in analytics.questions if q.attempted)


# Correction CATEGORY now comes from the shared correction_policy (§7) on the
# CorrectionTaskDraft itself — MasteryWriter is a pure persistence adapter and
# carries NO classification logic. It only persists draft.category verbatim.

# Observable signal for a recoverable deferral (mock_tests compat row not yet
# present). Tests read this; ops can scrape it. Not a silent skip.
correction_metrics: Counter = Counter()


def _require_link(name: str, value: Any) -> None:
    """SPINE-2-FIX1: every audit / shadow row carries its source link.

    user_topic_mastery_audit and mock_mastery_shadow CHECK at most one of
    attempt_id / mock_test_id (339); the writer guarantees exactly one by never
    issuing a write without the link its path keys on.
    """
    if not value:
        raise ValueError(f"MasteryWriter: {name} is required for a mastery audit/shadow write")


class MasteryWriter:
    def __init__(self, supabase: Any, flag_state: FlagState) -> None:
        self.supabase = supabase
        self.flag_state = flag_state

    async def process_attempt(self, attempt_id: str) -> None:
        self.process_attempt_sync(attempt_id)

    def process_attempt_sync(self, attempt_id: str) -> None:
        # Ordering decision (PR-fix-3): implementation B — the writer derives
        # mastery inline from the persisted raw attempt data (mock_attempts +
        # mock_attempt_responses, whose is_correct is set at submit time), NOT
        # from mock_attempt_summary. It therefore does not depend on PR4's
        # derivation having run, and a failed/pending derivation cannot silently
        # suppress mastery writes. See docs/study_os/mock_submit_flow.md.
        if self.flag_state == "off":
            return

        # TOPIC-LESS REFUSAL (SPINE-1 / ed665628) — terminal, first run. When the
        # user answered questions but none of them carries a topic_id, there is
        # nothing mastery could ever attach a delta to: the evidence loader drops
        # topic-less rows, so derivation yields no deltas, no error patterns and
        # no correction drafts for them. Waiting on classifications cannot change
        # that, so this sits BEFORE the readiness gate: no analytics re-enqueue,
        # no MasteryClassificationNotReady, no retry — the job completes refused.
        raw_answered, answered_with_topic = self._raw_answered_counts(attempt_id)
        if raw_answered > 0 and answered_with_topic == 0:
            mastery_gate_metrics["no_topics_refused"] += 1
            logger.info(
                "mastery refused (no topics): attempt=%s answered=%d flag=%s — "
                "no answered question carries a topic_id; terminal, no retry",
                attempt_id,
                raw_answered,
                self.flag_state,
            )
            self._record_outcome(
                attempt_id,
                result=OUTCOME_REFUSED,
                reason=REASON_NO_TOPICS,
                answered=raw_answered,
                topics_written=0,
                topics_below_floor=[],
            )
            return

        readiness = check_classification_readiness(self.supabase, attempt_id)
        if not readiness.ready:
            # Classifications not yet populated — analytics_retry hasn't run yet
            # (or ran and failed partially).  Re-enqueue analytics so it can
            # classify all responses; then the D4 handoff will re-enqueue this
            # mastery job once analytics succeeds.
            from app.study_os.mock_engine import JOB_ANALYTICS_RETRY, schedule_job  # noqa: PLC0415
            schedule_job(self.supabase, JOB_ANALYTICS_RETRY, attempt_id)
            raise MasteryClassificationNotReady(
                f"classification_not_ready: missing={len(readiness.missing_question_ids)} "
                f"duplicate={len(readiness.duplicate_question_ids)}"
            )

        analytics = self._load_analytics(attempt_id)
        if analytics is None:
            return

        trust_level = self._load_trust_level(attempt_id)
        current_mastery = self._load_current_mastery(analytics.user_id)
        existing_error_topics = self._load_existing_error_topics(analytics.user_id)
        result = derive_from_analytics(
            analytics, current_mastery, existing_error_topics, source_trust=trust_level
        )
        below_floor: list[str] = []

        # ATTEMPT FLOOR — the whole delta set is dropped, but derivation still
        # ran, so the error patterns derived from the same analytics survive
        # (correction drafts apply the same floor themselves — CORR-1). The
        # floor sits here rather than before derive_from_analytics because
        # error patterns are NOT rate estimates: an error is evidence at n=1.
        # Placing it earlier would also suppress them,
        # and ``error_signal`` is a flat 10.0 in the planner's _score_topic —
        # wider than the current top-eight score spread — so that placement
        # would change plan output more than the mastery gate itself.
        #
        # Nothing is written for a refused attempt: the empty list means no live
        # write and no mock_mastery_shadow row (the payload guard in
        # _write_shadow). The shadow table stays a clean pre-flip baseline — a
        # row written from a smoke test would be indistinguishable from a real
        # observation, and there is no "refused" marker in that schema.
        answered = _answered_question_count(analytics)
        if answered < MIN_ANSWERED_QUESTIONS_PER_ATTEMPT:
            mastery_gate_metrics["attempt_floor_refused"] += 1
            logger.info(
                "mastery refused (attempt floor): attempt=%s user=%s answered=%d "
                "minimum=%d questions=%d flag=%s — %d delta(s) dropped, no shadow "
                "row; error patterns unaffected, no correction drafts",
                attempt_id,
                analytics.user_id,
                answered,
                MIN_ANSWERED_QUESTIONS_PER_ATTEMPT,
                len(analytics.questions),
                self.flag_state,
                len(result.mastery_deltas),
            )
            deltas: list[Any] = []
        else:
            # TOPIC FLOOR — a topic backed by a single answered question is one
            # observation, and one observation can reach the ±15 cap (see the
            # module header). Refuse that topic's delta; every other topic in the
            # same attempt is unaffected and its delta is byte-identical to what
            # it would have been without this gate — nothing here rescales a
            # surviving delta. ``MasteryDelta.attempted`` is the per-topic
            # answered count the engine already computed
            # (mastery_engine/mastery_delta.py:64,86); no extra read.
            deltas = self._apply_topic_floor(
                attempt_id, analytics.user_id, result.mastery_deltas
            )
            kept_ids = {d.topic_id for d in deltas}
            below_floor = sorted(
                {str(d.topic_id) for d in result.mastery_deltas if d.topic_id not in kept_ids}
            )

        self._write_shadow(attempt_id, deltas, self.flag_state, trust_level)

        if self.flag_state == "live":
            self._apply_mastery(attempt_id, deltas, trust_level)
            # Never gated: a wrong answer is still evidence of an error even when
            # it is the only one for its topic, or the only one in the attempt.
            self._apply_error_patterns(result.error_signals)
            self._draft_correction_tasks(attempt_id, result.correction_task_drafts)

        # Recorded last, after every write above succeeded: an exception before
        # this point leaves the job to the existing retry path with no outcome.
        if deltas:
            outcome_result, reason = OUTCOME_WRITTEN, None
        elif raw_answered == 0:
            outcome_result, reason = OUTCOME_REFUSED, REASON_EMPTY_ATTEMPT
        elif answered < MIN_ANSWERED_QUESTIONS_PER_ATTEMPT:
            outcome_result, reason = OUTCOME_REFUSED, REASON_ATTEMPT_FLOOR
        elif below_floor:
            outcome_result, reason = OUTCOME_REFUSED, REASON_TOPIC_FLOOR
        else:
            # Answered enough, yet no topic produced a delta at all.
            outcome_result, reason = OUTCOME_REFUSED, REASON_NO_TOPICS
        self._record_outcome(
            attempt_id,
            result=outcome_result,
            reason=reason,
            answered=raw_answered,
            topics_written=len(deltas),
            topics_below_floor=below_floor,
        )

    def _raw_answered_counts(self, attempt_id: str) -> tuple[int, int]:
        """(answered, answered-with-topic) straight from mock_attempt_responses.

        Answered-ness is ``response_shape.response_answered`` (DEFECT-001,
        ANS-SHAPE-1: option, integer, text or authored arrangement); the
        topic is the frozen ``question_snapshot.topic_id`` the evidence loader
        reads. Counted before the readiness gate, so it never depends on
        classifications.
        """
        rows = (
            self.supabase.table("mock_attempt_responses")
            .select(f"{ANSWER_COLUMNS}, question_snapshot")
            .eq("attempt_id", attempt_id)
            .execute()
            .data
            or []
        )
        answered = [r for r in rows if response_answered(r)]
        with_topic = sum(1 for r in answered if (r.get("question_snapshot") or {}).get("topic_id"))
        return len(answered), with_topic

    def _record_outcome(
        self,
        attempt_id: str,
        *,
        result: str,
        reason: str | None,
        answered: int,
        topics_written: int,
        topics_below_floor: list[str],
    ) -> dict:
        """Write the outcome object onto this attempt's active mastery_retry job.

        Targets the pending/running row for (attempt, flag_state) — the row both
        the submit route (claimed as running) and the sweeper (marked running)
        complete right after this method returns — so the job runner itself
        needs no change. Idempotent: a re-run overwrites the same object.
        Failure raises (execute_or_raise), so the job is retried rather than
        completed without its outcome.
        """
        outcome = {
            "result": result,
            "reason": reason,
            "answered": answered,
            "topics_written": topics_written,
            "topics_below_floor": list(topics_below_floor),
            "flag_state": self.flag_state,
        }
        execute_or_raise(
            "mock_attempt_jobs.mastery_outcome",
            lambda: self.supabase.table("mock_attempt_jobs")
            .update({"outcome": outcome})
            .eq("job_kind", "mastery_retry")
            .eq("attempt_id", attempt_id)
            .eq("mastery_flag_state", self.flag_state)
            .in_("status", ["pending", "running"])
            .execute(),
        )
        return outcome

    def _apply_topic_floor(
        self, attempt_id: str, user_id: str, deltas: list[Any]
    ) -> list[Any]:
        """Drop deltas backed by fewer than MIN_ANSWERED_QUESTIONS_PER_TOPIC answers."""
        kept: list[Any] = []
        for d in deltas:
            if d.attempted < MIN_ANSWERED_QUESTIONS_PER_TOPIC:
                mastery_gate_metrics["topic_floor_refused"] += 1
                logger.info(
                    "mastery refused (topic floor): attempt=%s user=%s topic=%s "
                    "answered=%d minimum=%d — no delta for this topic",
                    attempt_id,
                    user_id,
                    d.topic_id,
                    d.attempted,
                    MIN_ANSWERED_QUESTIONS_PER_TOPIC,
                )
                continue
            kept.append(d)
        return kept

    def redraft_corrections(self, attempt_id: str) -> None:
        """Recovery entry point: re-derive and (idempotently) draft corrections
        for ``attempt_id`` AFTER its mock_tests compat row exists.

        Called by the mock_tests-retry sweeper hook so a transient missing-row
        miss in :meth:`_draft_correction_tasks` is recovered, not lost. Only
        meaningful at FF=live (corrections are a live-only write); shadow/off
        return without touching anything. Idempotent: the per-user open-draft
        unique indexes (migration 334) make ensure_mock_correction_drafts merge
        into the existing open draft, and its evidence entry is keyed by
        mock_test_id, so re-running adds nothing new.
        """
        if self.flag_state != "live":
            return
        analytics = self._load_analytics(attempt_id)
        if analytics is None:
            return
        trust_level = self._load_trust_level(attempt_id)
        current_mastery = self._load_current_mastery(analytics.user_id)
        existing_error_topics = self._load_existing_error_topics(analytics.user_id)
        result = derive_from_analytics(
            analytics, current_mastery, existing_error_topics, source_trust=trust_level
        )
        self._draft_correction_tasks(attempt_id, result.correction_task_drafts)

    # ── SPINE-2: self-reported mock reviews ─────────────────────────────────
    #
    # A review of a manual_log / imported_result mock carries per-topic totals,
    # not per-question responses, and has no mock_attempts row. It goes through
    # the same gates as an attempt — flag + allowlist (resolved by the caller
    # with resolve_effective_mastery_flag), both floors, the ±0.15 cap, trust
    # weighting and a recorded outcome — but is keyed on the mock_tests row:
    # shadow and audit rows carry mock_test_id (migration 339), the delta goes
    # through apply_mock_review_mastery_delta, and the outcome is stored on
    # mock_tests.analysis_payload.mastery_outcome (there is no job row).
    #
    # Trust is always self_reported: the reviewer typed these totals, whatever
    # the mock row's own trust_level. First review wins per (user, topic, mock):
    # the RPC skips a topic whose audit row already exists.
    def process_review(
        self, user_id: str, mock_test_id: str, topic_totals: list[dict[str, Any]]
    ) -> dict | None:
        """Apply one review's per-topic totals; return the recorded outcome.

        ``topic_totals`` is ``[{topic_id, correct_answers, wrong_answers}]``
        (repeats of a topic are summed). Answered = correct + wrong. Every DB
        failure raises ``DatabaseError`` (execute_or_raise) — nothing here is
        best-effort. Returns None when the flag is off (nothing is written).
        """
        if self.flag_state == "off":
            return None

        totals: dict[str, tuple[int, int]] = {}
        for t in topic_totals or []:
            topic_id = t.get("topic_id")
            if not topic_id:
                continue
            correct = max(0, int(t.get("correct_answers") or 0))
            wrong = max(0, int(t.get("wrong_answers") or 0))
            prev = totals.get(str(topic_id), (0, 0))
            totals[str(topic_id)] = (prev[0] + correct, prev[1] + wrong)
        answered = sum(c + w for c, w in totals.values())

        deltas: list[Any] = []
        below_floor: list[str] = []
        already_applied = 0
        if answered == 0:
            reason: str | None = REASON_EMPTY_ATTEMPT
        elif answered < MIN_ANSWERED_QUESTIONS_PER_ATTEMPT:
            mastery_gate_metrics["attempt_floor_refused"] += 1
            logger.info(
                "mastery refused (attempt floor): mock_review=%s user=%s answered=%d "
                "minimum=%d flag=%s",
                mock_test_id, user_id, answered, MIN_ANSWERED_QUESTIONS_PER_ATTEMPT,
                self.flag_state,
            )
            reason = REASON_ATTEMPT_FLOOR
        else:
            current = execute_or_raise(
                "mock_review.load_current_mastery",
                lambda: self._load_current_mastery(user_id),
            )
            proposed = derive_mastery_deltas_from_totals(user_id, totals, current)
            deltas = self._apply_topic_floor(mock_test_id, user_id, proposed)
            kept = {d.topic_id for d in deltas}
            below_floor = sorted({str(d.topic_id) for d in proposed if d.topic_id not in kept})
            self._write_review_shadow(mock_test_id, deltas)
            if self.flag_state == "live":
                already_applied = self._apply_review_mastery(mock_test_id, deltas)
            if deltas:
                reason = None
            elif below_floor:
                reason = REASON_TOPIC_FLOOR
            else:
                reason = REASON_NO_TOPICS

        outcome = {
            "result": OUTCOME_WRITTEN if deltas else OUTCOME_REFUSED,
            "reason": reason,
            "answered": answered,
            "topics_written": len(deltas),
            "topics_below_floor": below_floor,
            "flag_state": self.flag_state,
            # First review wins: topics a previous review of this mock already
            # moved, which this run therefore left alone.
            "topics_already_applied": already_applied,
            "source": REVIEW_SOURCE,
        }
        self._record_review_outcome(mock_test_id, outcome)
        return outcome

    def _write_review_shadow(self, mock_test_id: str, deltas: list[Any]) -> None:
        _require_link("mock_test_id", mock_test_id)
        payload = []
        for d in deltas:
            unweighted_db = (d.capped_delta * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            weighted = _weighted_delta(d.capped_delta, REVIEW_TRUST_LEVEL)
            delta_db = (weighted * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            current_db = (d.current_mastery * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            payload.append({
                "id": str(uuid4()),
                "mock_test_id": mock_test_id,
                "user_id": d.user_id,
                "topic_id": d.topic_id,
                "proposed_delta_unit": str(weighted),
                "proposed_delta_db": str(delta_db),
                "proposed_delta_db_unweighted": str(unweighted_db),
                "current_mastery_db": str(current_db),
                "would_be_mastery_db": str(min(Decimal("100"), max(Decimal("0"), current_db + delta_db))),
                "flag_state": self.flag_state,
                "trust_level": REVIEW_TRUST_LEVEL,
            })
        if payload:
            # First decision per (mock_test, topic, flag) wins, as for attempts.
            execute_or_raise(
                "mock_review.mock_mastery_shadow",
                lambda: self.supabase.table("mock_mastery_shadow").upsert(
                    payload,
                    on_conflict="mock_test_id,topic_id,flag_state",
                    ignore_duplicates=True,
                ).execute(),
            )

    def _apply_review_mastery(self, mock_test_id: str, deltas: list[Any]) -> int:
        """Apply capped, trust-weighted deltas; return how many were already applied."""
        _require_link("mock_test_id", mock_test_id)
        already = 0
        for d in deltas:
            delta_unit = min(_CAP_UNIT, max(-_CAP_UNIT, Decimal(str(d.capped_delta))))
            delta_unit = _weighted_delta(delta_unit, REVIEW_TRUST_LEVEL)
            delta_db = (delta_unit * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            res = execute_or_raise(
                "mock_review.apply_mock_review_mastery_delta",
                lambda d=d, delta_db=delta_db: self.supabase.rpc(
                    "apply_mock_review_mastery_delta",
                    {
                        "p_user_id": d.user_id,
                        "p_topic_id": d.topic_id,
                        "p_mock_test_id": mock_test_id,
                        "p_delta_db": float(delta_db),
                        "p_reason": REVIEW_SOURCE,
                    },
                ).execute(),
            )
            data = getattr(res, "data", None)
            if isinstance(data, list):
                data = data[0] if data else None
            learner_cache.invalidate_user(d.user_id)
            if isinstance(data, dict) and data.get("applied") is False:
                already += 1
        return already

    def _record_review_outcome(self, mock_test_id: str, outcome: dict) -> None:
        """Merge ``outcome`` into mock_tests.analysis_payload.mastery_outcome."""
        rows = execute_or_raise(
            "mock_review.read_analysis_payload",
            lambda: self.supabase.table("mock_tests")
            .select("analysis_payload")
            .eq("id", mock_test_id)
            .limit(1)
            .execute()
            .data
            or [],
        )
        payload = dict((rows[0].get("analysis_payload") if rows else None) or {})
        payload["mastery_outcome"] = outcome
        execute_or_raise(
            "mock_review.mastery_outcome",
            lambda: self.supabase.table("mock_tests")
            .update({"analysis_payload": payload})
            .eq("id", mock_test_id)
            .execute(),
        )

    def _load_analytics(self, attempt_id: str) -> DerivedAttemptAnalytics | None:
        # PR-7: the mock-attempt normalization now lives in the unified attempt
        # evidence adapter, so mock and direct-PYQ (trap-drill) attempts share one
        # evidence surface. Behaviour is unchanged for the mock path.
        return load_mock_attempt_evidence(self.supabase, attempt_id)

    def _load_trust_level(self, attempt_id: str) -> str:
        rows = (
            self.supabase.table("mock_tests")
            .select("trust_level")
            .eq("mock_attempt_id", attempt_id)
            .limit(1)
            .execute()
            .data or []
        )
        # Platform attempts always go through mock_attempts, so default to
        # platform_verified if the mock_tests row isn't written yet.
        return (rows[0].get("trust_level") or "platform_verified") if rows else "platform_verified"

    def _load_current_mastery(self, user_id: str) -> dict[str, Decimal]:
        rows = self.supabase.table("user_topic_mastery").select("topic_id,mastery_score").eq("user_id", user_id).execute().data or []
        out: dict[str, Decimal] = {}
        for r in rows:
            if r.get("topic_id"):
                out[r["topic_id"]] = Decimal(str(r.get("mastery_score") or "50")) / Decimal("100")
        return out

    def _load_existing_error_topics(self, user_id: str) -> set[str]:
        rows = self.supabase.table("user_topic_error_patterns").select("topic_id").eq("user_id", user_id).execute().data or []
        return {r.get("topic_id") for r in rows if r.get("topic_id")}

    def _write_shadow(self, attempt_id: str, deltas: list[Any], flag_state: FlagState, trust_level: str = "platform_verified") -> None:
        _require_link("attempt_id", attempt_id)
        payload = []
        for d in deltas:
            unweighted_db = (d.capped_delta * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            weighted = _weighted_delta(d.capped_delta, trust_level)
            delta_db = (weighted * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            current_db = (d.current_mastery * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            would_be = min(Decimal("100"), max(Decimal("0"), current_db + delta_db))
            payload.append({
                "id": str(uuid4()),
                "attempt_id": attempt_id,
                "user_id": d.user_id,
                "topic_id": d.topic_id,
                "proposed_delta_unit": str(weighted),
                "proposed_delta_db": str(delta_db),
                "proposed_delta_db_unweighted": str(unweighted_db),
                "current_mastery_db": str(current_db),
                "would_be_mastery_db": str(would_be),
                "flag_state": flag_state,
                "trust_level": trust_level,
            })
        if payload:
            # Idempotency boundary for submit replays and safe retries: preserve
            # the first accepted shadow decision for each attempt/topic/mode and
            # ignore later reruns instead of overwriting them. The backing unique
            # index is added in migration 180.
            self.supabase.table("mock_mastery_shadow").upsert(
                payload,
                on_conflict="attempt_id,topic_id,flag_state",
                ignore_duplicates=True,
            ).execute()

    def _apply_mastery(self, attempt_id: str, deltas: list[Any], trust_level: str = "platform_verified") -> None:
        _require_link("attempt_id", attempt_id)
        for d in deltas:
            # Cap (whiplash guard): bound one mock's swing to ±0.15 unit. PR5a
            # emits both delta_raw_unit and delta_capped_unit; we read the capped
            # field (``capped_delta``) and re-cap defensively so a bad upstream
            # value can never write more than ±15 db. This is a different
            # invariant from the [0,100] clamp the RPC applies (overflow guard).
            # Trust weight is applied after capping so a self-reported mock can
            # never exceed the cap even at weight=1.0.
            delta_unit = min(_CAP_UNIT, max(-_CAP_UNIT, Decimal(str(d.capped_delta))))
            delta_unit = _weighted_delta(delta_unit, trust_level)
            delta_db = (delta_unit * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            # Idempotent + atomic. The RPC skips when an audit row already exists
            # for (user, topic, attempt), and applies the clamp + mastery write +
            # audit insert in one transaction, so re-submission is a silent no-op
            # and partial failure can't desync mastery from its audit trail.
            self.supabase.rpc(
                "apply_mock_mastery_delta",
                {
                    "p_user_id": d.user_id,
                    "p_topic_id": d.topic_id,
                    "p_attempt_id": attempt_id,
                    "p_delta_db": float(delta_db),
                    "p_reason": "mock_submit",
                },
            ).execute()
            learner_cache.invalidate_user(d.user_id)

    def _apply_error_patterns(self, signals: list[Any]) -> None:
        # Schema: user_topic_error_patterns (migration 033).
        # Columns: id, user_id, topic_id, error_type, frequency_count, evidence, ...
        # microtopic_id and error_count are NOT in the schema; microtopic_id is
        # stored in evidence JSONB. No unique index covers (user_id, topic_id,
        # error_type) without exam_id/exam_phase_id, so each signal inserts a
        # new row; dedup/aggregation happens at read time.
        for s in signals:
            self.supabase.table("user_topic_error_patterns").insert({
                "id": str(uuid4()),
                "user_id": s.user_id,
                "topic_id": s.topic_id,
                "error_type": s.error_type,
                "frequency_count": s.count,
                "evidence": {
                    "microtopic_id": s.microtopic_id,
                    "signal_strength": float(s.signal_strength),
                    "evidence_question_ids": s.evidence_question_ids,
                },
            }).execute()

    def _load_mock_test_id_for_attempt(self, attempt_id: str) -> str | None:
        """The mock_tests.id for this attempt's compat row, or None if not emitted
        yet. mock_correction_tasks.mock_test_id is a NOT NULL FK to mock_tests, so
        corrections cannot be drafted until that row exists."""
        rows = (
            self.supabase.table("mock_tests")
            .select("id")
            .eq("mock_attempt_id", attempt_id)
            .limit(1)
            .execute()
            .data
            or []
        )
        return rows[0].get("id") if rows else None

    @staticmethod
    def _source_questions_from_evidence(draft: Any) -> list[str]:
        """The wrong/source question ids backing this draft (stored in the legacy
        ``source_questions`` jsonb column)."""
        return [str(q) for q in (draft.evidence.related_question_ids or [])]

    def _draft_correction_tasks(self, attempt_id: str, drafts: list[Any]) -> None:
        """Persist corrections into the EXISTING mock_correction_tasks schema (063).

        Pure persistence adapter: the CATEGORY is taken verbatim from
        ``draft.category`` (computed by the shared correction_policy from error
        evidence) — NO classification happens here. Writes only columns that
        exist (mock_test_id, user_id, category, title, topic, source_questions,
        state); never the mastery-engine-shaped task_type/priority/evidence_json/
        duration_minutes/source_attempt_id, and never mock_test_id=None.
        All unique (category, topic) keys are persisted in ONE call to the
        ensure_mock_correction_drafts RPC — the full correction set is atomic:
        either all new rows land or none do. CORR-1 (migration 334): a key that
        already has an open draft for this user (from any attempt) is merged
        into it — source question ids unioned, this attempt appended to
        metadata.evidence — instead of opening a second draft.
        When the mock_tests compat row is not present yet, corrections are
        deferred with an observable signal and recovered by the mock_tests-retry
        sweeper hook.
        """
        if not drafts:
            return
        mock_test_id = self._load_mock_test_id_for_attempt(attempt_id)
        if not mock_test_id:
            # RECOVERABLE, NOT silent: the mock_tests emit is best-effort with a
            # sweeper retry; redraft_corrections re-runs once the row lands.
            correction_metrics["correction_deferred_missing_mock_test"] += 1
            logger.warning(
                "correction draft deferred: no mock_tests compat row yet for "
                "attempt=%s (recoverable via mock_tests_retry sweeper)",
                attempt_id,
            )
            return

        from app.study_os.correction_policy import CANONICAL_CATEGORIES, correction_title

        seen: set[tuple[str, str | None]] = set()
        payload: list[dict] = []
        user_id: str | None = None
        for d in drafts:
            category = d.category
            if category not in CANONICAL_CATEGORIES:
                # Policy could not classify this draft — skip rather than guess
                # (no blind default; never violate the 063 CHECK).
                continue
            topic = d.topic_id
            key = (category, topic)
            if key in seen:
                continue  # de-dup within this batch
            seen.add(key)
            user_id = d.user_id
            payload.append({
                "category": category,
                "topic": topic,
                "title": correction_title(category),
                "source_questions": self._source_questions_from_evidence(d),
            })

        if not payload:
            return

        # Single RPC call — all desired keys in one DB transaction.
        # Any error propagates; ON CONFLICT merges into the user's open draft.
        self.supabase.rpc(
            "ensure_mock_correction_drafts",
            {
                "p_mock_test_id": mock_test_id,
                "p_user_id": user_id,
                "p_drafts": payload,
            },
        ).execute()


    def _load_persisted_shadow_decisions(self, attempt_id: str) -> list[dict]:
        """Read the frozen shadow write decisions for this attempt from mock_mastery_shadow."""
        return (
            self.supabase.table("mock_mastery_shadow")
            .select(
                "topic_id,proposed_delta_db,proposed_delta_db_unweighted,"
                "current_mastery_db,would_be_mastery_db,trust_level,flag_state,decided_at"
            )
            .eq("attempt_id", attempt_id)
            .execute()
            .data
            or []
        )

    def derive_preview(self, attempt_id: str) -> dict | None:
        """Read-only preview — zero writes, no feature-flag dependency.

        Delegates to attempt_derivation module.  Returns None when the attempt
        is not found.  Output shape:
          response_counts            — 4-bucket response state (selected /
                                       marked_unanswered / visited_unanswered /
                                       untouched)
          classification_coverage    — readiness snapshot from classification table
          classification_counts      — error_type → count
          persisted_shadow_decision  — frozen shadow rows + duplicate detection
          replay_consistency         — EXACT Decimal replay vs persisted baseline;
                                       no mutable current mastery in this section
          attempt_evidence_corrections — deterministic corrections (no user state)
          current_state_preview      — mutable-baseline re-derivation, explicitly
                                       labeled; never used to determine PASS/FAIL
        """
        from app.study_os.attempt_derivation import (  # noqa: PLC0415
            derive_attempt_evidence_corrections,
            derive_current_state_preview,
            load_attempt_inputs,
            load_persisted_shadow_decisions,
            replay_from_persisted_baseline,
        )

        inputs = load_attempt_inputs(self.supabase, attempt_id)
        if inputs is None:
            return None

        persisted = load_persisted_shadow_decisions(self.supabase, attempt_id)
        replay = replay_from_persisted_baseline(persisted, inputs.analytics, inputs.trust_level)
        corrections = derive_attempt_evidence_corrections(inputs.analytics, inputs.trust_level)
        current_state = derive_current_state_preview(
            self.supabase, inputs.analytics, inputs.trust_level
        )

        return {
            "response_counts": {
                "selected": inputs.response_counts.selected,
                "marked_unanswered": inputs.response_counts.marked_unanswered,
                "visited_unanswered": inputs.response_counts.visited_unanswered,
                "untouched": inputs.response_counts.untouched,
            },
            "classification_coverage": {
                "response_count": inputs.classification_coverage.response_count,
                "classification_count": inputs.classification_coverage.classification_count,
                "missing_question_ids": inputs.classification_coverage.missing_question_ids,
                "duplicate_question_ids": inputs.classification_coverage.duplicate_question_ids,
                "ready": inputs.classification_coverage.ready,
            },
            "classification_counts": inputs.classification_counts,
            "persisted_shadow_decision": {
                "rows": persisted.rows,
                "duplicate_keys": persisted.duplicate_keys,
            },
            "replay_consistency": {
                "status": replay.status,
                "sample_count": replay.sample_count,
                "exact_match_count": replay.exact_match_count,
                "missing": replay.missing,
                "extra": replay.extra,
                "mismatches": replay.mismatches,
            },
            "attempt_evidence_corrections": corrections,
            "current_state_preview": current_state,
        }


def get_mastery_write_flag() -> FlagState:
    raw = (os.getenv("FF_MOCK_MASTERY_WRITES") or "off").strip().lower()
    return raw if raw in {"off", "shadow", "live"} else "off"


LIVE_FOR_EVERYONE_SENTINEL = "*"


def resolve_effective_mastery_flag(requested_flag: FlagState, user_id: str) -> FlagState:
    """Resolve the global flag against the per-user live allowlist.

    Behaviour matrix:
      off    → off   (allowlist and sentinel irrelevant)
      shadow → shadow (allowlist and sentinel irrelevant)
      live + user_id missing/blank      → shadow   (fail-closed, even with `*`)
      live + allowlist contains `*`     → live     (everyone; MASTERY-FF-2)
      live + user in allowlist          → live
      live + user NOT in allowlist      → shadow   (fail-closed)
      live + allowlist empty/malformed  → shadow   (fail-closed)

    The allowlist is read from FF_MOCK_MASTERY_LIVE_USER_IDS as a
    comma-separated list of user UUIDs.  An empty or whitespace-only value,
    or one with no entries (``,,,``), is treated as "no users allowed"
    (fail-closed), so flipping the global FF to live with an empty allowlist
    produces shadow writes only.

    The one exception to fail-closed is the sentinel: the literal ``*`` as
    one entry of the list after trimming (``*``, `` * ``, ``*,<uuid>``) means
    every user with a non-blank id resolves to live.  No other spelling
    (``all``, ``ALL``, ``%``) is a sentinel — those are ordinary entries that
    match no user.  There is deliberately no second environment variable.
    """
    if requested_flag != "live":
        return requested_flag

    if not isinstance(user_id, str) or not user_id.strip():
        logger.warning(
            "resolve_effective_mastery_flag: FF=live but user_id is missing or "
            "blank — downgrading to shadow",
        )
        return "shadow"

    raw_ids = os.getenv("FF_MOCK_MASTERY_LIVE_USER_IDS", "").strip()
    if not raw_ids:
        logger.warning(
            "resolve_effective_mastery_flag: FF=live but FF_MOCK_MASTERY_LIVE_USER_IDS "
            "is empty — downgrading to shadow for user=%s",
            user_id,
        )
        return "shadow"

    try:
        allowlist = {uid.strip() for uid in raw_ids.split(",") if uid.strip()}
    except Exception:
        logger.exception(
            "resolve_effective_mastery_flag: failed to parse FF_MOCK_MASTERY_LIVE_USER_IDS — "
            "downgrading to shadow for user=%s",
            user_id,
        )
        return "shadow"

    if LIVE_FOR_EVERYONE_SENTINEL in allowlist:
        logger.info(
            "resolve_effective_mastery_flag: FF_MOCK_MASTERY_LIVE_USER_IDS contains "
            "the sentinel '*' — everyone is live (not a per-user allowlist match)",
        )
        return "live"

    if user_id in allowlist:
        return "live"

    return "shadow"
