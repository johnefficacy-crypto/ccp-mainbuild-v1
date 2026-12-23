# REG-DEDUP-1 — duplicate exam identities

_Date: 2026-12-23. Closes the registry question COV-WAVES-1 parked as INV-REG-DUP-01 (decision D8)._

Written from the repo only. **No production access:** every statement about production rows
below is either from a repo file (named) or marked "census". The operator runs
`workbench/sql/REG-DEDUP-1_census.sql` before applying migration 364.

## What this does

- Lists every pair of exam rows in the registry that are the same exam under two slugs.
- Recommends which slug to keep.
- Migration `364_reg_dedup_1_retire_duplicate_exam_identities.sql` sets `is_active = false`
  on the other row. Nothing else: no row removed, no data moved, no slug or name edited,
  `management_mode` untouched (retire ≠ archive).

## Limit of the scan

The repo does not hold a copy of the registry. State exam rows were seeded on production and
most of their slugs appear nowhere in the repo. Scanned: `app/supabase/migrations/` (244,
312, 317, 329, 358 name exam slugs), `app/supabase/seeds/`, every CSV / JSON / report under
`workbench/` (catalogs, corpus, cycles, eligibility packs / sources / waves, pattern packs /
held, competition packs / sources, phases, sql), `docs/`, `app/backend/app`,
`app/frontend/src`.

Three of the six slugs in the ticket's known pairs are not in the repo at all. So the list
below is every pair the repo can show; **census Query 1 finds the rest on production** (two
active exams with the same conducting body or state, names sharing most of their words).
Expected 0 rows; any row is a new candidate for a follow-up, not covered by 364.

## Pairs

| # | Body | Retire (`is_active = false`) | Keep (canonical) | Source of the pair |
|---|---|---|---|---|
| P1 | Gujarat PSC | `gujarat-gas-gcs-class-i-ii-combined-competitive-exam` | `gujarat-gpsc-class-1-2` | ticket; keep row created by 358 |
| P2 | Gujarat PSC | `gujarat-class-iii-deputy-section-officer-mamlatdar-officer-exams` | `gujarat-gpsc-dyso-deputy-mamlatdar` | ticket; keep row created by 358 |
| P3a | Maharashtra PSC | `maharashtra-maharashtra-civil-services-gazetted-combined-preliminary-examination` | `maharashtra-mpsc-rajyaseva-maharashtra-civil-services` | ticket |
| P3b | Maharashtra PSC | `maharashtra-state-services-main-examination` | `maharashtra-mpsc-rajyaseva-maharashtra-civil-services` | `docs/audits/COV-WAVES-1-sources.md` (registry notes) |
| P4 | UP PSC | `uttar-pradesh-combined-state-upper-subordinate-services-pcs` | `uttar-pradesh-uppsc-pcs` | COV-WAVES-1 registry notes |
| P5 | Rajasthan PSC | `rajasthan-ras-rts-combined-competitive-exam` | `rajasthan-rpsc-rajasthan-administrative-service-ras` | COV-WAVES-1 registry notes |
| P6 | Madhya Pradesh PSC | `madhya-pradesh-state-service-examination` | `madhya-pradesh-mppsc-state-service-exam` | COV-WAVES-1 registry notes |

P3 is one exam under three slugs: MPSC's Rajyaseva is the Maharashtra Gazetted Civil
Services exam; "combined preliminary examination" and "state services main examination" are
its two stages. Stages are phases of one exam, not exams.

### Not a duplicate: the combined RRB row

| # | Body | Combined row | Split rows (358) |
|---|---|---|---|
| S1 | Railway Recruitment Boards | `national-rrb-je-alp-technician` | `national-rrb-junior-engineer-je`, `national-rrb-assistant-loco-pilot-alp`, `national-rrb-technician` |

One row split three ways. The split rows are canonical: JE, ALP and Technician are separate
CENs with different stages and different eligibility, and each already has its own pack.
**The combined row is not retired by 364.** It holds every JE / ALP / Technician cycle from
2024 to 2026 (below); the split rows hold only their own 2026 cycle. Retiring it now would
hide that history from aspirants with nothing to replace it, and
`workbench/cycles/CYC-DATA-5_report.md` already records the order: re-point its cycles, then
retire. The data move is the follow-up; one more pair line in a later migration retires it.

### Checked, not duplicates

