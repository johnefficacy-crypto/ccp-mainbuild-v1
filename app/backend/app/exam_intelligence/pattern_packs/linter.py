"""Pattern pack linter (PATTERN-DATA-1).

``lint_pack`` checks one pack against its source text and returns a
machine-readable report. The CLI (``python -m
app.exam_intelligence.pattern_packs.lint``) and the importer's stage route run
exactly this function.

Checks, each with a stable ``code``:

  schema_invalid               not pack v1 (unknown keys included)
  duplicate_phase              two phases name the same phase_slug
  duplicate_section            two sections of a phase share (primary subject, label)
  duplicate_subject            a section lists the same subject twice
  unknown_phase_slug           the cycle has no such phase (only when the live
                               slugs are given; offline: warning phase_unverified)
  answer_mode_conflict         an objective phase with a descriptive section, or
                               a descriptive phase with an objective section
  negative_marking_missing     an objective / mixed section has no negative_marking
  negative_marking_invalid     a fraction outside 0 < f <= 1 (absolute is >= 0 by
                               its pattern)
  negative_marking_unnormalisable  a fraction whose per-question marks cannot be
                               computed (marks or question_count missing)
  marks_varies_absolute        marks_per_question_varies with an absolute penalty:
                               an absolute penalty is already per question, so
                               nothing varies and nothing may be discarded
  duplicate_replace_target     two sections of a phase replace the same live label
  question_count_sum_mismatch  sections' question_count sum != phase total_questions
  marks_sum_mismatch           sections' marks sum != phase total_marks
  evidence_missing / evidence_duplicate / evidence_value_mismatch / evidence_unclaimed
                               exactly one entry per populated value, same value
  source_path_invalid / manifest_missing / manifest_invalid / manifest_mismatch
  text_missing / page_count_mismatch / server_text_missing
  page_out_of_bounds           an evidence page outside the document
  evidence_quote_length        not 2-40 words
  evidence_number_missing      the claimed value is not in the quote (numbers
                               compare numerically; a duration in minutes also
                               matches "N hour(s)"; a fraction matches "a/b" or
                               its word form; "none" needs a no-penalty phrase)
  evidence_quote_not_found     not on the cited pages of the server text

PATTERN-DATA-3 (all backward compatible: packs without these lint as before):

  evidence_kind_conflict       a field has both a pdf and a secondary_web entry
                               (official text wins: drop the secondary one)
  secondary_url_invalid        secondary_web evidence whose url is not https

COV-WAVES-1-FIX1:

  official_url_invalid         official_document evidence whose url is not https on an
                               official host (OFFICIAL_HOST_SUFFIXES)
  item_range_mismatch          an item_range whose size is not the claimed count, on a
                               field that is not a count, or whose first/last item
                               number is not in the quote
  page_out_of_bounds / evidence_quote_length / evidence_number_missing apply to
  official_document entries too (pages are bounds-checked only for order).
  Warning secondary_web_pack_field: a pack field proved by secondary_web. The source
  rule (F3, locked) allows secondary_web only for syllabus lines, never for a pack
  field; the one pack that predates the rule (upsc-cse/2026-prelims) is listed by the
  authored-pack tests.

PACK-SEL-1 (E1; a pack without ``selection_kind`` lints exactly as before):

  elective_group_missing       an elective section without elective_group
  elective_group_unexpected    elective_group on a compulsory / qualifying section
  elective_group_multiple      a phase with more than one elective group (v1: one)
  elective_group_single        an elective group with only one section (no choice)
  elective_group_unequal       the phase states a total and the group's sections
                               differ in question_count / marks, so the total has
                               no single value
  Totals of a phase with selection kinds: a candidate sits every compulsory and
  qualifying section and ONE section of the elective group, so the sums count the
  group once. A qualifying section is outside the merit total in some notices and
  inside the paper total in others: the sum may include or leave out the
  qualifying sections.

Vulgar fractions (F2): a duration in minutes also matches "N½ hours" / "N ¼ hour"
/ "N ¾ hrs" (½ ¼ ¾, with or without a space): "2½ Hours" proves 150.
  duplicate_paper              two papers of a phase share a label
  paper_unknown                a section names a paper its phase does not list
  paper_unused                 a listed paper no section belongs to

Number words: a count or a duration also matches its written form ("one" …
"twenty", "thirty" … "ninety" by tens, "hundred", "two hundred"; for durations
"two hours", "three hours", "half an hour"). An absolute ``negative_marking``
also matches its written form directly before "mark(s)" ("one mark" proves 1;
PATTERN-DATA-4b).

Split decimals (PATTERN-DATA-4b): a digit, ".", whitespace, a digit reads as
the decimal ("0. 25" is 0.25), both when the claim is looked for in the quote
and when the quote is looked for in the server text. Nothing else is joined.
Both checks are additive: a quote that matched before still matches.

Secondary evidence (``kind: secondary_web``) is checked for shape only — https
url, 2-40 word quote, the claimed value in the quote — never against a page.
The report lists it under ``secondary`` ("SECONDARY (not machine-verified)").

The sums are checked only when both sides are present. Phase-level
``negative_marking`` is optional: a phase whose papers carry different penalties
(SSC CGL Tier-II: 1 mark vs 0.50) records them per section.

Warnings: ``phase_unverified`` (offline, phase slugs not checked against the
cycle); ``pattern_carried_forward`` (``cycle.pattern_from_year`` is set: the
notice is for an earlier cycle and the manifest is checked against that year).
"""
from __future__ import annotations

