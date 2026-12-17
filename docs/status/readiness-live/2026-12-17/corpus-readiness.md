# Corpus readiness

- generated-at: 2026-12-17
- mode: live
- source: prod
- script version: 1.0

<details><summary>Exact queries used</summary>

```sql
subjects        select id, name, slug from subjects
exams           select id, slug, name, is_active from exams
topics          select id, subject_id, parent_topic_id, level, is_active from topics
                  where is_active is not false
papers          select id, exam_id, trust_status, source_type, source_url,
                       source_document_id, metadata from pyq_papers
questions       select id, pyq_paper_id, reviewer_status, question_type,
                       metadata from pyq_questions
tags            select question_id, topic_id, tag_role, reviewer_status
                  from pyq_question_topic_tags
                  where tag_role = 'primary' and reviewer_status = 'verified'
projection      select id, pyq_question_id, topic_id, microtopic_id
                  from mock_question_bank
coverage        select exam_id, topic_id, reviewer_status, exam_phase_id
                  from exam_topic_coverage
Every read paginates via app/common/pagination.py — a short page is not the
last page. No statement in this script writes, and none calls a review RPC.
The gate verdict in section 3 is READ from pyq_papers.trust_status (--live) or
supplied per paper by the fixture; it is never computed from the columns above.
```

</details>

**Exclusions, applied in every section below.** Retired buckets (`metadata.retired` truthy) are dropped along with everything hanging off them. Thematic optional rows (`metadata.corpus_half='thematic'`) are counted as questions but never as papers — they carry no paper order. Topics with `is_active = false` are dropped, and never supply a subject to a question. Subjects reach their counts through `topics.subject_id`, never through `metadata.exams`: the shared body-agnostic subjects do not carry that key and any exam filter would empty them.

## 1. Corpus per subject × exam