| Slugs | Why not |
|---|---|
| `rrb-ntpc` / `national-rrb-ntpc-undergraduate` | Graduate (CEN 06/2026) and under-graduate (CEN 07/2026) notifications; separate eligibility |
| `national-ugc-net` / `national-csir-ugc-net` | Different exams |
| `national-ssc-junior-engineer-je` / `national-rrb-junior-engineer-je` | Different conducting bodies |
| `national-ibps-rrb-office-assistant` / `national-ibps-rrb-officer-scale-i-ii-iii` | Different posts, separate packs |
| `nabard-grade-a` / `national-nabard-grade-a` | Already resolved: 312 retired `nabard-grade-a` |
| `national-ssc-cgl`, `national-upsc-civil-services`, `national-pfrda-grade-a`, `rajasthan-rpsc-ras` | Not registry rows: an old doc label, `CYC_TEMPLATE.csv` comment examples and a test fixture. Query 1 would show them if they existed |

## References in the repo

No frontend constant, backend module, catalogue (`workbench/catalogs/`), coverage list,
pattern pack, PYQ corpus or competition pack names any slug in P1–P6 or S1. What does:

### Keep rows

| Slug | Files |
|---|---|
| `gujarat-gpsc-class-1-2` | `app/supabase/migrations/358_reg_add_2_wave_5_exam_identities.sql`; `workbench/eligibility/packs/gujarat-gpsc-class-1-2/2026.json`, `2026.report.md`; `workbench/eligibility/sources/gujarat-gpsc-class-1-2/2026.manifest.json`; `workbench/eligibility/waves/wave5.csv`; `workbench/cycles/CYC-DATA-5_cycles.csv`, `CYC-DATA-5_report.md`; `workbench/sql/REG-ADD-2_verify.sql`; `app/backend/tests/test_reg_add_2_migration.py`; `app/backend/tests/exam_eligibility/_golden_packs/gpsc_class_1_2_2026.py`; `app/backend/tests/exam_eligibility/test_elig_profile_matrix.py` |
| `gujarat-gpsc-dyso-deputy-mamlatdar` | `358_…sql`; `workbench/eligibility/packs/gujarat-gpsc-dyso-deputy-mamlatdar/2025.json`, `2025.report.md`; `workbench/eligibility/sources/gujarat-gpsc-dyso-deputy-mamlatdar/2025.manifest.json`; `wave5.csv`; `CYC-DATA-5_cycles.csv`, `CYC-DATA-5_report.md`; `REG-ADD-2_verify.sql`; `test_reg_add_2_migration.py`; `_golden_packs/gpsc_dyso_2025.py`; `test_elig_profile_matrix.py` |
| `maharashtra-mpsc-rajyaseva-maharashtra-civil-services` | `app/supabase/migrations/312_reg_fix_1_registry_data.sql` (org set to Maharashtra Public Service Commission), `329_…sql` (comment); `workbench/sql/REG-FIX-1_verify.sql`; `workbench/cycles/CYC-DATA-4_report.md` (no cycle: notice not reached); `app/backend/tests/test_reg_fix_1_migration.py`; `docs/audits/COV-WAVES-1-sources.md` |
| `uttar-pradesh-uppsc-pcs` | `docs/audits/COV-WAVES-1-sources.md` (year-less placeholder cycle `857761f3`, no coverage) |
| `rajasthan-rpsc-rajasthan-administrative-service-ras` | `docs/audits/COV-WAVES-1-sources.md` (placeholder cycle `7cab71a9`) |
| `madhya-pradesh-mppsc-state-service-exam` | `docs/audits/COV-WAVES-1-sources.md` (placeholder cycle `5bc83da8`) |

### Retire rows

| Slug | Files |
|---|---|
| `gujarat-gas-gcs-class-i-ii-combined-competitive-exam` | none |
| `gujarat-class-iii-deputy-section-officer-mamlatdar-officer-exams` | none |
| `maharashtra-maharashtra-civil-services-gazetted-combined-preliminary-examination` | none |
| `maharashtra-state-services-main-examination` | `docs/audits/COV-WAVES-1-sources.md` (named as the duplicate) |
| `uttar-pradesh-combined-state-upper-subordinate-services-pcs` | same |
| `rajasthan-ras-rts-combined-competitive-exam` | same |
| `madhya-pradesh-state-service-examination` | same |

No exam id of any of these rows is recorded in the repo.

### S1, the RRB rows