import json
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Iterable

from pydantic import ValidationError

from app.exam_eligibility.packs.linter import REPO_ROOT, SourceFiles, pack_sha256, read_sources
from app.exam_eligibility.packs.models import Manifest
from app.exam_eligibility.packs.text import DIRECT, normalise, quote_match, split_pages, word_count
from app.exam_intelligence.competition_packs.linter import number_in_quote
from app.exam_intelligence.pattern_packs.models import (
    KIND_ELECTIVE,
    KIND_QUALIFYING,
    NONE_CLAIM,
    AbsoluteMarking,
    FractionMarking,
    Pack,
    marking_claim,
)
from app.exam_intelligence.pattern_packs.normalise import NotNormalisable, fraction_in_range, per_question_penalty

__all__ = ["REPO_ROOT", "SourceFiles", "lint_pack", "pack_sha256", "read_sources",
           "claimed_values", "claim_in_quote", "quote_issues", "evidence_match", "number_word_in", "secondary_entries",
           "SECONDARY_LABEL", "official_document_entries", "OFFICIAL_DOCUMENT_LABEL"]

MIN_QUOTE_WORDS = 2
MAX_QUOTE_WORDS = 40

PHASE_FIELDS = ("total_questions", "total_marks", "duration_mins", "negative_marking")
SECTION_FIELDS = ("question_count", "marks", "duration_mins", "negative_marking")
PAPER_FIELDS = ("duration_mins",)
SECONDARY_LABEL = "SECONDARY (not machine-verified)"
OFFICIAL_DOCUMENT_LABEL = "OFFICIAL DOCUMENT (not the staged PDF; not machine-verified)"
#: Hosts an official_document url may name (host equals one, or ends with "." + one).
OFFICIAL_HOST_SUFFIXES = ("gov.in", "nic.in", "upsc.gov.in", "rbi.org.in", "ibps.in", "sbi.co.in", "sbi.bank.in",
                          "bank.sbi", "nta.ac.in")
_VULGAR = {"½": Decimal("0.5"), "¼": Decimal("0.25"), "¾": Decimal("0.75")}
_FRACTION_HOURS = re.compile(r"(\d+)?\s*([½¼¾])\s*(?:hours?|hrs?)\b", re.IGNORECASE)

_UNITS = ("one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
          "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty")
_TENS = ("thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety")
#: Written numbers a count or duration quote may use instead of digits.
NUMBER_WORDS: dict[str, int] = {
    **{w: n for n, w in enumerate(_UNITS, start=1)},
    **{w: n for n, w in zip(range(30, 100, 10), _TENS)},
    "hundred": 100, "one hundred": 100, "two hundred": 200,
}
_COUNT_FIELDS = (".question_count", ".total_questions")

_FRACTION_WORDS = {
    "1/2": ("one-half", "one half", "half of"),
    "1/3": ("one-third", "one third"),
    "1/4": ("one-fourth", "one fourth", "one-quarter", "one quarter"),
    "1/5": ("one-fifth", "one fifth"),
}
_NO_PENALTY = ("no negative", "no penalty", "not be any negative", "no deduction", "no marks will be deducted")


