"""ADAPT-1 — per-aspirant signals for the adaptive mock, read once per start.

Locked decisions (ADAPT-1 brief): A3 signals for ALL users (not allowlist
gated) — per-topic accuracy from every answered response in every submitted
attempt (generated mocks, template mocks, PYQ practice: all share
``mock_attempts`` / ``mock_attempt_responses``), plus the roadmap state
(studied / Weak / Revise) from ``roadmap.build_roadmap``. Live mastery is not
read. A5: fewer than ``ADAPT_COLD_START_MIN_ANSWERED`` answered responses on
this exam → adaptive is not offered.

TOPIC NODE (P3)
    Since migration 270 a bank row's ``topic_id`` is the top-level topic and
    ``microtopic_id`` the child (``270_pyq_projection_microtopic_fidelity.sql``).
    The frozen ``question_snapshot`` carries both (``mock_engine._question_snapshot``).
    ``node_for(topic_id, microtopic_id)``: the roadmap's macro for ``topic_id``
    (a legacy row whose ``topic_id`` is a microtopic rolls up to its parent),
    else the roadmap's macro for ``microtopic_id``, else ``topic_id``, else
    ``microtopic_id``.

READS (≤ 1 query per store, batched; no per-attempt or per-question query)
    mock_attempts           user_id + status='submitted' (idx_mock_attempts_user_id)
    mock_templates          exam_id of the template attempts' templates (only if any)
    mock_attempt_responses  by attempt_id chunks (idx_mock_attempt_responses_attempt_id)
    roadmap.build_roadmap   one call (its own bounded reads)
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field

from app.common.pagination import in_chunks
from app.study_os.response_shape import ANSWER_COLUMNS, response_answered

logger = logging.getLogger("career_copilot.study_os.adaptive_signals")

# ── constants (ADAPT-1 S3/S4/S5) ────────────────────────────────────────────
ADAPT_MIN_TOPIC_POOL = 9
ADAPT_SECTION_ELIGIBLE_SHARE = 0.60
ADAPT_EXPLORATION_SHARE = 0.20
ADAPT_MAX_PER_TOPIC = 3
ADAPT_WEAK_ACCURACY = 0.50
ADAPT_WEAK_MIN_ANSWERED = 3
ADAPT_COLD_START_MIN_ANSWERED = 30

# ANS-SHAPE-1 (AS-b): DB prefilter on any answer column; the Python
# ``response_answered`` check below is authoritative (blank text, empty list).
_ANSWERED_OR = (
    "selected_option_id.not.is.null,numeric_answer.not.is.null,"
    "text_answer.not.is.null,autosave_snapshot->response_meta->arrangement.not.is.null"
)

# Reason codes recorded per topic in ``adaptive_plan`` (A6 chips:
# "weak", "due for revision", "not yet tested", "new").
REASON_WEAK = "weak"
REASON_REVISE = "due_for_revision"
REASON_UNTESTED = "not_yet_tested"
REASON_NEW = "new"
BUCKET_ORDER = (REASON_WEAK, REASON_REVISE, REASON_UNTESTED)

_ROADMAP_STUDIED = ("studied", "mastered")
_ATTEMPT_ID_CHUNK = 200
_PAGE_SIZE = 1000


@dataclass
class AdaptiveSignals:
    """Per topic-level node: answered / correct, roadmap state and flags."""

    total_answered_on_exam: int = 0
    answered: dict[str, int] = field(default_factory=dict)
    correct: dict[str, int] = field(default_factory=dict)
    roadmap: dict[str, dict] = field(default_factory=dict)  # node -> {state, weak, revise, name}
    node_of: dict[str, str] = field(default_factory=dict)  # roadmap topic/micro id -> macro id
    names: dict[str, str] = field(default_factory=dict)
    roadmap_ok: bool = False

    def node_for(self, topic_id, microtopic_id=None) -> str | None:
        t = str(topic_id) if topic_id else None
        m = str(microtopic_id) if microtopic_id else None
        if t and t in self.node_of:
            return self.node_of[t]
        if m and m in self.node_of:
            return self.node_of[m]
        return t or m

    def accuracy(self, node: str) -> float | None:
        n = self.answered.get(node, 0)
        return self.correct.get(node, 0) / n if n else None

    def is_weak(self, node: str) -> bool:
        acc = self.accuracy(node)
        return (
            self.answered.get(node, 0) >= ADAPT_WEAK_MIN_ANSWERED
            and acc is not None
            and acc < ADAPT_WEAK_ACCURACY
        )

    def bucket(self, node: str) -> str | None:
        """A4 priority bucket for a topic node, or None (no adaptive reason)."""
        if self.is_weak(node):
            return REASON_WEAK
        rm = self.roadmap.get(node) or {}
        if rm.get("revise"):
            return REASON_REVISE
        if self.answered.get(node, 0) == 0:
            if rm.get("state") in _ROADMAP_STUDIED:
                return REASON_UNTESTED
            return REASON_NEW
        return None

    @property
    def answers_needed(self) -> int:
        return max(0, ADAPT_COLD_START_MIN_ANSWERED - self.total_answered_on_exam)

    @property
    def cold_start(self) -> bool:
        return self.total_answered_on_exam < ADAPT_COLD_START_MIN_ANSWERED


def _paged(make_query) -> list[dict]:
    rows: list[dict] = []
    start = 0
    while True:
        page = make_query().range(start, start + _PAGE_SIZE - 1).execute().data or []
        rows.extend(page)
        if len(page) < _PAGE_SIZE:
            return rows
        start += _PAGE_SIZE


def _json_field(row: dict, column: str, key: str):
    """``column->>key`` selected as ``key``; tolerate a client that returns the
    whole jsonb column instead of the projected alias."""
    if key in row:
        return row.get(key)
    blob = row.get(column)
    return blob.get(key) if isinstance(blob, dict) else None


def _roadmap_index(roadmap: dict, sig: AdaptiveSignals) -> None:
    for subject in roadmap.get("subjects") or []:
        for macro in subject.get("macros") or []:
            tid = str(macro.get("topic_id"))
            sig.node_of[tid] = tid
            sig.names[tid] = macro.get("name")
            sig.roadmap[tid] = {
                "state": macro.get("state"),
                "weak": bool(macro.get("weak")),
                "revise": bool(macro.get("revise")),
            }
            for micro in macro.get("micros") or []:
                mid = str(micro.get("topic_id"))
                sig.node_of[mid] = tid
                sig.names.setdefault(mid, micro.get("name"))


def load_signals(sb, user_id: str, exam_id: str, *, with_roadmap: bool = True) -> AdaptiveSignals:
    """One call per start. See the module docstring for reads and the node rule."""
    sig = AdaptiveSignals()
    if with_roadmap:
        from app.study_os.roadmap import build_roadmap

        try:
            _roadmap_index(build_roadmap(sb, user_id, exam_id), sig)
            sig.roadmap_ok = True
        except Exception as exc:  # noqa: BLE001 — roadmap is a signal, not a gate
            logger.warning("adaptive_signals: roadmap unavailable user=%s exam=%s: %s", user_id, exam_id, exc)
    if not user_id:
        return sig

    attempts = _paged(
        lambda: sb.table("mock_attempts")
        .select("id, template_id, exam_id:template_snapshot->>exam_id")
        .eq("user_id", user_id)
        .eq("status", "submitted")
    )
    if not attempts:
        return sig
    exam_of: dict[str, str | None] = {}
    template_ids: set[str] = set()
    for a in attempts:
        aid = a.get("id")
        if not aid:
            continue
        ex = _json_field(a, "template_snapshot", "exam_id")
        exam_of[aid] = str(ex) if ex else None
        if not ex and a.get("template_id"):
            template_ids.add(str(a["template_id"]))
    if template_ids:
        tpl_exam = {
            str(t["id"]): t.get("exam_id")
            for t in (
                in_chunks(
                    sorted(template_ids),
                    lambda batch: sb.table("mock_templates").select("id, exam_id").in_("id", batch).execute().data,
                )
                or []
            )
        }
        for a in attempts:
            if a.get("id") in exam_of and exam_of[a["id"]] is None and a.get("template_id"):
                ex = tpl_exam.get(str(a["template_id"]))
                exam_of[a["id"]] = str(ex) if ex else None

    ids = list(exam_of)
    responses: list[dict] = []
    for i in range(0, len(ids), _ATTEMPT_ID_CHUNK):
        chunk = ids[i : i + _ATTEMPT_ID_CHUNK]
        responses.extend(
            _paged(
                lambda c=chunk: sb.table("mock_attempt_responses")
                .select(
                    f"attempt_id, is_correct, {ANSWER_COLUMNS}, "
                    "topic_id:question_snapshot->>topic_id, "
                    "microtopic_id:question_snapshot->>microtopic_id"
                )
                .in_("attempt_id", c)
                .or_(_ANSWERED_OR)
            )
        )

    for r in responses:
        if not response_answered(r) or r.get("attempt_id") not in exam_of:
            continue
        if exam_of[r["attempt_id"]] == str(exam_id):
            sig.total_answered_on_exam += 1
        node = sig.node_for(
            _json_field(r, "question_snapshot", "topic_id"),
            _json_field(r, "question_snapshot", "microtopic_id"),
        )
        if not node:
            continue
        sig.answered[node] = sig.answered.get(node, 0) + 1
        if r.get("is_correct") is True:
            sig.correct[node] = sig.correct.get(node, 0) + 1
    return sig
