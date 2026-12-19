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

## Packs (19 to stage, every one `lint ok`; the only warnings are `phase_unverified` and, for CAPF and IFoS, `pattern_carried_forward`)

| exam | file | sections | notes |
|---|---|---|---|
| SBI PO 2026 | `sbi-po/2026-mains.json` | RCA, DA&I, GA/Economy/Banking, English, Descriptive | phase questions and time null ("3 hours 30 minutes" is not machine-readable) |
| SBI PO 2026 | `sbi-po/2026-prelims.json` | 3 | English 40 Q, QA 30 Q, Reasoning 30 Q, 20 min each, 1 hour, 1/4 penalty (notice p.7). **Section marks 40/30/30 are an owner decision (D9, 2026-12-14): 1 mark per question.** The notice gives only "Total Maximum Marks 100", so each marks entry quotes its section row (the count), and the sections add up to the stated 100 |
| IBPS PO 2026 | `ibps-po/2026-{prelims,mains}.json` | 3 / 5 (incl. descriptive) | Prelims QA 35 Q / 30 marks and RA 35 Q / 40 marks: the 1/4 penalty is normalised as uniform marks (accepted, D3: the notice gives no other rule) |
| IBPS Clerk 2026 | `national-ibps-clerk/2026-{prelims,mains}.json` | 3 / 4 | |
| IBPS RRB Officer Scale I 2026 | `national-ibps-rrb-officer-scale-i-ii-iii/2026-{prelims,mains}.json` | 2 / 5 | Mains language test: English (4a) only, Hindi out of scope. `single-exam` (Scale II/III) not packed |
| IBPS RRB Office Assistant 2026 | `national-ibps-rrb-office-assistant/2026-{prelims,mains}.json` | 2 / 5 | same PDF as Scale I |
| SBI Clerk 2026 | `national-sbi-clerk-junior-associate/2026-{prelims,mains}.json` | 3 / 4 | phases created first (OPS-PHASE-2) |
| RBI Assistant 2025 | `national-rbi-assistant/2025-{prelims,mains}.json` | 3 / 5 | |
| UPSC CDS (I) 2027 | `national-upsc-combined-defence-services-cds/2027-written-exam.json` | 3 | English 120 Q, GK 120 Q, Elementary Mathematics 100 Q (counts: CDS (II) 2026 question papers, `official_document` evidence: upsc.gov.in url, sha256, page). Marks, time and the 1/3 penalty from the notice. The IMA/INA/AFA scheme; OTA candidates sit English and GK only. Elementary Mathematics: quantitative-aptitude + statistics (D6) |
| UPSC NDA & NA (I) 2027 | `national-upsc-national-defence-academy-naval-academy-nda-na/2027-written-exam.json` | 3 | Papers: Mathematics and General Ability Test, 150 min each ("2½ Hours", notice p.20; the linter reads vulgar fractions, FIX1 F2). Sections: Mathematics 120 Q / 300; **Part A — English** 50 Q / 200 (english-language); **Part B — General Knowledge** 100 Q / 400 (general-knowledge) (FIX1 F1). Marks from the notice scheme (p.20, p.22). Counts from the NDA & NA (II) 2026 papers as `official_document`: Mathematics "contains 120 items"; Part A items 1–50 and Part B items 51–150 by `item_range` (GAT p.7 and p.9). 1/3 penalty from the notice (p.26). Mathematics names `mathematics-senior-secondary` by slug: run CAT-WAVES-1 first |
| UPSC CAPF (AC) 2027 | `national-upsc-capf-assistant-commandant/2027-written.json` | 2 | **Pattern from the 2026 notice** (`cycle.pattern_from_year: 2026`, D5). Paper I objective 125 Q / 250 / 2 h (count and time from the 2026 Paper I question paper, `official_document`); Paper II descriptive / 200, english-language primary + upsc-cse-prelims-gs. Re-check when the 2027 notice lands |
| UPSC IFoS 2027 | `national-upsc-indian-forest-service/2027-cse-prelims.json` | 2 | **Pattern from the 2026 notice** (D5). Prelims through CSE prelims: GS I 100 Q / 200 / 2 h and CSAT 80 Q / 200 / 2 h (counts from the CSE prelims 2026 papers, `official_document`). Mains (optionals) out of scope (L5). Re-check when the 2027 notice lands |
| UGC NET 2026 (II) | `national-ugc-net/2026-cbt.json` | 1 | Paper I: General Paper on Teaching and Research Aptitude, 50 Q / 100. D7 hold lifted (FIX1 F5): `teaching-research-aptitude` is named by slug and defined in CAT-WAVES-1 from the official UGC Paper-I syllabus. Run CAT-WAVES-1 first |

