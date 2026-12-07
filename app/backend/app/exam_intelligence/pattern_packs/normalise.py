"""Negative marking → stored string (PATTERN-DATA-1 §C, shared contract with MOCK-FIX-1).

``exam_phase_sections.negative_marking`` and ``exam_phases.negative_marking``
are written as a SIGNED ABSOLUTE PER-QUESTION penalty with four decimals
(ROUND_HALF_UP):

  fraction  "1/3" on a 2-mark question  → "-0.6667"   (−(f × marks ÷ question_count))
  fraction  "1/4" on a 1.25-mark question → "-0.3125"
  absolute  "0.50"                      → "-0.5000"
  none                                  → "0"

The original object is kept in ``metadata.negative_marking_source``. A fraction
needs the per-question marks; when marks or the question count is missing it
cannot be normalised and the linter refuses the pack.

A section whose questions carry different marks (``marks_per_question_varies``)
has no single per-question penalty: it is stored as NULL, never averaged, and
the source stays in ``metadata.negative_marking_source``.
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from fractions import Fraction
from typing import Any

from app.exam_intelligence.pattern_packs.models import AbsoluteMarking, FractionMarking, NoMarking

#: Four decimals: "-0.3125", "-0.2083", "-0.6667", "-0.5000".
_QUANTUM = Decimal("0.0001")


class NotNormalisable(ValueError):
    """A fraction whose per-question marks cannot be computed."""


def parse_fraction(value: str) -> Fraction:
    """``"a/b"`` → Fraction; raises ValueError on a zero denominator."""
    num, den = value.split("/", 1)
    if int(den) == 0:
        raise ValueError("denominator is zero")
    return Fraction(int(num), int(den))


def fraction_in_range(value: str) -> bool:
    """0 < f ≤ 1."""
    try:
        f = parse_fraction(value)
    except (ValueError, ZeroDivisionError):
        return False
    return 0 < f <= 1


def _signed(amount: Decimal) -> str:
    q = amount.quantize(_QUANTUM, rounding=ROUND_HALF_UP)
    return "0" if q == 0 else f"-{q}"


def per_question_penalty(
    marking: Any, marks: float | None, question_count: int | None, *, varies: bool = False,
) -> str | None:
    """The signed absolute per-question penalty string for one section/phase.

    ``varies`` (``marks_per_question_varies``) → ``None``: the section has no
    single per-question penalty, and an average would be a number the
    notification never states."""
    if marking is None:
        raise ValueError("no negative marking given")
    if varies:
        return None
    if isinstance(marking, dict):
        form = marking.get("form")
        marking = {"fraction": FractionMarking, "absolute": AbsoluteMarking, "none": NoMarking}[form] \
            .model_validate(marking)
    if isinstance(marking, NoMarking):
        return "0"
    if isinstance(marking, AbsoluteMarking):
        return _signed(Decimal(marking.value))
    if isinstance(marking, FractionMarking):
        if marks is None or not question_count:
            raise NotNormalisable("a fraction needs both marks and question_count to give a per-question penalty")
        try:
            f = parse_fraction(marking.value)
            per_question = Decimal(str(marks)) / Decimal(question_count)
        except (ValueError, ZeroDivisionError, InvalidOperation) as exc:
            raise NotNormalisable(str(exc)) from exc
        return _signed(per_question * Decimal(f.numerator) / Decimal(f.denominator))
    raise ValueError(f"unknown negative marking: {marking!r}")


def marking_source(marking: Any) -> dict[str, Any] | None:
    """The original object, as kept in ``metadata.negative_marking_source``."""
    if marking is None:
        return None
    return marking if isinstance(marking, dict) else marking.model_dump()
