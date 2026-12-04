# Competition packs (EI-VC-3)

A competition pack carries the cut-offs and vacancies an operator read out of
**one official PDF** for **one exam cycle** (VC-D11). Every value carries one
evidence entry: a page and a verbatim quote that the server finds on its own
extraction of that PDF.

```
workbench/competition/
  packs/<exam_slug>/<year>-<what>.json      the pack (committed)
  sources/<exam_slug>/<name>.manifest.json  manifest: PDF hash, page count, paths
  sources/<exam_slug>/<name>.txt            layout text (pdftotext -layout), for reading tables
  sources/<exam_slug>/<name>.server.txt     server text (pypdf), quotes are copied from here
```

PDFs are never committed (`workbench/competition/**/*.pdf` is ignored); the
importer uploads and registers the PDF itself (VC-D12). The manifest format and
the server-text tool are the eligibility packs':

    python -m app.exam_eligibility.packs.server_text <notice.pdf> <name>.server.txt

A synthetic example lives at
`app/backend/tests/fixtures/competition_packs/` — its numbers are invented.
Never put synthetic packs here.

## Pack fields

| field | meaning |
|---|---|
| `pack_version` | `1` |
| `exam_slug` | `exams.slug` — exactly one exam |
| `cycle.year`, `cycle.cycle_name?` | exactly one cycle of the exam (give `cycle_name` when the year has several) |
| `source.pdf_sha256` | sha256 of the PDF; must equal the manifest's and the uploaded file's |
| `source.document_kind` | `cutoff_notice` · `final_result` · `marks_notice` · `vacancy_notice` · `notification` |
| `source.title`, `source.manifest_path`, `source.text_path` | title shown as the evidence label; repo-relative paths |
| `streams[]` | `{stream_key, name}` for every stream a metric names. An existing `stream_key` of the exam is reused; a missing one is created active (VC-D13). Never duplicated. |
| `metrics[].kind` | `cycle_summary` (vacancies) or `phase_cutoff` (cut-offs) |
| `metrics[].phase_slug` | required iff `phase_cutoff`; resolves among the cycle's own phases (the stream's phase when phases are per stream) |
| `metrics[].stream_key?` | omit for an exam without streams |
| `metrics[].score_basis` | `raw` (default) or `normalised` |
| `vacancy_total`, `vacancy_by_category`, `breakdown_complete` | cycle_summary values |
| `cutoff_by_category` | phase_cutoff values, VC-D5 shape: `{"<code>": {"marks", "max_marks"?, "sections"?, "qualifying_only"?}}` |
| `metrics[].evidence[]` | `{claim_field, category_code?, claim_value, page_start, page_end, quote}` |

Category codes are `reservation_categories.code` (`general`, `ews`, `obc`, `sc`,
`st`, `pwbd_1`…, `esm`).

## Evidence rules

- **Total coverage.** Exactly one evidence entry per populated value:
  `vacancy_total`, each `vacancy_by_category` key, each `cutoff_by_category` key.
  `claim_value` equals the value (for a cut-off, its `marks`).
- **Quote.** 2–40 words, copied from the `.server.txt` file, on the cited pages.
- **Number.** The claimed number must be a numeric token of the quote
  (`98.5` matches `98.50`; `1234` matches `1,234`).
- **Labels are not machine-checked.** That the number in the quote belongs to the
  named category ("OBC") is not checked by the linter or the server; the
  reviewer reads every quote.

Lint before staging (from `app/backend`):

    python -m app.exam_intelligence.competition_packs.lint ../../workbench/competition/packs/<exam_slug>/<file>.json --categories general,ews,obc,sc,st

## Commit and review flow

`scripts/comp_pack.ps1` (Windows PowerShell 5.1) with `COMP_PACK_ADMIN_TOKEN`
(an `exam_intelligence.review` admin token; never printed) and
`COMP_PACK_API_URL`:

1. `comp_pack.ps1 stage -Pack <pack.json> -Pdf <notice.pdf>` — lint against the
   live categories, resolve exam / cycle / phases, register the PDF →
   `awaiting_extraction`.
2. `comp_pack.ps1 status -ImportId <id>` — once the server has extracted the
   PDF, every quote and its number are checked on the server's pages →
   `ready`, or `failed` with the failing entries.
3. `comp_pack.ps1 commit -ImportId <id>` — one transaction
   (`commit_competition_pack`): streams, draft metrics (v1, `bulk_import`) and
   their primary evidence. Refused (409 `SCOPE_OCCUPIED`) if any target scope
   already has a draft, pending or published metric; packs do not supersede.
4. `comp_pack.ps1 review -ImportId <id> -Mode submit -Reason '...'` — every
   pack metric draft → pending_review.
5. `comp_pack.ps1 review -ImportId <id> -Mode publish -Reason '...'` —
   pending_review → reviewed through `cms_review_competition_metric` (evidence
   and vacancy-sum gates). Stops at the first refusal and reports it. One
   operator may do both steps (VC-D14).
