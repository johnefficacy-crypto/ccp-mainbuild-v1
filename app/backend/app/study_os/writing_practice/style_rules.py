"""Deterministic advisory style pass for learner prose (EWP-SW-1).

Pure functions, no I/O, no model calls (IP-D23). The pass flags generic or
padded wording, informal forms the mock does not already flag, and two
paragraph-level cohesion patterns. It never suggests a replacement word and
never rewrites learner text ("precision over ornament"): every finding carries
``suggested_text=None`` and an explanation that says what to do, not what to
write.

Every finding is ``advisory``. Under SW-a an advisory issue never produces
mastery evidence (migration 343); it is shown to the learner only (IPL-j).

Offsets returned here are Python character indices into the text passed in.
The language evaluator converts them to UTF-16 code units (§4.5b).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

# --- Lexicons ---------------------------------------------------------------
# Matching is whole-phrase and case-insensitive, never inside a word. A straight
# apostrophe in a lexicon entry also matches a curly one (’).

# word_choice — generic wording that names no specific quality, amount or time.
# Phrases only: a single common word ("very", "good") is never flagged alone.
WORD_CHOICE_PHRASES: tuple[str, ...] = (
    "very good",          # vague praise; the reader cannot tell good in what way
    "very important",     # asserts importance instead of showing it
    "very big",           # size without a measure
    "a lot of",           # amount without a number or proportion
    "lots of",            # same as "a lot of", more informal
    "many things",        # unnamed items
    "various things",     # unnamed items
    "nowadays",           # vague time reference; name the period
    "these days",         # vague time reference
    "in today's world",   # stock opener that adds no information
    "in this modern era", # stock opener that adds no information
    "and so on",          # trails off instead of finishing the list
    "etc.",               # trails off instead of finishing the list
)

# redundancy — padding: the phrase repeats a meaning or adds nothing.
REDUNDANCY_PHRASES: tuple[str, ...] = (
    "in order to",                # "in order" adds nothing before "to"
    "due to the fact that",       # five words for one connective
    "each and every",             # the two words mean the same
    "first and foremost",         # the two words mean the same
    "at this point in time",      # long-winded time reference
    "the reason why is because",  # reason, why and because repeat one idea
    "end result",                 # a result is already the end
    "future plans",               # plans are already in the future
    "past history",               # history is already past
    "basic fundamentals",         # fundamentals are already basic
    "absolutely essential",       # essential cannot be graded
    "true fact",                  # a fact is already true
    "combine together",           # combining is already together
)

# informal_usage — forms the mock does NOT already flag. The mock's own lexicon
# (gonna, wanna, gotta, kinda, stuff, thing) stays with the mock; overlapping
# spans are de-duplicated against the mock's findings by the caller.
INFORMAL_FORMS: tuple[str, ...] = (
    "don't",    # contraction; formal exam writing spells it out
    "can't",    # contraction
    "won't",    # contraction
    "isn't",    # contraction
    "aren't",   # contraction
    "doesn't",  # contraction
    "didn't",   # contraction
    "it's",     # contraction (also often confused with "its")
    "that's",   # contraction
    "there's",  # contraction
    "dunno",    # spoken form
    "lemme",    # spoken form
    "gimme",    # spoken form
)

# --- Explanations (each at most 15 words, never naming a replacement) --------
EXPLAIN_WORD_CHOICE = "Generic wording. Name the specific quality, amount or time you mean."
EXPLAIN_REDUNDANCY = "Padding. Cut the words that repeat a meaning or add nothing."
EXPLAIN_INFORMAL = "Informal form. Write it out in full for formal exam writing."
EXPLAIN_REPEATED_OPENER = "Vary the opening: several sentences in a row start with this word."
EXPLAIN_MONOTONE_LENGTH = "Vary sentence length: combine or split."

# --- Caps -------------------------------------------------------------------
MAX_ISSUES_PER_RULE = 2
MAX_STYLE_ISSUES = 6

# --- Cohesion thresholds ------------------------------------------------------
_COHESION_MIN_SENTENCES = 3          # no paragraph-level rule below this
_OPENER_RUN = 3                      # rule (a): 3+ consecutive same openers
_MONOTONE_MIN_SENTENCES = 4          # rule (b): at least 4 sentences
_MONOTONE_MIN_WORDS = 8
_MONOTONE_MAX_WORDS = 14
_MONOTONE_SPREAD = 2                 # every sentence within ±2 words of the mean

# Same word rule as deterministic._WORD_RE, plus the curly apostrophe so
# "don’t" is one token.
_WORD_RE = re.compile(r"[^\W_]+(?:['’\-][^\W_]+)*", re.UNICODE)
# A sentence: text up to and including a run of terminators, or the trailing
# remainder. Coarse by design (abbreviations split), like deterministic.sentence_count.
_SENTENCE_RE = re.compile(r"[^.!?]+(?:[.!?]+|$)")


@dataclass(frozen=True)
class StyleFinding:
    """One advisory style finding, in Python character offsets."""

    issue_type: str
    start: int
    end: int
    quoted_text: str
    explanation: str
    severity: str = "advisory"


def _phrase_regex(phrases: Iterable[str]) -> re.Pattern[str]:
    """Whole-phrase, case-insensitive alternation; longest phrase wins.

    The lookbehind/lookahead forbid a word character, apostrophe or hyphen on
    either side, so "invery good" and "etc." inside a longer token never match.
    """
    parts = []
    for phrase in sorted(phrases, key=len, reverse=True):
        words = [re.escape(w).replace("'", "['’]") for w in phrase.split()]
        parts.append(r"\s+".join(words))
    return re.compile(
        r"(?<![\w'’\-])(?:" + "|".join(parts) + r")(?![\w'’\-])",
        re.IGNORECASE | re.UNICODE,
    )


_WORD_CHOICE_RE = _phrase_regex(WORD_CHOICE_PHRASES)
_REDUNDANCY_RE = _phrase_regex(REDUNDANCY_PHRASES)
_INFORMAL_RE = _phrase_regex(INFORMAL_FORMS)


def _lexicon_findings(text: str, pattern: re.Pattern[str], issue_type: str,
                      explanation: str) -> list[StyleFinding]:
    return [
        StyleFinding(issue_type, m.start(), m.end(), m.group(0), explanation)
        for m in pattern.finditer(text)
    ]


def split_sentences(text: str) -> list[tuple[int, int, str]]:
    """Return ``(start, end, sentence)`` for each non-blank sentence, trimmed."""
    out: list[tuple[int, int, str]] = []
    for m in _SENTENCE_RE.finditer(text):
        raw = m.group(0)
        if not raw.strip():
            continue
        lead = len(raw) - len(raw.lstrip())
        start = m.start() + lead
        sentence = raw.strip()
        out.append((start, start + len(sentence), sentence))
    return out


def _words(sentence: str) -> list[re.Match[str]]:
    return list(_WORD_RE.finditer(sentence))


def _cohesion_findings(text: str) -> list[StyleFinding]:
    sentences = split_sentences(text)
    if len(sentences) < _COHESION_MIN_SENTENCES:
        return []
    findings: list[StyleFinding] = []

    # (a) the same first word opens 3+ consecutive sentences: one issue on the
    # 3rd and each later repeat, quoting that sentence's first word.
    run = 0
    prev: str | None = None
    for start, _end, sentence in sentences:
        words = _words(sentence)
        first = words[0] if words else None
        key = first.group(0).casefold() if first else None
        run = run + 1 if (key is not None and key == prev) else 1
        prev = key
        if first is not None and run >= _OPENER_RUN:
            findings.append(StyleFinding(
                "cohesion", start + first.start(), start + first.end(),
                first.group(0), EXPLAIN_REPEATED_OPENER))

    # (b) 4+ sentences, every one 8–14 words and within ±2 words of the mean:
    # one issue spanning the first sentence.
    if len(sentences) >= _MONOTONE_MIN_SENTENCES:
        counts = [len(_words(s)) for _s, _e, s in sentences]
        mean = sum(counts) / len(counts)
        if all(_MONOTONE_MIN_WORDS <= c <= _MONOTONE_MAX_WORDS
               and abs(c - mean) <= _MONOTONE_SPREAD for c in counts):
            start, end, sentence = sentences[0]
            findings.append(StyleFinding(
                "cohesion", start, end, sentence, EXPLAIN_MONOTONE_LENGTH))
    return findings


def _overlaps(start: int, end: int, spans: Iterable[tuple[int, int]]) -> bool:
    return any(start < e and s < end for s, e in spans)


def style_findings(
    text: str,
    *,
    existing_informal_spans: Iterable[tuple[int, int]] = (),
) -> list[StyleFinding]:
    """Run every style rule over ``text`` and apply dedup and caps.

    ``existing_informal_spans`` are the character spans of the mock's own
    ``informal_usage`` findings; a style ``informal_usage`` finding that overlaps
    one is dropped, so the same span is never emitted twice.

    Caps: at most ``MAX_ISSUES_PER_RULE`` per rule (issue type) and
    ``MAX_STYLE_ISSUES`` in total; within each cap the earliest findings in
    text order are kept. The result is in text order.
    """
    if not text or not text.strip():
        return []
    taken = list(existing_informal_spans)
    informal = [
        f for f in _lexicon_findings(text, _INFORMAL_RE, "informal_usage", EXPLAIN_INFORMAL)
        if not _overlaps(f.start, f.end, taken)
    ]
    per_rule = [
        _lexicon_findings(text, _WORD_CHOICE_RE, "word_choice", EXPLAIN_WORD_CHOICE),
        _lexicon_findings(text, _REDUNDANCY_RE, "redundancy", EXPLAIN_REDUNDANCY),
        informal,
        _cohesion_findings(text),
    ]
    capped: list[StyleFinding] = []
    for findings in per_rule:
        ordered = sorted(findings, key=lambda f: (f.start, f.end))
        capped.extend(ordered[:MAX_ISSUES_PER_RULE])
    capped.sort(key=lambda f: (f.start, f.end, f.issue_type))
    return capped[:MAX_STYLE_ISSUES]
