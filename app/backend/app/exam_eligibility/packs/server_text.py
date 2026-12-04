"""Page text as the server extracts it (ELIG-PACK-2).

The importer checks evidence quotes against ``document_pages``, which
``app.library.text_extract`` fills with ``pypdf`` ``page.extract_text()``,
stripped. ``<year>.server.txt`` holds exactly that text, one form feed after
each page, and is what the linter checks quotes against. Layout text
(``pdftotext -layout``) differs in tables and columns and is a reading aid only.

    python -m app.exam_eligibility.packs.server_text <notification.pdf> <year>.server.txt
"""
from __future__ import annotations

import io
import sys
from pathlib import Path


def server_page_texts(pdf_bytes: bytes) -> list[str]:
    """One string per PDF page: ``page.extract_text()``, stripped — the same
    call and the same strip ``text_extract`` applies before storing a page."""
    from pypdf import PdfReader

    return [(page.extract_text() or "").strip() for page in PdfReader(io.BytesIO(pdf_bytes)).pages]


def render_server_text(pages: list[str]) -> str:
    """``<year>.server.txt``: every page followed by a form feed."""
    return "".join(page + "\f" for page in pages)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 2:
        print(__doc__.strip().splitlines()[-1].strip(), file=sys.stderr)
        return 2
    pages = server_page_texts(Path(args[0]).read_bytes())
    Path(args[1]).write_text(render_server_text(pages), encoding="utf-8", newline="\n")
    print(f"{len(pages)} pages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