| subject | exam | micro | macro | tagged | verified | descriptive | projected |
|---|---|---:|---:|---:|---:|---:|---:|
| Agriculture and Rural Development | national-nabard-grade-a | 109 | 10 | 268 | 268 | 0 | 268 |
| Anthropology Paper-1 (Optional) | upsc-cse | 122 | 20 | 905 | 905 | 905 | 0 |
| Anthropology Paper-2 (Optional) | upsc-cse | 64 | 13 | 783 | 783 | 783 | 0 |
| Banking | ibps-po | 30 | 8 | 0 | 0 | 0 | 0 |
| Banking | national-ibps-clerk | 30 | 8 | 0 | 0 | 0 | 0 |
| Banking | national-ibps-rrb-office-assistant | 30 | 8 | 0 | 0 | 0 | 0 |
| Banking | national-ibps-rrb-officer-scale-i-ii-iii | 30 | 8 | 0 | 0 | 0 | 0 |
| Banking | national-rbi-assistant | 30 | 8 | 0 | 0 | 0 | 0 |
| Banking | national-sbi-clerk-junior-associate | 30 | 8 | 0 | 0 | 0 | 0 |
| Banking | sbi-po | 30 | 8 | 0 | 0 | 0 | 0 |
| Commerce & Accountancy | ifsca-grade-a | 62 | 9 | 8 | 8 | 0 | 8 |
| Commerce & Accountancy | pfrda-grade-a | 62 | 9 | 23 | 18 | 0 | 18 |
| Commerce & Accountancy | sebi-grade-a | 62 | 9 | 74 | 69 | 0 | 69 |
| Companies Act 2013 | pfrda-grade-a | 91 | 13 | 19 | 18 | 0 | 18 |
| Companies Act 2013 | sebi-grade-a | 91 | 13 | 65 | 59 | 0 | 59 |
| Computer Knowledge | national-ibps-rrb-office-assistant | 32 | 6 | 0 | 0 | 0 | 0 |
| Computer Knowledge | national-ibps-rrb-officer-scale-i-ii-iii | 32 | 6 | 0 | 0 | 0 | 0 |
| Computer Knowledge | national-nabard-grade-a | 32 | 6 | 100 | 100 | 0 | 100 |
| Computer Knowledge | national-rbi-assistant | 32 | 6 | 0 | 0 | 0 | 0 |
| Computer Knowledge | national-sbi-clerk-junior-associate | 32 | 6 | 0 | 0 | 0 | 0 |
| Computer Knowledge | national-ssc-combined-graduate-level-cgl | 32 | 6 | 0 | 0 | 0 | 0 |
| Computer Knowledge | national-ssc-combined-higher-secondary-level-chsl | 32 | 6 | 0 | 0 | 0 | 0 |
| Computer Knowledge | sbi-po | 32 | 6 | 0 | 0 | 0 | 0 |
| Costing | ifsca-grade-a | 58 | 5 | 12 | 12 | 0 | 12 |
| Costing | pfrda-grade-a | 58 | 5 | 14 | 12 | 0 | 12 |
| Costing | sebi-grade-a | 58 | 5 | 72 | 68 | 0 | 68 |
| Decision Making | national-nabard-grade-a | 16 | 5 | 38 | 38 | 0 | 38 |
| Economic & Social Issues | national-nabard-grade-a | 136 | 9 | 286 | 286 | 0 | 286 |
| Economic & Social Issues | rbi-grade-b | 136 | 9 | 122 | 122 | 27 | 95 |
| Economics | pfrda-grade-a | 74 | 11 | 18 | 15 | 0 | 15 |
| Economics | rbi-grade-b | 74 | 11 | 23 | 23 | 1 | 22 |
| Economics | sebi-grade-a | 74 | 11 | 63 | 59 | 0 | 59 |
| English Language | ibps-po | 109 | 17 | 0 | 0 | 0 | 0 |
| English Language | ifsca-grade-a | 109 | 17 | 34 | 20 | 9 | 20 |
| English Language | national-ibps-clerk | 109 | 17 | 0 | 0 | 0 | 0 |
| English Language | national-ibps-rrb-office-assistant | 109 | 17 | 0 | 0 | 0 | 0 |
| English Language | national-ibps-rrb-officer-scale-i-ii-iii | 109 | 17 | 0 | 0 | 0 | 0 |
| English Language | national-nabard-grade-a | 109 | 17 | 160 | 160 | 0 | 160 |
| English Language | national-rbi-assistant | 109 | 17 | 0 | 0 | 0 | 0 |
| English Language | national-sbi-clerk-junior-associate | 109 | 17 | 0 | 0 | 0 | 0 |
| English Language | national-ssc-combined-graduate-level-cgl | 109 | 17 | 325 | 325 | 0 | 325 |
| English Language | national-ssc-combined-higher-secondary-level-chsl | 109 | 17 | 0 | 0 | 0 | 0 |
| English Language | national-ssc-cpo-delhi-police-capf-sub-inspector | 109 | 17 | 0 | 0 | 0 | 0 |
| English Language | national-ssc-gd-constable | 109 | 17 | 0 | 0 | 0 | 0 |
| English Language | national-ssc-multi-tasking-staff-mts-havaldar | 109 | 17 | 0 | 0 | 0 | 0 |
| English Language | national-upsc-capf-assistant-commandant | 109 | 17 | 0 | 0 | 0 | 0 |
| English Language | national-upsc-combined-defence-services-cds | 109 | 17 | 0 | 0 | 0 | 0 |
| English Language | national-upsc-national-defence-academy-naval-academy-nda-na | 109 | 17 | 0 | 0 | 0 | 0 |
| English Language | pfrda-grade-a | 109 | 17 | 18 | 5 | 9 | 5 |
| English Language | rbi-grade-b | 109 | 17 | 138 | 138 | 0 | 138 |
| English Language | sbi-po | 109 | 17 | 0 | 0 | 0 | 0 |
| English Language | ssc-cgl-legacy-sandbox-do-not-use | 109 | 17 | 0 | 0 | 0 | 0 |
| English Language | upsc-cse | 109 | 17 | 78 | 78 | 0 | 78 |
| Finance | ifsca-grade-a | 112 | 18 | 70 | 67 | 0 | 67 |
| Finance | pfrda-grade-a | 112 | 18 | 23 | 17 | 0 | 17 |
| Finance | rbi-grade-b | 112 | 18 | 105 | 105 | 9 | 96 |
| Finance | sebi-grade-a | 112 | 18 | 101 | 97 | 0 | 97 |
| Financial Awareness | ibps-po | 17 | 5 | 0 | 0 | 0 | 0 |
| Financial Awareness | ifsca-grade-a | 17 | 5 | 93 | 92 | 0 | 92 |
| Financial Awareness | national-ibps-clerk | 17 | 5 | 0 | 0 | 0 | 0 |
| Financial Awareness | national-ibps-rrb-office-assistant | 17 | 5 | 0 | 0 | 0 | 0 |
| Financial Awareness | national-ibps-rrb-officer-scale-i-ii-iii | 17 | 5 | 0 | 0 | 0 | 0 |
| Financial Awareness | national-rbi-assistant | 17 | 5 | 0 | 0 | 0 | 0 |
| Financial Awareness | national-sbi-clerk-junior-associate | 17 | 5 | 0 | 0 | 0 | 0 |
| Financial Awareness | sbi-po | 17 | 5 | 0 | 0 | 0 | 0 |
| Financial Sector Acts | ifsca-grade-a | 105 | 21 | 0 | 0 | 0 | 0 |
| Financial Sector Acts | pfrda-grade-a | 105 | 21 | 0 | 0 | 0 | 0 |
| Financial Sector Acts | sebi-grade-a | 105 | 21 | 0 | 0 | 0 | 0 |
| General Intelligence & Reasoning | ibps-po | 73 | 14 | 0 | 0 | 0 | 0 |
| General Intelligence & Reasoning | ifsca-grade-a | 73 | 14 | 54 | 46 | 0 | 46 |
| General Intelligence & Reasoning | national-ibps-clerk | 73 | 14 | 0 | 0 | 0 | 0 |
| General Intelligence & Reasoning | national-ibps-rrb-office-assistant | 73 | 14 | 0 | 0 | 0 | 0 |
| General Intelligence & Reasoning | national-ibps-rrb-officer-scale-i-ii-iii | 73 | 14 | 0 | 0 | 0 | 0 |
| General Intelligence & Reasoning | national-nabard-grade-a | 73 | 14 | 95 | 95 | 0 | 95 |
| General Intelligence & Reasoning | national-rbi-assistant | 73 | 14 | 0 | 0 | 0 | 0 |
| General Intelligence & Reasoning | national-sbi-clerk-junior-associate | 73 | 14 | 0 | 0 | 0 | 0 |
| General Intelligence & Reasoning | national-ssc-combined-graduate-level-cgl | 73 | 14 | 232 | 232 | 0 | 232 |
| General Intelligence & Reasoning | national-ssc-combined-higher-secondary-level-chsl | 73 | 14 | 0 | 0 | 0 | 0 |
| General Intelligence & Reasoning | national-ssc-cpo-delhi-police-capf-sub-inspector | 73 | 14 | 0 | 0 | 0 | 0 |
| General Intelligence & Reasoning | national-ssc-gd-constable | 73 | 14 | 0 | 0 | 0 | 0 |
| General Intelligence & Reasoning | national-ssc-multi-tasking-staff-mts-havaldar | 73 | 14 | 0 | 0 | 0 | 0 |
| General Intelligence & Reasoning | pfrda-grade-a | 73 | 14 | 13 | 9 | 0 | 9 |
| General Intelligence & Reasoning | rbi-grade-b | 73 | 14 | 285 | 285 | 0 | 285 |
| General Intelligence & Reasoning | sbi-po | 73 | 14 | 0 | 0 | 0 | 0 |
| General Intelligence & Reasoning | ssc-cgl-legacy-sandbox-do-not-use | 73 | 14 | 0 | 0 | 0 | 0 |
| General Intelligence & Reasoning | upsc-cse | 73 | 14 | 67 | 67 | 0 | 67 |
| General Knowledge | ibps-po | 62 | 7 | 0 | 0 | 0 | 0 |
| General Knowledge | national-ibps-clerk | 62 | 7 | 0 | 0 | 0 | 0 |
| General Knowledge | national-ibps-rrb-office-assistant | 62 | 7 | 0 | 0 | 0 | 0 |
| General Knowledge | national-ibps-rrb-officer-scale-i-ii-iii | 62 | 7 | 0 | 0 | 0 | 0 |
| General Knowledge | national-rbi-assistant | 62 | 7 | 0 | 0 | 0 | 0 |
| General Knowledge | national-sbi-clerk-junior-associate | 62 | 7 | 0 | 0 | 0 | 0 |
| General Knowledge | national-ssc-combined-graduate-level-cgl | 62 | 7 | 0 | 0 | 0 | 0 |
| General Knowledge | national-ssc-combined-higher-secondary-level-chsl | 62 | 7 | 0 | 0 | 0 | 0 |
| General Knowledge | national-ssc-cpo-delhi-police-capf-sub-inspector | 62 | 7 | 0 | 0 | 0 | 0 |
| General Knowledge | national-ssc-gd-constable | 62 | 7 | 0 | 0 | 0 | 0 |
| General Knowledge | national-ssc-multi-tasking-staff-mts-havaldar | 62 | 7 | 0 | 0 | 0 | 0 |
| General Knowledge | national-upsc-combined-defence-services-cds | 62 | 7 | 0 | 0 | 0 | 0 |
| General Knowledge | national-upsc-national-defence-academy-naval-academy-nda-na | 62 | 7 | 0 | 0 | 0 | 0 |
| General Knowledge | rbi-grade-b | 62 | 7 | 141 | 141 | 0 | 141 |
| General Knowledge | sbi-po | 62 | 7 | 0 | 0 | 0 | 0 |
| General Studies (Prelims) | national-upsc-capf-assistant-commandant | 246 | 7 | 0 | 0 | 0 | 0 |
| General Studies (Prelims) | national-upsc-indian-forest-service | 246 | 7 | 0 | 0 | 0 | 0 |
| General Studies (Prelims) | upsc-cse | 246 | 7 | 897 | 891 | 0 | 891 |
| General Studies I (Mains) | upsc-cse | 166 | 10 | 269 | 228 | 269 | 0 |
| General Studies II (Mains) | upsc-cse | 84 | 5 | 263 | 216 | 263 | 0 |
| General Studies III (Mains) | upsc-cse | 109 | 7 | 264 | 224 | 264 | 0 |
| General Studies IV — Ethics (Mains) | upsc-cse | 67 | 8 | 234 | 190 | 234 | 0 |
| Geography Paper-1 (Optional) | upsc-cse | 83 | 10 | 428 | 428 | 428 | 0 |
| Geography Paper-2 (Optional) | upsc-cse | 87 | 10 | 437 | 437 | 437 | 0 |
| History Paper-1 (Optional) | upsc-cse | 146 | 24 | 659 | 659 | 659 | 0 |
| History Paper-2 (Optional) | upsc-cse | 117 | 15 | 626 | 626 | 626 | 0 |
| IFSCA & GIFT City | ifsca-grade-a | 14 | 4 | 18 | 14 | 0 | 14 |
| Insurance | ifsca-grade-a | 26 | 5 | 18 | 17 | 0 | 17 |
| Insurance | rbi-grade-b | 26 | 5 | 1 | 1 | 0 | 1 |
| Management | ifsca-grade-a | 80 | 10 | 8 | 8 | 0 | 8 |
| Management | pfrda-grade-a | 80 | 10 | 24 | 22 | 0 | 22 |
| Management | rbi-grade-b | 80 | 10 | 19 | 19 | 11 | 8 |
| Management | sebi-grade-a | 80 | 10 | 55 | 50 | 0 | 50 |
| Mathematics (Senior Secondary) | national-upsc-national-defence-academy-naval-academy-nda-na | 66 | 8 | 0 | 0 | 0 | 0 |
| Pension Sector | ifsca-grade-a | 31 | 7 | 17 | 17 | 0 | 17 |
| Pension Sector | pfrda-grade-a | 31 | 7 | 22 | 21 | 0 | 21 |
| Pension Sector | rbi-grade-b | 31 | 7 | 1 | 1 | 0 | 1 |
| PSIR Paper-1 (Optional) | upsc-cse | 106 | 21 | 682 | 682 | 682 | 0 |
| PSIR Paper-2 (Optional) | upsc-cse | 93 | 19 | 669 | 669 | 669 | 0 |
| Public Administration Paper-1 (Optional) | upsc-cse | 75 | 12 | 759 | 759 | 759 | 0 |
| Public Administration Paper-2 (Optional) | upsc-cse | 75 | 14 | 794 | 794 | 794 | 0 |
| Quantitative Aptitude | ibps-po | 66 | 11 | 0 | 0 | 0 | 0 |
| Quantitative Aptitude | ifsca-grade-a | 66 | 11 | 70 | 61 | 0 | 61 |
| Quantitative Aptitude | national-ibps-clerk | 66 | 11 | 0 | 0 | 0 | 0 |
| Quantitative Aptitude | national-ibps-rrb-office-assistant | 66 | 11 | 0 | 0 | 0 | 0 |
| Quantitative Aptitude | national-ibps-rrb-officer-scale-i-ii-iii | 66 | 11 | 0 | 0 | 0 | 0 |
| Quantitative Aptitude | national-nabard-grade-a | 66 | 11 | 100 | 100 | 0 | 100 |
| Quantitative Aptitude | national-rbi-assistant | 66 | 11 | 0 | 0 | 0 | 0 |
| Quantitative Aptitude | national-sbi-clerk-junior-associate | 66 | 11 | 0 | 0 | 0 | 0 |
| Quantitative Aptitude | national-ssc-combined-graduate-level-cgl | 66 | 11 | 293 | 293 | 0 | 293 |
| Quantitative Aptitude | national-ssc-combined-higher-secondary-level-chsl | 66 | 11 | 0 | 0 | 0 | 0 |
| Quantitative Aptitude | national-ssc-cpo-delhi-police-capf-sub-inspector | 66 | 11 | 0 | 0 | 0 | 0 |
| Quantitative Aptitude | national-ssc-gd-constable | 66 | 11 | 0 | 0 | 0 | 0 |
| Quantitative Aptitude | national-ssc-multi-tasking-staff-mts-havaldar | 66 | 11 | 0 | 0 | 0 | 0 |
| Quantitative Aptitude | national-upsc-combined-defence-services-cds | 66 | 11 | 0 | 0 | 0 | 0 |
| Quantitative Aptitude | pfrda-grade-a | 66 | 11 | 5 | 5 | 0 | 5 |
| Quantitative Aptitude | rbi-grade-b | 66 | 11 | 108 | 108 | 0 | 108 |
| Quantitative Aptitude | sbi-po | 66 | 11 | 0 | 0 | 0 | 0 |
| Quantitative Aptitude | ssc-cgl-legacy-sandbox-do-not-use | 66 | 11 | 0 | 0 | 0 | 0 |
| Quantitative Aptitude | upsc-cse | 66 | 11 | 170 | 170 | 0 | 170 |
| Sociology Paper-1 (Optional) | upsc-cse | 43 | 10 | 723 | 723 | 723 | 0 |
| Sociology Paper-2 (Optional) | upsc-cse | 58 | 15 | 723 | 723 | 723 | 0 |
| Statistics | national-upsc-combined-defence-services-cds | 0 | 12 | 0 | 0 | 0 | 0 |
| Teaching and Research Aptitude | national-ugc-net | 47 | 10 | 0 | 0 | 0 | 0 |
| UPSC CSAT | national-upsc-capf-assistant-commandant | 0 | 6 | 0 | 0 | 0 | 0 |
| UPSC CSAT | national-upsc-indian-forest-service | 0 | 6 | 0 | 0 | 0 | 0 |

