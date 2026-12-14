# Runbook: Wave 1–3 pattern packs (PATTERN-DATA-5)

## Why

A coverage row needs a section on its phase, and sections come from a pattern pack. This batch writes packs for the
Wave 1–3 exams whose official notice is a local PDF (`workbench/eligibility/sources/<slug>/<year>.manifest.json`,
`pdf_sha256`) and whose structure the pack format can state from that text alone. Status per exam and the "PDF
needed" list are in `docs/audits/COV-WAVES-1-sources.md` (COV-WAVES-1 PR).

Owner decisions of 2026-12-14 (D1–D8, recorded in `docs/audits/COV-WAVES-1-sources.md`) changed this batch:
SSC JE and UGC NET are held out of staging (D2, D7); CDS and NDA question counts come from UPSC's own question
papers (D4); CAPF (AC) and IFoS carry the 2026 notice forward to the 2027 cycle (D5); the IBPS PO prelims
quarter penalty is accepted as normalised (D3).

## Packs (17 to stage, every one `lint ok`; the only warnings are `phase_unverified` and, for CAPF and IFoS, `pattern_carried_forward`)

| exam | file | sections | notes |
|---|---|---|---|
| SBI PO 2026 | `sbi-po/2026-mains.json` | RCA, DA&I, GA/Economy/Banking, English, Descriptive | phase questions and time null ("3 hours 30 minutes" is not machine-readable) |
| IBPS PO 2026 | `ibps-po/2026-{prelims,mains}.json` | 3 / 5 (incl. descriptive) | Prelims QA 35 Q / 30 marks and RA 35 Q / 40 marks: the 1/4 penalty is normalised as uniform marks (accepted, D3: the notice gives no other rule) |
| IBPS Clerk 2026 | `national-ibps-clerk/2026-{prelims,mains}.json` | 3 / 4 | |
| IBPS RRB Officer Scale I 2026 | `national-ibps-rrb-officer-scale-i-ii-iii/2026-{prelims,mains}.json` | 2 / 5 | Mains language test: English (4a) only, Hindi out of scope. `single-exam` (Scale II/III) not packed |
| IBPS RRB Office Assistant 2026 | `national-ibps-rrb-office-assistant/2026-{prelims,mains}.json` | 2 / 5 | same PDF as Scale I |
| SBI Clerk 2026 | `national-sbi-clerk-junior-associate/2026-{prelims,mains}.json` | 3 / 4 | phases created first (OPS-PHASE-2) |
| RBI Assistant 2025 | `national-rbi-assistant/2025-{prelims,mains}.json` | 3 / 5 | |
| UPSC CDS (I) 2027 | `national-upsc-combined-defence-services-cds/2027-written-exam.json` | 3 | English 120 Q, GK 120 Q, Elementary Mathematics 100 Q (counts: CDS (II) 2026 question papers, `secondary_web` on upsc.gov.in). Marks, time and the 1/3 penalty from the notice. The IMA/INA/AFA scheme; OTA candidates sit English and GK only. Elementary Mathematics: quantitative-aptitude + statistics (D6) |
| UPSC NDA & NA (I) 2027 | `national-upsc-national-defence-academy-naval-academy-nda-na/2027-written-exam.json` | 2 | Mathematics 120 Q / 300; General Ability Test 150 Q / 600 as **one** section (one booklet: Part A English items 1–50, Part B GK items 51–150; the notice states only the part marks), general-knowledge primary + english-language secondary. Counts from the NDA & NA (II) 2026 papers. Time null: "2½ Hours" is not machine-readable. Mathematics names `mathematics-senior-secondary` by slug: run CAT-WAVES-1 first |
| UPSC CAPF (AC) 2027 | `national-upsc-capf-assistant-commandant/2027-written.json` | 2 | **Pattern from the 2026 notice** (`cycle.pattern_from_year: 2026`, D5). Paper I objective 125 Q / 250 / 2 h (count and time from the 2026 Paper I question paper); Paper II descriptive / 200, english-language primary + upsc-cse-prelims-gs. Re-check when the 2027 notice lands |
| UPSC IFoS 2027 | `national-upsc-indian-forest-service/2027-cse-prelims.json` | 2 | **Pattern from the 2026 notice** (D5). Prelims through CSE prelims: GS I 100 Q / 200 / 2 h and CSAT 80 Q / 200 / 2 h (counts from the CSE prelims 2026 papers). Mains (optionals) out of scope (L5). Re-check when the 2027 notice lands |

### Held (`workbench/pattern/held/`, not staged)

| exam | file | held until |
|---|---|---|
| SSC JE 2026 | `national-ssc-junior-engineer-je/2026-{paper-i,paper-ii}.json` | PACK-SEL-1 (D2): the Civil, Electrical and Mechanical branches are three plain sections, so a full mock would serve all three together. PACK-SEL-1 adds section `selection_kind` (elective / qualifying) to the format, and also covers the CGL Tier II Statistics / Paper-III gap. JE coverage loads after |
| UGC NET 2026 (II) | `national-ugc-net/2026-cbt.json` | `teaching-research-aptitude` exists (D7): it needs the UGC Paper-I syllabus PDF |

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
| CTET | the notice in the repo is for 2026 (I); the current cycle is 2026 (II) |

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
1. CAT-WAVES-1 live (for NDA Mathematics: `mathematics-senior-secondary`).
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
- **Carried-forward packs (CAPF, IFoS).** Stage with the **2026** notice PDF. The import lands on the 2027 cycle,
  the lint report warns `pattern_carried_forward`, and the stored document and the import report carry
  `pattern_note: "pattern from 2026 notice"`. When the 2027 notice lands: add its source, re-author the pack against
  it without `pattern_from_year`, and stage again.
- **`secondary_web` values (CDS, NDA, CAPF, IFoS).** The question counts (and CAPF Paper I's time) come from UPSC's
  question papers. `review` needs `-ConfirmSecondary`, as for UPSC CSE prelims.

## Lint locally

```powershell
cd app\backend
python -m app.exam_intelligence.pattern_packs.lint ..\..\workbench\pattern\packs\<slug>\<file>.json --repo-root ..\..
```
