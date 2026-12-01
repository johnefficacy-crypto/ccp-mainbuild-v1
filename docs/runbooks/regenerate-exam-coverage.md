# Runbook — regenerate evidence-derived coverage for one exam

Goal: take one exam from **"verified PYQ questions carry verified primary tags, no
locked coverage"** to **locked `exam_topic_coverage` rows** that the planner and
learner surfaces read.

Every claim here is from code, with file:line cited. Nothing in this runbook has
been run against a live database. Record the run as evidence (row counts before
and after, the derive response) rather than treating this document as proof.

---

## 0. The chain: four steps, two human gates

```
1. compute   POST …/exams/{exam_id}/score-snapshots/compute    → DRAFT exam_topic_score_snapshots
2. [HUMAN]   PATCH …/score-snapshots/{id}/review               draft → reviewed → locked
3. derive    POST …/exams/{exam_id}/coverage/derive            reads LOCKED snapshots only → DRAFT exam_topic_coverage
4. [HUMAN]   PATCH …/topic-coverage/{id}/review                draft → pending_review → reviewed → locked
```

- Step 3 reads only `status='locked'` snapshots of the current `MODEL_VERSION`
  (`app/backend/app/exam_intelligence/score_snapshots.py:816-817`). If you skip
  step 2, derive finds no snapshots. Every topic then either gets no row or gets
  a `mentioned` row from syllabus mentions alone, with priority 0.
- Only `locked` coverage reaches learners (`app/backend/app/api/admin_exam_intelligence.py:1008-1010`).
  Nothing locks automatically, by design (OD-4, `admin_exam_intelligence.py:3290-3304`).

Base URL for all calls: `$API/api/admin/exam-intelligence` (`app/backend/server.py:269,359`;
`admin_exam_intelligence.py:59`).

### Permissions

`require_permission` does **not** let `role='admin'` through. Only `super_admin`
bypasses it; everyone else must carry the permission itself (`app/backend/app/core/auth.py:352-359`).

| Step | Permission |
|---|---|
| 1 compute, 2 snapshot review, 4 coverage review, list reads | `exam_intelligence.review` (`admin_exam_intelligence.py:53`) |
| 3 derive | `exam_intelligence.manage` (`admin_exam_intelligence.py:3311`) |

One operator needs both permissions, or must be `super_admin`.

```bash
export API="https://<backend-host>"
export TOKEN="<supabase access token>"   # expires in about 1h; refresh before long review loops
export EXAM_ID="<exam uuid>"
H=(-H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json")
```

---

## 1. Choose the scope (do this first; it determines everything else)

Each invocation derives **exactly one** scope: exam-wide (`exam_phase_id: null`)
or one phase. Cycle-only scope does not exist (`admin_exam_intelligence.py:2930-2950`;
`coverage_derivation.py:38-42`). Snapshots, derive and the review lists must all
use the **same** scope. Locked rows at a different scope are invisible to
derive (see §7).

Throughout this runbook, `SCOPE` means either `null` or `"<exam_phase_id>"`.

---

## 2. Preflight (read-only SQL, Supabase SQL editor)

```sql
-- 2a. Current coverage at every scope for this exam
select reviewer_status, source_basis, model_version,
       exam_cycle_id is null as cycle_null, exam_phase_id,
       count(*)
from public.exam_topic_coverage
where exam_id = '<EXAM_ID>'
group by 1,2,3,4,5
order by 5 nulls first, 1, 2;

-- 2b. Snapshot state (current model is v2.0 — score_snapshots.py:30)
select exam_phase_id, status, model_version, count(*)
from public.exam_topic_score_snapshots
where exam_id = '<EXAM_ID>'
group by 1,2,3 order by 1 nulls first, 2;

-- 2c. Evidence that compute will count (mirrors score_snapshots.py:335-455)
select count(distinct q.id) as verified_questions_with_primary_tag
from public.pyq_papers p
join public.pyq_questions q on q.pyq_paper_id = p.id and q.reviewer_status = 'verified'
join public.pyq_question_topic_tags t on t.question_id = q.id
     and t.reviewer_status = 'verified' and t.tag_role = 'primary'
where p.exam_id = '<EXAM_ID>' and p.trust_status = 'verified';
-- For a phase scope, add: and p.exam_phase_id = '<PHASE_ID>'.
-- Exam-wide compute does NOT filter papers by phase — it reads every verified paper of the exam.
```