## 2. Feature readiness per subject

Derived from the counts in section 1, never asserted. The rule for each column, in one line:

- `mcq_practice` — projected > 0
- `topic_mastery` — projected rows carrying microtopic_id AND >=1 locked coverage row
- `answer_writing` — verified descriptive questions AND tags present
- `syllabus_navigation` — macro AND micro layers both present

| subject | mcq_practice | topic_mastery | answer_writing | syllabus_navigation |
|---|---|---|---|---|
| Agriculture and Rural Development | yes | yes | no | yes |
| Anthropology Paper-1 (Optional) | no | no | yes | yes |
| Anthropology Paper-2 (Optional) | no | no | yes | yes |
| Banking | no | no | no | yes |
| Commerce & Accountancy | yes | yes | no | yes |
| Companies Act 2013 | yes | yes | no | yes |
| Computer Knowledge | yes | yes | no | yes |
| Costing | yes | yes | no | yes |
| Decision Making | yes | yes | no | yes |
| Economic & Social Issues | yes | yes | yes | yes |
| Economics | yes | yes | yes | yes |
| English Language | yes | yes | no | yes |
| Finance | yes | yes | yes | yes |
| Financial Awareness | yes | yes | no | yes |
| Financial Sector Acts | no | no | no | yes |
| General Intelligence & Reasoning | yes | yes | no | yes |
| General Knowledge | yes | yes | no | yes |
| General Studies (Prelims) | yes | yes | no | yes |
| General Studies I (Mains) | no | no | yes | yes |
| General Studies II (Mains) | no | no | yes | yes |
| General Studies III (Mains) | no | no | yes | yes |
| General Studies IV — Ethics (Mains) | no | no | yes | yes |
| Geography Paper-1 (Optional) | no | no | yes | yes |
| Geography Paper-2 (Optional) | no | no | yes | yes |
| History Paper-1 (Optional) | no | no | yes | yes |
| History Paper-2 (Optional) | no | no | yes | yes |
| IFSCA & GIFT City | yes | yes | no | yes |
| Insurance | yes | yes | no | yes |
| Management | yes | yes | yes | yes |
| Mathematics (Senior Secondary) | no | no | no | yes |
| Pension Sector | yes | yes | no | yes |
| PSIR Paper-1 (Optional) | no | no | yes | yes |
| PSIR Paper-2 (Optional) | no | no | yes | yes |
| Public Administration Paper-1 (Optional) | no | no | yes | yes |
| Public Administration Paper-2 (Optional) | no | no | yes | yes |
| Quantitative Aptitude | yes | yes | no | yes |
| Sociology Paper-1 (Optional) | no | no | yes | yes |
| Sociology Paper-2 (Optional) | no | no | yes | yes |
| Statistics | no | no | no | no |
| Teaching and Research Aptitude | no | no | no | yes |
| UPSC CSAT | no | no | no | no |