#: A decimal split by extraction ("0. 25"): digit, ".", whitespace, digit.
_SPLIT_DECIMAL = re.compile(r"(?<=\d)\.\s+(?=\d)")


def join_split_decimals(text: str) -> str:
    """``text`` with every "digit . whitespace digit" joined into one decimal."""
    return _SPLIT_DECIMAL.sub(".", text or "")


def _penalty_word_in(value: Any, text: str) -> bool:
    """``value`` (an absolute penalty) as a number word directly before
    "mark"/"marks" in the normalised ``text`` ("one mark")."""
    target = _decimal(value)
    if target is None:
        return False
    for word, n in NUMBER_WORDS.items():
        if Decimal(n) == target and re.search(rf"(?<![a-z-]){re.escape(word)}\s+marks?(?![a-z])", text):
            return True
    return False


def _fraction_in_text(claim: str, text: str) -> bool:
    """``claim`` (e.g. ``1/3``) as a whole fraction in ``text``: found in
    "1/3rd" or "(1/3)", never inside another number such as "11/30" or "1/30"."""
    return re.search(rf"(?<![\d./]){re.escape(claim)}(?![\d/]|\.\d)", text) is not None


def number_word_in(value: Any, text: str) -> bool:
    """``value`` written as a number word in the (normalised) ``text``:
    "two" never matches inside "two hundred", nor "hundred" after "two"."""
    target = _decimal(value)
    if target is None:
        return False
    for word, n in NUMBER_WORDS.items():
        if Decimal(n) != target:
            continue
        pattern = rf"(?<![a-z-]){re.escape(word)}(?![a-z-])"
        if " " not in word:
            pattern = rf"(?<!two )(?<!one ){pattern}(?!\s+hundred)" if word == "hundred" else \
                rf"{pattern}(?!\s+hundred)"
        if re.search(pattern, text):
            return True
    return False


def _issue(code: str, path: str, message: str) -> dict[str, str]:
    return {"code": code, "path": path, "message": message}


def _decimal(value: Any) -> Decimal | None:
    if isinstance(value, bool):
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None


def claimed_values(pack: Pack) -> dict[str, Any]:
    """``{field_path: claim}`` for every populated value of the pack."""
    out: dict[str, Any] = {}
    for i, phase in enumerate(pack.phases):
        for field in PHASE_FIELDS:
            value = getattr(phase, field)
            if value is not None:
                out[f"phases.{i}.{field}"] = marking_claim(value) if field == "negative_marking" else value
        for j, section in enumerate(phase.sections):
            for field in SECTION_FIELDS:
                value = getattr(section, field)
                if value is not None:
                    out[f"phases.{i}.sections.{j}.{field}"] = (
                        marking_claim(value) if field == "negative_marking" else value)
        for k, paper in enumerate(phase.papers):
            for field in PAPER_FIELDS:
                value = getattr(paper, field)
                if value is not None:
                    out[f"phases.{i}.papers.{k}.{field}"] = value
    return out


def _same_claim(field_path: str, pack_value: Any, evidence_value: Any) -> bool:
    if field_path.endswith(".negative_marking"):
        return str(evidence_value).strip().lower() == str(pack_value).strip().lower()
    a, b = _decimal(pack_value), _decimal(evidence_value)
    return a is not None and a == b


def claim_in_quote(field_path: str, value: Any, quote: str) -> bool:
    """True when the claimed value is visibly in the quote (see module doc)."""
    text = normalise(quote)
    if field_path.endswith(".negative_marking"):
        claim = str(value).strip().lower()
        if claim == NONE_CLAIM:
            return any(p in text for p in _NO_PENALTY)
        if "/" in claim:
            return _fraction_in_text(claim, text) or any(w in text for w in _FRACTION_WORDS.get(claim, ()))
        return number_in_quote(claim, quote) or number_in_quote(claim, join_split_decimals(quote)) \
            or _penalty_word_in(claim, text)
    if number_in_quote(value, quote) or number_in_quote(value, join_split_decimals(quote)):
        return True
    if field_path.endswith(_COUNT_FIELDS):
        return number_word_in(value, text)
    if field_path.endswith(".duration_mins"):
        minutes = _decimal(value)
        if minutes is None:
            return False
        if minutes == 30 and "half an hour" in text:
            return True
        if minutes in _fraction_hour_minutes(quote):
            return True
        if minutes % 60 == 0 and "hour" in text:
            hours = minutes / 60
            # "2½ Hours" is 150 minutes, never "2 hours" (F2): fraction forms are read above only.
            whole = _FRACTION_HOURS.sub(" ", quote)
            return number_in_quote(hours, whole) or (minutes == 60 and "one hour" in text) \
                or number_word_in(hours, normalise(whole))
        return number_word_in(minutes, text)
    return False


