"""Offline server check for one competition pack (EI-DATA-3).

Runs, without a database or the API, the two checks a pack meets on its way
to ``ready``:

1. the repo linter (``lint_pack``) — schema, evidence coverage, quote length,
   number-in-quote, quote on the cited page of the committed ``.server.txt``;
2. the server's evidence check (``evidence.check_evidence``, the one the
   importer uses) against pages extracted from the PDF itself by the server's
   extraction code
   (``app.library.text_extract``: ``_open_pdf_pages`` + ``_extract_pages``,
   kept as ``importer._server_pages`` keeps them — ``extracted`` rows only).

It also reports when the committed ``.server.txt`` differs from that fresh
extraction (``server_text_drift``): the linter would then pass quotes the
server will not find, or the reverse.

Nothing here reimplements extraction or matching; it imports both.

    python -m app.exam_intelligence.competition_packs.offline_check <pack.json> --pdf <notice.pdf> [--repo-root <dir>]

Prints one JSON report; exit code 0 when ``ok``, else 1.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from app.exam_eligibility.packs.text import same_text, split_pages
from app.exam_intelligence.competition_packs.evidence import check_evidence
from app.exam_intelligence.competition_packs.linter import REPO_ROOT, lint_pack
from app.exam_intelligence.competition_packs.models import Pack


def server_pages(pdf_bytes: bytes) -> dict[int, str]:
    """``{page_number: text}`` exactly as the server stores and reads it:
    ``text_extract`` rows, ``extracted`` status only (``importer._server_pages``)."""
    from app.library import text_extract

    pages = text_extract._open_pdf_pages(pdf_bytes)
    if pages is None:
        return {}
    rows, _ = text_extract._extract_pages(pages, start_page=1, last_page=len(pages),
                                          deadline=float("inf"))
    return {int(r["page_number"]): r["text_content"] for r in rows
            if r["extraction_status"] == "extracted"}


def _issue(code: str, path: str, message: str) -> dict[str, str]:
    return {"code": code, "path": path, "message": message}


def check_pack(raw: Any, pdf_bytes: bytes, *, repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    """Lint report of ``raw`` plus the server evidence check on ``pdf_bytes``."""
    report = lint_pack(raw, repo_root=repo_root)
    errors: list[dict[str, str]] = report["errors"]
    sha = hashlib.sha256(pdf_bytes).hexdigest()
    report["pdf_sha256"] = sha
    try:
        pack = Pack.model_validate(raw)
    except ValidationError:
        report["ok"] = False
        return report
    if pack.source.pdf_sha256.lower() != sha:
        errors.append(_issue("pdf_mismatch", "source.pdf_sha256",
                             f"the pack names {pack.source.pdf_sha256.lower()}, the PDF is {sha}"))
    pages = server_pages(pdf_bytes)
    report["server_pages_extracted"] = len(pages)
    for failure in check_evidence(pack, pages):
        detail = failure.get("message") or f"pages {failure.get('pages')}"
        errors.append(_issue(f"server_{failure['reason']}", failure["path"], detail))

    # The committed server text must be what the server will extract.
    manifest_path = repo_root / pack.source.manifest_path
    try:
        manifest = json.loads(manifest_path.read_bytes().decode("utf-8-sig"))
        committed = split_pages((repo_root / manifest["server_text_path"]).read_bytes()
                                .decode("utf-8-sig", errors="replace"))
    except (OSError, ValueError, KeyError, TypeError):
        committed = None  # the linter has already reported the missing file
    if committed is not None:
        drift = [n for n in range(1, max(len(committed), max(pages, default=0)) + 1)
                 if not same_text(committed[n - 1] if n <= len(committed) else "", pages.get(n, ""))]
        if drift:
            errors.append(_issue("server_text_drift", "manifest.server_text_path",
                                 f"committed server text differs from the PDF's extraction on page(s) {drift}"))
    report["ok"] = not errors
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.exam_intelligence.competition_packs.offline_check")
    parser.add_argument("pack", type=Path)
    parser.add_argument("--pdf", type=Path, required=True)
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    args = parser.parse_args(argv)
    try:
        raw = json.loads(args.pack.read_bytes().decode("utf-8-sig"))
    except (OSError, ValueError) as exc:
        report = {"ok": False, "errors": [_issue("schema_invalid", "", f"not readable JSON: {exc}")],
                  "warnings": []}
    else:
        report = check_pack(raw, args.pdf.read_bytes(), repo_root=args.repo_root)
    json.dump({"pack": str(args.pack), "pdf": str(args.pdf), **report}, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