## 3. Blocked corpora

**This section never computes the gate's verdict.** `review_pyq_paper` is the authority, and it is PL/pgSQL (migration `271_review_pyq_paper_question_count_gate.sql`, previously 185/186). It is a review action rather than a predicate — it locks rows, writes an audit row and updates `trust_status` — and it offers no dry-run path, so this report does not call it. Nor does it re-implement the Python re-statement at `admin_exam_intel_cms.py:1266-1298`.

So what follows is the observable provenance fields the gate reads, plus a verdict that was **observed or operator-supplied, never derived here**. Each exam names its own source below. A paper carrying no verdict is reported as "gate verdict unavailable" — never as passing. A gate that moves cannot silently desync this document, because this document transcribes none of its logic.

`scripts/ssc_cgl_readiness.py` is the older single-exam report over this same ground for SSC CGL; it does re-state the gate in Python, and this report deliberately does not.

### ifsca-grade-a

- 444 questions exist; 82 are not verified, 42 carry no verified primary tag, 73 objective questions are not projected.
- 43 papers in scope. Observed provenance fields: 43 are not `source_type='official'`; 43 have no `source_url`; 0 have no `source_document_id`; 11 are not `trust_status='verified'`; 11 carry no questions.
- Gate verdict, migration `271_review_pyq_paper_question_count_gate.sql` in force: 32 passing, 0 failing, 11 unavailable. Source: `observed:pyq_papers.trust_status`. Observed or supplied — not computed by this report.

