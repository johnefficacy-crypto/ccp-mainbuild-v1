TASK: LPC-1 — End-to-end critical audit of LEARNING PROGRESS and COMMUNITY features in ccp-mainbuild-v1. READ-ONLY. No edits, no commits, no migrations, no live DB calls.

GROUND RULES
- Assume nothing. Do not trust names, comments, docs, PR titles, or AGENTS.md claims about behaviour. Every claim needs file:line evidence from code you actually opened.
- If a feature is referenced but you cannot find its implementation, report it as ABSENT or STUB — do not infer it works.
- Anything that needs a live DB, credentials, or runtime data to confirm → put in "NEEDS-OPERATOR" list with the exact query/check. Do not guess the answer.
- Read AGENTS.md first for conventions. Migrations are immutable — recommend new migrations, never edits to old ones.

STEP 0 — INVENTORY (do first, before judging anything)
Search migrations, FastAPI routers/services, Supabase RPCs/triggers/RLS, React routes/components/hooks/stores for:
- Progress: attempts, answers, scores, mastery, accuracy, streaks, study plan/Study OS progress, topic/subject coverage, dashboards, analytics, XP/badges, goals, resume-where-left, anon→auth progress merge (claim-token flow).
- Community: peer support, mentors, forums/threads/posts/comments, groups, chat/DM, follows, likes/votes, reports/flags, moderation, blocking, notifications, leaderboards.
Output an inventory table: Feature | DB objects | Backend endpoints | Frontend entry | State (BUILT / PARTIAL / STUB / ABSENT / DEAD-CODE).

STEP 1 — TRACE EACH BUILT/PARTIAL FEATURE END TO END
UI action → hook/API client → FastAPI route → service → DB write/RPC → trigger/view → read path → UI render. Name every hop with file:line. Flag broken hops (UI calls endpoint that doesn't exist, field name mismatch, response shape mismatch, unused endpoint, table written but never read).

STEP 2 — LEARNING PROGRESS CHECKS
- Correctness: how is each metric computed? Double counting on re-attempts/resubmits? Idempotency of attempt submit (retry, double-click, network replay)? Partial/abandoned attempts counted?
- Denominators: accuracy/mastery divide-by-zero, skipped vs wrong, negative marking handled per exam?
- Tag mapping: mastery must roll up from PRIMARY tag subject_id (CSAT → shared QRE subjects). Check secondary tags are not also counted.
- Entity FKs: progress keyed to exams vs recruitments correctly? Any code treating them as same table?
- Time: streaks/daily goals use IST or UTC? Midnight boundary bugs?
- Anon→auth merge: progress rows fully re-keyed? duplicates? replay protection actually enforced server-side?
- Deleted/rejected content: progress when a pyq_question/paper is later rejected or deleted — orphans, FK behaviour, stale mastery?
- Scale: N+1 queries, unbounded reads, missing indexes on user_id + time columns, recompute-on-every-read.
- Frontend: loading/empty/error states, stale cache after attempt, optimistic updates that never reconcile.

STEP 3 — COMMUNITY CHECKS
- Authz: every read/write endpoint checks ownership/role? IDOR via ids in path/body? Role from Supabase app_metadata.role only (not user_metadata / client input)?
- RLS: every community table has RLS enabled + policies for select/insert/update/delete? Service-role key used where user-scoped client should be?
- Privacy: PII (email, phone, real name) leaked in public payloads? Blocked users still visible/contactable?
- Abuse: rate limits, spam, content length limits, HTML/markdown sanitisation (XSS), file upload validation.
- Moderation: report → review → action flow exists end to end? Who can act? Audit trail?
- Mentor features: mentor verification, paid (Razorpay) access gating + refund revocation actually removes access?
- Notifications: fan-out cost, duplicates, unsubscribes.

STEP 4 — TESTS
Which of the above paths have tests? List untested critical paths. Do not write tests.

PRIORITISATION (single pass — go depth-first by risk)
Order: security/authz/RLS → data corruption/wrong progress numbers → broken E2E hops → performance → UX gaps. If time runs short, finish P0/P1 fully before lower severities; state what was not covered.

OUTPUT (one markdown report)
1. Inventory table (Step 0).
2. Findings table: ID | Severity P0–P3 | Area | Finding | Evidence file:line | Repro/trigger | Fix sketch.
3. E2E trace per feature (compact hop list).
4. NEEDS-OPERATOR list: exact SQL/runtime check + what it confirms.
5. Not covered / uncertain.
No praise, no summary fluff.