Stop and fix the data first if any of these is true:

- **2c is 0.** Compute writes nothing (`score_snapshots.py:395-396,432-433`).
- **2a shows `evidence_derived` rows at your scope that are already `locked`.**
  Derive will not refresh them (§7). Decide beforehand whether they should be
  refreshed.
- **2a shows `evidence_derived` rows whose `model_version` is not `v1.0`.**
  Derive will not overwrite them. It flags them for triage instead
  (`coverage_derivation.py:1004-1016`).

---

## 3. Optional dry-run preview (writes nothing)

```bash
export NEXT_PUBLIC_SUPABASE_URL=... SUPABASE_SERVICE_ROLE_KEY=...
python scripts/regenerate_exam_coverage.py --exam "$EXAM_ID" --assume-locked --explain
# phase scope: add  --phase <exam_phase_id>
```

This runs steps 1 and 3 with `dry_run=True` and feeds step 1's proposed
snapshots into step 3 as if they were locked (`scripts/regenerate_exam_coverage.py:36-43`).
Do **not** pass `--live` here. The API calls below do the writes, and each one is audited.

---

## 4. Step 1 — compute draft snapshots

```bash
curl -sS -X POST "$API/api/admin/exam-intelligence/exams/$EXAM_ID/score-snapshots/compute" "${H[@]}" \
  -d '{"exam_phase_id": null}'
# phase scope: -d '{"exam_phase_id": "<exam_phase_id>"}'
```

- Body model: `ComputeSnapshotBody{exam_phase_id: str|None = None}`, extra fields
  forbidden (`admin_exam_intelligence.py:2925-2927`). Here `{}` also means
  exam-wide. Send the key explicitly anyway.
- Response: `{written, skipped, errors, total_topics, read_error, …, exam_id, model_version}`.
  422 means the phase is not in the exam. 502 means an input read failed; retry.
- Idempotent: a topic whose existing draft already carries the same input
  fingerprint is skipped (`score_snapshots.py:708-712`). Locked snapshots are
  never touched.

## 5. Step 2 — lock the snapshots (human gate 1)

List the drafts. The list is capped at 200 per page, so page through with `offset`:

```bash
curl -sS "$API/api/admin/exam-intelligence/exams/$EXAM_ID/score-snapshots?status=draft&limit=200&offset=0" "${H[@]}"
# phase scope: append &exam_phase_id=<exam_phase_id>   (omitting it returns exam-wide rows only)
```

A topic can hold several drafts from earlier fingerprints. **Lock only the
newest draft per topic** (highest `computed_at`). If a newer snapshot is
already locked, locking an older one is refused with `superseded_snapshot`
(`app/supabase/migrations/206_snapshot_lock_authority_guards.sql:175-187`).

Each snapshot needs two PATCHes, because the allowed transitions are
`draft→reviewed→locked` (`admin_exam_intelligence.py:3014-3019`):

```bash
curl -sS -X PATCH "$API/api/admin/exam-intelligence/score-snapshots/<SNAPSHOT_ID>/review" "${H[@]}" \
  -d '{"status": "reviewed", "reviewer_notes": "Reviewed score_components for <exam> <scope>"}'

curl -sS -X PATCH "$API/api/admin/exam-intelligence/score-snapshots/<SNAPSHOT_ID>/review" "${H[@]}" \
  -d '{"status": "locked", "reviewer_notes": null}'
```

- Body: `{status, reviewer_notes?}`, extra fields forbidden (`admin_exam_intelligence.py:2919-2922`).
- There is **no bulk endpoint**. The loop below walks one page. Review the numbers
  before you run it; the loop only saves typing:

