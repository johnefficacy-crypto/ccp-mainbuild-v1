# Eligibility rule packs

One JSON pack per exam cycle: `<exam_slug>/<year>.json`. Format:
`docs/architecture/eligibility-pack.schema.json`. Each pack cites the source
text under `workbench/eligibility/sources/`.

Lint before importing (from `app/backend`):

    python -m app.exam_eligibility.packs.lint ../../workbench/eligibility/packs/<exam_slug>/<year>.json

Every pack in this directory is linted by
`app/backend/tests/exam_eligibility/test_pack_linter.py`.

## Evidence quotes come from the server text

Each source has two text files under `workbench/eligibility/sources/<exam_slug>/`:

- `<year>.server.txt` — the page text exactly as the server extracts it from the
  PDF (pypdf `page.extract_text()`, stripped; one form feed after each page). The
  manifest names it in `server_text_path`. **Copy every `evidence_quote` from this
  file.** The importer checks quotes against the server's own extraction of the
  PDF, and the linter checks them against this file, so a quote that lints is a
  quote the server will find.
- `<year>.txt` — the layout text (`pdftotext -layout`). Use it to read tables and
  columns. It is not used for the quote check: table rows, wrapped cells and
  multi-column blocks come out in a different order, and words are sometimes
  split differently ("ex -servicemen").

A manifest without `server_text_path`, or whose file is missing, fails the lint
with `server_text_missing`. The linter never falls back to the layout text.

For a table row, quote the flattened run as it appears in the server text (the
row label and its values) when it reads unambiguously; otherwise quote the
clause or caption that introduces the table. Do not widen a page range to find
a match unless the clause really continues onto that page.

To produce the server text for a new source (from `app/backend`):

    python -m app.exam_eligibility.packs.server_text <notification.pdf> <year>.server.txt

