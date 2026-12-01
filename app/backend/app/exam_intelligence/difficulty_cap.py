"""Memory-based PYQ difficulty cap — the one shared write-time guard.

THE RULE (locked 2026-09-05, regulatory PYQ programme)
------------------------------------------------------
A question on a ``pyq_papers`` row whose ``source_type`` is ``memory_based``
caps at ``observed_difficulty = 'medium'``. Judging a recollected question
"hard" measures the recollection, not the question.

WHERE IT IS ENFORCED
--------------------
At write time only, in the FastAPI backend, by every path that can put the two
facts together:

* a question's difficulty being set (single create / patch, the generic CMS
  bulk import, the PYQ bulk-import commit) — HTTP 422;
* a paper becoming ``memory_based`` while it already holds a ``hard`` question
  (paper patch, set-provenance) — HTTP 409.

Both carry ``detail.code == "difficulty_cap_memory_based"``.

WHAT THIS MODULE DOES NOT DO
----------------------------
* It does not clamp on read. A stored ``hard`` on a memory-based paper is a
  data defect to correct at the source, not a value to rewrite for display.
* It does not touch NULL. "No difficulty recorded" stays legal.
* It is not a database constraint. Anything that writes ``pyq_questions`` or
  ``pyq_papers`` without going through these endpoints (hand-run SQL, a direct
  service-role RPC call) is outside it.

WHY ITS OWN MODULE
------------------
The only other owner of difficulty validation in this package is
``pyq_bulk_import._parse_observed_difficulty`` (vocabulary only). The CMS
router imports that module lazily inside two handlers, and has its own
vocabulary tuple. A neutral module lets the router, the bulk importer and the
tests share one predicate without the router importing the importer at load.
"""
from __future__ import annotations

from typing import Any

from app.common.pagination import paginate

#: ``detail.code`` on every rejection raised for this rule.
DIFFICULTY_CAP_CODE = "difficulty_cap_memory_based"

MEMORY_BASED_SOURCE_TYPE = "memory_based"
CAPPED_DIFFICULTY = "hard"

_QUESTION_MESSAGE = (
    "Questions on a memory-based paper cap at 'medium': 'hard' is not allowed "
    "when the paper's source_type is 'memory_based'."
)
_PAPER_MESSAGE = (
    "This paper cannot become memory-based while it holds questions marked "
    "'hard'. Lower those questions to 'medium' (or clear them) first."
)


def _norm(value: Any) -> str:
    return str(value).strip().lower() if value is not None else ""


def is_capped_difficulty(observed_difficulty: Any) -> bool:
    """True when the value is ``hard`` in any case / surrounding whitespace."""
    return _norm(observed_difficulty) == CAPPED_DIFFICULTY


def violates_difficulty_cap(source_type: Any, observed_difficulty: Any) -> bool:
    """The rule itself: ``hard`` on a ``memory_based`` paper.

    Case- and whitespace-insensitive on both sides. NULL / blank difficulty
    never violates, and neither does any other source type.
    """
    return (
        _norm(source_type) == MEMORY_BASED_SOURCE_TYPE
        and is_capped_difficulty(observed_difficulty)
    )


class DifficultyCapError(ValueError):
    """Raised by non-HTTP callers (the bulk importer) when rows breach the cap.

    ``offending`` lists what breached it, in the caller's own row vocabulary.
    """

    def __init__(self, offending: list[dict[str, Any]]):
        self.offending = offending
        super().__init__(_QUESTION_MESSAGE)


def question_cap_detail(offending: list[dict[str, Any]]) -> dict[str, Any]:
    """HTTP 422 ``detail`` for a question write that breaches the cap."""
    return {
        "code": DIFFICULTY_CAP_CODE,
        "message": _QUESTION_MESSAGE,
        "offending": offending,
    }


def paper_cap_detail(hard_question_count: int) -> dict[str, Any]:
    """HTTP 409 ``detail`` for a paper that cannot become memory-based."""
    return {
        "code": DIFFICULTY_CAP_CODE,
        "message": _PAPER_MESSAGE,
        "hard_question_count": hard_question_count,
    }


def paper_source_type(supabase: Any, paper_id: Any) -> str | None:
    """``pyq_papers.source_type`` for one paper, or ``None`` if it has no row.

    Deliberately NOT best-effort: a read failure propagates. A guard that
    answers "not memory-based" when it could not read the paper is a guard
    that is off whenever the database is slow.
    """
    if not paper_id:
        return None
    rows = (
        supabase.table("pyq_papers")
        .select("id, source_type")
        .eq("id", paper_id)
        .limit(1)
        .execute()
        .data
    ) or []
    return rows[0].get("source_type") if rows else None


def count_hard_questions(supabase: Any, paper_id: Any) -> int:
    """How many of a paper's questions carry ``hard`` (any case / whitespace).

    Counts every ``reviewer_status`` — the cap is about what is stored, not
    about what is currently published. Matched in Python rather than with a
    server-side ``eq`` so a ``'Hard'`` or ``' hard '`` written before the
    vocabulary was enforced is still seen. Fail-closed: an incomplete read
    raises rather than under-counting.
    """
    if not paper_id:
        return 0
    walk = paginate(
        lambda from_n, to_n: (
            supabase.table("pyq_questions")
            .select("id, observed_difficulty")
            .eq("pyq_paper_id", paper_id)
            .order("id")
            .range(from_n, to_n)
            .execute()
            .data
        ),
        table="pyq_questions",
        operation="difficulty_cap.count_hard",
    )
    if not walk.complete:
        raise RuntimeError(
            f"difficulty_cap: could not read pyq_questions for paper {paper_id!r}"
        )
    return sum(1 for r in walk.rows if is_capped_difficulty(r.get("observed_difficulty")))
