"""Text normalisation shared by the repo linter and the server evidence check.

Both sides compare an evidence quote with page text after the same
normalisation: NFKC, lower-case, dashes and quotes unified, whitespace
collapsed. Nothing else is forgiven — a quote that is not on the cited pages
does not match.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Mapping, Sequence

MIN_QUOTE_WORDS = 6
MAX_QUOTE_WORDS = 40

_DASHES = dict.fromkeys(map(ord, "‐‑‒–—―−﹘﹣－"), "-")
_SINGLE = dict.fromkeys(map(ord, "‘’‚‛′`´"), "'")
_DOUBLE = dict.fromkeys(map(ord, "“”„‟″«»"), '"')
_TABLE = {**_DASHES, **_SINGLE, **_DOUBLE, 0x00AD: None}
_WS = re.compile(r"\s+")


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


def quote_on_pages(quote: str, pages: Mapping[int, str] | Sequence[str],
                   page_start: int, page_end: int) -> bool:
    """True when ``quote`` occurs within pages ``page_start..page_end``
    (1-based, inclusive). A quote may run across a page break."""
    needle = normalise(quote)
    if not needle:
        return False
    parts: list[str] = []
    for number in range(page_start, page_end + 1):
        if isinstance(pages, Mapping):
            page = pages.get(number)
        else:
            page = pages[number - 1] if 1 <= number <= len(pages) else None
        if page is None:
            return False
        parts.append(page)
    return needle in normalise(" ".join(parts))
