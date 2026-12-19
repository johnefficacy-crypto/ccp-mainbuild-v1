# EI-DATA-3 — competition-pack coverage (six exams)

Branch `data/ei-data-3`. All packs are offline-validated with
`scripts/comp_pack_batch.py validate`: every evidence quote is checked against the
pypdf server text of its official PDF. Nothing has been staged, imported or
published. Phase slugs come from the pattern packs, migration 317 and the
2026-12-07 operator note in `workbench/pattern/README.md`, and they are **not verified against
the live cycles**. A wrong slug fails closed at stage (`422 phase_not_resolved`).

## Packs per exam

| Exam | Cut-off packs | Cut-off years | Vacancy packs | Vacancy years (basis) |
|---|---|---|---|---|
| SSC CGL | 14 | 2017–2025 | 10 | 2016–2025 (pre-VC-5, no basis key) |
| UPSC CSE | 10 | 2016–2025 | 5 | 2016, 2018 final · 2023, 2024 (pre-VC-5) · 2025 advertised |
| SEBI Grade A | 16 | 2018, 2020, 2022, 2024, 2025 | 5 | 2018, 2020, 2022, 2024, 2025 final |
| NABARD Grade A | 14 | 2017, 2020–2025 | 14 | 2016–2025 advertised |
| PFRDA Grade A | 9 | 2020, 2021, 2022, 2025 | 5 | 2021, 2022 final · 2020, 2025, 2026 advertised |
| IFSCA Grade A | 4 | 2023, 2024, 2025 | 3 | 2024, 2025 final · 2023 advertised |

## Per-exam notes

### UPSC CSE
- 2016–2022: one pack per year (prelims, mains, personality-test).
- 2025 vacancies come from the 2025 notification (979 posts, PwBD 1/2/3/5), with `vacancy_basis`
  advertised and `breakdown_complete` false (VC-D29).
- 2023–2025 cut-offs and 2023–2024 vacancies are unchanged, as instructed.
- Gaps:
  - No vacancy packs for 2017 or 2019–2022: their final-result PDFs were not downloaded.
  - The 2020 Prelims ST cut-off (68.71) is omitted because the server text splits it as "68. 71".
  - The 2016 and 2017 PH-1/2/3 columns are omitted. Their PH numbering predates RPwD, so the columns do
    not map cleanly to pwbd_1–5.

### SEBI Grade A
- Phase I, 2020–2025: exam-wide aggregate 80/200.
- Phase II: weighted score per stream, out of 100.
- Final: last-selected score per stream, phase slug `sebi-grade-a-interview-<year>`.
- 2020 also has a separate Legal final pack, taken from the revised Legal notice (revised beats original).
- Vacancies are the numbers selected per stream (`vacancy_basis` final, by category only).
- 2024 and 2025 cut-offs are packed, not `not_published`. The PDFs exist, and the EI-DATA-SRC-1 operator
  decision of 2026-12-07 excludes SEBI from VC-D30.
- Skipped:
  - 2017: no production cycle and no CSV row.
  - 2023: only a Legal notice exists, and the cycle has no production or CSV row.

### NABARD Grade A
- Phase I and Phase II cut-offs are per discipline, with slugs `phase-1` and `phase-2`.
- Not packed:
  - PwBD cut-offs. They are printed once across all RDBS disciplines in merged cells.
  - Final ("last selected") sheets. The cycles have no interview phase for them to land on.
- Advertised vacancies are per discipline, from each notification's reservation table. Protocol & Security
  and Rajbhasha come from their own notifications, as separate packs (`-pss`, `-rajbhasha-pss`).
- An exam-wide summary is packed only where the table prints an exam total: 2020, 2023, 2024 and 2025.
- PwBD vacancy counts are packed where the footnote gives category (a)/(b)/(c) counts: 2023 and 2025.
- Gaps:
  - 2016, 2018 and 2019 cut-off sheets are scanned and need OCR. The 2017 final sheet is also scanned.
  - 2021 final: not found.
  - 2016 RDBS: the notification prints only one RDBS-wide row (100 posts) with no discipline split. It is
    not packed; Rajbhasha (8) and Protocol & Security (6) are.
  - 2022 "Total 161" is the RDBS subtotal (Rajbhasha 7 and P&SS 2 come on top), so it is not packed as an
    exam total.