| Slug | Files |
|---|---|
| `national-rrb-je-alp-technician` | Cycles: `workbench/cycles/CYC-DATA-1_cycles.csv` (RRB ALP 2024 / 2025 / 2026, RRB JE 2024 / 2026, RRB Technician 2025 / 2026), `CYC-CHK-1_commit.csv`, `existing_cycles.csv` (placeholder `191fb07b`), `CYC-DATA-2_phases.csv`, `CYC-DATA-2_held_new_phase_names.csv`, and the CYC-DATA-1 / -2 / -4 / -5 reports. Phase templates: `app/supabase/migrations/317_phase_fix_1_phase_templates.sql`, `workbench/sql/PHASE-FIX-1_verify.sql`. Org: `312_…sql`, `REG-FIX-1_verify.sql`. Also `workbench/eligibility/waves/wave2.csv` (row 10, RRB JE 2026), `329_…sql`, `358_…sql`, `REG-ADD-2_verify.sql`, three migration tests, `docs/audits/COV-WAVES-1-sources.md` |
| `national-rrb-junior-engineer-je`, `national-rrb-assistant-loco-pilot-alp`, `national-rrb-technician` | Each: `358_…sql`; `workbench/eligibility/packs/<slug>/2026.json`, `2026.report.md`; `workbench/eligibility/sources/<slug>/2026.manifest.json`; `wave5.csv`; `CYC-DATA-5_cycles.csv`, `CYC-DATA-5_report.md`; `REG-ADD-2_verify.sql`; `test_reg_add_2_migration.py`; `_golden_packs/rrb_je_2026.py` / `rrb_alp_2026.py` / `rrb_technician_2026.py` |

## Production references: the census

`workbench/sql/REG-DEDUP-1_census.sql`, read-only (one `READ ONLY` transaction, ends in
`ROLLBACK`).

| Query | Shows | Expected |
|---|---|---|
| 0 | The 17 registry rows: id, name, active, lane, conducting body | Before 364: all present and active |
| 1 | Other look-alike pairs | 0 rows |
| 2 | Rows per slug in every table with an FK onto `public.exams` (read from the catalog) | — |
| 3 | References with no FK: `user_exam_goals`, `profiles.target_exam`, `aspirant_preferences.target_exams`, the `exam_slug` text columns | — |
| 4 | One row per slug: user targets, study plans, mock tests, PYQ papers and questions, topics covered, phases, cycles, eligibility rules, pack imports, competition metrics | — |
| 5 | The decision 364 reaches for each pair | `retire` × 7 |

## Recommendation

Rule: keep the row with more production references. User data outranks registry content,
because a pack or a cycle can be re-keyed or re-imported and a user's target or plan cannot.

| # | Keep | Why (from the repo) |
|---|---|---|
| P1, P2 | The 358 slugs | Two eligibility packs, their sources, the wave-5 cycles and seven test files are keyed on them. The seeded rows have no file in the repo. Other seeded state rows that COV-WAVES-1 inspected held only a year-less placeholder cycle |
| P3a, P3b | `maharashtra-mpsc-rajyaseva-maharashtra-civil-services` | The only one of the three with its conducting body set (312) and the one every later wave refers to. The other two are named after a stage |
| P4, P5, P6 | The body-named slug (`…-uppsc-pcs`, `…-rpsc-…-ras`, `…-mppsc-…`) | The row COV-WAVES-1 treated as the registry row; the slug names the body, as every later slug does. Both rows of each pair held only a placeholder cycle on 2026-12-14 |
| S1 | The three split rows | Separate notifications; not retired yet (above) |

What the repo cannot show is whether an aspirant targets a seeded row. Rows seeded months ago
may; rows created by 358 in December cannot have many. **So the migration does not trust this
table.** Before writing, it counts both rows of each pair on the database it runs on and
skips the pair when the retire row holds more user data, or equal user data and more
registry content. Census Query 5 shows the same decision in advance.

## Migration 364

For each pair, in one transaction:

| Condition on this database | Result |
|---|---|
| Either row absent (every pair on a fresh CI / local database) | skipped |
| Retire row already inactive | no-op |
| Keep row not active | skipped, WARNING |
| Both rows have a conducting body and they differ | skipped, WARNING |
| Retire row holds more user data, or equal user data and more content | skipped, WARNING |
| Otherwise | retire row `is_active = false`, one `admin_audit_logs` row (`registry.reg_dedup_1.exam_retire`, notes `REG-DEDUP-1`, both counts recorded) |