### national-nabard-grade-a

- 1055 questions exist; 7 are not verified, 8 carry no verified primary tag, 8 objective questions are not projected.
- 41 papers in scope. Observed provenance fields: 41 are not `source_type='official'`; 41 have no `source_url`; 0 have no `source_document_id`; 0 are not `trust_status='verified'`; 0 carry no questions.
- Gate verdict, migration `271_review_pyq_paper_question_count_gate.sql` in force: 41 passing, 0 failing, 0 unavailable. Source: `observed:pyq_papers.trust_status`. Observed or supplied — not computed by this report.

### pfrda-grade-a

- 201 questions exist; 59 are not verified, 22 carry no verified primary tag, 50 objective questions are not projected.
- 47 papers in scope. Observed provenance fields: 47 are not `source_type='official'`; 47 have no `source_url`; 0 have no `source_document_id`; 19 are not `trust_status='verified'`; 19 carry no questions.
- Gate verdict, migration `271_review_pyq_paper_question_count_gate.sql` in force: 28 passing, 0 failing, 19 unavailable. Source: `observed:pyq_papers.trust_status`. Observed or supplied — not computed by this report.

### rbi-grade-b

- 1015 questions exist; 72 are not verified, 72 carry no verified primary tag, 44 objective questions are not projected.
- 11 papers in scope. Observed provenance fields: 11 are not `source_type='official'`; 11 have no `source_url`; 0 have no `source_document_id`; 4 are not `trust_status='verified'`; 0 carry no questions.
- Gate verdict, migration `271_review_pyq_paper_question_count_gate.sql` in force: 7 passing, 0 failing, 4 unavailable. Source: `observed:pyq_papers.trust_status`. Observed or supplied — not computed by this report.