- New stream keys, created at commit (VC-D13): rdbs-agriculture, rdbs-animal-husbandry, rdbs-forestry,
  rdbs-geo-informatics, rdbs-development-management, rdbs-statistics, rdbs-environmental-engineering,
  rdbs-human-resource-management, rdbs-agri-marketing, rdbs-water-resources, rdbs-social-work, rajbhasha.
- Label mappings:
  - "Agriculture Economics/Economics" → rdbs-economics.
  - "Information Technology" → rdbs-computer-it.
  - "Minor Irrigation (Water Resources)" → rdbs-water-resources.
  - "Land Development (Soil Science) / Agriculture" (2018) → rdbs-land-development-soil-science.
- 2017 vacancies: the table leaves blank cells blank. Columns were assigned from PDF x-coordinates, and
  every row's vertical sum equals its printed total.

### PFRDA Grade A
- Phase II: total weighted score per stream, out of 100, with Paper 1 and Paper 2 as `sections`.
- Final: minimum weighted score per stream, out of 100, slug `pfrda-grade-a-interview-<year>`.
- Phase I: 2022 prints an aggregate (out of 200) and is packed. 2021 and 2025 print per-paper cut-offs only
  (2021: "Cut-off has not been applied on the aggregate score"), so they are not packed.
- 2020 had one online exam, packed as `pfrda-grade-a-phase-1-2020` (slug unverified), plus a combined final.
  - The "Unreserved (SC, ST, EWS, UR, PwBD [OC, VI & ID/MD])" row is packed as `general` only.
  - OBC and PwBD (D&HH → pwbd_2) are packed as printed.
- "PwBD – ID/MD" (2025) is a combined category and is not mapped.
- Vacancies:
  - 2022 final: per stream, from the final result's "No. of Vacancies".
  - 2021 final: per stream, by category only. The result prints a distribution but no stream totals.
  - 2020, 2025 and 2026 advertised: from the notification post tables.
- Gaps:
  - 2017: the cut-off notice was not found. 2017 is a CSV-only cycle; its notification exists, but no pack
    was built.
  - 2026: notification only. The cycle has not run.
- New stream keys: legal, finance-accounts, information-technology, research-economics, research-statistics.
  The 2026 eligibility pack's research-economics-statistics is used for 2026's single Research stream.

### IFSCA Grade A
- Phase II: aggregate out of 100, per stream (general, legal, information-technology).
- Phase I:
  - 2024 and 2025: not published. Recorded as `cutoffs_status` not_published with
    `cutoffs_not_published_phases` (VC-D30).
  - 2023: a uniform minimum of 80/200 for all categories, with Paper 1 30 and Paper 2 40 as `sections`.
- 2024 Legal: EWS 75.67 is packed as printed ("$ kept at par with UR").
- Vacancies:
  - 2024 and 2025 final: the "Number of candidates Selected Category Wise" table on the cut-off notice
    (15 and 19).
  - 2023 advertised: 20 posts, General stream.
- Not packed:
  - The 2025 advertised 20 posts. The selected count is used instead.
  - Final cut-offs. No interview phase is known for IFSCA cycles; migration 317 added only Coding Test.
- Skipped: 2020 and 2021. They are not exam cycles and appear in neither production nor the CSV.

## Cycle-years outside the production census (2026-12-19)

| Exam | Pack years not in production | In `EI-DATA-SRC-1_cycles.csv`? |
|---|---|---|
| UPSC CSE | 2016, 2017, 2018, 2019 | yes |
| SEBI Grade A | 2018 | yes (Phase I and II only; the interview row needs the import) |
| PFRDA Grade A | 2020 | **no**: production census says "probably 2020"; confirm before staging |
| NABARD Grade A | the census names 3 cycles, not which; 2016–2024 are all in the CSV, 2025 is production | yes |
| SSC CGL | (unchanged from EI-DATA-3 v1) 2016–2019 | yes |
| IFSCA Grade A | none | — |

## Downloader

`scripts/fetch_sources.py`:
- An existing target file is reported `exists` with no request; `--refetch` restores download-and-compare.
- Consecutive web.archive.org requests are spaced 5 s apart.
- Retries back off 2/4 s, or 15/30 s for the archive.
- A 429/503 `Retry-After` header (seconds or HTTP date, capped at 300 s) is honoured when it is longer
  than the backoff.
- Tests: `app/backend/tests/scripts/test_fetch_sources.py`.
- The workbench README still describes the old "same bytes → exists" behaviour. It is outside this task's
  blast radius and needs a one-line follow-up.