def _fraction_hour_minutes(quote: str) -> set[Decimal]:
    """Minutes stated with a vulgar fraction of an hour: "2½ Hours" -> 150,
    "2 ¼ hours" -> 135, "¾ hour" -> 45 (F2)."""
    out: set[Decimal] = set()
    for m in _FRACTION_HOURS.finditer(quote or ""):
        whole = Decimal(m.group(1)) if m.group(1) else Decimal(0)
        out.add((whole + _VULGAR[m.group(2)]) * 60)
    return out


def _official_host(url: str) -> bool:
    m = re.match(r"^https://([^\s/:]+)", url or "")
    if not m:
        return False
    host = m.group(1).lower()
    return any(host == s or host.endswith("." + s) for s in OFFICIAL_HOST_SUFFIXES)


def _official_document_issues(ev) -> list[dict[str, str]]:
    """Shape only (the document is not the staged PDF): an official https url,
    ordered pages, a 2-40 word quote holding the value, or an item_range whose
    size is the count and whose first or last item number is quoted."""
    out: list[dict[str, str]] = []
    if not _official_host(ev.url):
        out.append(_issue("official_url_invalid", "url",
                          "official_document evidence needs an https url on an official host"))
    if ev.page_end < ev.page_start:
        out.append(_issue("page_out_of_bounds", "page_start", "page_end is before page_start"))
    words = word_count(ev.quote)
    if not MIN_QUOTE_WORDS <= words <= MAX_QUOTE_WORDS:
        out.append(_issue("evidence_quote_length", "quote",
                          f"{words} words; must be {MIN_QUOTE_WORDS}-{MAX_QUOTE_WORDS}"))
        return out
    if ev.item_range is not None:
        first, last = ev.item_range
        size = _decimal(ev.claim_value)
        quoted = {int(n) for n in re.findall(r"(?<![\d.])(\d+)\s*\.", ev.quote)}
        if (not ev.field_path.endswith(_COUNT_FIELDS) or size != Decimal(last - first + 1)
                or not ({first, last} & quoted)):
            out.append(_issue("item_range_mismatch", "item_range",
                              f"items {first}-{last} do not prove the count {ev.claim_value} "
                              "(size, count field, and the first or last item number quoted as 'N.')"))
        return out
    if not claim_in_quote(ev.field_path, ev.claim_value, ev.quote):
        out.append(_issue("evidence_number_missing", "quote",
                          f"the claimed value {ev.claim_value} is not in the quote"))
    return out


def quote_issues(ev, pages, page_count: int | None) -> list[dict[str, str]]:
    """Page bounds, word bounds, value-in-quote and quote-on-page for one entry.
    ``pages`` is the server text (list, 1-based by position, or ``{page: text}``);
    ``None`` skips the on-page check."""
    out: list[dict[str, str]] = []
    if getattr(ev, "is_secondary", False):
        return _secondary_issues(ev)
    if getattr(ev, "is_official_document", False):
        return _official_document_issues(ev)
    in_bounds = ev.page_end >= ev.page_start and (page_count is None or ev.page_end <= page_count)
    if not in_bounds:
        out.append(_issue("page_out_of_bounds", "page_start",
                          f"pages {ev.page_start}-{ev.page_end} are not within 1-{page_count}"
                          if page_count else "page_end is before page_start"))
    words = word_count(ev.quote)
    if not MIN_QUOTE_WORDS <= words <= MAX_QUOTE_WORDS:
        out.append(_issue("evidence_quote_length", "quote",
                          f"{words} words; must be {MIN_QUOTE_WORDS}-{MAX_QUOTE_WORDS}"))
        return out
    if not claim_in_quote(ev.field_path, ev.claim_value, ev.quote):
        out.append(_issue("evidence_number_missing", "quote",
                          f"the claimed value {ev.claim_value} is not in the quote"))
    if pages is not None and in_bounds and evidence_match(ev, pages) is None:
        out.append(_issue("evidence_quote_not_found", "quote",
                          f"not found on page(s) {ev.page_start}-{ev.page_end} of the server text"))
    return out


