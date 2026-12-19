"""Pattern-driven marking for generated mocks (MOCK-FIX-1, D3).

Stdlib-only leaf module: the readiness verdict (``exam_intelligence.diagnostics``)
and the generated-attempt freeze (``study_os.generated_mock_attempt``) both resolve
a section's marks through ``resolve_section_marking`` so the gate and the frozen
attempt can never disagree.

Stored contract (PATTERN-DATA-1, ``pattern_packs.normalise``):
``exam_phase_sections.negative_marking`` / ``exam_phases.negative_marking`` hold a
SIGNED ABSOLUTE PER-QUESTION penalty string with four decimals ("-0.5000",
"-0.3125", "0"), or NULL where it is missing or where
``metadata.marks_per_question_varies`` is true. Legacy free-text fractions
("1/3", "1/4th") are still parsed, scaled by the per-question marks.

There is NO default penalty. A section whose marks cannot be resolved is not
ready; it never falls back to 0.25.
"""
from __future__ import annotations

import re
from fractions import Fraction

# Readiness reason codes (vocabulary shared with diagnostics.readiness_verdict).
REASON_NO_OBJECTIVE_SECTIONS = "no_objective_sections"
REASON_MARKS_MISSING = "marks_missing"
REASON_NEGATIVE_MARKING_MISSING = "negative_marking_missing"
REASON_MARKS_PER_QUESTION_VARIES = "marks_per_question_varies"
REASON_NEGATIVE_MARKING_INVALID = "negative_marking_invalid"
# A SECTION whose own answer mode is "mixed" holds both MCQ and descriptive items;
# a generated MCQ mock cannot fill only its objective share, so it is refused.
REASON_MIXED_SECTION_UNSUPPORTED = "mixed_section_unsupported"

MARKING_REASONS = (
    REASON_MIXED_SECTION_UNSUPPORTED,
    REASON_MARKS_MISSING,
    REASON_NEGATIVE_MARKING_MISSING,
    REASON_MARKS_PER_QUESTION_VARIES,
    REASON_NEGATIVE_MARKING_INVALID,
)

ANSWER_MODE_DESCRIPTIVE = "descriptive"
ANSWER_MODE_MIXED = "mixed"

_ZERO_WORDS = {"nil", "none", "no"}
_DECIMAL = re.compile(r"^[+-]?(\d+(\.\d*)?|\.\d+)$")
_FRACTION = re.compile(r"^(\d+)\s*/\s*(\d+)\s*(st|nd|rd|th)?$", re.IGNORECASE)


class NegativeMarkingInvalid(ValueError):
    """A negative-marking value that is neither a number, a fraction nor a 'none' word."""


def parse_negative_marking(value, *, marks_per_question: float | None) -> float | None:
    """The absolute per-question wrong-answer penalty, or ``None`` when missing.

    * ``None`` / ``""`` → ``None`` (missing; the caller decides what that means)
    * ``"0"``, ``"0.0000"``, ``"nil"``, ``"none"``, ``"no"`` → ``0.0``
    * signed/unsigned decimal (``"-0.5000"``, ``"0.5"``) → ``abs(value)``
    * fraction ``"a/b"``, ``"a/bth"``, ``"1/3rd"`` → ``(a/b) × marks_per_question``
    * anything else → ``NegativeMarkingInvalid``
    """
    if value is None:
        return None
    if isinstance(value, bool):
        raise NegativeMarkingInvalid(f"negative marking is not a number: {value!r}")
    if isinstance(value, (int, float)):
        return abs(float(value))
    text = str(value).strip()
    if text == "":
        return None
    if text.lower() in _ZERO_WORDS:
        return 0.0
    if _DECIMAL.match(text):
        return abs(float(text))
    m = _FRACTION.match(text)
    if m:
        num, den = int(m.group(1)), int(m.group(2))
        if den == 0:
            raise NegativeMarkingInvalid(f"negative marking has a zero denominator: {value!r}")
        if marks_per_question is None:
            raise NegativeMarkingInvalid(
                f"fraction negative marking {value!r} needs the per-question marks"
            )
        return round(float(Fraction(num, den) * Fraction(str(marks_per_question))), 4)
    raise NegativeMarkingInvalid(f"unrecognised negative marking: {value!r}")


def is_descriptive(answer_mode) -> bool:
    """A descriptive section is not part of a generated MCQ mock."""
    return isinstance(answer_mode, str) and answer_mode.strip().lower() == ANSWER_MODE_DESCRIPTIVE


def is_mixed(answer_mode) -> bool:
    return isinstance(answer_mode, str) and answer_mode.strip().lower() == ANSWER_MODE_MIXED


def _per_question_marks(marks, count) -> float | None:
    try:
        if marks is None or count is None or int(count) <= 0:
            return None
        return float(marks) / int(count)
    except (TypeError, ValueError):
        return None


def _missing(value) -> bool:
    return value is None or (isinstance(value, str) and value.strip() == "")


def resolve_section_marking(section: dict) -> dict:
    """Resolve one OBJECTIVE section's per-question marks from the live pattern.

    ``section`` carries the section's ``question_count`` / ``marks`` /
    ``negative_marking`` / ``marks_per_question_varies`` and its phase's
    ``phase_total_marks`` / ``phase_total_questions`` / ``phase_negative_marking``
    (as ``diagnostics.section_structure_completeness`` emits them).

    Returns ``{"marks_per_correct", "marks_per_wrong", "reasons"}``. ``reasons`` is
    empty only when both marks resolved; otherwise the unresolved value is None.
    """
    if is_mixed(section.get("answer_mode")):
        return {
            "marks_per_correct": None,
            "marks_per_wrong": None,
            "reasons": [REASON_MIXED_SECTION_UNSUPPORTED],
        }
    if section.get("marks_per_question_varies") is True:
        return {
            "marks_per_correct": None,
            "marks_per_wrong": None,
            "reasons": [REASON_MARKS_PER_QUESTION_VARIES],
        }

    reasons: list[str] = []
    per_correct = _per_question_marks(section.get("marks"), section.get("question_count"))
    if per_correct is None:
        per_correct = _per_question_marks(
            section.get("phase_total_marks"), section.get("phase_total_questions")
        )
    if per_correct is None:
        reasons.append(REASON_MARKS_MISSING)

    raw_neg = section.get("negative_marking")
    if _missing(raw_neg):
        raw_neg = section.get("phase_negative_marking")

    per_wrong: float | None = None
    if _missing(raw_neg):
        reasons.append(REASON_NEGATIVE_MARKING_MISSING)
    else:
        try:
            # A fraction needs per-question marks; when they are missing the
            # marks_missing reason already blocks, so validate the form only.
            parsed = parse_negative_marking(
                raw_neg, marks_per_question=per_correct if per_correct is not None else 1.0
            )
        except NegativeMarkingInvalid:
            reasons.append(REASON_NEGATIVE_MARKING_INVALID)
        else:
            per_wrong = parsed if per_correct is not None else None

    return {
        "marks_per_correct": per_correct,
        "marks_per_wrong": per_wrong,
        "reasons": reasons,
    }
