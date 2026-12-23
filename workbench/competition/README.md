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
| `metrics[].phase_slug` | required iff `phase_cutoff`; resolves among the cycle's own phases (the stream's phase when phases are per stream). Use the live slug, even when its year is not the cycle's: PFRDA 2020 Phase I is `pfrda-grade-a-phase-1-2025` (EI-DATA-3-FIX1 F1-d; live slugs are not renamed) |
| `metrics[].stream_key?` | omit for an exam without streams |
| `metrics[].score_basis` | `raw` (default) or `normalised` |
| `vacancy_total`, `vacancy_by_category`, `breakdown_complete` | cycle_summary values |
| `cutoff_by_category` | phase_cutoff values, VC-D5 shape: `{"<code>": {"marks", "max_marks"?, "sections"?, "qualifying_only"?}}` |
| `metrics[].evidence[]` | `{claim_field, category_code?, claim_value, page_start, page_end, quote}` |

Category codes are `reservation_categories.code` (`general`, `ews`, `obc`, `sc`,
`st`, `pwbd_1`…, `esm`).

State-scoped codes (CAT-STATE-1, migration 357) are valid only on an exam whose
conducting organization's `organizations.state` equals the code's state; an exam
whose organization has no state (SSC, UPSC, ...) cannot use them. National codes
stay valid on every exam. The server lint (stage) and the CMS refuse a wrong-state
code with a 422; offline lint does not check the state, and the database trigger
`trg_ecm_check_state_category_scope` refuses it at commit.

| state | codes |
|---|---|
| Bihar | `br_ebc` (EBC) |
| Rajasthan | `rj_mbc` (MBC) |
| Tamil Nadu | `tn_bcm` (BC Muslim), `tn_mbc_dc` (MBC/DC) |
| Haryana | `hr_bca` (BC-A), `hr_bcb` (BC-B) |
| West Bengal | `wb_obc_a` (OBC-A), `wb_obc_b` (OBC-B) |
| Karnataka | `ka_c1` (Category-1), `ka_2a`, `ka_2b`, `ka_3a`, `ka_3b` (Category 2A/2B/3A/3B) |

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

## Batch loading (EI-VC-4)

Two Python 3 tools (`requests` only; run from the repo root) take a whole
exam's packs through the flow above. The per-pack rules do not change: the
batch runs exactly the stage / status / commit / review calls of
`comp_pack.ps1`, and the server checks everything again.

```
fetch  →  agent writes packs  →  report  →  run  →  sign-off  →  publish
```

1. **Fetch the official PDFs** — `scripts/fetch_sources.py`. Input CSV columns:
   `exam_slug, cycle_year, document_kind, url, file_name, notes, original_url`.

       python scripts/fetch_sources.py <list.csv> --root D:\GovtExamAgent\Resources\Notifications

   Each row goes to `<root>/<exam_slug>/results/<file_name>`. The root is
   outside the repository: PDFs never live in the repo. Every host
   (redirects included) must end in `.gov.in` / `.nic.in` or be (a subdomain of)
   a domain in `sources/official_domains.txt`; the response must be
   `Content-Type: application/pdf` **and** start with `%PDF-`. A row whose
   target file already exists is **not requested**: it is reported `exists`
   with the local file's size and sha256 (the row's own checks still run).
   `--refetch` downloads it again and compares: same bytes → `exists`;
   different bytes → the download is kept as `<file_name>.conflict` and the
   row is `conflict`; an earlier conflict file is never replaced (new bytes go
   to `<file_name>.conflict.<n>`). An existing file is never overwritten. One
   request at a time, browser User-Agent, 3 attempts; a retryable failure
   (network error, HTTP 5xx, 429) backs off 2 s then 4 s (15 s then 30 s for
   `web.archive.org`), or waits a 429/503 `Retry-After` when that is longer,
   up to 300 s. Requests to `web.archive.org` are spaced at least 5 s apart.
   Results (status, bytes, sha256) go to `<list.csv>.result.csv`; the exit
   code is 1 if any row was not downloaded or present. Add a conducting body to `official_domains.txt` only when it is
   the official site of the body that conducts the exam.

   **Wayback copies (VC-D26).** When the official site no longer serves a
   notice, `url` may be `https://web.archive.org/web/<timestamp>[id_]/<original-url>`.
   It is accepted only when `<original-url>`'s host passes the same rule
   (`.gov.in` / `.nic.in` / `official_domains.txt`, subdomains included), and
   `original_url` must equal that embedded `<original-url>` exactly, else the
   row is refused. The tool fetches the `id_` form (the raw archived bytes, no
   Wayback toolbar); a redirect may only stay on `web.archive.org` (a
   `/web/<timestamp>/` copy of an official URL, again fetched as `id_`) or go to
   an official host. All the checks above still apply. `web.archive.org` is
   never added to `official_domains.txt`. For a direct row leave
   `original_url` blank (or equal to `url`). The result CSV records `url`,
   `original_url` and `fetched_url` (the capture that served the bytes).
2. **Author packs** (manifest, `.txt`, `.server.txt` and pack per PDF) as above.
3. **Report** — no network:

       python scripts/comp_pack_batch.py report --packs workbench/competition/packs/<exam_slug>

   Prints and writes `packs/reports/<exam_slug>_mapping.md`: every value by
   metric / phase / stream × category. **DUP** marks two categories of one
   metric that share a value — often a mis-read column; sometimes genuine. Check
   each against its quote.
4. **Run** — with `COMP_PACK_ADMIN_TOKEN` / `COMP_PACK_API_URL` set:

       python scripts/comp_pack_batch.py run --packs workbench/competition/packs/<exam_slug> --pdf-root D:\GovtExamAgent\Resources\Notifications --state workbench/competition/<batch>.state.json

   For each `*.json` pack in name order: the PDF whose sha256 equals
   `source.pdf_sha256` must be the only such file under `--pdf-root`; the repo
   linter runs locally and offline (category codes are checked for shape only;
   which codes are active, horizontal `pwbd_*` / `esm` included, is the
   server's check at stage); the pack file is sent unchanged; then stage → status every 15 s (up to 10 min) until
   `ready` → commit → review `submit` with reason
   `EI-VC-4 batch <batch>: <pack file>`. The state file (gitignored; holds live
   import ids) is rewritten after every step. The batch stops at the first
   failure and prints the server's detail; re-running with the same `--state`
   resumes where it stopped and never stages a staged pack again. A pack whose
   import failed the server's evidence check is staged again only after the
   pack file changes; a pack edited after a successful stage is refused.
5. **Sign-off** — a person reads the report and the submitted metrics.
6. **Publish**:

       python scripts/comp_pack_batch.py publish --state workbench/competition/<batch>.state.json --signed-off-by "<name>"

   Review `publish` for every pack at `submitted`, reason
   `EI-VC-4 batch publish, signed off by <name>`. Stops at the first refusal.
