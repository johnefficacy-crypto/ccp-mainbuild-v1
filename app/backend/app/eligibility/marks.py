"""Percentage / CGPA arithmetic for eligibility (ELIG-1, decisions D1–D3).

This is the ONLY module that turns an education record into a percentage or
compares one with a notification's minimum. Both the exam-level evaluator
(``app/exam_eligibility/evaluator.py``) and the recruitment engine
(``app/eligibility/engine.py``) call it.

Arithmetic rules:
  * ``Decimal`` built from ``str(value)``, never from a float, so 29/50 is 58.00
    and not 57.99 (the float_trap fixtures).
  * Computed percentages are TRUNCATED to two places with
    ``quantize(Decimal('0.01'), ROUND_DOWN)``. 59.99 fails 60 (D3).
  * Comparisons are exact: ``pct >= required`` with no rounding.

The frontend calculator (``src/features/exam-eligibility/marksMath.js``) must
agree with this module case for case; both are checked against
``app/backend/tests/fixtures/marks_cases.json``.
"""
from __future__ import annotations

from decimal import ROUND_DOWN, Decimal, InvalidOperation, localcontext
from typing import Any, Mapping

HUNDREDTH = Decimal("0.01")
_PREC = 60  # far beyond any marks / CGPA magnitude, so division never rounds early

SOURCE_MARKS = "computed_from_marks"
SOURCE_FORMULA = "university_formula"
SOURCE_UNCONVERTED = "cgpa_unconverted"
SOURCE_SELF_REPORTED = "self_reported"

NEEDS_CONVERSION_CERT = "university_conversion_certificate"
NEEDS_MARKS = "marks"


