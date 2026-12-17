# Runbook: banking exams draw Banking, Financial Awareness and CK questions (SCOPE-BANK-1)

## Why

`app/backend/app/exam_intelligence/authored_scope.py` decides which **authored** bank rows (`source_kind='authored'`,
`exam_id` NULL, no `pyq_question_id`) an exam may draw:

- A topic whose `metadata.exams` is a list serves only exams whose key (`EXAM_TOPIC_KEYS`) is in it.
- A topic with no such list serves an exam only when its subject is in `BODY_AGNOSTIC_SUBJECTS` and one of the exam's
  sections maps that subject (primary or secondary).

Before this ticket, Banking and Financial Awareness topics carried `["ifsca"]` (IFSCA only), and Computer Knowledge
was in neither path (no exam).

| decision | where |
|---|---|
| K1 `computer-knowledge` is body-agnostic | code (this PR) |
| K2 the 7 banking slugs hold topic key `bank` | code (this PR) |
| K3 every active Banking / Financial Awareness topic with `"ifsca"` gains `"bank"` | **this runbook** (`scripts/scope_bank_1.py`, CMS API) |

**Live note (2026-12-17):** no authored Banking, Financial Awareness or CK rows exist yet. The FA rows (92) are
IFSCA past-paper rows and the CK rows (100) NABARD past-paper rows, all exam-scoped. Neither is touched by authored
scope. So the pools in step 7 stay unchanged until authored rows in these subjects are imported; this ticket opens
the path for them.

**K1 also reaches non-banking exams with a CK section:** NABARD Grade A Phase I, SSC CGL Tier II and SSC CHSL Tier II
map computer-knowledge, so future authored CK rows reach them too. No exam without a CK section (UPSC CSE, SSC MTS, …)
is affected: the gate is `agnostic_subject_ids_for_exam` (sections only), and topic practice adds only the QRE + GK
subjects (`configured_agnostic_subjects`).

## Order matters

The code must be live **before** the metadata step. Topics tagged `bank` on a backend that has no `bank` key serve
nobody new (harmless, but the check in step 7 would read nothing).

## Steps (PowerShell)

1. **Merge the PR and let Render deploy** `ccp-api-demo`. Confirm the deploy shows the merge commit.
2. **Wake the backend and load a token** (`exam_intelligence.cms` permission):
   ```powershell
   . D:\GovtExamAgent\Set-CcpToken.ps1; Set-CcpToken
   Invoke-RestMethod "$env:CCP_API_BASE/api/health"
   ```
3. **Dry run** (writes nothing; prints the plan and its sha):
   ```powershell
   python scripts\scope_bank_1.py
   ```
   Expected (live catalogue 2026-12-17):

   | subject | level | to append | already `bank` | no `ifsca` | inactive |
   |---|---|---|---|---|---|
   | banking | topic | 8 | 0 | 0 | 0 |
   | banking | microtopic | 30 | 0 | 0 | 0 |
   | financial-awareness | topic | 5 | 0 | 0 | 0 |
   | financial-awareness | microtopic | 17 | 0 | 0 | 0 |
   | **total** | | **60** | 0 | 0 | 0 |

   STOP and ask on any other shape (a topic with no `ifsca`, an inactive topic, a missing subject).
4. **Live run** with the sha printed by step 3:
   ```powershell
   python scripts\scope_bank_1.py --live --plan-sha <sha>
   ```
   The script refuses if the catalogue changed since the dry run (sha drift): repeat step 3. It ends with a re-read:
   `to append 0`, and exit 0. Exit 4 lists the failures; fix and repeat steps 3–4 (only what is left is planned).
5. **Re-read:** run step 3 again. `to append 0`, `already 'bank' 60`.
6. **Read-only verify (Supabase SQL editor)**, one statement per block. Each returns no rows.

Active topics of the two subjects that carry `ifsca` but still lack `bank`:

```sql
select s.slug, t.id, t.name, t.metadata->'exams' as exams
from public.topics t join public.subjects s on s.id = t.subject_id
where s.slug in ('banking', 'financial-awareness') and t.is_active
  and t.metadata->'exams' ? 'ifsca' and not (t.metadata->'exams' ? 'bank');
```

Any topic of the two subjects that carries `bank` without `ifsca` (lost `ifsca`):

```sql
select s.slug, t.id, t.name, t.metadata->'exams' as exams
from public.topics t join public.subjects s on s.id = t.subject_id
where s.slug in ('banking', 'financial-awareness')
  and t.metadata->'exams' ? 'bank' and not (t.metadata->'exams' ? 'ifsca');
```

Any topic outside the two subjects that gained `bank`:

```sql
select s.slug, t.id, t.name
from public.topics t join public.subjects s on s.id = t.subject_id
where s.slug not in ('banking', 'financial-awareness') and t.metadata->'exams' ? 'bank';
```

7. **Live pools.** The pack-status pool is a snapshot; read the live readiness instead.

Exam and phase ids for the two checks:

```sql
select e.slug, e.id as exam_id, p.id as exam_phase_id, p.phase_name
from public.exams e join public.exam_phases p on p.exam_id = e.id
where e.slug in ('national-sbi-clerk-junior-associate', 'national-ibps-rrb-office-assistant')
  and p.phase_name ilike 'main%';
```

   Then, per row (PowerShell):
   ```powershell
   Invoke-RestMethod -Headers @{Authorization = "Bearer $env:CCP_ADMIN_JWT"} "$env:CCP_API_BASE/api/admin/exam-intelligence/exams/<exam_id>/mock-readiness?exam_phase_id=<exam_phase_id>"
   ```
   Read the section counts for SBI Clerk "General/ Financial Awareness" and IBPS RRB OA "Computer Knowledge".

Authored rows those sections can now draw (counts by subject; 0 until authored banking rows exist):

```sql
select s.slug, q.metadata->>'exam_tier' as tier, count(*)
from public.mock_question_bank q
join public.topics t on t.id = coalesce(q.microtopic_id, q.topic_id)
join public.subjects s on s.id = t.subject_id
where q.source_kind = 'authored' and q.exam_id is null and q.pyq_question_id is null
  and q.reviewer_status in ('verified', 'published') and q.question_type = 'mcq'
  and ((s.slug in ('banking', 'financial-awareness') and t.metadata->'exams' ? 'bank')
       or s.slug = 'computer-knowledge')
group by 1, 2 order by 1, 2;
```

## Rollback

Code: revert the PR. Metadata: harmless without the code (no exam holds `bank`); leave it, or remove `bank` with the
CMS topic PATCH under a new ticket.