def evidence_match(ev, pages) -> str | None:
    """``quote_match`` for the entry's quote: on the pages as extracted, or with
    split decimals joined on both sides (PATTERN-DATA-4b)."""
    found = quote_match(ev.quote, pages, ev.page_start, ev.page_end)
    if found == DIRECT:
        return found
    if isinstance(pages, dict):
        joined = {k: join_split_decimals(v) for k, v in pages.items()}
    else:
        joined = [join_split_decimals(p) for p in pages]
    joined_match = quote_match(join_split_decimals(ev.quote), joined, ev.page_start, ev.page_end)
    return joined_match if joined_match == DIRECT else found or joined_match


def _secondary_issues(ev) -> list[dict[str, str]]:
    """Shape only: an https url, a 2-40 word quote holding the claimed value."""
    out: list[dict[str, str]] = []
    if not re.match(r"^https://[^\s/]+\.[^\s/]+", ev.url or ""):
        out.append(_issue("secondary_url_invalid", "url", "secondary_web evidence needs an https url"))
    words = word_count(ev.quote)
    if not MIN_QUOTE_WORDS <= words <= MAX_QUOTE_WORDS:
        out.append(_issue("evidence_quote_length", "quote",
                          f"{words} words; must be {MIN_QUOTE_WORDS}-{MAX_QUOTE_WORDS}"))
        return out
    if not claim_in_quote(ev.field_path, ev.claim_value, ev.quote):
        out.append(_issue("evidence_number_missing", "quote",
                          f"the claimed value {ev.claim_value} is not in the quote"))
    return out


def secondary_entries(pack: Pack) -> list[dict[str, Any]]:
    """The pack's secondary_web values, as the stage/check report lists them."""
    return [{"field_path": ev.field_path, "claim_value": ev.claim_value, "url": ev.url,
             "publisher": ev.publisher, "retrieved_on": ev.retrieved_on.isoformat() if ev.retrieved_on else None,
             "quote": ev.quote}
            for ev in pack.evidence if ev.is_secondary]


def official_document_entries(pack: Pack) -> list[dict[str, Any]]:
    """The pack's official_document values (not on the staged PDF)."""
    return [{"field_path": ev.field_path, "claim_value": ev.claim_value, "url": ev.url,
             "pdf_sha256": ev.pdf_sha256.lower(), "page_start": ev.page_start, "page_end": ev.page_end,
             "item_range": ev.item_range, "publisher": ev.publisher,
             "retrieved_on": ev.retrieved_on.isoformat() if ev.retrieved_on else None, "quote": ev.quote}
            for ev in pack.evidence if ev.is_official_document]


def _schema_errors(exc: ValidationError) -> list[dict[str, str]]:
    out = []
    for err in exc.errors(include_url=False):
        loc = [str(p) for p in err.get("loc", ()) if not str(p).startswith("function-")]
        out.append(_issue("schema_invalid", ".".join(loc), err.get("msg", "invalid")))
    return out