### sebi-grade-a

- 440 questions exist; 38 are not verified, 10 carry no verified primary tag, 38 objective questions are not projected.
- 48 papers in scope. Observed provenance fields: 48 are not `source_type='official'`; 48 have no `source_url`; 0 have no `source_document_id`; 5 are not `trust_status='verified'`; 5 carry no questions.
- Gate verdict, migration `271_review_pyq_paper_question_count_gate.sql` in force: 43 passing, 0 failing, 5 unavailable. Source: `observed:pyq_papers.trust_status`. Observed or supplied — not computed by this report.

### upsc-cse

- 10720 questions exist; 382 are not verified, 290 carry no verified primary tag, 76 objective questions are not projected.
- 219 papers in scope. Observed provenance fields: 205 are not `source_type='official'`; 205 have no `source_url`; 76 have no `source_document_id`; 66 are not `trust_status='verified'`; 0 carry no questions.
- Gate verdict, migration `271_review_pyq_paper_question_count_gate.sql` in force: 153 passing, 1 failing, 65 unavailable. Source: `observed:pyq_papers.trust_status`. Observed or supplied — not computed by this report. Recorded reasons: trust_status='rejected'.

## 4. Catalogues with zero questions

- Capital Market
- Child Development and Pedagogy
- Civil Engineering
- E2E Polity
- Electrical Engineering
- Environmental Studies
- Essay (Mains)
- Finance & Management
- General Awareness
- General Studies I (Mains)
- General Studies II (Mains)
- General Studies III (Mains)
- General Studies IV - Ethics (Mains)
- General Studies Paper I
- Mechanical Engineering
- Political Science and International Relations Paper-I (Optional)
- PSIR Paper-2 (Optional)
- Sociology Paper-1 (Optional)