```bash
curl -sS "$API/api/admin/exam-intelligence/exams/$EXAM_ID/score-snapshots?status=draft&limit=200&offset=0" "${H[@]}" \
| jq -r '.snapshots | group_by(.topic_id) | map(max_by(.computed_at)) | .[].id' \
| while read -r SID; do
    for S in reviewed locked; do
      curl -sS -o /dev/null -w "$SID $S %{http_code}\n" -X PATCH \
        "$API/api/admin/exam-intelligence/score-snapshots/$SID/review" "${H[@]}" \
        -d "{\"status\": \"$S\", \"reviewer_notes\": null}"
    done
  done
```

Responses: 409 means the row was modified concurrently, so re-list. 422 carrying
`stale_model_version` means the draft was computed by an older model, so recompute.

Verify with query 2b: the scope now shows `locked` rows at `v2.0`.

## 6. Step 3 — derive draft coverage

```bash
curl -sS -X POST "$API/api/admin/exam-intelligence/exams/$EXAM_ID/coverage/derive" "${H[@]}" \
  -d '{"exam_phase_id": null}'
# phase scope: -d '{"exam_phase_id": "<exam_phase_id>"}'
```

- The `exam_phase_id` key is **required**. `{}` returns 422 (`admin_exam_intelligence.py:2937-2950`).
- Response: `{written, updated, skipped, triaged, no_row, errors, total_topics,
  deltas[], triage[], stale_reconciled, stale_rows[], proposed[], exam_id, derivation_version}`
  (`coverage_derivation.py:1130-1146`). An `admin_audit_logs` row
  `exam_topic_coverage.derive` records the counts and deltas (`admin_exam_intelligence.py:3344-3363`).
- **Save the full response.** `deltas` is the only record of what derive
  *would* have changed on rows it refused to touch.
- `errors > 0` means some rows were not written. Writes go row by row and are
  not rolled back. Derive is idempotent, so re-run it.

## 7. Step 4 — lock the coverage rows (human gate 2)

List the drafts (capped at 200 per page). This endpoint does not filter by phase
or source_basis, so filter on the client:

```bash
curl -sS "$API/api/admin/exam-intelligence/topic-coverage?exam_id=$EXAM_ID&status=draft&limit=200&offset=0" "${H[@]}"
```

Only act on items where `source_basis == "evidence_derived"` and `exam_phase_id`
matches your scope. The list's `evidence_count` column always reads **0** for
derived rows: it reads `metadata.evidence_count` (`admin_exam_intelligence.py:971`),
but derive stores the value at `metadata.evidence.evidence_count`
(`coverage_derivation.py:569-576`). Check depth and priority, not that column.

Walk each row `draft → pending_review → reviewed → locked`:

```bash
curl -sS -X PATCH "$API/api/admin/exam-intelligence/topic-coverage/<ROW_ID>/review" "${H[@]}" \
  -d '{"reviewer_status": "pending_review"}'
curl -sS -X PATCH "$API/api/admin/exam-intelligence/topic-coverage/<ROW_ID>/review" "${H[@]}" \
  -d '{"reviewer_status": "reviewed"}'
curl -sS -X PATCH "$API/api/admin/exam-intelligence/topic-coverage/<ROW_ID>/review" "${H[@]}" \
  -d '{"reviewer_status": "locked"}'
```

This endpoint behaves differently from the snapshot review endpoint in four ways
(`admin_exam_intelligence.py:1000-1036`):

- **No transition guard, no expected-status check.** Any target status is
  accepted from any current status. The endpoint does not enforce the order;
  the three-step walk above is the documented lifecycle, not something the code checks.
- **No bulk endpoint.** One row per call.
- **No `admin_audit_logs` row.** It only sets `reviewed_by`/`reviewed_at`. Keep
  your own list of the row ids you locked as evidence.
- **`reviewer_notes` is accepted but not stored.** The patch writes only
  `reviewer_status`, `reviewed_by` and `reviewed_at` (`:1015-1019`).

