# Runbook: PACK-SEL-1 — elective and qualifying sections; SSC JE load

## Why

SSC JE has three General Engineering branch sections (Civil, Electrical, Mechanical) and a candidate sits one. As
three plain sections a full mock would have served all three, so both JE packs were held (COV-WAVES-1 D2).
PACK-SEL-1 lets a pack section say `selection_kind`:

| kind | meaning | in mocks |
|---|---|---|
| `compulsory` (default) | every candidate sits it | as before |
| `elective` (+ `elective_group`) | the candidate sits one section of the group | full, short and adaptive mocks hold exactly one section of the group, picked at mock start |
| `qualifying` | sat by all, pass/fail only | in full and short (and adaptive, which fills the short shell); scored and shown apart, not in the total |

Migration 359 widens the existing `exam_phase_sections.selection_kind` check (migration 287) to the three kinds and
makes `commit_pattern_pack` write `selection_kind` / `elective_group`. No column is added. A pack section that does
not name `selection_kind` leaves the live values as they are.

Order matters: **migration → merge → deploy → packs → coverage**. The backend this PR ships sends the two fields in
the commit plan; the pre-359 function would drop them silently, so the migration goes first.

## 1. Migration 359 (before merge)

Apply `app/supabase/migrations/359_pack_sel_1_selection_kind.sql` in the Supabase SQL editor (one transaction,
re-runnable). Then, read-only:

```sql
select conname, pg_get_constraintdef(oid)
from pg_constraint
where conrelid = 'public.exam_phase_sections'::regclass
  and conname in ('exam_phase_sections_selection_kind_check', 'exam_phase_sections_elective_group_check');
```

Expect the kind check to list `compulsory`, `elective`, `qualifying`, and the group check to read
`selection_kind <> 'elective' OR elective_group IS NOT NULL`.

```sql
select selection_kind, count(*) from public.exam_phase_sections group by 1 order by 1;
```

Expect the same counts as before the migration (it rewrites no row).

```sql
select position('elective_choice' in pg_get_functiondef('public.commit_pattern_pack(text,text,text,text)'::regprocedure)) > 0 as is_359;
```

Expect `true`.

## 2. Merge, then Render deploy

Merge the PR after step 1. Wait for the Render backend deploy and the frontend deploy to finish.

```powershell
. D:\GovtExamAgent\Set-CcpToken.ps1; Set-CcpToken
Invoke-RestMethod "$env:CCP_API_BASE/api/health"
```

## 3. Both JE packs: stage → status → commit → review

Paper I first, then Paper II. Both stage against the same notice PDF (`ssc-je-2026.pdf`, sha256 `3efcdd94…0156d`).

```powershell
$env:PATTERN_PACK_ADMIN_TOKEN = $env:CCP_ADMIN_JWT
$env:PATTERN_PACK_API_URL     = $env:CCP_API_BASE
.\scripts\pattern_pack.ps1 stage  -Pack workbench\pattern\packs\national-ssc-junior-engineer-je\2026-paper-i.json -Pdf D:\GovtExamAgent\Resources\Notifications\ssc-je-2026.pdf
.\scripts\pattern_pack.ps1 status -ImportId <id>
.\scripts\pattern_pack.ps1 commit -ImportId <id>
.\scripts\pattern_pack.ps1 review -ImportId <id> -Reason 'PACK-SEL-1: checked against the notification'
```

Repeat with `2026-paper-ii.json`.

Read `status` before `commit`. Expected plan:

| pack | sections |
|---|---|
| Paper I (`paper-i`, 120 min, 0.25 penalty) | General Intelligence and Reasoning 50 Q; General Awareness 50 Q; Part-A General Engineering (Civil & Structural) 100 Q `<elective, group branch>`; Part-B … (Electrical) 100 Q `<elective, group branch>`; Part-C … (Mechanical) 100 Q `<elective, group branch>` |
| Paper II (`paper-ii`, 120 min, 1 mark penalty) | the three General Engineering sections, 100 Q / 300 marks each, all `<elective, group branch>` |

- The three branch lines must each show `<elective, group branch>`. If they do not, the deployed backend is not
  this PR's: STOP.
