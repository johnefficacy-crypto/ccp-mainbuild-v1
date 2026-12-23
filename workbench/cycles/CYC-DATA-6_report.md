# CYC-DATA-6 / REG-ADD-3 — MPSC cycles

Compiled 2026-12-23. The dates, statuses and source URLs come from the REG-ADD-3 brief. The two notices were **not opened** while preparing this file, so every value must be checked against them before the cycles are verified. No migration: both exams are expected to exist already.

## Cycles (`CYC-DATA-6_cycles.csv`)

Both rows are cycle-only: no phase names, no phase dates. `planner_activation_enabled` is false.

| Exam | Cycle | Status | Notification date | Source |
|---|---|---|---|---|
| `maharashtra-mpsc-rajyaseva-maharashtra-civil-services` | MPSC Rajyaseva 2026 | completed | 2025-12-24 | https://mpsc.gov.in/web/api/v1/downloadFile/english/12414 |
| `maharashtra-maharashtra-non-gazetted-group-b-services` | MPSC Group B 2026 | completed | 2026-04-09 | https://mpsc.gov.in/web/api/v1/downloadFile/english/13068 |

## Held (`CYC-DATA-6_held_phases.csv`)

| Cycle | Phase | Date |
|---|---|---|
| MPSC Rajyaseva 2026 | Prelims | 2026-05-31 |
| MPSC Group B 2026 | Prelims | 2026-06-14 |

**Why held:** neither exam's phase names are recorded in the repo, and the importer rejects a `phase_name` the exam does not have. `Prelims` is a stand-in until Query 3 shows the stored name.

**No mains row:** the Rajyaseva mains is known only as October 2026, without a day. No mains date was given for Group B.

The cycle columns, `source_note` included, are the same in both files, so importing the held file adds the phase and its dates and changes nothing else that was typed on the cycle.

## Official-domain allowlist

| Organization | Domains |
|---|---|
| Maharashtra Public Service Commission / MPSC | mpsc.gov.in, mpsconline.gov.in |

The full name is the exact production name: migration 312 (REG-FIX-1) refuses to run unless organization `be687a2e-0de0-40c3-8554-60f50db56410` carries it. Migration 358 does not mention it.

"MPSC" is also the usual abbreviation of the Manipur, Meghalaya and Mizoram commissions. The entry matches only an organization whose *name* is exactly "MPSC"; do not give another state's commission that name.

## Check before importing

Run each query on its own. All are read-only.

```sql
-- Query 1: both exams exist, are active, and sit on the MPSC organization.
-- Expected: 2 rows, org_name 'Maharashtra Public Service Commission' on both.
SELECT e.slug, e.name, e.is_active, o.name AS org_name
FROM public.exams e
LEFT JOIN public.organizations o ON o.id = e.conducting_organization_id
WHERE e.slug IN ('maharashtra-mpsc-rajyaseva-maharashtra-civil-services',
                 'maharashtra-maharashtra-non-gazetted-group-b-services');
```

```sql
-- Query 2: cycles already stored for the two exams.
SELECT e.slug, c.id, c.cycle_name, c.year, c.status, c.reviewer_status, c.source_url
FROM public.exam_cycles c
JOIN public.exams e ON e.id = c.exam_id
WHERE e.slug IN ('maharashtra-mpsc-rajyaseva-maharashtra-civil-services',
                 'maharashtra-maharashtra-non-gazetted-group-b-services')
ORDER BY e.slug, c.year, c.cycle_name;
```

```sql
-- Query 3: phase names, needed for the held file.
SELECT e.slug, p.phase_name, p.phase_slug, p.exam_cycle_id IS NULL AS is_template
FROM public.exam_phases p
JOIN public.exams e ON e.id = p.exam_id
WHERE e.slug IN ('maharashtra-mpsc-rajyaseva-maharashtra-civil-services',
                 'maharashtra-maharashtra-non-gazetted-group-b-services')
ORDER BY e.slug, p.phase_order, p.phase_name;
```

1. **Group B exam not confirmed.** `maharashtra-maharashtra-non-gazetted-group-b-services` appears nowhere else in the repo, and REG-FIX-1 set the MPSC organization only on the Rajyaseva exam. If Query 1 shows no row, or another organization or none, the importer reports an error on that row, and one bad row stops the whole file. Fix the exam's organization in the CMS, or import the Rajyaseva row alone.
2. **Placeholder cycle.** `docs/audits/COV-WAVES-1-sources.md` lists a year-less placeholder cycle on the Rajyaseva exam (`60e71b10`). The importer matches on exam and cycle name, so "MPSC Rajyaseva 2026" is created beside it.
3. **"completed".** The brief gives a mains in October 2026 for Rajyaseva and only a preliminary date for Group B. If a mains, interview or result is still pending, change the status to `active` in both files first.

## Operator steps

1. Run Queries 1–3 and settle the three points above.
2. Deploy the backend, so the importer has the new allowlist entry.
3. Dry-run, then commit. The dry-run must report 0 row errors and 2 new cycles.

   ```bash
   export CCP_API_BASE=https://<host>
   export CCP_ADMIN_JWT=<admin access token>
   python scripts/cycles_bulk_import.py workbench/cycles/CYC-DATA-6_cycles.csv --reviewer "<your name>"
   python scripts/cycles_bulk_import.py workbench/cycles/CYC-DATA-6_cycles.csv --reviewer "<your name>" --mode commit
   ```

4. For the held file, replace `Prelims` with the stored phase name where it differs. If the exam has no phases, add an exam-level template in the CMS first. Then repeat step 3 with `CYC-DATA-6_held_phases.csv`. Do this before verifying: a phase date is a material edit and sends a verified cycle back to `reviewed`.
5. Open both notices, check every value, then verify. This needs `ELIG_SINGLE_OPERATOR_REVIEW` on, and the file imported last for the cycles:

   ```bash
   python scripts/cycles_bulk_import.py workbench/cycles/CYC-DATA-6_held_phases.csv --reviewer "<your name>" --mode verify-dry-run --single-operator
   python scripts/cycles_bulk_import.py workbench/cycles/CYC-DATA-6_held_phases.csv --reviewer "<your name>" --mode verify --single-operator
   ```

## Validation

- `cycle_bulk_import.parse_csv` + `_parse_row`: 0 errors in both files (2 rows each).
- No (`exam_slug`, `cycle_name`) clash with any other file in `workbench/cycles/`.
- `app/backend/tests/exam_intelligence/test_reg_add_3_mpsc.py` pins the files and the allowlist entry.
- **Not done:** nothing was imported, and the importer's database-side checks run only at the operator's dry-run.
