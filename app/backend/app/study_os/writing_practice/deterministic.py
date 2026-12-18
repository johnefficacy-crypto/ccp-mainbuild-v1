"""Stage-1 deterministic writing checks (architecture §5.2, §4.7).

Pure, synchronous, no external calls. These are the authoritative
server-side checks run at submit time. The word-count rule is versioned so the
counting semantics stay auditable (§5.2).

Nothing here touches the database — callers persist the results.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

# Bump when the counting/tokenisation rule changes; stored on the evaluation row
# as deterministic_evaluator_version so historical counts stay auditable.
DETERMINISTIC_EVALUATOR_VERSION = "det-v1"

# A "word" is a maximal run of letters/digits/apostrophes/hyphens. Punctuation
# and whitespace separate words; hyphenated words count once.
_WORD_RE = re.compile(r"[^\W_]+(?:['\-][^\W_]+)*", re.UNICODE)
# Sentence terminators for a coarse sentence count.
_SENTENCE_SPLIT_RE = re.compile(r"[.!?]+(?:\s|$)")


def _normalise(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def tokenize_words(text: str) -> list[str]:
    """Return the list of word tokens (see module docstring for the rule)."""
    return _WORD_RE.findall(_normalise(text))


def word_count(text: str) -> int:
    return len(tokenize_words(text))


def sentence_count(text: str) -> int:
    stripped = _normalise(text).strip()
    if not stripped:
        return 0
    parts = [p for p in _SENTENCE_SPLIT_RE.split(stripped) if p.strip()]
    # A trailing clause without terminal punctuation still counts as a sentence.
    return max(len(parts), 1)


def required_word_present(answer_text: str, required_word: str) -> bool:
    """Case-insensitive word-boundary token presence (§4.7 stage-1)."""
    target = _normalise(required_word).casefold()
    return any(tok.casefold() == target for tok in tokenize_words(answer_text))


@dataclass
class DeterministicResult:
    """Structured Stage-1 result (persisted as writing_evaluations.deterministic_result)."""

    evaluator_version: str = DETERMINISTIC_EVALUATOR_VERSION
    server_word_count: int = 0
    sentence_count: int = 0
    is_empty: bool = False
    min_words_ok: bool = True
    max_words_ok: bool = True
    required_words_present: dict[str, bool] = field(default_factory=dict)
    required_words_all_present: bool = True
    duplicate_of_units: list[int] = field(default_factory=list)
    violations: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        """Unit-level deterministic gate: no blocking violations."""
        return not self.violations

    def to_dict(self) -> dict:
        return {
            "evaluator_version": self.evaluator_version,
            "server_word_count": self.server_word_count,
            "sentence_count": self.sentence_count,
            "is_empty": self.is_empty,
            "min_words_ok": self.min_words_ok,
            "max_words_ok": self.max_words_ok,
            "required_words_present": self.required_words_present,
            "required_words_all_present": self.required_words_all_present,
            "duplicate_of_units": self.duplicate_of_units,
            "violations": self.violations,
        }


def evaluate_unit(
    answer_text: str,
    *,
    min_words: int | None = None,
    max_words: int | None = None,
    required_words: list[str] | None = None,
    other_unit_texts: dict[int, str] | None = None,
) -> DeterministicResult:
    """Run all Stage-1 checks for one unit's answer.

    ``other_unit_texts`` maps unit_number -> answer_text for sibling units, used
    for cross-unit duplicate detection. ``required_words`` here is the per-unit
    subset if the exercise assigns words to a unit; session-level coverage is a
    separate check (§4.7).
    """
    result = DeterministicResult()
    wc = word_count(answer_text)
    result.server_word_count = wc
    result.sentence_count = sentence_count(answer_text)
    result.is_empty = wc == 0

    if result.is_empty:
        result.violations.append("empty_answer")

    if min_words is not None and wc < min_words:
        result.min_words_ok = False
        result.violations.append("below_min_words")
    if max_words is not None and wc > max_words:
        result.max_words_ok = False
        result.violations.append("above_max_words")

    for rw in required_words or []:
        present = required_word_present(answer_text, rw)
        result.required_words_present[rw] = present
        if not present:
            result.required_words_all_present = False
    if not result.required_words_all_present:
        result.violations.append("missing_required_word")

    if other_unit_texts:
        norm_self = _normalise(answer_text).strip().casefold()
        if norm_self:
            for num, txt in sorted(other_unit_texts.items()):
                if _normalise(txt).strip().casefold() == norm_self:
                    result.duplicate_of_units.append(num)
        if result.duplicate_of_units:
            result.violations.append("duplicate_sentence")

    return result


def required_word_coverage(
    required_words: list[str], submitted_texts: list[str]
) -> tuple[bool, dict[str, bool]]:
    """Session-level required-word coverage (§4.7).

    Coverage is satisfied when each required word appears (case-insensitively,
    as a whole token) in at least one submitted answer. One sentence may satisfy
    multiple required words. Returns (all_covered, per-word presence).
    """
    per_word = {
        rw: any(required_word_present(txt, rw) for txt in submitted_texts)
        for rw in required_words
    }
    return (all(per_word.values()) if per_word else True), per_word


# ---------------------------------------------------------------------------
# Compress (précis / summary) — EWP-SW-3, decision SW3-c.
#
# A purely arithmetic check: compression ratio = answer words / source words,
# compared with a target band, plus an optional hard word limit. It says
# NOTHING about whether the key points of the source survived — that needs
# semantic evaluation (Track B) or a human. Every finding is advisory and uses
# the existing ``word_limit`` issue type (writing_issue_events CHECK, migration
# 205:308-312; microtopic map 'word-limit', 205:1056).
# ---------------------------------------------------------------------------

DEFAULT_COMPRESSION_BAND: tuple[float, float] = (0.30, 0.40)
COMPRESS_EXERCISE_TYPES: frozenset[str] = frozenset({"precis_practice", "summary_writing"})

EXPLAIN_OVER_LIMIT = "Over the word limit. Cut until you are within it."
EXPLAIN_TOO_LONG = "Not compressed enough for a précis. Cut repetition, examples and asides."
EXPLAIN_TOO_SHORT = "Shorter than the target length. Check nothing essential was dropped."


@dataclass(frozen=True)
class CompressFinding:
    """One advisory compress finding in Python character offsets."""

    issue_type: str
    start: int
    end: int
    quoted_text: str
    explanation: str
    severity: str = "advisory"


@dataclass(frozen=True)
class CompressResult:
    source_words: int
    answer_words: int
    ratio: float | None
    band: tuple[float, float]
    limit: int | None
    findings: tuple[CompressFinding, ...]


def normalise_band(band: tuple[float, float] | list[float] | None) -> tuple[float, float]:
    """Return a valid ``(low, high)`` band, falling back to the default.

    A band is valid when ``0 < low <= high <= 1``. Anything else (missing,
    malformed, inverted) falls back to ``DEFAULT_COMPRESSION_BAND`` rather than
    raising: a bad per-prompt band must never fail an evaluation job.
    """
    try:
        low, high = float(band[0]), float(band[1])  # type: ignore[index]
    except (TypeError, ValueError, IndexError):
        return DEFAULT_COMPRESSION_BAND
    if not (0.0 < low <= high <= 1.0):
        return DEFAULT_COMPRESSION_BAND
    return (low, high)


def compress_check(
    source_text: str | None,
    answer_text: str | None,
    band: tuple[float, float] | list[float] | None = None,
    limit: int | None = None,
) -> CompressResult:
    """Deterministic compression check for précis / summary answers.

    Findings (all ``word_limit``, all ``advisory``, at most one):
      * answer words > ``limit``                → over the hard limit;
      * otherwise ratio > band high             → not compressed enough;
      * otherwise ratio < band low              → shorter than the target.
    Band edges are inclusive: a ratio exactly on ``low`` or ``high`` passes.
    No source words or no answer words → no finding (the empty-answer rule in
    ``evaluate_unit`` already covers a blank answer). The finding spans the
    trimmed answer so ``quoted_text`` equals the span.
    """
    lo_hi = normalise_band(band)
    src_words = word_count(source_text or "")
    text = answer_text or ""
    ans_words = word_count(text)
    hard = limit if isinstance(limit, int) and limit > 0 else None
    if src_words == 0 or ans_words == 0:
        return CompressResult(src_words, ans_words, None, lo_hi, hard, ())

    ratio = ans_words / src_words
    explanation: str | None = None
    if hard is not None and ans_words > hard:
        explanation = EXPLAIN_OVER_LIMIT
    elif ratio > lo_hi[1]:
        explanation = EXPLAIN_TOO_LONG
    elif ratio < lo_hi[0]:
        explanation = EXPLAIN_TOO_SHORT

    findings: tuple[CompressFinding, ...] = ()
    if explanation is not None:
        stripped = text.strip()
        start = text.find(stripped)
        findings = (CompressFinding("word_limit", start, start + len(stripped), stripped, explanation),)
    return CompressResult(src_words, ans_words, ratio, lo_hi, hard, findings)