def _structure_errors(pack: Pack, phase_slugs: set[str] | None) -> list[dict[str, str]]:
    errors: list[dict[str, str]] = []
    seen_phase: dict[str, int] = {}
    for i, phase in enumerate(pack.phases):
        base = f"phases.{i}"
        if phase.phase_slug in seen_phase:
            errors.append(_issue("duplicate_phase", f"{base}.phase_slug",
                                 f"'{phase.phase_slug}' is also phases.{seen_phase[phase.phase_slug]}"))
        seen_phase.setdefault(phase.phase_slug, i)
        if phase_slugs is not None and phase.phase_slug not in phase_slugs:
            errors.append(_issue("unknown_phase_slug", f"{base}.phase_slug",
                                 f"the cycle has no phase '{phase.phase_slug}'; packs never create phases"))

        papers: dict[str, int] = {}
        for k, paper in enumerate(phase.papers):
            key = paper.label.strip().lower()
            if key in papers:
                errors.append(_issue("duplicate_paper", f"{base}.papers.{k}.label",
                                     f"'{paper.label}' is also papers.{papers[key]}"))
            papers.setdefault(key, k)
        used_papers: set[str] = set()

        seen_section: dict[tuple[str, str], int] = {}
        seen_replace: dict[str, int] = {}
        for j, section in enumerate(phase.sections):
            sbase = f"{base}.sections.{j}"
            key = (section.subjects[0].key(), section.section_label.strip().lower())
            if key in seen_section:
                errors.append(_issue("duplicate_section", sbase,
                                     f"same primary subject and label as sections.{seen_section[key]}"))
            seen_section.setdefault(key, j)
            if section.replaces_section_label is not None:
                target = section.replaces_section_label.strip().lower()
                if target in seen_replace:
                    errors.append(_issue("duplicate_replace_target", f"{sbase}.replaces_section_label",
                                         f"sections.{seen_replace[target]} replaces the same live section"))
                seen_replace.setdefault(target, j)
            if section.paper is not None:
                pkey = section.paper.strip().lower()
                used_papers.add(pkey)
                if pkey not in papers:
                    errors.append(_issue("paper_unknown", f"{sbase}.paper",
                                         f"the phase lists no paper '{section.paper}'"))
            keys = [s.key() for s in section.subjects]
            if len(set(keys)) != len(keys):
                errors.append(_issue("duplicate_subject", f"{sbase}.subjects", "a subject is listed twice"))
            if (phase.answer_mode == "objective" and section.answer_mode != "objective") or \
                    (phase.answer_mode == "descriptive" and section.answer_mode != "descriptive"):
                errors.append(_issue("answer_mode_conflict", f"{sbase}.answer_mode",
                                     f"a {section.answer_mode} section in a {phase.answer_mode} phase"))
            if section.answer_mode in ("objective", "mixed") and section.negative_marking is None:
                errors.append(_issue("negative_marking_missing", f"{sbase}.negative_marking",
                                     f"an {section.answer_mode} section needs negative_marking "
                                     "({form: fraction|absolute|none})"))
            errors.extend(_marking_errors(section.negative_marking, section.marks, section.question_count,
                                          f"{sbase}.negative_marking",
                                          varies=section.marks_per_question_varies))
        errors.extend(_marking_errors(phase.negative_marking, phase.total_marks, phase.total_questions,
                                      f"{base}.negative_marking"))
        for key, k in papers.items():
            if key not in used_papers:
                errors.append(_issue("paper_unused", f"{base}.papers.{k}",
                                     f"no section belongs to paper '{phase.papers[k].label}'"))

        group_keys: dict[str, int] = {}
        electives: list = []
        for j, section in enumerate(phase.sections):
            sbase = f"{base}.sections.{j}"
            if section.selection_kind == KIND_ELECTIVE:
                electives.append(section)
                if section.elective_group is None:
                    errors.append(_issue("elective_group_missing", f"{sbase}.elective_group",
                                         "an elective section needs elective_group"))
                else:
                    group_keys.setdefault(section.elective_group, j)
            elif section.elective_group is not None:
                errors.append(_issue("elective_group_unexpected", f"{sbase}.elective_group",
                                     f"a {section.selection_kind} section has no elective_group"))
        if len(group_keys) > 1:
            errors.append(_issue("elective_group_multiple", f"{base}.sections",
                                 f"a phase has at most one elective group; found {sorted(group_keys)}"))
        for group, j in group_keys.items():
            if sum(1 for s in electives if s.elective_group == group) < 2:
                errors.append(_issue("elective_group_single", f"{base}.sections.{j}.elective_group",
                                     f"elective group '{group}' has one section: nothing to choose"))

        errors.extend(_sum_errors(phase, base, electives))
    return errors


