# Eligibility rule packs

One JSON pack per exam cycle: `<exam_slug>/<year>.json`. Format:
`docs/architecture/eligibility-pack.schema.json`. Each pack cites the source
text under `workbench/eligibility/sources/`.

Lint before importing (from `app/backend`):

    python -m app.exam_eligibility.packs.lint ../../workbench/eligibility/packs/<exam_slug>/<year>.json

Every pack in this directory is linted by
`app/backend/tests/exam_eligibility/test_pack_linter.py`.
