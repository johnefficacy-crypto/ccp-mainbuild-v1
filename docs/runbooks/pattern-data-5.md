# Runbook: Wave 1–3 pattern packs (PATTERN-DATA-5)

## Why

A coverage row needs a section on its phase, and sections come from a pattern pack. This batch writes packs for the
Wave 1–3 exams whose official notice is a local PDF (`workbench/eligibility/sources/<slug>/<year>.manifest.json`,
`pdf_sha256`) and whose structure the pack format can state from that text alone. Status per exam and the "PDF
needed" list are in `docs/audits/COV-WAVES-1-sources.md` (COV-WAVES-1 PR).

## Packs (16, every one `lint ok`; the only warning is `phase_unverified`)

| exam | file | sections | notes |
|---|---|---|---|
| SBI PO 2026 | `sbi-po/2026-mains.json` | RCA, DA&I, GA/Economy/Banking, English, Descriptive | phase questions and time null ("3 hours 30 minutes" is not machine-readable) |
| IBPS PO 2026 | `ibps-po/2026-{prelims,mains}.json` | 3 / 5 (incl. descriptive) | Prelims QA 35 Q / 30 marks and RA 35 Q / 40 marks: the 1/4 penalty is normalised as uniform marks |
| IBPS Clerk 2026 | `national-ibps-clerk/2026-{prelims,mains}.json` | 3 / 4 | |
| IBPS RRB Officer Scale I 2026 | `national-ibps-rrb-officer-scale-i-ii-iii/2026-{prelims,mains}.json` | 2 / 5 | Mains language test: English (4a) only, Hindi out of scope. `single-exam` (Scale II/III) not packed |
| IBPS RRB Office Assistant 2026 | `national-ibps-rrb-office-assistant/2026-{prelims,mains}.json` | 2 / 5 | same PDF as Scale I |
| SBI Clerk 2026 | `national-sbi-clerk-junior-associate/2026-{prelims,mains}.json` | 3 / 4 | phases created first (OPS-PHASE-2) |
| RBI Assistant 2025 | `national-rbi-assistant/2025-{prelims,mains}.json` | 3 / 5 | |
| SSC JE 2026 | `national-ssc-junior-engineer-je/2026-{paper-i,paper-ii}.json` | 5 / 3 | Parts A, B and C are three plain sections (no elective flag in the format). Parts D–G are out. Subjects by slug: run CAT-WAVES-1 first |
| UGC NET 2026 (II) | `national-ugc-net/2026-cbt.json` | 1 (Paper I) | Paper II is out of scope. Subject `teaching-research-aptitude` does not exist yet, so **do not stage** until a follow-up CAT creates it (UGC NET is BLOCKED-SOURCE for the syllabus) |

### Section-to-subject convention

| section | primary subject | secondary subjects |
|---|---|---|
| GA / Financial Awareness | general-knowledge | banking, financial-awareness |
| Reasoning & Computer Aptitude | general-intelligence-reasoning | computer-knowledge |
| Descriptive | english-language (descriptive section) | — |

### Not written

| exam | missing from the notice |
|---|---|
| SBI PO prelims | per-section marks |
| RBI Grade B Phase I and II | negative marking; Phase I per-test counts |
| CDS-I 2027, NDA-I 2027 | question counts |
| CTET, CAPF, IFoS | the notice in the repo is not for the current cycle |

The drafts are not in the repo.

## OPS-PHASE-2: phases first

`workbench/phases/ops_phase_2.json` holds two phases for SBI Clerk 2026 (cycle `fa8c053c`, which has none):
`prelims` (order 1, "Preliminary Examination") and `mains` (order 2, "Main Examination"). Status is `expected`, and
`metadata.ticket` is `OPS-PHASE-2`. No cycle is needed.

```powershell
. D:\GovtExamAgent\Set-CcpToken.ps1; Set-CcpToken
$h = @{Authorization = "Bearer $env:CCP_ADMIN_JWT"}
$exam = (Invoke-RestMethod -Headers $h "$env:CCP_API_BASE/api/admin/exam-intelligence-cms/exams?limit=200").items |
  ? slug -eq 'national-sbi-clerk-junior-associate'
$cyc = (Invoke-RestMethod -Headers $h "$env:CCP_API_BASE/api/admin/exam-intelligence-cms/exam-cycles?exam_id=$($exam.id)&year=2026").items
foreach ($p in (Get-Content workbench\phases\ops_phase_2.json | ConvertFrom-Json).phases) {
  $body = @{reason = 'OPS-PHASE-2: phase needed by a PATTERN-DATA-5 pack'; payload = @{
    exam_id = $exam.id; exam_cycle_id = $cyc[0].id; phase_name = $p.phase_name; phase_slug = $p.phase_slug
    phase_order = $p.phase_order; status = $p.status
    metadata = @{ticket = 'OPS-PHASE-2'; schedule_note = $p.schedule_note; source = $p.source}}} | ConvertTo-Json -Depth 5
  Invoke-RestMethod -Method Post -Headers $h -ContentType 'application/json' -Body $body `
    "$env:CCP_API_BASE/api/admin/exam-intelligence-cms/exam-phases"
}
```

Check that `$cyc` holds exactly one row ("SBI Clerk 2026") before the loop.

## Per pack: stage → status → commit → review

Order:
1. CAT-WAVES-1 live (for SSC JE).
2. OPS-PHASE-2 (for SBI Clerk).
3. The packs, in the table order.

```powershell
$env:PATTERN_PACK_ADMIN_TOKEN = $env:CCP_ADMIN_JWT
$env:PATTERN_PACK_API_URL     = $env:CCP_API_BASE
.\scripts\pattern_pack.ps1 stage  -Pack workbench\pattern\packs\<slug>\<file>.json -Pdf D:\GovtExamAgent\Resources\Notifications\<pdf_filename>
.\scripts\pattern_pack.ps1 status -ImportId <id>
.\scripts\pattern_pack.ps1 commit -ImportId <id>
.\scripts\pattern_pack.ps1 review -ImportId <id> -Reason 'PATTERN-DATA-5: checked against the notification'
```

- **`-Pdf`.** The file named by `pdf_filename` in the pack's manifest. Staging refuses unless its sha256 equals the
  pack's `source.pdf_sha256`.
- **Read `status` before `commit`.** Expect only `[insert]` lines: none of these phases has sections today.
  - Any `blocking` entry: STOP.
  - Any delete: STOP.
- **SSC JE.** The plan lists three branch sections per paper. Decide before commit whether to set
  `selection_kind='elective'` on them afterwards (a CMS edit, not part of this pack).

## Lint locally

```powershell
cd app\backend
python -m app.exam_intelligence.pattern_packs.lint ..\..\workbench\pattern\packs\<slug>\<file>.json --repo-root ..\..
```
