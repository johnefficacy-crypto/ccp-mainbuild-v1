# INV-COV-WAVE1-01 — sources the operator must place

Place each document in `D:\GovtExamAgent\Resources\Notifications`. Use a file name of the form
`<exam-slug>_<year>_<kind>.pdf`, so the PATTERN-DATA-1 / ELIG source tooling can pick it up and write
`workbench/eligibility/sources/<slug>/<year>.{txt,server.txt,manifest.json}`.

Each row unblocks a BLOCKED-SOURCE item in `docs/audits/INV-COV-WAVE1-01.md`.

- "URL" is given only where the repo already records it (an existing manifest) or the host is the official one.
- Where the exact URL is not known, the row says so. Nothing here was fetched: the session network refused the
  official RRB hosts and the non-official mirrors on 2026-12-12.
- CEN numbers marked *(verify)* are from general knowledge, not from a repo source. Confirm them against the RRB site
  before placing the file.

## Priority 1: blocks a whole family

| # | Exam (slug) | Year | Document | Official source | Unblocks |
|---|---|---|---|---|---|
| 1 | RRB NTPC, graduate posts (`rrb-ntpc`) | latest (2025 cycle, else CEN 05/2024 *(verify)*) | Centralised Employment Notice, full PDF with the "Scheme of Examination" and syllabus annexure | `https://www.rrbcdg.gov.in/` → CEN list. Exact PDF URL unknown. | Q1 pattern, Q2 mapping, Railways batch |
| 2 | RRB NTPC, undergraduate posts (`rrb-ntpc`) | latest (else CEN 06/2024 *(verify)*) | CEN PDF, as above | `https://www.rrbcdg.gov.in/`. URL unknown. | The same (the UG and graduate CBT patterns differ; the exam row is shared) |
| 3 | RRB Group D / Level 1 (`national-rrb-group-d-level-1`) | latest (else CEN 08/2024 *(verify)*) | CEN PDF with CBT scheme (Maths, GI&R, General Science, GA) and syllabus | `https://www.rrbcdg.gov.in/` or `https://rrbapply.gov.in/`. URL unknown. | Q1, Q2, the General Science NEW-CONTENT outline |

The acceptable fallback (decision 2026-12-08) is one authoritative non-official exam-pattern page per exam, saved as
PDF or HTML with its URL and retrieval date. Example publishers: Testbook, Adda247, Careerpower. Record each fact's
source per the PATTERN-DATA-3 `secondary_web` evidence rules (`workbench/pattern/README.md`).

## Priority 2: banking syllabus (Q2 mapping is provisional until these land)

None of the notifications below contains syllabus lines. Each defers to a handout or booklet that is published with
the call letter. Exact URLs are not in the repo.

| # | Exam (slug) | Year | Document | Where | Notification already in repo |
|---|---|---|---|---|---|
| 4 | IBPS PO (`ibps-po`) | CRP PO/MT-XVI (2026) | Information Handout, Prelims **and** Mains | ibps.in, with the call letter (notification L723-725) | https://www.ibps.in/wp-content/uploads/Detailed-Notification_CRP-PO-XVI_Final_V1_30.06.2026.pdf |
| 5 | IBPS Clerk (`national-ibps-clerk`) | CRP CSA-XVI (2026) | Information Handout, Prelims and Mains | ibps.in (notification L822-825) | https://www.ibps.in/wp-content/uploads/Notification_CRP_CSA_XVI-Final.pdf |
| 6 | IBPS RRB Officer Scale I + Office Assistant (`national-ibps-rrb-officer-scale-i-ii-iii`, `national-ibps-rrb-office-assistant`) | CRP RRBs-XV (2026) | Information Handouts, Officer Scale I and Office Assistant, Prelims and Mains | ibps.in (notification L1078-1080) | https://www.ibps.in/wp-content/uploads/CRP-RRBs-XV-notification_Revised.pdf |
| 7 | SBI PO (`sbi-po`) | CRPD/PO/2026-27/09 | Information Handout. It must also state the **Prelims per-section marks** (blank in the advertisement, L314-321). | sbi.bank.in careers, with the call letter | https://sbi.bank.in/csfile/18062026_1_Detailed_Adv.2026.pdf |
| 8 | SBI Clerk / Junior Associate (`national-sbi-clerk-junior-associate`) | CRPD/CR/2026-27/17 | "Acquaint Yourself" booklet (advertisement L335-337) | sbi.bank.in careers | https://sbi.bank.in/webfiles/uploads/files_2627/08/JA_2026_Detailed_Advt_Eng.pdf |
| 9 | RBI Assistant (`national-rbi-assistant`) | Panel year 2025 | Information Handout, Prelims and Mains | rbi.org.in → Opportunities, with the call letter | https://rbidocs.rbi.org.in/rdocs/Content/PDFs/DAASSISTANT2025CCB4E54CEB5542D9987FE6D1EA51D143.PDF |

If a handout states only section names, which is common for banking, the operator may instead lock the Q2 provisional
mapping by decision. That is the operator's decision to take. Record it, and these rows close.

## Priority 3: core fixes

| # | Exam (slug) | Year | Document | Where | Unblocks |
|---|---|---|---|---|---|
| 10 | RBI Grade B, DR General (`rbi-grade-b`) | 2026 | Phase I Information Handout: per-section questions, marks, time and any negative marking (the notification defers them, L1873) | rbi.org.in, with the Phase I call letter. Notification in repo: https://rbidocs.rbi.org.in/rdocs/Content/PDFs/DEPR29042026BE94DEA85E3C4753A82B191EB6A795ED.PDF | RBI Grade B Phase I pack; Phase I `section_id` for the GK / QRE parents |

## Not needed

These Wave 1 exams already have complete official pattern **and** syllabus text in the repo:
- SSC CGL 2026
- SSC CHSL 2026
- SSC MTS & Havaldar 2025
- SSC GD 2026
- SSC CPO 2026
- NABARD Grade A 2025 (Phase II syllabus; Phase I has no syllabus by design)
- RBI Grade B 2026 Phase II