- Expect only `[insert]` lines. Any `blocking` entry or any delete: STOP.
- The phase totals count the branch group once (Paper I 200 Q / 200 marks, Paper II 100 Q / 300 marks).

Read-only check after both reviews:

```sql
select p.phase_slug, s.sort_order, s.section_label, s.selection_kind, s.elective_group,
       s.metadata->>'elective_choice' as elective_choice
from public.exam_phase_sections s
join public.exam_phases p on p.id = s.exam_phase_id
join public.exams e on e.id = p.exam_id
where e.slug = 'national-ssc-junior-engineer-je'
order by 1, 2;
```

Expect 8 rows: 2 `compulsory` (Paper I), 6 `elective` / `branch` / `per_mock`.

## 4. Coverage (COV-SSC-JE-1): dry run, then live

Same script and steps as `docs/runbooks/cov-waves-1.md` steps 2–6, with the JE data file.

```powershell
python scripts\cov_ssc_1.py --data workbench\catalogs\cov_ssc_je_1_topics.json --out-dir cov_ssc_je_1_out
```

Review `cov_ssc_je_1_out\plan.txt`. Expected, **84 rows to create**:

| phase · section | rows |
|---|---|
| Paper I · General Intelligence and Reasoning | 7 |
| Paper I · General Awareness | 7 |
| Paper I · Part-A (Civil & Structural) | 13 |
| Paper I · Part-B (Electrical) | 11 |
| Paper I · Part-C (Mechanical) | 11 |
| Paper II · Part-A (Civil & Structural) | 13 |
| Paper II · Part-B (Electrical) | 11 |
| Paper II · Part-C (Mechanical) | 11 |

Nothing UNPLACED. Any other shape: STOP.

```powershell
python scripts\cov_ssc_1.py --data workbench\catalogs\cov_ssc_je_1_topics.json --out-dir cov_ssc_je_1_out --live --workers 8
```

The closing re-read shows 0 to create and 0 to resume. Then recompute and lock the score snapshots per phase
(Paper I, Paper II), as in `docs/runbooks/cov-ssc-1-ssc-coverage.md` step 5. Never exam-wide.

```sql
select p.phase_slug, s.section_label, count(*) as locked_rows
from public.exam_topic_coverage c
join public.exam_phases p on p.id = c.exam_phase_id
join public.exam_phase_sections s on s.id = c.section_id
where c.reviewer_status = 'locked' and c.metadata->>'ticket' = 'COV-SSC-JE-1'
group by 1, 2 order by 1, 2;
```

Matches the table above, 84 in all.

## 5. App check (test learner with SSC JE as target exam)

1. **Roadmap.** Topics of all three branches are listed (E6: the roadmap does not narrow to one branch).
2. **Mock launcher** (`/app/study/mock`). With a JE paper selected, a "Your section for this paper" picker lists
   only branches that have enough questions. A branch with no verified questions is absent; if none is ready the
   picker is absent and full / short / adaptive show as not ready.
3. **Start a short mock** on one branch. The attempt holds only that branch's General Engineering section (plus
   Reasoning and General Awareness on Paper I). No question from another branch.
4. **Come back to the launcher.** The picker now defaults to the branch just used.
5. **A non-JE exam** (SSC CGL Tier I): no picker; mock starts and scores as before.

```sql
select id, mode, started_at, template_snapshot->'elective' as elective
from public.mock_attempts
where user_id = '<test learner>' and template_snapshot->>'exam_id' = '<ssc je exam id>'
order by started_at desc limit 5;
```

The newest row's `elective` names the picked section.

There is no qualifying section live after this runbook (no pack names one yet), so the qualifying result view has
no live smoke here; it is covered by tests only.

## Rollback

- Before any JE commit: nothing to undo; 359 is additive (a wider check, a function that writes two more fields
  only when a pack names them).
- After a JE commit: do not hand-edit rows. Re-stage a corrected pack; a section that names
  `"selection_kind": "compulsory"` resets kind and group.

## Evidence

Attach one evidence record to gate `pack-sel-1` in `docs/operator-validation/registry.json`: step 1 query results,
both import ids with their plan sha256, the dry-run plan sha256 and row count, the step 4 verify result, and the
step 5 observations.
