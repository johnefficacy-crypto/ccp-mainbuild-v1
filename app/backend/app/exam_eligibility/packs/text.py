"""Text normalisation shared by the repo linter and the server evidence check.

Both sides compare an evidence quote with page text after the same
normalisation: NFKC, lower-case, dashes and quotes unified, whitespace
collapsed. A quote that does not match that way is tried once more with all
whitespace removed from both sides, except that a gap between two digits stays
a gap ("5 41" is not "54 1"), and nothing else changed (no case, punctuation or
digit folding): pypdf versions place spaces differently
("co -owner" / "co-owner"). Such a match is reported as
``WHITESPACE_NORMALISED``. Nothing else is forgiven — a quote that is not on the
cited pages does not match.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Mapping, Sequence

MIN_QUOTE_WORDS = 6
MAX_QUOTE_WORDS = 40

#: ``quote_match`` results.
DIRECT = "direct"
WHITESPACE_NORMALISED = "whitespace_normalised"

_DASHES = dict.fromkeys(map(ord, "‐‑‒–—―−﹘﹣－"), "-")
_SINGLE = dict.fromkeys(map(ord, "‘’‚‛′`´"), "'")
_DOUBLE = dict.fromkeys(map(ord, "“”„‟″«»"), '"')
_TABLE = {**_DASHES, **_SINGLE, **_DOUBLE, 0x00AD: None}
_WS = re.compile(r"\s+")
_DIGIT_GAP = re.compile(r"(?<=\d)\s+(?=\d)")


def normalise(text: str) -> str:
    out = unicodedata.normalize("NFKC", text or "").translate(_TABLE)
    # NFKC can itself produce characters the table maps (e.g. a compatibility dash).
    out = out.translate(_TABLE).lower()
    return _WS.sub(" ", out).strip()


def word_count(text: str) -> int:
    return len(normalise(text).split())


def split_pages(text: str) -> list[str]:
    """Pages of a source text file (layout or server). Every page ends with a form
    feed, so the piece after the last one is not a page unless it has text."""
    pages = (text or "").split("\f")
    if pages and not pages[-1].strip():
        pages.pop()
    return pages


def strip_whitespace(text: str) -> str:
    """``text`` without whitespace, except one space where whitespace separates
    two digits; every other character is unchanged."""
    return " ".join(_WS.sub("", part) for part in _DIGIT_GAP.split(text or ""))


def same_text(a: str, b: str) -> bool:
    """Two extractions of one page agree under the rules ``quote_match`` uses."""
    return normalise(a) == normalise(b) or strip_whitespace(a) == strip_whitespace(b)


def quote_match(quote: str, pages: Mapping[int, str] | Sequence[str],
                page_start: int, page_end: int) -> str | None:
    """How ``quote`` occurs within pages ``page_start..page_end`` (1-based,
    inclusive): ``DIRECT``, ``WHITESPACE_NORMALISED`` (only with whitespace
    removed from both sides) or ``None``. A quote may run across a page break."""
    needle = normalise(quote)
    if not needle:
        return None
    parts: list[str] = []
    for number in range(page_start, page_end + 1):
        if isinstance(pages, Mapping):
            page = pages.get(number)
        else:
            page = pages[number - 1] if 1 <= number <= len(pages) else None
        if page is None:
            return None
        parts.append(page)
    text = " ".join(parts)
    if needle in normalise(text):
        return DIRECT
    return WHITESPACE_NORMALISED if strip_whitespace(quote) in strip_whitespace(text) else None


def quote_on_pages(quote: str, pages: Mapping[int, str] | Sequence[str],
                   page_start: int, page_end: int) -> bool:
    """True when ``quote_match`` finds the quote, either way."""
    return quote_match(quote, pages, page_start, page_end) is not None