## 5. Topic trees

| subject | macro | micro | micro without a macro layer |
|---|---:|---:|---|
| Agriculture and Rural Development | 10 | 109 | no |
| Anthropology Paper-1 (Optional) | 20 | 122 | no |
| Anthropology Paper-2 (Optional) | 13 | 64 | no |
| Banking | 8 | 30 | no |
| Capital Market | 4 | 18 | no |
| Child Development and Pedagogy | 8 | 70 | no |
| Civil Engineering | 13 | 80 | no |
| Commerce & Accountancy | 9 | 62 | no |
| Companies Act 2013 | 13 | 91 | no |
| Computer Knowledge | 6 | 32 | no |
| Costing | 5 | 58 | no |
| Decision Making | 5 | 16 | no |
| E2E Polity | 1 | 0 | no |
| Economic & Social Issues | 9 | 136 | no |
| Economics | 11 | 74 | no |
| Electrical Engineering | 11 | 49 | no |
| English Language | 17 | 109 | no |
| Environmental Studies | 6 | 4 | no |
| Finance | 18 | 112 | no |
| Financial Awareness | 5 | 17 | no |
| Financial Sector Acts | 21 | 105 | no |
| General Awareness | 7 | 0 | no |
| General Intelligence & Reasoning | 14 | 73 | no |
| General Knowledge | 7 | 62 | no |
| General Studies (Prelims) | 7 | 246 | no |
| General Studies I (Mains) | 10 | 166 | no |
| General Studies II (Mains) | 5 | 84 | no |
| General Studies III (Mains) | 7 | 109 | no |
| General Studies IV — Ethics (Mains) | 8 | 67 | no |
| Geography Paper-1 (Optional) | 10 | 83 | no |
| Geography Paper-2 (Optional) | 10 | 87 | no |
| History Paper-1 (Optional) | 24 | 146 | no |
| History Paper-2 (Optional) | 15 | 117 | no |
| IFSCA & GIFT City | 4 | 14 | no |
| Insurance | 5 | 26 | no |
| Management | 10 | 80 | no |
| Mathematics (Senior Secondary) | 8 | 66 | no |
| Mechanical Engineering | 11 | 91 | no |
| Pension Sector | 7 | 31 | no |
| PSIR Paper-1 (Optional) | 21 | 106 | no |
| PSIR Paper-2 (Optional) | 19 | 93 | no |
| Public Administration Paper-1 (Optional) | 12 | 75 | no |
| Public Administration Paper-2 (Optional) | 14 | 75 | no |
| Quantitative Aptitude | 11 | 66 | no |
| Sociology Paper-1 (Optional) | 10 | 43 | no |
| Sociology Paper-2 (Optional) | 15 | 58 | no |
| Statistics | 12 | 0 | no |
| Teaching and Research Aptitude | 10 | 47 | no |
| UPSC CSAT | 6 | 0 | no |