A self-check fails the transaction if any exam's slug, name, lane or conducting body changed,
if any other exam's `is_active` changed, or if a row was added or removed.

Numbered 364: 359-362 are on `main` and PACK-SEL-1 takes 363, so apply 363 first. `schema_migrations` on production was not
read; confirm before apply.

### Operator steps

1. Run the census. Query 0: all rows present and active. Query 1: no rows. Query 5: read the
   decision column.
2. Apply 364. Read the NOTICE / WARNING lines; they repeat Query 5.
3. Re-run Query 0 (retire rows inactive, keep rows active, lanes unchanged) and Query 5
   (`no-op: already retired`).
4. Record the three outputs as evidence on gate `reg-dedup-1-duplicate-exam-identities`.

Undo for one pair: set `is_active = true` on the retired row in the admin console. Nothing
else was changed.

### After 364: what a retired row still holds

364 moves nothing. Whatever Queries 2–4 show on a retired row stays on it and is hidden from
aspirants with the exam. An aspirant whose target or plan points at a retired row keeps that
row until the follow-up moves them. If Query 4 shows user targets or study plans on a retire
row and Query 5 still says `retire` (the keep row has more), move those users before or right
after applying.

### When a pair is skipped

The recommendation is wrong for production on that pair. Two ways forward, both follow-ups:

- **Move first.** Re-point the retire row's user data and content to the keep row, then apply
  a one-pair migration.
- **Flip the pair.** Keep the old slug and retire the new one. Then these files are re-keyed
  to the old slug (folder renames plus the `exam_slug` inside each file). Not done here.

| Flipped pair | Files to re-key |
|---|---|
| P1 → `gujarat-gas-gcs-class-i-ii-combined-competitive-exam` | `workbench/eligibility/packs/gujarat-gpsc-class-1-2/2026.json`; `workbench/eligibility/packs/gujarat-gpsc-class-1-2/2026.report.md`; `workbench/eligibility/sources/gujarat-gpsc-class-1-2/` (`2026.manifest.json`, `2026.server.txt`, `2026.txt`); `workbench/eligibility/waves/wave5.csv` (1 row); `workbench/cycles/CYC-DATA-5_cycles.csv` (3 rows); `app/backend/tests/exam_eligibility/_golden_packs/gpsc_class_1_2_2026.py`; `app/backend/tests/exam_eligibility/test_elig_profile_matrix.py` (1 line) |
| P2 → `gujarat-class-iii-deputy-section-officer-mamlatdar-officer-exams` | `workbench/eligibility/packs/gujarat-gpsc-dyso-deputy-mamlatdar/2025.json`; `…/2025.report.md`; `workbench/eligibility/sources/gujarat-gpsc-dyso-deputy-mamlatdar/` (`2025.manifest.json`, `2025.server.txt`, `2025.txt`); `wave5.csv` (1 row); `CYC-DATA-5_cycles.csv` (2 rows); `_golden_packs/gpsc_dyso_2025.py`; `test_elig_profile_matrix.py` (1 line) |
| P3–P6 | None. No pack, source, wave or cycle file names either slug of these pairs |

Not re-keyed in either case: migration 358 and `test_reg_add_2_migration.py` (landed
history), `REG-ADD-2_verify.sql`, `CYC-DATA-5_report.md`. If the wave-5 cycles and packs were
already imported on production under the 358 slug, they are rows on the 358 exam and count
as its content in the census; a flip then also needs those rows moved.

When the RRB follow-up runs, the files to re-key from `national-rrb-je-alp-technician` are
`workbench/eligibility/waves/wave2.csv` row 10 (RRB JE 2026 → `national-rrb-junior-engineer-je`)
and nothing else; its cycles are production rows, re-pointed by exam id.

## Checks run

- 364 applied twice on a scratch PostgreSQL 16 with a minimal copy of the tables it reads
  (`exams`, `organizations`, `exam_cycles`, `exam_phases`, `study_plans`, `user_exam_goals`,
  `profiles`, `admin_audit_logs`): a database with none of the slugs (no change), and a
  seeded one covering every branch (retire, already retired, keep row inactive, different
  bodies, more user data, row absent). Second apply: exam state identical, no new audit
  rows. The full migration history was not replayed; there is no harness for it.
- The census ran on the same scratch database; Query 5 matched the migration's decisions.
- `pytest app/backend/tests/test_reg_dedup_1_migration.py` and the other REG migration suites.