def _sum_errors(phase, base: str, electives: list) -> list[dict[str, str]]:
    """Section sums against the phase totals. Without selection kinds: every
    section, exactly as before. With them: the elective group once, and the
    qualifying sections either in or out (see the module docstring)."""
    errors: list[dict[str, str]] = []
    qualifying = [s for s in phase.sections if s.selection_kind == KIND_QUALIFYING]
    for field, total, code in (("question_count", phase.total_questions, "question_count_sum_mismatch"),
                               ("marks", phase.total_marks, "marks_sum_mismatch")):
        values = [getattr(s, field) for s in phase.sections]
        if total is None or any(v is None for v in values):
            continue
        path = f"{base}.total_questions" if field == "question_count" else f"{base}.total_marks"
        counted = [s for s in phase.sections if s.selection_kind != KIND_ELECTIVE]
        if electives:
            if len({_decimal(getattr(s, field)) for s in electives}) > 1:
                errors.append(_issue("elective_group_unequal", path,
                                     f"the elective sections differ in {field}, so the phase total has no "
                                     "single value: leave the total out"))
                continue
            counted = counted + [electives[0]]
        full = sum(getattr(s, field) for s in counted)
        accepted = {_decimal(full)}
        if qualifying:
            accepted.add(_decimal(full - sum(getattr(s, field) for s in qualifying)))
        if _decimal(total) not in accepted:
            errors.append(_issue(code, path, f"sections sum to {full:g}, phase says {total:g}"))
    return errors


def _marking_errors(marking, marks, count, path: str, *, varies: bool = False) -> list[dict[str, str]]:
    if varies and isinstance(marking, AbsoluteMarking):
        return [_issue("marks_varies_absolute", path,
                       "an absolute penalty is already per question; drop marks_per_question_varies")]
    if not isinstance(marking, FractionMarking):
        return []
    if not fraction_in_range(marking.value):
        return [_issue("negative_marking_invalid", path, f"fraction {marking.value} must be 0 < f <= 1")]
    if varies:
        # Stored as NULL (never averaged): the per-question marks are not needed.
        return []
    try:
        per_question_penalty(marking, marks, count)
    except NotNormalisable as exc:
        return [_issue("negative_marking_unnormalisable", path, str(exc))]
    return []


def _coverage_errors(pack: Pack) -> list[dict[str, str]]:
    errors: list[dict[str, str]] = []
    claims = claimed_values(pack)
    entries: dict[str, list[int]] = {}
    for k, ev in enumerate(pack.evidence):
        entries.setdefault(ev.field_path, []).append(k)
    for path, value in claims.items():
        found = entries.get(path, [])
        kinds = {pack.evidence[k].kind for k in found}
        if not found:
            errors.append(_issue("evidence_missing", "evidence", f"{path} has no evidence entry"))
        elif len(kinds) > 1:
            errors.append(_issue("evidence_kind_conflict", "evidence",
                                 f"{path} has both pdf and secondary_web evidence; the official text wins: "
                                 "drop the secondary entry"))
        elif len(found) > 1:
            errors.append(_issue("evidence_duplicate", "evidence",
                                 f"{path} has {len(found)} evidence entries; give exactly one"))
        elif not _same_claim(path, value, pack.evidence[found[0]].claim_value):
            errors.append(_issue("evidence_value_mismatch", f"evidence.{found[0]}.claim_value",
                                 f"{path} is {value} in the pack, "
                                 f"{pack.evidence[found[0]].claim_value} in the evidence"))
    for path, found in entries.items():
        if path not in claims:
            for k in found:
                errors.append(_issue("evidence_unclaimed", f"evidence.{k}",
                                     f"{path} is not a populated value of this pack"))
    return errors


