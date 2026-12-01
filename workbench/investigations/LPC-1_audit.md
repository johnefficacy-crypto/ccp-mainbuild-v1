# LPC-1 — Learning Progress & Community audit (re-run)

- Audited tree: `origin/main` @ `9a6ac664` (detached worktree `D:/GovtExamAgent/ccp-lpc1-audit`). Read-only: no edits, migrations or DB calls.
- Prompt: `workbench/prompts/LPC-1.md` (recovered from prompt history; the 2026-09-26 run's transcript was purged by retention cleanup).
- Paths relative to `app/`. Source IDs from the four audit slices are kept in brackets (LP-C correctness, LP-T traces, LP-F frontend/tests, CM community) so each row can be traced back.
- Spot-verified by the integrator against the tree: L-02 (finalize update has no status predicate, `mock_engine.py:1110-1121`), L-06 (`trust_label` in `report_cards.py:416`, absent from all migrations), L-15 (`taken_at` in `admin_kpis.py:70`, absent from all migrations), C-01 (no `enable row level security` for `mentor_verification` / `partner_rematch_blocks` in any migration; forum/community tables only in `migrations_legacy/`), C-08 (`_settle_paid_order` short-circuits only on `status=='paid'`, no refunded guard, `marketplace.py:543-546`).

---

## 1. Inventory

### Learning progress

| Feature | DB objects | Backend endpoints | Frontend entry | State |
|---|---|---|---|---|
| Mock attempts (start/answer/submit/score) | `mock_attempts`, `mock_attempt_responses` (135), `mock_attempt_events`, `mock_attempt_jobs` (145) | `/api/study/mocks/attempts/*` (api/mock_engine.py:89-338), `/study/mocks/attempts/{id}/events` | Mocks.jsx:292 → AttemptShellRouter.jsx:13 → MockAttemptShell / TcsIonAttemptShell → MockResult.jsx:48 | BUILT (L-02, L-07, L-10) |
| Per-attempt analytics | `mock_attempt_summary`, `_section_breakdown`, `_topic_breakdown`, `_response_classification` (137) | attempt_analytics/service.py:59-90; read mock_engine.py:1472 | MockResult.jsx:52 | BUILT (L-05, L-11) |
| `mock_tests` compat + manual mock logs | `mock_tests`, `mock_subject_breakdowns`, `mock_topic_breakdowns` | `/api/study/mocks*` (study_os.py:1844-1898), `POST /study/mocks/{id}/review` (canonical.py:2288) | Mocks.jsx:92-211 | BUILT; canonical `/review` has no UI caller |
| Topic mastery (mock write-back) | `user_topic_mastery` (033), `_audit`, `mock_mastery_shadow` (144), RPC `apply_mock_mastery_delta` (145) | inline in submit → mastery_writer.py | read by roadmap/planner/report card | PARTIAL — `FF_MOCK_MASTERY_WRITES` default off + allowlist |
| Topic mastery (legacy second writer) | same table | mastery.py:155-256 via canonical.py:2450 | none | PARTIAL / latent (L-12) |
| Score trend (Progress tab) | `mock_attempts` | `GET /api/study/reports/mock-trend` (study_os.py:1000-1021) | StudyProgressHub.jsx:15 | BUILT, wrong window (L-08) |
| Syllabus roadmap (ROADMAP-01) | coverage, `topics`, mastery + audit, `study_tasks` | `GET /api/study/progress/roadmap` (study_os.py:1219) | SyllabusRoadmap.jsx:234-299 | BUILT; mastery fields empty unless flag `live` (L-24) |
| Topic-recovery / subject-mastery reports | `user_topic_mastery_audit`; `subject_mastery_snapshots` (no migration) | study_os.py:1201-1216; reports.py:117-179 | Reports.jsx:43 export only | DEAD / broken (L-25) |
| Mistake patterns | `user_topic_error_patterns` | `GET /study/reports/mistakes` (study_os.py:1024) | Mistakes.jsx:7 | BUILT, empty while flag ≠ live; page broken (L-21) |
| Mistake journal | `mistake_entries` | `/api/mistakes/*` | `mistakesService` imported nowhere | DEAD-CODE (L-30) |
| Revision SRS | `revision_items` | `/api/revision*` (revision.py:72-218) | Revision.jsx | BUILT (L-09) |
| Flashcard SRS | `flashcards`, `flashcard_reviews` | flashcards.py:271-311 | FlashcardsDeck.jsx | BUILT (L-17) |
| Study plan / tasks | `study_plans`, `study_tasks`, versions, adaptation events | canonical.py:1897-2048; study_os.py:782-947 | StudyPlan.jsx, StudyHome.jsx | BUILT (L-29) |
| Mission control | tasks, sessions, `mock_tests` | `GET /api/study/mission-control` (study_os.py:635) | StudyHome.jsx:514 | BUILT (L-19, L-22) |
| Focus sessions / hours / "streak" | `study_sessions` | `/study/focus/*` (canonical.py:2058-2151) | Focus.jsx | BUILT; streak wrong + unused (L-28) |
| Trap-drill streak | `user_trap_drill_attempts` (106) | exam_intelligence.py:1168, 1275 | TrapDrillModal.jsx:137 | BUILT, client-trusted (L-04) |
| Weekly review / report card | `study_report_cards` (100) | study_os.py:1412-1488 → report_cards.py, weekly_review.py | WeeklyReview.jsx, StudyHome Truth panel | BUILT; mocks always 0 (L-06), frozen (L-07b) |
| Titles / behaviour index | `study_behavior_daily_snapshots` | study_compare.py:71-391 | Compare.jsx | PARTIAL — write-on-read (L-26) |
| XP / points / badges | — | — | — | ABSENT |
| Goals | derived from `study_policy.daily_minutes_target` | mission control | StudyHome | PARTIAL (derived only) |
| Resume where left | none for mocks | 409 on active attempt, no list/abandon | Mocks.jsx:296 dead-end | PARTIAL (L-10) |
| Anon → auth merge | `anonymous_profile_merge_claims`, `profile_merge_audit`, RPC `consume_profile_merge_claim` (128, 203) | `/api/onboarding/merge-claim/*` (profile/merge_claim.py) | GoogleLinkBanner → Login → AuthCallback | PARTIAL — profile only (L-03) |
| Background sweeper | `mock_attempt_jobs` | `run_sweeper` via scheduler.py:162 | — | Only when `ENABLE_SCHEDULER=true` (default false) |

### Community

| Feature | DB objects | Backend endpoints | Frontend entry | State |
|---|---|---|---|---|
| Channel forum | `community_spaces/_channels/_threads/_replies` (018) | community_runtime.py:261-399 | `/app/community/*` CommunityScreen.jsx | PARTIAL |
| Legacy forum | `forum_*` (002, 018) | canonical.py:1556-1797 | none | PARTIAL / live API, no UI |
| Votes | `community_votes`, `community_resource_votes` | community_runtime.py:406-484, 1145 | CommunityScreen, ResourcesScreen | BUILT (C-13) |
| Reports / flags | `community_reports`, `forum_reports`, `community_resource_reports`, `moderation_items/_events` (095) | thread/resource report, `/moderation/report` | resource report only | PARTIAL (C-07) |
| Moderation | above + `admin_audit_logs` | `/admin/community/flags*`, `/admin/moderation/*` | ModerationQueue.jsx (moderation_items only) | PARTIAL — loop broken (C-07) |
| Study groups | `study_groups`, `study_group_members` (070) | community_runtime.py:455-505; study_compare.py:158-200 | StudyGroupsScreen | PARTIAL (C-04, C-05) |
| Study rooms / social sessions | `social_study_sessions`, `social_session_attendance` (070) | community_runtime.py:508-545; study_compare.py:212-266 | StudyGroupsScreen | PARTIAL (C-12) |
| Accountability partner | `accountability_partner_requests`, `accountability_pairs`, RPC `accept_partner_request` (193) | community_runtime.py:551-747 | PartnersScreen (no `/respond` caller) | PARTIAL (C-03) |
| Mentors / booking | `mentor_bookings`, `courses`, `profiles.is_instructor` | community_runtime.py:770-889; accountability.py:101-237 | MentorsScreen | PARTIAL — seed catalogue (C-09) |
| Mentor verification | `mentor_verification` (105) | `/admin/mentors/*` | admin Mentors.jsx | PARTIAL — never consulted (C-09) |
| Mentor feedback | `mentor_session_feedback` (073) | `social_sessions.write_mentor_feedback` | — | STUB |
| Rematch blocks / group freeze | `partner_rematch_blocks`, `study_groups.frozen_*` (105) | admin endpoints | admin consoles | DEAD-CODE — never enforced (C-17) |
| Community resources | `community_resources` | community_runtime.py:1032-1191; admin governance | ResourcesScreen, ResourcesReviewQueue | PARTIAL — admin queue broken (C-14) |
| Leaderboards | `study_leaderboard_entries` | `GET /study/leaderboard` | Compare.jsx:113 | STUB — builders have no caller (C-10) |
| Notifications | `notification_alerts` | `_notify()`, dispatcher.py | in-app feed | PARTIAL (C-19) |
| Legacy accountability groups | `accountability_groups*` (019) | — | — | DEAD-CODE |
| Blocking / follows / DM | — | — | — | ABSENT |

---

## 2. Findings

Ordered by severity, then by risk area: security → wrong progress numbers → broken hops → performance → UX.

### P0

| ID | Area | Finding | Evidence | Repro / trigger | Fix sketch |
|---|---|---|---|---|---|
| C-01 [CM-1] | RLS | Canonical `migrations/` never enables RLS on 17 community tables: 7 `forum_*`, `forum_reports`, 6 `community_*` forum tables, `partner_rematch_blocks`, `mentor_verification`. Only `migrations_legacy/040,041,050` enable it for forum/community. The last two have no RLS anywhere. There is no `ALTER DEFAULT PRIVILEGES`, so the default anon/authenticated grants apply. The legacy policy "Users update own non-locked threads" (050:237-240) lets an author reset `status='visible'` to undo a moderation hide. **P0 if live matches repo — confirm with OP-1.** | 018:34-145; 105:32-70; grep of `migrations/` | `PATCH /rest/v1/mentor_verification?user_id=eq.X {status:'approved'}`; `GET /rest/v1/partner_rematch_blocks` leaks `blocked_by_email` | New migration: enable RLS on all of them; service_role-all policy; public select only `status='visible'`; reporter-insert only on `*_reports`; no authenticated write on verification/blocks; column-restricted author updates. |

### P1

| ID | Area | Finding | Evidence | Repro / trigger | Fix sketch |
|---|---|---|---|---|---|
| L-01 [LP-T-21] | RLS score tampering | `mock_attempts_user_own` and `mock_attempt_responses_user_own` are `FOR ALL USING (user_id=auth.uid())` with no `WITH CHECK` and no column restriction. Users can PATCH their own `score_percentage`, `status` or `is_correct`. `mock_question_options_read` is `USING (true)`, so answer keys are readable if SELECT is granted. Grant state is OP-2. | 135:149-182; 203:25-37 | `PATCH /rest/v1/mock_attempts?id=eq.X {"score_percentage":100}` | New migration: owner SELECT-only on attempts/responses; restrict options SELECT or move `is_correct` out. |
| L-01b [LP-C-20] | RLS mastery forgery | `authenticated` has INSERT and UPDATE policies on its own `user_topic_mastery` and `user_topic_error_patterns`, which bypasses the deterministic engine. | 035:116-130 | `PATCH /rest/v1/user_topic_mastery?topic_id=eq.X {mastery_score:100}` | New migration: drop the insert/update policies (writes already use service_role). |
| C-02 [CM-2] | RPC grants | `community_inc_*` are SECURITY DEFINER, take an arbitrary `p_delta`, and are granted to authenticated. `revoke from public` does not remove the explicit anon grant. | 089:10-31, 115-124 | `rpc/community_inc_resource_upvote_count {p_delta:100000}` re-ranks resources | Revoke from anon and authenticated; grant to service_role only. |
| C-03 [CM-3] | Partner consent | The recipient update policy has no column restriction, so the requester can be rewritten to the victim. Accept then pairs the victim with the attacker and locks the victim out of other pairs. Rematch blocks are never checked. | 070:325; 193:31-83; social_sessions.py:479,543 | Insert self-request → PATCH `requester_id=victim` → respond accept | Drop `apr_recipient_update`/`apr_requester_write`; CHECK `requester_id<>partner_id`; enforce rematch blocks. |
| C-04 [CM-4] | Groups authz | `sgm_self_join` lets a user insert themselves into any group as `owner`. Backend join ignores visibility, `max_members` and `frozen_at`, and its upsert reverts admin removal (`removed`→`active`). | 070:185-186; community_runtime.py:476-494; social_sessions.py:164-170 | Admin removes U; U re-joins | Backend rejects private/frozen/full/removed; drop or restrict the policy. |
| C-05 [CM-5] | Privacy / IDOR | Group list and detail return private groups, member ids and others' check-in text to anonymous callers. Check-in POST requires no membership. The list read is unbounded. | community_runtime.py:455-505 | Anonymous GET of a private group id | Filter by public or membership; require membership for detail/check-in. |
| C-06 [CM-6] | Moderation effectiveness | Admin hide sets `forum_posts.status='hidden'`, but legacy forum reads never filter status. `add_comment` accepts any post id. Community replies and votes are accepted on hidden threads. | canonical.py:1637-1680, 1741-1766; community_runtime.py:385-392, 411; admin hide :1281 | Hide a post, then GET it: still served | Filter `status='visible'` on reads; check status/lock on writes. |
| C-07 [CM-7] | Moderation loop | No thread-report UI. Reports land in tables the admin desk never reads (the desk reads only `moderation_items`, which nothing in the UI writes). Ban/suspend resolutions are labels only. Reporter-chosen severity (including p0). No report dedupe. | admin_moderation.py:113-120, 337-363; studyToolsService.js:61-76 | Report a resource → never appears in `/admin/moderation` | Write `moderation_items` from every report endpoint; derive severity server-side; add `user_sanctions` enforced on writes; unique (reporter, target). |
| C-08 [CM-8] | Payments / refund | After an approved refund, replaying the original verify triple (or a redelivered `payment.captured` webhook) re-marks the order paid and reactivates the enrollment. Settle short-circuits only on `status=='paid'`. | marketplace.py:543-586, 596-627, 666-667; admin_marketplace.py:383-389 | Buy → refund → re-POST `/marketplace/resources/{id}/verify` | Settle only from `created`/`pending`; refuse `refunded`/`failed`; add regression test. |
| L-02 [LP-C-1/2, LP-T-19] | Submit idempotency → inflated counts | `_finalize_submission` flips status with `.eq("id")` only: no `status='in_progress'` predicate and no lock. Concurrent submits, or a submit racing the sweeper, both finalize, double-emit `ATTEMPT_SUBMITTED` and insert two `mock_tests` rows (index is non-unique). Duplicates feed at least 8 readers: weekly review, mission control, planner, timeline, report cards, behaviour, admin KPIs, legacy mastery. Mastery itself is protected by the claim RPC and the audit unique key. | mock_engine.py:1197-1247, 1110-1121, 1690-1731; 148:19 | Double-click Submit / network retry | Conditional update, 0 rows = already submitted; new migration: dedupe + partial unique `mock_tests(mock_attempt_id)`; or one `FOR UPDATE` RPC. |
| L-03 [LP-C-5, LP-T-1] | Anon→auth merge drops progress | The merge RPC re-keys only `profiles`, `aspirant_*` and persona answers. It deletes the anon certifications, experience and credentials without copying them. It then deletes the anon profile and auth user, which cascades `mock_attempts`, `user_topic_mastery`, trap drills and the rest. Anonymous users can reach `/app/study` (`get_current_user` allows them; ProtectedRoute checks only `isAuthed`). | 128:147-314 (deletes :301-311); merge_claim.py:136-152; core/auth.py:176-205; ProtectedRoute.jsx:22-26; 135:95 | Guest takes a mock → Google conflict → consume claim → progress gone | New migration: v2 RPC re-keys progress tables with per-unique-index conflict rules; or block study writes for anon. |
| L-03b [LP-F-3/4, LP-T-22] | Merge claim frontend | The token is consumed only on the Google OAuth return (AuthCallback). Phone-OTP login never consumes it. On any consume error, including 5xx or network, the token is cleared with no retry. Navigation does not await the merge, so the landing page shows pre-merge progress. The token travels in a URL query param. | Login.jsx:50-52, 108-121; AuthCallback.jsx:102-123; GoogleLinkBanner.jsx:38 | Conflict → login via phone OTP | Shared post-auth drain hook; clear only on 2xx or definitive 4xx; await then refetch; pass the token via sessionStorage, not the URL. |
| L-04 [LP-C-4, LP-T-7] | Trap-drill integrity | Client-supplied `is_correct`, `topic_id` and `question_id` are stored verbatim: no exam/verified/answer check, no idempotency, no batch cap. They feed streaks, adaptive ranking and the mastery shadow. One bad FK silently drops the batch. The comment at attempt_evidence.py:44-45 ("server computes is_correct") is false. | exam_intelligence.py:1154-1215; trap_drill.py:377-424 | POST `{is_correct:true}` repeatedly | Grade from `pyq_options` server-side; take topic from the verified primary tag; unique `(user_id, drill_seed, question_id)`; cap the batch. |
| L-05 [LP-C-3] | Score % shown wrong | The analytics summary uses `score/total_question_count` and always deducts negative marks, ignoring `negative_marking=false`. `_build_result` prefers the summary over the correct finalize value. 2-mark questions (UPSC GS, SSC) can show up to 200%. | attempt_analytics/scoring.py:20-21, 45; mock_engine.py:1041, 1103, 1458 | Template with marks ≠ 1, or `negative_marking=false` and `marks_per_wrong>0` | Use summed marks as the denominator and respect the flag, or read score from `mock_attempts`; add a marks=2 test. |
| L-06 [LP-T-2] | Report card numbers always 0 | `_compute` selects `mock_tests.trust_label`, a column that exists in no migration. `_safe` swallows the error, so `mocks_taken`/`mocks_reviewed` are always 0, `mock_review_score` is None, and persisted cards keep those values. | report_cards.py:416 (verified) | Any user with mocks this week | Drop the column from the select; stop swallowing select errors. |
| L-07 [LP-F-1, LP-T-17] | Report card frozen | `get_report_card` returns the persisted row whenever one exists, and no job recomputes it. The current week freezes at first read (comment at :514 claims otherwise). `trust_label` is hard-coded `platform_verified`. Invalid `?date=` returns 500. | report_cards.py:505, 514, 520-536; study_os.py:1452, 1468 | Open Monday, study all week, reopen: Monday's numbers | Recompute while `period_end >= today`; persist closed periods only; 400 on a bad date. |
| L-08 [LP-F-2/7, LP-T-6] | Progress trend wrong | mock-trend sorts ascending with `limit(100)` and ignores `days`, so it freezes after 100 attempts. It mixes PYQ practice, English drills and full mocks across exams. `time_used_sec` is hard-coded 0. No error or empty state. | study_os.py:1000-1021; pyq_practice.py:832-842; StudyProgressHub.jsx:15-22 | User with >100 attempts, or any practice drill | Order desc + limit, then reverse; filter kind and exam_id; apply `days`; add error/empty states. |
| L-09 [LP-F-5, LP-T-14] | Revision SRS forks | `POST /revision/{id}/complete` has no status guard. Each call inserts another scheduled row. Buttons have no busy state. No tests exist. | revision.py:144-193; Revision.jsx:36-40, 109-112 | Double-click "Good" | `.eq("status","scheduled")`, insert next only if a row updated; disable while busy. |
| L-10 [LP-T-8] | Stuck attempt (if scheduler off) | `start_attempt` returns 409 on any `in_progress` row without checking `expires_at`. The 409 has no attempt id, and there is no abandon or list-active endpoint. Expiry is cleared only by the sweeper, which needs `ENABLE_SCHEDULER=true` (default false). | mock_engine.py:677-688, 1250-1277; server.py:181-224; Mocks.jsx:296-300 | Start, close tab, wait past expiry, start again | Lazily auto-submit expired attempts in `start_attempt`; return the id and a resume CTA. |
| L-11 [LP-C-13, LP-T-4] | Integer answers broken (conditional) | The server counts only `selected_option_id`. The client counts numeric answers, so submit gets 409 "Some answers didn't save" in a loop, and mastery evidence treats integer answers as unattempted. | useAnswerSync.js:225-229; mock_engine.py:1218-1235; attempt_evidence.py:131; mastery_delta.py:52-53 | Integer question answered → submit | Count `selected_option_id OR numeric_answer`. |

### P2

| ID | Area | Finding | Evidence | Fix sketch |
|---|---|---|---|---|
| L-12 [LP-C-7/8, LP-T-3] | Mastery | Two writers target the same NULL-scope row: the delta RPC (baseline 50, ±15, trust-weighted) and legacy `recompute_topic_mastery` (raw accuracy, full weight, no audit). `_load_current_mastery` keys rows by topic only, so the baseline can come from a different scope row. Roadmap picks the most recently updated row. | mastery.py:200-246; canonical.py:2436-2451; mastery_writer.py:252-258; 145:84-110; roadmap.py:249-281 | Retire the legacy writer or route it through the RPC at 0.3 trust; filter NULL scope. |
| L-13 [LP-C-9] | Mastery | `apply_mock_mastery_delta` reads without `FOR UPDATE`, so concurrent jobs lose a delta. | 145:84-104 | Atomic `mastery_score = clamp(mastery_score + delta)`. |
| L-14 [LP-C-10, LP-T-20] | Error patterns | A new row is inserted per signal on every retry, inflating `frequency_count` and the Mistakes page. | mastery_writer.py:197-201, 326-345 | Unique key `(user, topic, error_type, attempt_id)`; upsert/ignore. |
| L-15 [LP-C-19] | Broken column | `mock_tests.taken_at` does not exist (the column is `attempted_at`). Admin KPI `mocks_taken_7d` is always 0, and the mock-analytics user report fails. | admin_kpis.py:36-44, 70 (verified); reports.py:134-138 | Use `attempted_at`. |
| L-16 [LP-C-11, LP-T-9] | Analytics duplicates | `unique(attempt_id, topic_id, microtopic_id)` treats NULLs as distinct, so every recompute (retry, late events) inserts duplicates and the heatmap double-counts. | 137:32-44; service.py:82-84 | New migration: dedupe + `NULLS NOT DISTINCT` (check PG version, OP-9). |
| L-17 [LP-C-17, LP-F-6] | Flashcard SRS | Non-atomic read-modify-write with no idempotency. A double-tap applies `schedule()` twice. No busy guard, no error handling, no tests. | flashcards.py:271-311; FlashcardsDeck.jsx:101-116 | Client review id + unique index; disable while rating. |
| L-18 [LP-C-18] | Mistake-book SRS | `interval_days=0` is always passed, lapses increment reps, and a lapse never reverts "mastered". | mistakes.py:229-251 | Persist ease/interval/reps; reset on lapse. |
| L-19 [LP-C-16, LP-F-15, LP-T-16] | IST boundary | Every "today", streak and week boundary is UTC or server-local. No Asia/Kolkata handling anywhere in Study OS. Activity between 00:00 and 05:30 IST counts for the previous day. Week windows use `lte`, so midnight rows land in two weeks. | mission_control.py:308-319, 894-914; planner.py:146; weekly_review.py:56-63; trap_drill.py:464-485; revision.py:107; Revision.jsx:14 | One `ist_today()` helper used on both sides; half-open windows. |
| L-20 [LP-C-6] | Anon cleanup | Cron deletes anon profiles 30 days after `created_at`, ignoring activity, so a daily guest loses everything. | anonymous_cleanup.py:31-42 | Key the cleanup on last activity. |
| L-21 [LP-F-11] | Mistakes page | Passes the wrong prop to `AccuracyHeatmap` (always empty). Accuracy is fabricated (`100 - count*5`). Raw `error_type` codes and question UUIDs are shown. Page is in the sidebar. | Mistakes.jsx:7-10; AccuracyHeatmap.jsx:4 | Remove the fake heatmap; map labels; resolve titles. |
| L-22 [LP-F-8] | Mission control | Backend returns 200 + `meta.degraded` on failure. The frontend ignores it and shows "No active plan … Create plan". | study_os.py:643-660; StudyHome.jsx:514-536 | Render error/retry on `degraded`, or return 503. |
| L-23 [LP-F-12] | Internal-state leakage (CLAUDE.md rule) | Learner copy shows "trust · preview", "Trust: platform_verified", "ask an admin to lock topics in /admin/exam-intelligence", and the `exam_start` field name. | WeeklyReview.jsx:85, 194-209; ExamCycleTimeline.jsx:130; CycleProgressRail.jsx:64; NextRecommendedActions.jsx:63; ExamContextCard.jsx:76-87 | Rewrite as learner copy. |
| L-24 [LP-T-10] | Roadmap dependency | Roadmap score/attempts/mastered/weak, high-yield coverage and Mistakes all depend on mastery writes that only happen when the flag is `live`. With the flag at shadow, "mastered" is unreachable. | mastery_writer.py:183-188; roadmap.py:279-388 | Product call: flip the flag (gate-blocked) or label the roadmap task-based. |
| L-25 [LP-T-11] | Dead / broken endpoints | `/reports/topic-recovery` selects non-existent audit columns (500). `subject_mastery_snapshots` has no migration; the export type is user-selectable and always fails. | study_os.py:1201-1216; reports.py:117-179, 295 | Delete the endpoints; drop or back the export type. |
| L-26 [LP-T-18] | Titles | Behaviour snapshots are written only when Compare is opened, so titles track visit frequency, not study. | behavior_scores.py:425; study_compare.py:314, 386; titles.py:73-104 | Nightly IST snapshot job. |
| L-27 [LP-T-12] | Hours | Weekly hours sum never-stopped sessions, and every session gets its *planned* duration, so stopping early earns full credit. Today's-task loader limits 200 before filtering to today. | mission_control.py:793-822, 936-1050; canonical.py:2058-2115 | Actual duration at stop (capped); filter `ended_at`; filter the date in SQL. |
| L-31 [LP-F-9/10/13/14/16/17] | Frontend states & mutations | MockResult/MockReview have no catch (stuck on "Loading…"). Progress and Mistakes have no error UI. After a failed submit the timer freezes, auto-submit fails silently, and a 503 arrives after the status already flipped. WeeklyReview period-switch race and fake zeros. Log-mock double-submit. Logged-mock exam list comes from `/api/recruitments` (entity-rule violation). | MockResult.jsx:47-108; MockReview.jsx:53-107; MockAttemptShell.jsx:153-173, 465-510; api/mock_engine.py:232-247; WeeklyReview.jsx:48-151; Mocks.jsx:124-205 | Four-state contract; restart timer; 200 + `mastery_deferred`; abort token; `useApiAction`; source the list from exams. |
| L-32 [LP-T-5] | TCS shell | Section expiry posts `enter-section` with `{}`, which returns 422 because `section_index` is required, so the section never advances server-side. | TcsIonAttemptShell.jsx:111; api/mock_engine.py:58-59, 158-170 | Send `section_index`. |
| L-33 [LP-C-14] | Manual breakdowns | Delete runs inside `_safe`, then insert proceeds anyway, so a delete failure doubles the breakdowns. | canonical.py:2437-2449 | Abort on delete failure / one RPC. |
| L-34 [LP-C-15, LP-T-23] | Stale on content correction | Changing or un-verifying a PYQ never regrades attempts or reverses mastery deltas. The review page still shows the snapshot explanation (no verified check). Trap-drill rows cascade on PYQ delete. | 184:614-630; 186:255-306; mock_engine.py:1650; 106 FKs | Regrade job keyed by `pyq_question_id` with compensating deltas; hide unverified explanations. |
| L-35 [LP-C-12] | Mastery uniqueness | No unique index for "exam set, phase NULL". The legacy find-then-insert races. | 033:59-65; mastery.py:79-111 | Third partial unique index after dedupe. |
| C-09 [CM-9] | Mentor gating | Paid orders go against a hard-coded catalogue of fictitious mentors. `mentor_id` is NULL, so nobody can fulfil them. Cancelling a captured booking issues no refund. `/community/mentors` ignores `mentor_verification`. | placeholders.py:29-34; accountability.py:101-301; community_runtime.py:770-838 | Gate on `status='approved'`; remove the seed from the paid path; refund on cancel. |
| C-10 [CM-10] | Leaderboard privacy | Service-role read assumes RLS, so non-opt-in and admin-hidden rows are returned. Latent while the builders have no caller. | study_compare.py:65-66, 153; leaderboards.py:236-251 | Filter in Python or use a user-scoped client. |
| C-11 [CM-11] | PII / blocking | The legacy forum serves `profiles.full_name` unauthenticated. The community forum shows the raw author UUID as the name, and that UUID is exactly what partner invites take. No blocking feature exists. | canonical.py:1601-1675; community_runtime.py:215, 230, 690 | Display handle only; `user_blocks` table checked in invite, reply and notify. |
| C-12 [CM-12] | Session trust | RSVP inserts attendance into any session, which then lets the user end another group's session. Self-declared focus upgrades trust to 0.90. RLS lets users write `presence_minutes`. | social_sessions.py:178-316; community_runtime.py:534-545; 070:246-255; trust_weights.py:170-185 | Membership checks; server-side focus; drop the ssa write policies. |
| C-13 [CM-13] | Abuse | `community_votes` has no unique key and uses read-then-write (double-count). No rate limits on any community endpoint. | 018:123-130; community_runtime.py:411-428 | Partial unique indexes; rate limits on post, reply, report, invite. |
| C-14 [CM-14] | Broken admin hop | The resource review queue selects non-existent columns (`summary`, `exam_slug`, `created_by`). `_safe` returns empty, so contributions can never be approved. Stub tests hide it. | admin_community_governance.py:816-821, 919 | Select `contributed_by`/`exam`. |
| C-15 [CM-15] | Verified-only leak | `resource_detail` serves `pending_review` resources to anyone. | community_runtime.py:1088-1094 | Restrict to contributor or admin. |
| C-16 [CM-16] | Wrong-thread write | A non-UUID thread ref falls back to the oldest visible thread. | community_runtime.py:79-88, 380 | Return 404. |
| C-17 [CM-17] | Dead controls | `frozen_at` and `partner_rematch_blocks` are never enforced. | grep | Enforce in join, session and partner request. |
| C-21 [CM-21] | Paywall (out of slice) | Notes Pro gate reads `plan` from client-writable `user_metadata`. | auth.py:196; notes.py:23-25 | Read from app_metadata or subscriptions. |

### P3

| ID | Finding | Evidence |
|---|---|---|
| L-28 [LP-F-25, LP-T-13] | `streak_days` counts distinct days (not consecutive), capped at 7, with no consumer. Unlimited concurrent focus sessions are allowed. | canonical.py:2058-2151 |
| L-29 [LP-T-15] | Task un-toggle writes status `pending`, which is not in `TASK_STATES`. | canonical.py:1974-1990 |
| L-30 | Mistake journal API has no UI (`mistakesService` unused). | studyToolsService.js:28-39 |
| L-36 [LP-C-21] | Unordered capped reads (2000 / 20000 limits) and unbounded per-user loads. | mastery.py:120-150; trap_drill.py:451; mastery_writer.py:252-262 |
| L-37 [LP-C-22] | `now_year=2026` is hard-coded, so recency decay freezes from 2027. | mastery_delta.py:30 |
| L-38 [LP-C-23] | `negative_marks or marks_per_wrong` treats an explicit 0 as unset. | mock_engine.py:1357; scoring.py:21 |
| L-39 [LP-C-24] | SRS docstring contradicts the code for rating 3. | srs.py:11, 73-79 |
| L-40 [LP-F-18/19/20/21/22/23] | Raw `api.post` mutations bypass `useApiAction`. Report-card error branch is unreachable. Platform-mock launch is hard-coded to IBPS. Dead `__attemptEventBus` telemetry. Raw exception strings reach `alert`. "0% / 0%" empty state. `navigate()` during render. | StudyHome.jsx:493-568; Mocks.jsx:289-338; attemptEventBus.js:5-18; mock_engine.py:285-289; StudyProgressHub.jsx:22 |
| L-41 [LP-F-24, LP-T-24] | CLAUDE.md surface map is wrong: `/api/mastery/*`, `/api/progress/*` and `/api/review/*` do not exist. Actual: `/api/study/reports/mock-trend`, `/api/study/progress/roadmap`, `/api/study/report-card*`. | server.py:352-437 |
| C-18 [CM-18] | Broken hops: create-channel route missing (CommunityScreen:1109); mentor-earnings role `mentor` unreachable; partner `/respond` has no UI; RPC `increment_forum_post_reply_count` undefined; `youVoted` never set; self-referential RLS on `sgm`/`ssa` select (recursion risk). | as cited in CM-18 |
| C-19 [CM-19] | Notifications: no `dedupe_key` (invite spam); email link `/app/exams/None`; check-in notifies the poster themselves. | community_runtime.py:139-153, 504; dispatcher.py:155 |
| C-20 [CM-20] | `_audit` swallows failures; moderation update and its event are not atomic; no unhide path. | community_runtime.py:108-124; admin_moderation.py:350-362 |

Clean checks (no finding):
- Answer-save idempotency: `client_seq` plus a unique `(attempt_id, question_id)`.
- One active attempt per user/template (`uq_mock_attempts_active`).
- Divide-by-zero guarded throughout.
- Skipped vs wrong handled correctly.
- Mock projection uses the verified primary tag only, at both query and loop level (pyq_mock_projection.py:141-188).
- Merge-claim replay protection: `FOR UPDATE`, `consumed_at` and a unique hash.
- Mastery FKs point to `public.exams`.
- Role is read from `app_metadata` only.
- Admin gates use `require_admin`/`_require_perm`.
- `book_mentor` signature and replay checks.
- No `dangerouslySetInnerHTML` on community surfaces; `sourceUrl` is an `HttpUrl`.
- Pydantic length limits on community bodies.
- No file uploads in community.

---

## 3. E2E traces (compact)

- **Mock attempt:** Mocks.jsx:292 → `attempts/start` (api/mock_engine.py:129 → mock_engine.py:655). Answer: useAnswerSync → `/answer` → `save_answer` :861-958 (client_seq guard). Submit: MockAttemptShell.jsx:498 → api:218 → `submit_attempt` :1197 → `_finalize_submission` :1015-1158 (**unguarded flip**) → `_emit_mock_tests_row` :1690 → `compute_and_persist` :1241 → mastery flag → MasteryWriter. Result: MockResult.jsx:48/52 → :1280 / :1472 (**summary % preferred**).
- **Mastery:** submit → `claim_mock_mastery_retry` → `process_attempt_sync` (mastery_writer.py:104) → evidence (attempt_evidence.py:80-141, primary-tag topic from snapshot) → floors → shadow → (live only) RPC `apply_mock_mastery_delta`, error patterns, correction drafts. Readers: roadmap.py:168, planner.py:758, report_cards.py:274.
- **Progress tab:** StudyProgressHub.jsx:15 → study_os.py:1000 (asc, limit 100). SyllabusRoadmap.jsx:248/252 → `/study/target-exam`, `/progress/roadmap` → roadmap.py:98 `load_roadmap_inputs` → `derive_roadmap` :306. Handles all states.
- **Report card:** WeeklyReview.jsx:50 → study_os.py:1445 → report_cards.py:522 (cached row, otherwise `_compute` :412-519 with the **bad `trust_label` select**).
- **Trap drill:** TrapDrillModal.jsx:137 → exam_intelligence.py:1168 → trap_drill.py:375-424 (**client `is_correct`**) → shadow. Streak: TrapDrillLauncher.jsx:44 → :1275 → trap_drill.py:427-505.
- **Revision:** Revision.jsx:36 → revision.py:144 (**unguarded insert**).
- **Merge claim:** GoogleLinkBanner.jsx:30 → create (merge_claim.py:64) → `/login?merge_claim=` → Login.jsx:51 stash → **AuthCallback.jsx:102 only** → consume → RPC 128:83-323 (**profile-only re-key, cascade deletes**).
- **Community thread/reply/vote:** CommunityScreen.jsx:1006/885/520 → community_runtime.py:340-484 (service-role insert; author UUID as name; reply allowed on hidden threads; vote read-then-write).
- **Report → moderation:** ResourcesScreen.jsx:139 → `/community/resources/{id}/report` → `community_resource_reports` → **never read by ModerationQueue** (which reads `moderation_items`).
- **Partner:** PartnersScreen.jsx:589 → :694-712 → `request_partner` → `_notify`; accept `/respond` (:719) **has no UI**.
- **Resource contribute:** ResourcesScreen.jsx:606 → :1135 `pending_review` → ResourcesReviewQueue.jsx:33 → governance :816 (**bad columns → empty queue**).
- **Paid marketplace:** checkout → verify (marketplace.py:596) → `_settle_paid_order` :543 (**no refunded guard**).

---

## 4. Test coverage gaps (Step 4)

Untested critical paths:
- Revision SRS (no backend or frontend test).
- Flashcard review.
- Concurrent submit / `mock_tests` dedupe.
- Report card `_compute` (L-06/L-07).
- `/reports/mock-trend`, `/reports/mistakes`.
- Mistakes page.
- MockResult/MockReview error states.
- Timer after a failed submit.
- Phone-OTP merge and token loss on consume failure.
- Mastery reflected on Progress after a submit (no FE/E2E test).
- Any `pg_policies`/RLS test for community or attempt tables (`supabase/tests` has none).
- Counter RPC grants.
- Refund → verify replay.
- Private, removed or frozen group join.
- Partner request tampering.
- Legacy forum hidden filter.
- Concurrent vote.
- Leaderboard opt-in on read.
- Mentor verification gating.
- Report → moderation queue integration.
- Admin governance tests use stubs, which mask C-14.

Existing coverage, by area:
- **Answer save/submit:** MockAttemptShell.* tests, `test_answer_save_idempotency.py`, E2E `attempt-happy-path`/`answer-save-failure`/`submit-review-navigation`.
- **Scoring:** `test_mock_integer_scoring.py`, `test_mock_correctness_*`.
- **Mastery:** `test_mastery*.py`.
- **Roadmap:** `test_roadmap.py`, `SyllabusRoadmap.test.jsx`.
- **Merge claim:** `test_merge_claim.py` (backend), `AuthCallback.test.jsx` (happy path).
- **Community:** `test_community_runtime.py`, `test_partner_consent_lifecycle.py`.
- **Security / payments:** `test_security_authz_hardening.py` (mentor payment, end_session), marketplace webhook/checkout/admin tests.

---

## 5. NEEDS-OPERATOR

| # | Check | Confirms |
|---|---|---|
| OP-1 | `select c.relname, c.relrowsecurity from pg_class c join pg_namespace n on n.oid=c.relnamespace where n.nspname='public' and c.relname in ('forum_categories','forum_posts','forum_comments','forum_post_upvotes','forum_comment_upvotes','forum_saved_posts','forum_reputation','forum_reports','community_spaces','community_channels','community_threads','community_replies','community_votes','community_reports','partner_rematch_blocks','mentor_verification','study_group_members','social_session_attendance');` then `select tablename, policyname, cmd, roles, qual, with_check from pg_policies where tablename in (<same>, 'accountability_partner_requests') order by 1,2;` | C-01, C-03, C-04 |
| OP-2 | `select grantee, table_name, privilege_type from information_schema.role_table_grants where table_schema='public' and grantee in ('anon','authenticated') and table_name in ('mock_attempts','mock_attempt_responses','mock_question_options','user_topic_mastery','user_topic_error_patterns', <OP-1 list>);` plus `pg_policies` for the same tables | L-01, L-01b, C-01 |
| OP-3 | `select p.proname, has_function_privilege('anon',p.oid,'execute'), has_function_privilege('authenticated',p.oid,'execute') from pg_proc p where p.proname like 'community_inc_%' or p.proname='accept_partner_request';` | C-02 |
| OP-4 | `select version from supabase_migrations.schema_migrations order by version;` — were `migrations_legacy/` applied? Does `public.current_user_is_community_admin` exist? | C-01 severity |
| OP-5 | Render env: `FF_MOCK_MASTERY_WRITES`, `FF_MOCK_MASTERY_LIVE_USER_IDS`, `ENABLE_SCHEDULER`; `select flag_state, count(*) from mock_mastery_shadow group by 1;` | L-10, L-12–14, L-24 |
| OP-6 | `select mock_attempt_id, count(*) from mock_tests where mock_attempt_id is not null group by 1 having count(*)>1;` | L-02 |
| OP-7 | `select count(*) from mock_attempts where status='in_progress' and expires_at < now();` | L-10 |
| OP-8 | `select count(distinct a.user_id) from mock_attempts a join auth.users u on u.id=a.user_id where u.is_anonymous;` (repeat for `study_tasks`, `user_topic_mastery`, `user_trap_drill_attempts`, `flashcards`); `select tables_merged from profile_merge_audit order by ran_at desc limit 20;` | L-03 |
| OP-9 | `select attempt_id, topic_id, microtopic_id, count(*) from mock_attempt_topic_breakdown group by 1,2,3 having count(*)>1;` and `show server_version;` | L-16 |
| OP-10 | `select user_id, topic_id, exam_id, exam_phase_id, count(*) from user_topic_mastery group by 1,2,3,4 having count(*)>1;` and `... group by user_id, topic_id having count(*)>1;` | L-12, L-35 |
| OP-11 | `select user_id, topic_id, error_type, count(*) from user_topic_error_patterns group by 1,2,3 having count(*)>1 order by 4 desc limit 50;` | L-14 |
| OP-12 | `select column_name from information_schema.columns where table_name='mock_tests' and column_name in ('taken_at','attempted_at','trust_label');` and `select to_regclass('public.subject_mastery_snapshots');` | L-06, L-15, L-25 |
| OP-13 | `select column_name from information_schema.columns where table_name='community_resources' and column_name in ('summary','exam_slug','created_by','contributed_by','exam');` | C-14 |
| OP-14 | `select count(*) from user_trap_drill_attempts t join pyq_options o on o.id=t.option_id where o.is_correct is distinct from t.is_correct;` | L-04 |
| OP-15 | `select question_type, count(*) from mock_question_bank where reviewer_status in ('reviewed','locked') group by 1;` | L-11 |
| OP-16 | `select user_id, source_id, scheduled_for, count(*) from revision_items where status='scheduled' group by 1,2,3 having count(*)>1;` | L-09 |
| OP-17 | `select user_id, count(*) from mock_attempts where status='submitted' group by 1 having count(*)>100;` | L-08 |
| OP-18 | `select o.id from marketplace_orders o join marketplace_refunds r on r.order_id=o.id where r.status='processed' and o.status='paid';` plus active `enrollments` with a processed refund | C-08 |
| OP-19 | `select indexdef from pg_indexes where tablename='community_votes';` and `select thread_id,user_id,count(*) from community_votes group by 1,2 having count(*)>1;` | C-13 |
| OP-20 | `select count(*) from mentor_bookings where payment_status='captured' and mentor_id is null;` and Razorpay key mode on Render | C-09 |
| OP-21 | `select count(*) from mock_attempt_responses r join pyq_questions q on q.id=(r.question_snapshot->>'pyq_question_id')::uuid where q.reviewer_status<>'verified';` | L-34 |
| OP-22 | `select status, count(*) from study_tasks group by 1;` | L-29 |
| OP-23 | `select 1 from pg_proc where proname='increment_forum_post_reply_count';` | C-18 |

---

## 6. Not covered / uncertain

- Whether `migrations_legacy/` was applied live. This decides C-01 between P0 and lower (OP-4).
- Live grants decide L-01/L-01b (OP-2).
- Not traced in depth:
  - `weekly_review.py` internals and planner scoring
  - calibration and self-assessment writes
  - writing-practice (EWP) mastery outbox
  - current-affairs and calc-gym attempt runtimes
  - descriptive attempts
  - `behavior_scores` formulas and `peer_benchmark`
  - generated-mock / `start_pyq_practice`
  - `TcsIonAttemptShell` submit and `useAnswerSync` internals
  - `/app/today` hooks
  - `Subjects.jsx`, `StudyLearningHub.jsx`, `StudyPlan.jsx`, the descriptive Progress surface
- Community not fully traced:
  - the `/study/social/*` and `/accountability/partners|groups` duplicate routers, beyond join/start/check-in/end
  - marketplace `/resources/{id}/access` gating (trusted from test name)
  - admin_study_os social console 2200-2460 (partial)
- CSAT → shared-QRE subject roll-up was not verified in data. Mastery is keyed per topic.
- `user_id` + time index coverage on `user_trap_drill_attempts`, `flashcard_reviews` and `study_sessions` was not checked.
- E2E (Playwright) coverage for community was not checked.
- Unverified: whether plan regeneration creates a new `study_plans` row. If it does, weekly completed-task counts would reset mid-week.