Loop for one page. It filters by scope and source_basis first:

```bash
PHASE=null   # or "\"<exam_phase_id>\""
curl -sS "$API/api/admin/exam-intelligence/topic-coverage?exam_id=$EXAM_ID&status=draft&limit=200&offset=0" "${H[@]}" \
| jq -r --argjson p "$PHASE" '.items[] | select(.source_basis=="evidence_derived" and .exam_phase_id==$p) | .id' \
| while read -r RID; do
    for S in pending_review reviewed locked; do
      curl -sS -o /dev/null -w "$RID $S %{http_code}\n" -X PATCH \
        "$API/api/admin/exam-intelligence/topic-coverage/$RID/review" "${H[@]}" \
        -d "{\"reviewer_status\": \"$S\"}"
    done
  done
```

Verify with query 2a: the scope now shows `locked / evidence_derived / v1.0` rows.

---

## 8. Re-running on an exam that already has locked coverage

Derive looks up existing rows by `(exam_id, topic_id, scope, exam_cycle_id IS NULL)`
(`coverage_derivation.py:334-352`). For a topic whose row already exists at that scope:

| Existing row | What derive does | Cite |
|---|---|---|
| `evidence_derived`, `v1.0`, **locked** or reviewed | **skip**, delta recorded. Not updated, not reset, not duplicated | `:1089-1094` |
| `evidence_derived`, `v1.0`, pending_review | skip + delta | `:1085-1088` |
| `evidence_derived`, `v1.0`, draft, same fingerprint | skip (no-op) | `:1024-1026` |
| `evidence_derived`, `v1.0`, draft/rejected, new inputs | CAS update in place. A rejected row returns to `draft` | `:1017-1065` |
| `evidence_derived`, other or null model_version | triage + delta, not written | `:1004-1016` |
| manual / admin_review / official_syllabus / pyq_analysis / hybrid | skip + delta | `:993-996` |
| model_generated | triage + delta | `:998-1002` |

Stale-flagging only touches `draft`/`rejected` rows (`:710`), so a locked row
is never flagged stale.

Two consequences follow:

1. **Locked rows never refresh by themselves.** After new tags land, a locked
   row keeps its old depth and priority, and the new numbers appear only in
   `deltas`. To refresh it, walk the row back with
   `PATCH /topic-coverage/{id}/review {"reviewer_status":"rejected"}`, re-run
   derive (which returns it to `draft` with fresh inputs), then lock it again.
   **Learners lose the row from the moment it leaves `locked`** until it is locked again.
2. **A different scope means a second row, not a skip.** Rows locked exam-wide
   are not seen by a phase-scoped derive, and the reverse is also true. The
   other scope gets new draft rows for the same topics. The unique indexes allow
   this (`217_evidence_derived_coverage.sql:104-106`; `242_exam_streams_schema.sql:143-150`),
   and the planner then picks one row per topic (`app/backend/app/study_os/planner.py:476-500`).
   Use the scope that already holds the locked rows unless you mean to move them.

---

## 9. What a derived row carries

Set by derive (`coverage_derivation.py:547-578`): `source_basis='evidence_derived'`,
`model_version='v1.0'`, `reviewer_status='draft'`, `exam_cycle_id=NULL`,
`section_id` (phase scope only, and only when the subject maps to exactly one
section), `exam_priority_score`, `is_high_yield`, `confidence_score`,
`predictability`, `predictability_band` (all copied from the locked snapshot),
`coverage_depth`, and `metadata.evidence{snapshot_id, evidence_count, syllabus_mentions, fingerprint, derivation_basis}`.

Not set by derive:

- `source_kind`: takes the column default **`'manual'`** (`app/supabase/migrations/149_exam_intelligence_extraction_runs.sql:122-124`).
  Do not read derived rows' `source_kind` as provenance. Use `source_basis` + `model_version`.
- `extraction_run_id`, `extractor_version`: **NULL** (`149_…:250-264`). Derive is not an extraction run.
- `stream_id`: NULL.