def lint_pack(
    raw: Any,
    *,
    repo_root: Path | None = None,
    sources: SourceFiles | None = None,
    phase_slugs: Iterable[str] | None = None,
) -> dict[str, Any]:
    """Lint one decoded pack. ``sources`` overrides reading the manifest, the
    layout text and the server text from ``repo_root``; ``phase_slugs`` (the
    cycle's live phase slugs) turns the phase check on."""
    errors: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []
    report: dict[str, Any] = {"ok": False, "pack_version": None, "exam_slug": None,
                              "cycle": None, "summary": {}, "errors": errors, "warnings": warnings}
    try:
        pack = Pack.model_validate(raw)
    except ValidationError as exc:
        errors.extend(_schema_errors(exc))
        return report
    report.update(pack_version=pack.pack_version, exam_slug=pack.exam_slug, cycle=pack.cycle.model_dump(
        exclude={"pattern_from_year"} if pack.cycle.pattern_from_year is None else None))

    slugs = None if phase_slugs is None else set(phase_slugs)
    if slugs is None:
        warnings.append(_issue("phase_unverified", "phases",
                               "phase slugs were not checked against the cycle's phases"))
    if pack.cycle.pattern_from_year is not None:
        warnings.append(_issue("pattern_carried_forward", "cycle.pattern_from_year",
                               f"{pack.cycle.pattern_note()} carried to the {pack.cycle.year} cycle; "
                               "re-check when that cycle's notice lands"))
    errors.extend(_structure_errors(pack, slugs))
    errors.extend(_coverage_errors(pack))

    # ── source: manifest, text, pages, evidence ─────────────────────────────
    if sources is None:
        sources, path_errors = read_sources(pack, repo_root or REPO_ROOT)
        errors.extend(path_errors)
    manifest: Manifest | None = None
    if sources.manifest is None:
        errors.append(_issue("manifest_missing", "source.manifest_path", "manifest file not found"))
    else:
        try:
            manifest = Manifest.model_validate(json.loads(sources.manifest.decode("utf-8-sig")))
        except (ValueError, ValidationError) as exc:
            errors.append(_issue("manifest_invalid", "source.manifest_path", str(exc).splitlines()[0]))
    if manifest is not None:
        report["manifest"] = {"pdf_sha256": manifest.pdf_sha256.lower(), "page_count": manifest.page_count,
                              "pdf_filename": manifest.pdf_filename, "official_url": manifest.official_url}
        if manifest.exam_slug != pack.exam_slug:
            errors.append(_issue("manifest_mismatch", "exam_slug", f"manifest is for '{manifest.exam_slug}'"))
        if manifest.cycle_year != pack.cycle.notice_year:
            field = "cycle.pattern_from_year" if pack.cycle.pattern_from_year is not None else "cycle.year"
            errors.append(_issue("manifest_mismatch", field, f"manifest is for {manifest.cycle_year}"))
        if manifest.pdf_sha256.lower() != pack.source.pdf_sha256.lower():
            errors.append(_issue("manifest_mismatch", "source.pdf_sha256",
                                 "the pack and the manifest name different PDFs"))

    pages: list[str] | None = None
    if sources.text is None:
        errors.append(_issue("text_missing", "source.text_path", "source text file not found"))
    else:
        pages = split_pages(sources.text.decode("utf-8-sig", errors="replace"))
        if manifest is not None and len(pages) != manifest.page_count:
            errors.append(_issue("page_count_mismatch", "source.text_path",
                                 f"text has {len(pages)} pages, manifest says {manifest.page_count}"))

    # Quotes are checked against the text the server will extract (pypdf).
    server_pages: list[str] | None = None
    if manifest is not None and not (manifest.server_text_path or "").strip():
        errors.append(_issue("server_text_missing", "manifest.server_text_path",
                             "the manifest names no server text (<year>.server.txt)"))
    elif sources.server_text is None:
        if manifest is not None:
            errors.append(_issue("server_text_missing", "manifest.server_text_path",
                                 "server text file not found"))
    else:
        server_pages = split_pages(sources.server_text.decode("utf-8-sig", errors="replace"))
        if manifest is not None and len(server_pages) != manifest.page_count:
            errors.append(_issue("page_count_mismatch", "manifest.server_text_path",
                                 f"server text has {len(server_pages)} pages, "
                                 f"manifest says {manifest.page_count}"))

    page_count = len(pages) if pages is not None else (manifest.page_count if manifest else None)
    for k, ev in enumerate(pack.evidence):
        for issue in quote_issues(ev, server_pages, page_count):
            errors.append(_issue(issue["code"], f"evidence.{k}.{issue['path']}", issue["message"]))

    report["summary"] = {
        "phases": len(pack.phases),
        "sections": sum(len(p.sections) for p in pack.phases),
        "evidence": len(pack.evidence),
        "page_count": page_count,
    }
    secondary = secondary_entries(pack)
    if secondary:
        report["summary"]["secondary_evidence"] = len(secondary)
        report["secondary"] = {"label": SECONDARY_LABEL, "entries": secondary}
        for entry in secondary:
            warnings.append(_issue("secondary_web_pack_field", entry["field_path"],
                                   "secondary_web may prove syllabus lines only, never a pack field (F3): "
                                   "cite the notice or an official document"))
    official = official_document_entries(pack)
    if official:
        report["summary"]["official_document_evidence"] = len(official)
        report["official_documents"] = {"label": OFFICIAL_DOCUMENT_LABEL, "entries": official}
    report["ok"] = not errors
    return report