def to_decimal(value: Any) -> Decimal | None:
    """``Decimal`` from a DB / JSON value via its string form. Floats go through
    ``str`` (shortest round-trip repr), so 6.9 becomes Decimal('6.9')."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, Decimal):
        return value
    try:
        d = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        return None
    return d if d.is_finite() else None


def truncate2(value: Decimal) -> Decimal:
    return value.quantize(HUNDREDTH, rounding=ROUND_DOWN)


def fmt(value: Decimal | None) -> str | None:
    """Two-place string ('58.00'); the JSON form shared with the frontend."""
    return None if value is None else f"{value:.2f}"


def _scale(record: Mapping[str, Any]) -> Decimal:
    basis = to_decimal(record.get("cgpa_basis"))
    return basis if basis is not None and basis > 0 else Decimal(10)


def _grading_system(record: Mapping[str, Any]) -> str | None:
    gs = record.get("grading_system")
    if gs in ("marks", "cgpa", "percentage"):
        return gs
    return None


def _formula_applies(record: Mapping[str, Any], formula: Mapping[str, Any] | None) -> bool:
    if not formula or formula.get("reviewer_status") != "verified":
        return False
    scale_max = to_decimal(formula.get("scale_max"))
    return scale_max is not None and scale_max == _scale(record)


def record_percentage(
    record: Mapping[str, Any], formula: Mapping[str, Any] | None = None
) -> dict[str, Any]:
    """``{pct, source, needs}`` for one education record.

    ``pct`` is a ``Decimal`` (two places for computed and self-reported values)
    or ``None``. ``formula`` is a ``cgpa_conversion_formulas`` row; only a
    ``verified`` one whose ``scale_max`` equals the record's scale is used.
    """
    gs = _grading_system(record)
    if gs is None:
        # Legacy row (before 315): a stored percentage is self-reported; a
        # stored CGPA has no conversion.
        if to_decimal(record.get("percentage")) is not None:
            gs = "percentage"
        elif to_decimal(record.get("cgpa")) is not None:
            gs = "cgpa"
        else:
            return {"pct": None, "source": None, "needs": NEEDS_MARKS}

    with localcontext() as ctx:
        ctx.prec = _PREC
        if gs == "marks":
            obtained = to_decimal(record.get("marks_obtained"))
            maximum = to_decimal(record.get("marks_max"))
            if obtained is None or maximum is None or maximum <= 0 or obtained < 0:
                return {"pct": None, "source": SOURCE_MARKS, "needs": NEEDS_MARKS}
            return {
                "pct": truncate2(obtained * 100 / maximum),
                "source": SOURCE_MARKS,
                "needs": None,
            }
        if gs == "percentage":
            pct = to_decimal(record.get("percentage"))
            if pct is None:
                return {"pct": None, "source": SOURCE_SELF_REPORTED, "needs": NEEDS_MARKS}
            return {"pct": truncate2(pct), "source": SOURCE_SELF_REPORTED, "needs": None}
        # cgpa
        cgpa = to_decimal(record.get("cgpa"))
        if cgpa is None:
            return {"pct": None, "source": SOURCE_UNCONVERTED, "needs": NEEDS_MARKS}
        if _formula_applies(record, formula):
            multiplier = to_decimal(formula.get("multiplier"))  # type: ignore[union-attr]
            offset = to_decimal(formula.get("offset")) or Decimal(0)  # type: ignore[union-attr]
            if multiplier is not None:
                return {
                    "pct": truncate2(cgpa * multiplier + offset),
                    "source": SOURCE_FORMULA,
                    "needs": None,
                }
        return {"pct": None, "source": SOURCE_UNCONVERTED, "needs": NEEDS_CONVERSION_CERT}


def normalised_cgpa(record: Mapping[str, Any]) -> Decimal | None:
    """CGPA on a 10-point scale: ``cgpa × 10 / scale`` (exact, not truncated)."""
    cgpa = to_decimal(record.get("cgpa"))
    if cgpa is None:
        return None
    with localcontext() as ctx:
        ctx.prec = _PREC
        return (cgpa * 10 / _scale(record)).normalize()


def _equivalence_threshold(
    marks_policy: Mapping[str, Any] | None, required: Decimal
) -> Decimal | None:
    if not marks_policy:
        return None
    eq = marks_policy.get("cgpa_equivalence")
    if not isinstance(eq, Mapping):
        return None
    for point in eq.get("points") or []:
        if not isinstance(point, (list, tuple)) or len(point) != 2:
            continue
        cgpa_pt, pct_pt = to_decimal(point[0]), to_decimal(point[1])
        if cgpa_pt is not None and pct_pt is not None and pct_pt == required:
            return cgpa_pt
    return None


_SOURCE_LABEL = {
    SOURCE_MARKS: "computed from your marks and truncated to two decimals",
    SOURCE_FORMULA: "converted with your university's verified formula and truncated to two decimals",
    SOURCE_SELF_REPORTED: "as you entered it (self-reported)",
}


def meets_min_percentage(
    record: Mapping[str, Any],
    required_pct: Any,
    marks_policy: Mapping[str, Any] | None = None,
    formula: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Compare one record with a minimum percentage.

    Returns ``{result, pct, source, needs, method, gap, explanation}`` where
    ``result`` is ``pass`` / ``fail`` / ``missing``. ``formula`` defaults to
    ``record['cgpa_formula']`` (the loader attaches the verified formula row).
    The explanation always names the method and the exact gap.
    """
    required = to_decimal(required_pct)
    if required is None:
        return {"result": "pass", "pct": None, "source": None, "needs": None,
                "method": None, "gap": None, "explanation": "No minimum percentage applies."}
    if formula is None:
        formula = record.get("cgpa_formula")  # type: ignore[assignment]
    rp = record_percentage(record, formula)
    pct, source = rp["pct"], rp["source"]

    if pct is not None:
        label = _SOURCE_LABEL.get(source, source)
        if pct >= required:
            return {
                "result": "pass", "pct": pct, "source": source, "needs": None,
                "method": "percentage", "gap": Decimal(0),
                "explanation": f"Your {fmt(pct)}% ({label}) meets the required {fmt(required)}%.",
            }
        gap = required - pct
        return {
            "result": "fail", "pct": pct, "source": source, "needs": None,
            "method": "percentage", "gap": gap,
            "explanation": (
                f"Your {fmt(pct)}% ({label}) is {fmt(gap)} below the required {fmt(required)}%. "
                "Percentages are truncated, never rounded up."
            ),
        }

    if source == SOURCE_UNCONVERTED:
        threshold = _equivalence_threshold(marks_policy, required)
        norm = normalised_cgpa(record)
        truncated = bool(marks_policy and marks_policy.get("normalise_to_10") is True)
        if truncated and norm is not None:
            # ELIG-SCHEMA-2 D29: the notification converts other scales to 10
            # (cgpa × 10 / scale), truncated like every other figure (D3).
            norm = truncate2(norm).normalize()
        if threshold is not None and norm is not None:
            scale = _scale(record)
            scale_note = "" if scale == 10 else (
                f" (normalised from {record.get('cgpa')}/{scale}"
                + (", truncated to two decimals as the notification requires)" if truncated else ")"))
            if norm >= threshold:
                return {
                    "result": "pass", "pct": None, "source": source, "needs": None,
                    "method": "cgpa_equivalence", "gap": Decimal(0),
                    "explanation": (
                        f"Your CGPA {norm}/10{scale_note} meets the notification's equivalence "
                        f"of {threshold} CGPA = {fmt(required)}%."
                    ),
                }
            gap = threshold - norm
            return {
                "result": "fail", "pct": None, "source": source, "needs": None,
                "method": "cgpa_equivalence", "gap": gap,
                "explanation": (
                    f"Your CGPA {norm}/10{scale_note} is {gap} CGPA points below the "
                    f"notification's equivalence of {threshold} CGPA = {fmt(required)}%."
                ),
            }
        return {
            "result": "missing", "pct": None, "source": source, "needs": NEEDS_CONVERSION_CERT,
            "method": None, "gap": None,
            "explanation": (
                f"Your CGPA has no verified university conversion and the notification gives no "
                f"equivalence for {fmt(required)}%. Upload your university's CGPA-to-percentage "
                "conversion certificate."
            ),
        }

    return {
        "result": "missing", "pct": None, "source": source, "needs": rp["needs"] or NEEDS_MARKS,
        "method": None, "gap": None,
        "explanation": f"Add your marks to check the required {fmt(required)}%.",
    }


def as_json(result: Mapping[str, Any]) -> dict[str, Any]:
    """JSON-safe copy: Decimals become two-place strings (CGPA gaps keep their
    exact digits)."""
    out = dict(result)
    if isinstance(out.get("pct"), Decimal):
        out["pct"] = fmt(out["pct"])
    gap = out.get("gap")
    if isinstance(gap, Decimal):
        out["gap"] = fmt(gap) if out.get("method") == "percentage" else format(gap.normalize(), "f")
    return out
