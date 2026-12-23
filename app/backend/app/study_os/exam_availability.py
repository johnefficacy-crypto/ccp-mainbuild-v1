"""GATE-1 — what a learner can use today for one exam (read-only).

Backs ``GET /api/study/exams/{slug}/availability``, the read behind the
``ExamNotReady`` screen. Every fact reuses a query another surface already
runs:

* ``planner_ready`` — the exam drawer's rule (active + >=1 locked coverage row).
* ``has_pyqs``      — the Exam Intelligence learner paper set is non-empty
  (verified papers with >=1 verified question).
* ``has_mocks``     — some generated-mock mode can start, by the Mocks page's
  own options read.
* ``related_ready`` — up to three other planner-ready exams: same family
  first, then same category, then the ready exams most learners target.

Fails soft: a failed read reports ``False`` / ``[]`` for that fact, never an
exception. The screen then simply offers less; it never claims content that a
read did not confirm.
"""
from __future__ import annotations

import logging
from typing import Any, Callable

from app.common.pagination import in_chunks

logger = logging.getLogger(__name__)

RELATED_LIMIT = 3
_POPULARITY_ROW_CAP = 5000


def _soft(label: str, fn: Callable[[], Any], default: Any) -> Any:
    try:
        return fn()
    except Exception:  # noqa: BLE001 - fail-soft by contract
        logger.warning("exam availability: %s read failed", label, exc_info=True)
        return default


def _has_pyqs(supabase: Any, exam_id: str) -> bool:
    from app.exam_intelligence import pyq_learner

    _papers, questions = pyq_learner.load_learner_paper_set(supabase, exam_id)
    return bool(questions)


def _has_mocks(supabase: Any, exam_id: str) -> bool:
    from app.study_os.generated_mock_attempt import build_mode_options

    options = build_mode_options(supabase, exam_id=exam_id)
    for phase in options.get("phases") or []:
        if any((mode or {}).get("ready") for mode in (phase.get("modes") or {}).values()):
            return True
        if any(s.get("ready") for s in phase.get("topic_sections") or []):
            return True
    return False


def _popularity(supabase: Any, exam_ids: list[str]) -> dict[str, int]:
    """How many learners target each exam. Ranking input only; never returned."""
    if not exam_ids:
        return {}
    rows = (
        in_chunks(exam_ids, lambda batch: (
            supabase.table("profiles")
            .select("target_exam")
            .in_("target_exam", batch)
            .limit(_POPULARITY_ROW_CAP)
            .execute()
            .data
        ))
        or []
    )
    counts: dict[str, int] = {}
    for r in rows:
        key = str(r.get("target_exam"))
        counts[key] = counts.get(key, 0) + 1
    return counts


def _related_ready(
    supabase: Any,
    exam: dict[str, Any],
    locked_counts: Callable[[Any, list[str]], dict[str, int] | None],
) -> list[dict[str, Any]]:
    rows = (
        supabase.table("exams")
        .select("id,slug,name,exam_type,exam_family_id,is_active")
        .eq("is_active", True)
        .order("name")
        .limit(500)
        .execute()
        .data
        or []
    )
    others = [r for r in rows if r.get("id") and str(r["id"]) != str(exam.get("id")) and r.get("is_active")]
    if not others:
        return []
    counts = locked_counts(supabase, [r["id"] for r in others])
    if counts is None:
        return []  # fail closed: never suggest an exam we could not confirm ready
    ready = [r for r in others if counts.get(str(r["id"]), 0) > 0]
    if not ready:
        return []
    popularity = _soft(
        "popularity", lambda: _popularity(supabase, [str(r["id"]) for r in ready]), {}
    )
    family = exam.get("exam_family_id")
    category = exam.get("exam_type")

    def rank(r: dict[str, Any]) -> tuple[int, int, str]:
        if family and r.get("exam_family_id") == family:
            tier = 0
        elif category and r.get("exam_type") == category:
            tier = 1
        else:
            tier = 2
        return (tier, -popularity.get(str(r["id"]), 0), str(r.get("name") or ""))

    ready.sort(key=rank)
    return [
        {"id": r["id"], "slug": r.get("slug"), "name": r.get("name")}
        for r in ready[:RELATED_LIMIT]
    ]


def build_availability(
    supabase: Any,
    slug: str,
    *,
    locked_counts: Callable[[Any, list[str]], dict[str, int] | None],
    is_planner_ready: Callable[[dict[str, Any], dict[str, int] | None], bool],
) -> dict[str, Any]:
    """The availability payload for ``slug``. Never raises.

    An unknown, retired or unreadable exam returns the soft defaults with
    ``exam: None`` (Retire != Archive: a retired exam offers nothing).
    """
    out: dict[str, Any] = {
        "exam": None,
        "planner_ready": False,
        "has_pyqs": False,
        "has_mocks": False,
        "related_ready": [],
    }
    rows = _soft(
        "exam",
        lambda: (
            supabase.table("exams")
            .select("id,slug,name,exam_type,exam_family_id,is_active")
            .eq("slug", slug)
            .limit(1)
            .execute()
            .data
            or []
        ),
        [],
    )
    exam = rows[0] if rows else None
    if not exam or not exam.get("id") or not exam.get("is_active"):
        return out
    exam_id = str(exam["id"])
    out["exam"] = {"id": exam["id"], "slug": exam.get("slug"), "name": exam.get("name")}
    out["planner_ready"] = bool(
        _soft("coverage", lambda: is_planner_ready(exam, locked_counts(supabase, [exam_id])), False)
    )
    out["has_pyqs"] = bool(_soft("pyqs", lambda: _has_pyqs(supabase, exam_id), False))
    out["has_mocks"] = bool(_soft("mocks", lambda: _has_mocks(supabase, exam_id), False))
    out["related_ready"] = _soft(
        "related", lambda: _related_ready(supabase, exam, locked_counts), []
    )
    return out