### Held (`workbench/pattern/held/`, not staged)

| exam | file | held until |
|---|---|---|
| SSC JE 2026 | `national-ssc-junior-engineer-je/2026-{paper-i,paper-ii}.json` | PACK-SEL-1 (D2): the Civil, Electrical and Mechanical branches are three plain sections, so a full mock would serve all three together. PACK-SEL-1 adds section `selection_kind` (elective / qualifying) to the format, and also covers the CGL Tier II Statistics / Paper-III gap. JE coverage loads after |

### Section-to-subject convention

| section | primary subject | secondary subjects |
|---|---|---|
| GA / Financial Awareness | general-knowledge | banking, financial-awareness |
| Reasoning & Computer Aptitude | general-intelligence-reasoning | computer-knowledge |
| Descriptive | english-language (descriptive section) | — |

### Not written

| exam | missing from the notice |
|---|---|
| RBI Grade B Phase I and II | negative marking; Phase I per-test counts |
| CTET 2026 (II) | nothing missing: the bulletin is staged as `workbench/eligibility/sources/national-ctet-central-teacher-eligibility-test/2026-ii.*` (FIX1 F5; manifest `cycle_name` CTET 2026 (II)). Not written because Paper II's "Mathematics and Science 60 OR Social Studies 60" and the Language I/II choice are electives (PACK-SEL-1, as SSC JE under D2), and there are no live science, social-science or non-English language subjects. The pattern (server text p.9–10) is two papers × 150 one-mark MCQs, 2½ hours each, no negative marking |

The drafts are not in the repo.

## Phase check for the UPSC 2027 packs (FIX1 F4)

Read-only, live registry, 2026-12-14 (no repo seed holds these phases; `workbench/eligibility/waves/wave2.csv` and
`workbench/sql/REG-ADD-1_verify.sql` hold cycles only):

| pack | target cycle | phases on it | needed | to add |
|---|---|---|---|---|
| CDS (I) 2027 | `UPSC CDS 2027 (I)` `486c04fc`, open | 1 `written-exam` | `written-exam` | none |
| NDA & NA (I) 2027 | `UPSC NDA & NA 2027 (I)` `1a0e5abf`, open | 1 `written-exam` | `written-exam` | none |
| CAPF (AC) 2027 | `UPSC CAPF AC 2027` `107db569`, expected | 1 `written` | `written` | none |
| IFoS 2027 | `UPSC IFoS 2027` `39421a8c`, expected | 1 `cse-prelims`, 2 `mains` | `cse-prelims` | none |

So `ops_phase_2.json` gains nothing for them. Before staging, re-run the check:

```sql
select e.slug, c.cycle_name, p.phase_order, p.phase_slug
from public.exams e join public.exam_cycles c on c.exam_id = e.id
left join public.exam_phases p on p.exam_cycle_id = c.id
where c.id in ('486c04fc-c870-48ba-b906-361e9e80cca1', '1a0e5abf-25ce-4ec6-bf03-af75905d9138',
               '107db569-8bd0-4fcc-b891-4f0bfbacde28', '39421a8c-6543-46ea-91bd-79e92e0ed1ca')
order by 1, 3;
```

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
- **`official_document` values (CDS, NDA, CAPF, IFoS).** The question counts (and CAPF Paper I's time) come from
  UPSC's question papers, cited by url, sha256 and page; the stage and check reports list them under
  `OFFICIAL DOCUMENT (not the staged PDF; not machine-verified)`. Open each cited page and check the value, then
  `review` with `-ConfirmSecondary` (the same switch confirms every value not on the staged PDF).
- **Source rule (FIX1 F3, locked).** `secondary_web` never proves a pack field. Only `upsc-cse/2026-prelims` (two
  question counts) predates the rule; its lint warns `secondary_web_pack_field` until it is re-authored.

## Lint locally

```powershell
cd app\backend
python -m app.exam_intelligence.pattern_packs.lint ..\..\workbench\pattern\packs\<slug>\<file>.json --repo-root ..\..
```
