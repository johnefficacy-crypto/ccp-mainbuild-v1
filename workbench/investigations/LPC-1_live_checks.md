# LPC-1 — live database checks (SEC-OP-1, SEC-OP-2)

- Run against: PRODUCTION Supabase (SQL editor), read-only catalog queries
- Run date: 2026-12-01
- Audit under test: `workbench/investigations/LPC-1_audit.md` (re-run on main `9a6ac664`)
- Scope: direct PostgREST access with the public anon key / an authenticated user JWT. The FastAPI backend uses the service role and bypasses RLS, so API-layer findings (L-02 double submit, C-08 refund replay, API-side check-in visibility) are NOT tested here.

## Verdict

| Finding | Live verdict | Evidence |
|---|---|---|
| C-01 community tables without RLS (audit P0) | CLEARED | SEC-OP-1 Q1/Q2 empty: every `public` table has RLS on. `mentor_verification`, `forum_*`, `community_*` are RLS-on with zero policies (SEC-OP-2 Q7) = deny-all to clients. |
| L-01 / L-01b users edit own scores / mastery | CLEARED at DB level | `mock_attempts`, `mock_attempt_responses`, `user_topic_mastery` have owner SELECT only (Q5); summary/breakdown tables deny-all (Q7). |
| `review_pyq_paper` callable via RPC | CLEARED | Q11: no anon/authenticated EXECUTE. |
| `essay_themes` without RLS (open item) | CLEARED | RLS on, zero policies (Q7) = deny-all. |
| Definer views readable by anon | NEW — CONFIRMED | Q6: `v_notification_feed`, `kpi_latest_v`, `v_admin_queue_review`, `admin_courses_needing_delivery_review` are `security_invoker=false` with anon + authenticated SELECT → RLS bypassed. |
| Answer-key / corpus exposure | CONFIRMED | Q5: `mock_question_bank_read_verified` on role `public` — anon can read every verified/live/published question row. |
| C-04 self-join as owner | CONFIRMED | Q3 `sgm_self_join` / `agm_self_join` check only `user_id`; Q9 `study_group_members_role_check` allows `owner`; `accountability_group_members.role` has no CHECK; no `max_members` enforcement; Q10 no triggers. Private / invite / frozen / full groups joinable. |
| C-04 re-join after admin removal | DEPENDS ON CODE | Q9 `UNIQUE (group_id, user_id)` + no member UPDATE policy blocks it if removal sets `status='removed'`; open if removal DELETEs the row. |
| Creator undoes admin freeze | NEW — CONFIRMED | Q3 `sg_creator_update` lets the creator write `frozen_at`, `frozen_by`, `frozen_reason`, `status` (Q8). |
| C-03 non-consensual pairing | CONFIRMED | Q3 `apr_requester_write` checks only `requester_id`; Q8/Q9 `status` has no CHECK → insert `status='accepted'` for any partner. `apr_recipient_update` lets recipient rewrite `requester_id`. No unique constraint → request spam. Server RPC `accept_partner_request` exists but is bypassed. |
| L-04 trap drill verdict | CONFIRMED (DB side too) | Q5 `user_trap_drill_attempts_insert_own`: client inserts own attempts with arbitrary values. |
| Self-attest / edit attempts | PROBABLE | Q5 `msv_owner_insert` (`mock_score_verification`), `descriptive_attempts_owner_update`. Column-level impact not yet checked. |
| Vote privacy | CONFIRMED | Q3 `crv_public_read` exposes every `community_resource_votes` row incl. `user_id` to anon. |
| `is_admin(uid)` anon-callable | LOW | Q11: lets anyone probe whether a uuid is admin. Authenticated EXECUTE is needed by policies; anon is not. |
| Other client-executable SECURITY DEFINER functions | HARMLESS | `ca_guard_bundle_membership_mutation`, `fn_enqueue_eligibility_for_new_recruitment`, `fn_invalidate_pyq_projection`, `fn_profiles_protect_privileged_columns` are trigger functions, not RPC-callable. |

Note: SEC-OP-2 Q7 output stopped at 100 rows (`mock_mastery_shadow`). Re-run with `AND c.relname > 'mock_mastery_shadow'` for the remainder if needed.

Next: SEC-FIX-1 (single forward migration) after decisions D1–D7 are locked.

---

# Raw output


## SEC-OP-1 (queries + results)

```text
-- SEC-OP-1  (Supabase SQL editor, PRODUCTION, run each Qn separately)

-- Q1: public tables/partitions with RLS OFF
SELECT c.relname AS table_name, c.relrowsecurity, c.relforcerowsecurity
FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname = 'public' AND c.relkind IN ('r','p') AND NOT c.relrowsecurity
ORDER BY 1;

Success. No rows returned


-- Q2: what anon / authenticated can do on those RLS-off tables
SELECT g.table_name, g.grantee, string_agg(g.privilege_type, ',' ORDER BY g.privilege_type) AS privs
FROM information_schema.role_table_grants g
JOIN pg_class c ON c.relname = g.table_name
JOIN pg_namespace n ON n.oid = c.relnamespace AND n.nspname = g.table_schema
WHERE g.table_schema = 'public' AND g.grantee IN ('anon','authenticated')
  AND c.relkind IN ('r','p') AND NOT c.relrowsecurity
GROUP BY 1,2 ORDER BY 1,2;
Success. No rows returned



-- Q3: policies on community / partner / group / mentor tables
SELECT tablename, policyname, cmd, roles, qual, with_check
FROM pg_policies
WHERE schemaname = 'public'
  AND tablename ~ '(forum|communit|partner|group|mentor|check_?in)'
ORDER BY 1,2;
[
  {
    "tablename": "accountability_group_members",
    "policyname": "agm_self_join",
    "cmd": "INSERT",
    "roles": "{public}",
    "qual": null,
    "with_check": "(auth.uid() = user_id)"
  },
  {
    "tablename": "accountability_group_members",
    "policyname": "agm_self_select",
    "cmd": "SELECT",
    "roles": "{public}",
    "qual": "(auth.uid() = user_id)",
    "with_check": null
  },
  {
    "tablename": "accountability_group_members",
    "policyname": "agm_service_role_all",
    "cmd": "ALL",
    "roles": "{service_role}",
    "qual": "true",
    "with_check": "true"
  },
  {
    "tablename": "accountability_groups",
    "policyname": "ag_authenticated_select",
    "cmd": "SELECT",
    "roles": "{authenticated}",
    "qual": "(is_active = true)",
    "with_check": null
  },
  {
    "tablename": "accountability_groups",
    "policyname": "ag_service_role_all",
    "cmd": "ALL",
    "roles": "{service_role}",
    "qual": "true",
    "with_check": "true"
  },
  {
    "tablename": "accountability_partner_requests",
    "policyname": "apr_recipient_update",
    "cmd": "UPDATE",
    "roles": "{public}",
    "qual": "(auth.uid() = partner_id)",
    "with_check": "(auth.uid() = partner_id)"
  },
  {
    "tablename": "accountability_partner_requests",
    "policyname": "apr_requester_write",
    "cmd": "INSERT",
    "roles": "{public}",
    "qual": null,
    "with_check": "(auth.uid() = requester_id)"
  },
  {
    "tablename": "accountability_partner_requests",
    "policyname": "apr_self_select",
    "cmd": "SELECT",
    "roles": "{public}",
    "qual": "((auth.uid() = requester_id) OR (auth.uid() = partner_id))",
    "with_check": null
  },
  {
    "tablename": "accountability_partner_requests",
    "policyname": "apr_service_role_all",
    "cmd": "ALL",
    "roles": "{service_role}",
    "qual": "true",
    "with_check": "true"
  },
  {
    "tablename": "affiliate_partners",
    "policyname": "ap_auth_select_active",
    "cmd": "SELECT",
    "roles": "{authenticated}",
    "qual": "(status = 'active'::text)",
    "with_check": null
  },
  {
    "tablename": "affiliate_partners",
    "policyname": "ap_service_role_all",
    "cmd": "ALL",
    "roles": "{service_role}",
    "qual": "true",
    "with_check": "true"
  },
  {
    "tablename": "community_resource_reports",
    "policyname": "crr_reporter_insert",
    "cmd": "INSERT",
    "roles": "{public}",
    "qual": null,
    "with_check": "(auth.uid() = reporter_id)"
  },
  {
    "tablename": "community_resource_reports",
    "policyname": "crr_reporter_read_own",
    "cmd": "SELECT",
    "roles": "{public}",
    "qual": "(auth.uid() = reporter_id)",
    "with_check": null
  },
  {
    "tablename": "community_resource_reports",
    "policyname": "crr_service_role_all",
    "cmd": "ALL",
    "roles": "{service_role}",
    "qual": "true",
    "with_check": "true"
  },
  {
    "tablename": "community_resource_votes",
    "policyname": "crv_owner_manage",
    "cmd": "ALL",
    "roles": "{public}",
    "qual": "(auth.uid() = user_id)",
    "with_check": "(auth.uid() = user_id)"
  },
  {
    "tablename": "community_resource_votes",
    "policyname": "crv_public_read",
    "cmd": "SELECT",
    "roles": "{public}",
    "qual": "true",
    "with_check": null
  },
  {
    "tablename": "community_resources",
    "policyname": "cr_public_read_approved",
    "cmd": "SELECT",
    "roles": "{public}",
    "qual": "((status = 'approved'::text) OR (auth.uid() = contributed_by))",
    "with_check": null
  },
  {
    "tablename": "community_resources",
    "policyname": "cr_service_role_all",
    "cmd": "ALL",
    "roles": "{service_role}",
    "qual": "true",
    "with_check": "true"
  },
  {
    "tablename": "mentor_bookings",
    "policyname": "mb_mentor_read",
    "cmd": "SELECT",
    "roles": "{public}",
    "qual": "(auth.uid() = mentor_id)",
    "with_check": null
  },
  {
    "tablename": "mentor_bookings",
    "policyname": "mb_owner_read",
    "cmd": "SELECT",
    "roles": "{public}",
    "qual": "(auth.uid() = user_id)",
    "with_check": null
  },
  {
    "tablename": "mentor_bookings",
    "policyname": "mb_self_select",
    "cmd": "SELECT",
    "roles": "{public}",
    "qual": "((auth.uid() = user_id) OR (auth.uid() = mentor_id))",
    "with_check": null
  },
  {
    "tablename": "mentor_bookings",
    "policyname": "mb_service_role_all",
    "cmd": "ALL",
    "roles": "{service_role}",
    "qual": "true",
    "with_check": "true"
  },
  {
    "tablename": "mentor_session_feedback",
    "policyname": "msf_mentor_insert",
    "cmd": "INSERT",
    "roles": "{public}",
    "qual": null,
    "with_check": "(auth.uid() = mentor_id)"
  },
  {
    "tablename": "mentor_session_feedback",
    "policyname": "msf_party_select",
    "cmd": "SELECT",
    "roles": "{public}",
    "qual": "((auth.uid() = mentor_id) OR (auth.uid() = mentee_id))",
    "with_check": null
  },
  {
    "tablename": "mentor_session_feedback",
    "policyname": "msf_service_role_all",
    "cmd": "ALL",
    "roles": "{service_role}",
    "qual": "true",
    "with_check": "true"
  },
  {
    "tablename": "mock_question_groups",
    "policyname": "mqg_admin_all",
    "cmd": "ALL",
    "roles": "{public}",
    "qual": "(( SELECT ((auth.jwt() ->> 'role'::text) = 'service_role'::text)) OR ( SELECT (((auth.jwt() -> 'app_metadata'::text) ->> 'role'::text) = ANY (ARRAY['admin'::text, 'super_admin'::text]))))",
    "with_check": "(( SELECT ((auth.jwt() ->> 'role'::text) = 'service_role'::text)) OR ( SELECT (((auth.jwt() -> 'app_metadata'::text) ->> 'role'::text) = ANY (ARRAY['admin'::text, 'super_admin'::text]))))"
  },
  {
    "tablename": "study_group_members",
    "policyname": "sgm_member_select",
    "cmd": "SELECT",
    "roles": "{public}",
    "qual": "((auth.uid() = user_id) OR (EXISTS ( SELECT 1\n   FROM study_group_members m2\n  WHERE ((m2.group_id = study_group_members.group_id) AND (m2.user_id = auth.uid()) AND (m2.status = 'active'::text)))))",
    "with_check": null
  },
  {
    "tablename": "study_group_members",
    "policyname": "sgm_self_join",
    "cmd": "INSERT",
    "roles": "{public}",
    "qual": null,
    "with_check": "(auth.uid() = user_id)"
  },
  {
    "tablename": "study_group_members",
    "policyname": "sgm_service_role_all",
    "cmd": "ALL",
    "roles": "{service_role}",
    "qual": "true",
    "with_check": "true"
  },
  {
    "tablename": "study_groups",
    "policyname": "sg_creator_update",
    "cmd": "UPDATE",
    "roles": "{public}",
    "qual": "(auth.uid() = created_by)",
    "with_check": "(auth.uid() = created_by)"
  },
  {
    "tablename": "study_groups",
    "policyname": "sg_creator_write",
    "cmd": "INSERT",
    "roles": "{public}",
    "qual": null,
    "with_check": "(auth.uid() = created_by)"
  },
  {
    "tablename": "study_groups",
    "policyname": "sg_member_or_public_select",
    "cmd": "SELECT",
    "roles": "{public}",
    "qual": "((visibility = 'public'::text) OR (auth.uid() = created_by) OR (EXISTS ( SELECT 1\n   FROM study_group_members m\n  WHERE ((m.group_id = study_groups.id) AND (m.user_id = auth.uid()) AND (m.status = 'active'::text)))))",
    "with_check": null
  },
  {
    "tablename": "study_groups",
    "policyname": "sg_service_role_all",
    "cmd": "ALL",
    "roles": "{service_role}",
    "qual": "true",
    "with_check": "true"
  }
]

-- Q4: client-role grants on score / mastery / attempt / answer tables (L-01, L-01b, answer-key exposure)
SELECT table_name, grantee, string_agg(privilege_type, ',' ORDER BY privilege_type) AS privs
FROM information_schema.role_table_grants
WHERE table_schema = 'public' AND grantee IN ('anon','authenticated')
  AND table_name ~ '(mock|mastery|attempt|answer)'
GROUP BY 1,2 ORDER BY 1,2;
[
  {
    "table_name": "answer_structures",
    "grantee": "authenticated",
    "privs": "INSERT,SELECT,UPDATE"
  },
  {
    "table_name": "aspirant_exam_attempts",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "aspirant_exam_attempts",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "aspirant_recruitment_attempts",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "aspirant_recruitment_attempts",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "attempt_limits",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "attempt_limits",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "descriptive_attempt_pages",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "descriptive_attempt_pages",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,SELECT"
  },
  {
    "table_name": "descriptive_attempts",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "descriptive_attempts",
    "grantee": "authenticated",
    "privs": "INSERT,SELECT,UPDATE"
  },
  {
    "table_name": "effective_user_topic_mastery_evidence",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_attempt_events",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_attempt_events",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_attempt_jobs",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_attempt_jobs",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_attempt_response_classification",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_attempt_response_classification",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_attempt_responses",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_attempt_responses",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_attempt_section_breakdown",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_attempt_section_breakdown",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_attempt_section_state",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_attempt_section_state",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_attempt_summary",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_attempt_summary",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_attempt_topic_breakdown",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_attempt_topic_breakdown",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_attempts",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_attempts",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_breakdown_recompute_runs",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_breakdown_recompute_runs",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_correction_tasks",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_correction_tasks",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_generated_blueprints",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_generated_blueprints",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_mastery_shadow",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_mastery_shadow",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_question_bank",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_question_bank",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_question_groups",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_question_groups",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_question_options",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_question_options",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_question_review_log",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_question_review_log",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_question_sources",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_question_sources",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_question_stimuli",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_question_stimuli",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_question_topic_tags",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_question_topic_tags",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_score_verification",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_score_verification",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_source_mix_policies",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_source_mix_policies",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_subject_breakdowns",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_subject_breakdowns",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_template_audit_log",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_template_audit_log",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_template_sections",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_template_sections",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_templates",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_templates",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_tests",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_tests",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_topic_breakdowns",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "mock_topic_breakdowns",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "official_resolution_attempts",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "official_resolution_attempts",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "onboarding_answers",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "onboarding_answers",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "onboarding_session_answers",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "onboarding_session_answers",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "persona_question_answers",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "persona_question_answers",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "pyq_mock_question_projections",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "pyq_mock_question_projections",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "trap_drill_mastery_shadow",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "trap_drill_mastery_shadow",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "user_topic_mastery",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "user_topic_mastery",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "user_topic_mastery_audit",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "user_topic_mastery_audit",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "user_topic_mastery_evidence",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "user_topic_mastery_evidence",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "user_trap_drill_attempts",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "user_trap_drill_attempts",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "writing_mastery_outbox",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "writing_mastery_outbox",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "writing_mastery_shadow",
    "grantee": "anon",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  },
  {
    "table_name": "writing_mastery_shadow",
    "grantee": "authenticated",
    "privs": "DELETE,INSERT,REFERENCES,SELECT,TRIGGER,TRUNCATE,UPDATE"
  }
]
```

## SEC-OP-2 (queries + results)

```text
-- SEC-OP-2  (Supabase SQL editor, PRODUCTION, read-only, run each Qn separately, paste all results)

-- Q5: non-service-role policies on mock / mastery / attempt / answer / trap / writing / onboarding / persona tables
SELECT tablename, policyname, cmd, roles, qual, with_check
FROM pg_policies
WHERE schemaname = 'public'
  AND tablename ~ '(mock|mastery|attempt|answer|trap|writing|onboarding|persona)'
  AND NOT (roles = ARRAY['service_role']::name[])
ORDER BY 1,2;
[
  {
    "tablename": "answer_structures",
    "policyname": "answer_structures_admin_insert",
    "cmd": "INSERT",
    "roles": "{authenticated}",
    "qual": null,
    "with_check": "is_admin(auth.uid())"
  },
  {
    "tablename": "answer_structures",
    "policyname": "answer_structures_admin_select",
    "cmd": "SELECT",
    "roles": "{authenticated}",
    "qual": "is_admin(auth.uid())",
    "with_check": null
  },
  {
    "tablename": "answer_structures",
    "policyname": "answer_structures_admin_update",
    "cmd": "UPDATE",
    "roles": "{authenticated}",
    "qual": "is_admin(auth.uid())",
    "with_check": "is_admin(auth.uid())"
  },
  {
    "tablename": "answer_structures",
    "policyname": "answer_structures_learner_select_verified",
    "cmd": "SELECT",
    "roles": "{authenticated}",
    "qual": "((status = 'verified'::text) AND (EXISTS ( SELECT 1\n   FROM pyq_questions q\n  WHERE ((q.id = answer_structures.pyq_question_id) AND (q.reviewer_status = 'verified'::text)))))",
    "with_check": null
  },
  {
    "tablename": "descriptive_attempt_pages",
    "policyname": "descriptive_attempt_pages_owner_delete",
    "cmd": "DELETE",
    "roles": "{authenticated}",
    "qual": "(EXISTS ( SELECT 1\n   FROM descriptive_attempts a\n  WHERE ((a.id = descriptive_attempt_pages.attempt_id) AND (a.user_id = auth.uid()))))",
    "with_check": null
  },
  {
    "tablename": "descriptive_attempt_pages",
    "policyname": "descriptive_attempt_pages_owner_insert",
    "cmd": "INSERT",
    "roles": "{authenticated}",
    "qual": null,
    "with_check": "(EXISTS ( SELECT 1\n   FROM descriptive_attempts a\n  WHERE ((a.id = descriptive_attempt_pages.attempt_id) AND (a.user_id = auth.uid()))))"
  },
  {
    "tablename": "descriptive_attempt_pages",
    "policyname": "descriptive_attempt_pages_owner_select",
    "cmd": "SELECT",
    "roles": "{authenticated}",
    "qual": "(EXISTS ( SELECT 1\n   FROM descriptive_attempts a\n  WHERE ((a.id = descriptive_attempt_pages.attempt_id) AND (a.user_id = auth.uid()))))",
    "with_check": null
  },
  {
    "tablename": "descriptive_attempts",
    "policyname": "descriptive_attempts_owner_delete",
    "cmd": "DELETE",
    "roles": "{authenticated}",
    "qual": "(auth.uid() = user_id)",
    "with_check": null
  },
  {
    "tablename": "descriptive_attempts",
    "policyname": "descriptive_attempts_owner_insert",
    "cmd": "INSERT",
    "roles": "{authenticated}",
    "qual": null,
    "with_check": "(auth.uid() = user_id)"
  },
  {
    "tablename": "descriptive_attempts",
    "policyname": "descriptive_attempts_owner_select",
    "cmd": "SELECT",
    "roles": "{authenticated}",
    "qual": "(auth.uid() = user_id)",
    "with_check": null
  },
  {
    "tablename": "descriptive_attempts",
    "policyname": "descriptive_attempts_owner_update",
    "cmd": "UPDATE",
    "roles": "{authenticated}",
    "qual": "(auth.uid() = user_id)",
    "with_check": "(auth.uid() = user_id)"
  },
  {
    "tablename": "mock_attempt_responses",
    "policyname": "mock_attempt_responses_owner_select",
    "cmd": "SELECT",
    "roles": "{authenticated}",
    "qual": "((attempt_id IN ( SELECT mock_attempts.id\n   FROM mock_attempts\n  WHERE (mock_attempts.user_id = auth.uid()))) OR (((auth.jwt() -> 'app_metadata'::text) ->> 'role'::text) = ANY (ARRAY['admin'::text, 'super_admin'::text])))",
    "with_check": null
  },
  {
    "tablename": "mock_attempts",
    "policyname": "mock_attempts_owner_select",
    "cmd": "SELECT",
    "roles": "{authenticated}",
    "qual": "((user_id = auth.uid()) OR (((auth.jwt() -> 'app_metadata'::text) ->> 'role'::text) = ANY (ARRAY['admin'::text, 'super_admin'::text])))",
    "with_check": null
  },
  {
    "tablename": "mock_correction_tasks",
    "policyname": "mock_correction_tasks_owner_select",
    "cmd": "SELECT",
    "roles": "{public}",
    "qual": "(auth.uid() = user_id)",
    "with_check": null
  },
  {
    "tablename": "mock_generated_blueprints",
    "policyname": "mock_generated_blueprints_owner_select",
    "cmd": "SELECT",
    "roles": "{authenticated}",
    "qual": "(user_id = auth.uid())",
    "with_check": null
  },
  {
    "tablename": "mock_question_bank",
    "policyname": "mock_question_bank_admin_all",
    "cmd": "ALL",
    "roles": "{public}",
    "qual": "(( SELECT ((auth.jwt() ->> 'role'::text) = 'service_role'::text)) OR ( SELECT (((auth.jwt() -> 'app_metadata'::text) ->> 'role'::text) = ANY (ARRAY['admin'::text, 'super_admin'::text]))))",
    "with_check": "(( SELECT ((auth.jwt() ->> 'role'::text) = 'service_role'::text)) OR ( SELECT (((auth.jwt() -> 'app_metadata'::text) ->> 'role'::text) = ANY (ARRAY['admin'::text, 'super_admin'::text]))))"
  },
  {
    "tablename": "mock_question_bank",
    "policyname": "mock_question_bank_read_verified",
    "cmd": "SELECT",
    "roles": "{public}",
    "qual": "(reviewer_status = ANY (ARRAY['verified'::text, 'live'::text, 'published'::text]))",
    "with_check": null
  },
  {
    "tablename": "mock_question_groups",
    "policyname": "mqg_admin_all",
    "cmd": "ALL",
    "roles": "{public}",
    "qual": "(( SELECT ((auth.jwt() ->> 'role'::text) = 'service_role'::text)) OR ( SELECT (((auth.jwt() -> 'app_metadata'::text) ->> 'role'::text) = ANY (ARRAY['admin'::text, 'super_admin'::text]))))",
    "with_check": "(( SELECT ((auth.jwt() ->> 'role'::text) = 'service_role'::text)) OR ( SELECT (((auth.jwt() -> 'app_metadata'::text) ->> 'role'::text) = ANY (ARRAY['admin'::text, 'super_admin'::text]))))"
  },
  {
    "tablename": "mock_question_review_log",
    "policyname": "mqrl_admin_all",
    "cmd": "ALL",
    "roles": "{public}",
    "qual": "(( SELECT ((auth.jwt() ->> 'role'::text) = 'service_role'::text)) OR ( SELECT (((auth.jwt() -> 'app_metadata'::text) ->> 'role'::text) = ANY (ARRAY['admin'::text, 'super_admin'::text]))))",
    "with_check": "(( SELECT ((auth.jwt() ->> 'role'::text) = 'service_role'::text)) OR ( SELECT (((auth.jwt() -> 'app_metadata'::text) ->> 'role'::text) = ANY (ARRAY['admin'::text, 'super_admin'::text]))))"
  },
  {
    "tablename": "mock_question_sources",
    "policyname": "mqs_admin_all",
    "cmd": "ALL",
    "roles": "{public}",
    "qual": "(( SELECT ((auth.jwt() ->> 'role'::text) = 'service_role'::text)) OR ( SELECT (((auth.jwt() -> 'app_metadata'::text) ->> 'role'::text) = ANY (ARRAY['admin'::text, 'super_admin'::text]))))",
    "with_check": "(( SELECT ((auth.jwt() ->> 'role'::text) = 'service_role'::text)) OR ( SELECT (((auth.jwt() -> 'app_metadata'::text) ->> 'role'::text) = ANY (ARRAY['admin'::text, 'super_admin'::text]))))"
  },
  {
    "tablename": "mock_question_stimuli",
    "policyname": "mock_question_stimuli_admin_all",
    "cmd": "ALL",
    "roles": "{public}",
    "qual": "(( SELECT ((auth.jwt() ->> 'role'::text) = 'service_role'::text)) OR ( SELECT (((auth.jwt() -> 'app_metadata'::text) ->> 'role'::text) = ANY (ARRAY['admin'::text, 'super_admin'::text]))))",
    "with_check": "(( SELECT ((auth.jwt() ->> 'role'::text) = 'service_role'::text)) OR ( SELECT (((auth.jwt() -> 'app_metadata'::text) ->> 'role'::text) = ANY (ARRAY['admin'::text, 'super_admin'::text]))))"
  },
  {
    "tablename": "mock_question_topic_tags",
    "policyname": "mqtt_admin_all",
    "cmd": "ALL",
    "roles": "{public}",
    "qual": "(( SELECT ((auth.jwt() ->> 'role'::text) = 'service_role'::text)) OR ( SELECT (((auth.jwt() -> 'app_metadata'::text) ->> 'role'::text) = ANY (ARRAY['admin'::text, 'super_admin'::text]))))",
    "with_check": "(( SELECT ((auth.jwt() ->> 'role'::text) = 'service_role'::text)) OR ( SELECT (((auth.jwt() -> 'app_metadata'::text) ->> 'role'::text) = ANY (ARRAY['admin'::text, 'super_admin'::text]))))"
  },
  {
    "tablename": "mock_score_verification",
    "policyname": "msv_owner_insert",
    "cmd": "INSERT",
    "roles": "{public}",
    "qual": null,
    "with_check": "(auth.uid() = user_id)"
  },
  {
    "tablename": "mock_score_verification",
    "policyname": "msv_owner_or_attester_select",
    "cmd": "SELECT",
    "roles": "{public}",
    "qual": "((auth.uid() = user_id) OR (auth.uid() = attested_by))",
    "with_check": null
  },
  {
    "tablename": "mock_source_mix_policies",
    "policyname": "source_mix_admin_all",
    "cmd": "ALL",
    "roles": "{public}",
    "qual": "(( SELECT ((auth.jwt() ->> 'role'::text) = 'service_role'::text)) OR ( SELECT (((auth.jwt() -> 'app_metadata'::text) ->> 'role'::text) = ANY (ARRAY['admin'::text, 'super_admin'::text]))))",
    "with_check": "(( SELECT ((auth.jwt() ->> 'role'::text) = 'service_role'::text)) OR ( SELECT (((auth.jwt() -> 'app_metadata'::text) ->> 'role'::text) = ANY (ARRAY['admin'::text, 'super_admin'::text]))))"
  },
  {
    "tablename": "mock_templates",
    "policyname": "mock_templates_read_active",
    "cmd": "SELECT",
    "roles": "{public}",
    "qual": "(status = 'active'::mock_template_status)",
    "with_check": null
  },
  {
    "tablename": "mock_topic_breakdowns",
    "policyname": "mock_topic_breakdowns_owner_select",
    "cmd": "SELECT",
    "roles": "{authenticated}",
    "qual": "(EXISTS ( SELECT 1\n   FROM mock_tests mt\n  WHERE ((mt.id = mock_topic_breakdowns.mock_test_id) AND (mt.user_id = auth.uid()))))",
    "with_check": null
  },
  {
    "tablename": "personal_notes",
    "policyname": "pn_owner_all",
    "cmd": "ALL",
    "roles": "{public}",
    "qual": "(auth.uid() = user_id)",
    "with_check": "(auth.uid() = user_id)"
  },
  {
    "tablename": "pyq_mock_question_projections",
    "policyname": "pyq_proj_admin_all",
    "cmd": "ALL",
    "roles": "{public}",
    "qual": "(( SELECT ((auth.jwt() ->> 'role'::text) = 'service_role'::text)) OR ( SELECT (((auth.jwt() -> 'app_metadata'::text) ->> 'role'::text) = ANY (ARRAY['admin'::text, 'super_admin'::text]))))",
    "with_check": "(( SELECT ((auth.jwt() ->> 'role'::text) = 'service_role'::text)) OR ( SELECT (((auth.jwt() -> 'app_metadata'::text) ->> 'role'::text) = ANY (ARRAY['admin'::text, 'super_admin'::text]))))"
  },
  {
    "tablename": "user_topic_mastery",
    "policyname": "user_topic_mastery_owner_select",
    "cmd": "SELECT",
    "roles": "{authenticated}",
    "qual": "(auth.uid() = user_id)",
    "with_check": null
  },
  {
    "tablename": "user_trap_drill_attempts",
    "policyname": "user_trap_drill_attempts_insert_own",
    "cmd": "INSERT",
    "roles": "{public}",
    "qual": null,
    "with_check": "(user_id = auth.uid())"
  },
  {
    "tablename": "user_trap_drill_attempts",
    "policyname": "user_trap_drill_attempts_own",
    "cmd": "SELECT",
    "roles": "{public}",
    "qual": "(user_id = auth.uid())",
    "with_check": null
  },
  {
    "tablename": "writing_evaluations",
    "policyname": "writing_evaluations_owner_select",
    "cmd": "SELECT",
    "roles": "{public}",
    "qual": "(EXISTS ( SELECT 1\n   FROM ((writing_unit_versions v\n     JOIN writing_session_units u ON ((u.id = v.unit_id)))\n     JOIN writing_sessions s ON ((s.id = u.session_id)))\n  WHERE ((v.id = writing_evaluations.unit_version_id) AND (s.user_id = auth.uid()) AND ((s.mode = 'learning'::text) OR ((s.feedback_released_at IS NOT NULL) AND (s.feedback_released_at <= now()))))))",
    "with_check": null
  },
  {
    "tablename": "writing_issue_events",
    "policyname": "writing_issue_events_owner_select",
    "cmd": "SELECT",
    "roles": "{public}",
    "qual": "((EXISTS ( SELECT 1\n   FROM (((writing_evaluations e\n     JOIN writing_unit_versions v ON ((v.id = e.unit_version_id)))\n     JOIN writing_session_units u ON ((u.id = v.unit_id)))\n     JOIN writing_sessions s ON ((s.id = u.session_id)))\n  WHERE ((e.id = writing_issue_events.evaluation_id) AND (s.user_id = auth.uid()) AND ((s.mode = 'learning'::text) OR ((s.feedback_released_at IS NOT NULL) AND (s.feedback_released_at <= now())))))) AND (NOT ewp_private.ewp_issue_effectively_invalidated(id)))",
    "with_check": null
  },
  {
    "tablename": "writing_issue_projections",
    "policyname": "writing_issue_projections_owner_select",
    "cmd": "SELECT",
    "roles": "{public}",
    "qual": "((EXISTS ( SELECT 1\n   FROM ((((writing_issue_events ie\n     JOIN writing_evaluations e ON ((e.id = ie.evaluation_id)))\n     JOIN writing_unit_versions v ON ((v.id = e.unit_version_id)))\n     JOIN writing_session_units u ON ((u.id = v.unit_id)))\n     JOIN writing_sessions s ON ((s.id = u.session_id)))\n  WHERE ((ie.id = writing_issue_projections.issue_event_id) AND (s.user_id = auth.uid()) AND ((s.mode = 'learning'::text) OR ((s.feedback_released_at IS NOT NULL) AND (s.feedback_released_at <= now())))))) AND (NOT ewp_private.ewp_issue_effectively_invalidated(issue_event_id)))",
    "with_check": null
  },
  {
    "tablename": "writing_issue_resolution_events",
    "policyname": "writing_issue_resolution_events_owner_select",
    "cmd": "SELECT",
    "roles": "{public}",
    "qual": "((EXISTS ( SELECT 1\n   FROM ((((writing_issue_events ie\n     JOIN writing_evaluations e ON ((e.id = ie.evaluation_id)))\n     JOIN writing_unit_versions v ON ((v.id = e.unit_version_id)))\n     JOIN writing_session_units u ON ((u.id = v.unit_id)))\n     JOIN writing_sessions s ON ((s.id = u.session_id)))\n  WHERE ((ie.id = writing_issue_resolution_events.issue_event_id) AND (s.user_id = auth.uid()) AND ((s.mode = 'learning'::text) OR ((s.feedback_released_at IS NOT NULL) AND (s.feedback_released_at <= now())))))) AND (NOT ewp_private.ewp_issue_effectively_invalidated(issue_event_id)))",
    "with_check": null
  },
  {
    "tablename": "writing_issue_type_microtopic_map",
    "policyname": "issue_type_microtopic_map_read",
    "cmd": "SELECT",
    "roles": "{public}",
    "qual": "(is_active = true)",
    "with_check": null
  },
  {
    "tablename": "writing_rubrics",
    "policyname": "writing_rubrics_read",
    "cmd": "SELECT",
    "roles": "{public}",
    "qual": "true",
    "with_check": null
  },
  {
    "tablename": "writing_session_checks",
    "policyname": "writing_session_checks_owner_select",
    "cmd": "SELECT",
    "roles": "{public}",
    "qual": "(EXISTS ( SELECT 1\n   FROM writing_sessions s\n  WHERE ((s.id = writing_session_checks.session_id) AND (s.user_id = auth.uid()))))",
    "with_check": null
  },
  {
    "tablename": "writing_session_units",
    "policyname": "writing_session_units_owner_select",
    "cmd": "SELECT",
    "roles": "{public}",
    "qual": "(EXISTS ( SELECT 1\n   FROM writing_sessions s\n  WHERE ((s.id = writing_session_units.session_id) AND (s.user_id = auth.uid()))))",
    "with_check": null
  },
  {
    "tablename": "writing_sessions",
    "policyname": "writing_sessions_owner_select",
    "cmd": "SELECT",
    "roles": "{public}",
    "qual": "(user_id = auth.uid())",
    "with_check": null
  },
  {
    "tablename": "writing_unit_versions",
    "policyname": "writing_unit_versions_owner_select",
    "cmd": "SELECT",
    "roles": "{public}",
    "qual": "(EXISTS ( SELECT 1\n   FROM (writing_session_units u\n     JOIN writing_sessions s ON ((s.id = u.session_id)))\n  WHERE ((u.id = writing_unit_versions.unit_id) AND (s.user_id = auth.uid()))))",
    "with_check": null
  }
]

-- Q6: views / materialized views — RLS bypass check
SELECT c.relname, c.relkind,
  COALESCE((SELECT option_value FROM pg_options_to_table(c.reloptions)
            WHERE option_name = 'security_invoker'), 'false') AS security_invoker,
  has_table_privilege('anon', c.oid, 'SELECT')          AS anon_select,
  has_table_privilege('authenticated', c.oid, 'SELECT') AS auth_select
FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname = 'public' AND c.relkind IN ('v','m')
ORDER BY 1;
[
  {
    "relname": "admin_courses_needing_delivery_review",
    "relkind": "v",
    "security_invoker": "false",
    "anon_select": true,
    "auth_select": true
  },
  {
    "relname": "effective_user_topic_mastery_evidence",
    "relkind": "v",
    "security_invoker": "true",
    "anon_select": true,
    "auth_select": false
  },
  {
    "relname": "kpi_latest_v",
    "relkind": "v",
    "security_invoker": "false",
    "anon_select": true,
    "auth_select": true
  },
  {
    "relname": "v_admin_queue_review",
    "relkind": "v",
    "security_invoker": "false",
    "anon_select": true,
    "auth_select": true
  },
  {
    "relname": "v_notification_feed",
    "relkind": "v",
    "security_invoker": "false",
    "anon_select": true,
    "auth_select": true
  }
]

-- Q7: RLS ON but zero policies (deny-all to clients)
SELECT c.relname
FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname = 'public' AND c.relkind IN ('r','p') AND c.relrowsecurity
  AND NOT EXISTS (SELECT 1 FROM pg_policies p WHERE p.schemaname = 'public' AND p.tablename = c.relname)
ORDER BY 1;
[
  {
    "relname": "_pre_final_import_exam_org_snapshot_20260604"
  },
  {
    "relname": "_pre_final_import_upsc_seed_cycles_20260604"
  },
  {
    "relname": "age_criteria"
  },
  {
    "relname": "age_relaxation_rules"
  },
  {
    "relname": "aggregator_listings"
  },
  {
    "relname": "ai_action_policies"
  },
  {
    "relname": "ai_jobs"
  },
  {
    "relname": "ai_prompt_versions"
  },
  {
    "relname": "ai_review_queue"
  },
  {
    "relname": "alert_events"
  },
  {
    "relname": "anonymous_profile_merge_claims"
  },
  {
    "relname": "aspirant_certifications"
  },
  {
    "relname": "aspirant_education"
  },
  {
    "relname": "aspirant_exam_attempts"
  },
  {
    "relname": "aspirant_exam_credentials"
  },
  {
    "relname": "aspirant_experience"
  },
  {
    "relname": "aspirant_location"
  },
  {
    "relname": "aspirant_persona_snapshots"
  },
  {
    "relname": "aspirant_preferences"
  },
  {
    "relname": "aspirant_recruitment_attempts"
  },
  {
    "relname": "aspirant_reservations"
  },
  {
    "relname": "attempt_limits"
  },
  {
    "relname": "blog_categories"
  },
  {
    "relname": "blog_ctas"
  },
  {
    "relname": "blog_post_tags"
  },
  {
    "relname": "blog_posts"
  },
  {
    "relname": "blog_recruitment_links"
  },
  {
    "relname": "blog_tags"
  },
  {
    "relname": "calc_gym_session_items"
  },
  {
    "relname": "calc_gym_sessions"
  },
  {
    "relname": "candidate_field_registry"
  },
  {
    "relname": "candidate_observations"
  },
  {
    "relname": "certification_criteria"
  },
  {
    "relname": "certifications"
  },
  {
    "relname": "chat_sessions"
  },
  {
    "relname": "community_channels"
  },
  {
    "relname": "community_replies"
  },
  {
    "relname": "community_reports"
  },
  {
    "relname": "community_spaces"
  },
  {
    "relname": "community_threads"
  },
  {
    "relname": "community_votes"
  },
  {
    "relname": "content_access_requests"
  },
  {
    "relname": "content_card_links"
  },
  {
    "relname": "content_cards"
  },
  {
    "relname": "current_affairs_attempt_responses"
  },
  {
    "relname": "current_affairs_attempts"
  },
  {
    "relname": "current_affairs_bundle_questions"
  },
  {
    "relname": "current_affairs_bundles"
  },
  {
    "relname": "current_affairs_claim_evidence"
  },
  {
    "relname": "current_affairs_claims"
  },
  {
    "relname": "current_affairs_documents"
  },
  {
    "relname": "current_affairs_events"
  },
  {
    "relname": "current_affairs_generation_jobs"
  },
  {
    "relname": "current_affairs_generation_runs"
  },
  {
    "relname": "current_affairs_question_candidates"
  },
  {
    "relname": "current_affairs_question_links"
  },
  {
    "relname": "current_affairs_retry_items"
  },
  {
    "relname": "current_affairs_sources"
  },
  {
    "relname": "disability_types"
  },
  {
    "relname": "education_criteria"
  },
  {
    "relname": "essay_brainstorm_blocks"
  },
  {
    "relname": "essay_pyq_tags"
  },
  {
    "relname": "essay_themes"
  },
  {
    "relname": "exam_candidate_count_evidence"
  },
  {
    "relname": "exam_competition_metric_evidence"
  },
  {
    "relname": "exam_cycle_stream_eligibility"
  },
  {
    "relname": "exam_document_evidence"
  },
  {
    "relname": "exam_document_evidence_roles"
  },
  {
    "relname": "exam_eligibility_rules"
  },
  {
    "relname": "exam_evidence_kinds"
  },
  {
    "relname": "exam_evidence_requirement_overrides"
  },
  {
    "relname": "exam_evidence_requirements"
  },
  {
    "relname": "exam_patterns"
  },
  {
    "relname": "exam_registry_actions"
  },
  {
    "relname": "exam_subject_resources"
  },
  {
    "relname": "external_api_usage"
  },
  {
    "relname": "form_submissions"
  },
  {
    "relname": "forum_categories"
  },
  {
    "relname": "forum_comment_upvotes"
  },
  {
    "relname": "forum_comments"
  },
  {
    "relname": "forum_post_upvotes"
  },
  {
    "relname": "forum_posts"
  },
  {
    "relname": "forum_reports"
  },
  {
    "relname": "forum_reputation"
  },
  {
    "relname": "forum_saved_posts"
  },
  {
    "relname": "funnel_events"
  },
  {
    "relname": "funnel_sessions"
  },
  {
    "relname": "knowledge_base_university_thresholds"
  },
  {
    "relname": "listing_observations"
  },
  {
    "relname": "low_quality_extractions"
  },
  {
    "relname": "mentor_verification"
  },
  {
    "relname": "mock_attempt_events"
  },
  {
    "relname": "mock_attempt_jobs"
  },
  {
    "relname": "mock_attempt_response_classification"
  },
  {
    "relname": "mock_attempt_section_breakdown"
  },
  {
    "relname": "mock_attempt_section_state"
  },
  {
    "relname": "mock_attempt_summary"
  },
  {
    "relname": "mock_attempt_topic_breakdown"
  },
  {
    "relname": "mock_breakdown_recompute_runs"
  },
  {
    "relname": "mock_mastery_shadow"
  }
]
-- Q8: columns on community membership / request tables (self-promotion surface)
SELECT table_name, column_name, data_type, column_default, is_nullable
FROM information_schema.columns
WHERE table_schema = 'public'
  AND table_name IN ('study_group_members','accountability_group_members',
                     'accountability_partner_requests','study_groups','accountability_groups')
ORDER BY table_name, ordinal_position;
[
  {
    "table_name": "accountability_group_members",
    "column_name": "id",
    "data_type": "uuid",
    "column_default": "gen_random_uuid()",
    "is_nullable": "NO"
  },
  {
    "table_name": "accountability_group_members",
    "column_name": "group_id",
    "data_type": "uuid",
    "column_default": null,
    "is_nullable": "NO"
  },
  {
    "table_name": "accountability_group_members",
    "column_name": "user_id",
    "data_type": "uuid",
    "column_default": null,
    "is_nullable": "NO"
  },
  {
    "table_name": "accountability_group_members",
    "column_name": "role",
    "data_type": "text",
    "column_default": "'member'::text",
    "is_nullable": "NO"
  },
  {
    "table_name": "accountability_group_members",
    "column_name": "joined_at",
    "data_type": "timestamp with time zone",
    "column_default": "now()",
    "is_nullable": "NO"
  },
  {
    "table_name": "accountability_groups",
    "column_name": "id",
    "data_type": "uuid",
    "column_default": "gen_random_uuid()",
    "is_nullable": "NO"
  },
  {
    "table_name": "accountability_groups",
    "column_name": "name",
    "data_type": "text",
    "column_default": null,
    "is_nullable": "NO"
  },
  {
    "table_name": "accountability_groups",
    "column_name": "exam_tag",
    "data_type": "text",
    "column_default": null,
    "is_nullable": "YES"
  },
  {
    "table_name": "accountability_groups",
    "column_name": "description",
    "data_type": "text",
    "column_default": null,
    "is_nullable": "YES"
  },
  {
    "table_name": "accountability_groups",
    "column_name": "is_active",
    "data_type": "boolean",
    "column_default": "true",
    "is_nullable": "NO"
  },
  {
    "table_name": "accountability_groups",
    "column_name": "created_at",
    "data_type": "timestamp with time zone",
    "column_default": "now()",
    "is_nullable": "NO"
  },
  {
    "table_name": "accountability_partner_requests",
    "column_name": "id",
    "data_type": "uuid",
    "column_default": "gen_random_uuid()",
    "is_nullable": "NO"
  },
  {
    "table_name": "accountability_partner_requests",
    "column_name": "requester_id",
    "data_type": "uuid",
    "column_default": null,
    "is_nullable": "NO"
  },
  {
    "table_name": "accountability_partner_requests",
    "column_name": "partner_id",
    "data_type": "uuid",
    "column_default": null,
    "is_nullable": "YES"
  },
  {
    "table_name": "accountability_partner_requests",
    "column_name": "message",
    "data_type": "text",
    "column_default": null,
    "is_nullable": "YES"
  },
  {
    "table_name": "accountability_partner_requests",
    "column_name": "status",
    "data_type": "text",
    "column_default": "'pending'::text",
    "is_nullable": "NO"
  },
  {
    "table_name": "accountability_partner_requests",
    "column_name": "created_at",
    "data_type": "timestamp with time zone",
    "column_default": "now()",
    "is_nullable": "NO"
  },
  {
    "table_name": "accountability_partner_requests",
    "column_name": "responded_at",
    "data_type": "timestamp with time zone",
    "column_default": null,
    "is_nullable": "YES"
  },
  {
    "table_name": "accountability_partner_requests",
    "column_name": "pairing_goal",
    "data_type": "text",
    "column_default": "'discipline'::text",
    "is_nullable": "NO"
  },
  {
    "table_name": "accountability_partner_requests",
    "column_name": "exam_id",
    "data_type": "uuid",
    "column_default": null,
    "is_nullable": "YES"
  },
  {
    "table_name": "study_group_members",
    "column_name": "id",
    "data_type": "uuid",
    "column_default": "gen_random_uuid()",
    "is_nullable": "NO"
  },
  {
    "table_name": "study_group_members",
    "column_name": "group_id",
    "data_type": "uuid",
    "column_default": null,
    "is_nullable": "NO"
  },
  {
    "table_name": "study_group_members",
    "column_name": "user_id",
    "data_type": "uuid",
    "column_default": null,
    "is_nullable": "NO"
  },
  {
    "table_name": "study_group_members",
    "column_name": "role",
    "data_type": "text",
    "column_default": "'member'::text",
    "is_nullable": "NO"
  },
  {
    "table_name": "study_group_members",
    "column_name": "status",
    "data_type": "text",
    "column_default": "'active'::text",
    "is_nullable": "NO"
  },
  {
    "table_name": "study_group_members",
    "column_name": "joined_at",
    "data_type": "timestamp with time zone",
    "column_default": "now()",
    "is_nullable": "NO"
  },
  {
    "table_name": "study_groups",
    "column_name": "id",
    "data_type": "uuid",
    "column_default": "gen_random_uuid()",
    "is_nullable": "NO"
  },
  {
    "table_name": "study_groups",
    "column_name": "name",
    "data_type": "text",
    "column_default": null,
    "is_nullable": "NO"
  },
  {
    "table_name": "study_groups",
    "column_name": "group_type",
    "data_type": "text",
    "column_default": "'behavior'::text",
    "is_nullable": "NO"
  },
  {
    "table_name": "study_groups",
    "column_name": "exam_id",
    "data_type": "uuid",
    "column_default": null,
    "is_nullable": "YES"
  },
  {
    "table_name": "study_groups",
    "column_name": "exam_cycle_id",
    "data_type": "uuid",
    "column_default": null,
    "is_nullable": "YES"
  },
  {
    "table_name": "study_groups",
    "column_name": "exam_phase_id",
    "data_type": "uuid",
    "column_default": null,
    "is_nullable": "YES"
  },
  {
    "table_name": "study_groups",
    "column_name": "max_members",
    "data_type": "integer",
    "column_default": "8",
    "is_nullable": "NO"
  },
  {
    "table_name": "study_groups",
    "column_name": "visibility",
    "data_type": "text",
    "column_default": "'private'::text",
    "is_nullable": "NO"
  },
  {
    "table_name": "study_groups",
    "column_name": "created_by",
    "data_type": "uuid",
    "column_default": null,
    "is_nullable": "NO"
  },
  {
    "table_name": "study_groups",
    "column_name": "status",
    "data_type": "text",
    "column_default": "'active'::text",
    "is_nullable": "NO"
  },
  {
    "table_name": "study_groups",
    "column_name": "created_at",
    "data_type": "timestamp with time zone",
    "column_default": "now()",
    "is_nullable": "NO"
  },
  {
    "table_name": "study_groups",
    "column_name": "frozen_at",
    "data_type": "timestamp with time zone",
    "column_default": null,
    "is_nullable": "YES"
  },
  {
    "table_name": "study_groups",
    "column_name": "frozen_by",
    "data_type": "uuid",
    "column_default": null,
    "is_nullable": "YES"
  },
  {
    "table_name": "study_groups",
    "column_name": "frozen_reason",
    "data_type": "text",
    "column_default": null,
    "is_nullable": "YES"
  }
]
-- Q9: constraints on the same tables (re-join after removal, status checks)
SELECT conrelid::regclass AS tbl, conname, contype, pg_get_constraintdef(oid) AS def
FROM pg_constraint
WHERE conrelid::regclass::text IN ('study_group_members','accountability_group_members',
                                   'accountability_partner_requests','study_groups','accountability_groups')
  AND contype IN ('p','u','c','f')
ORDER BY 1,2;
[
  {
    "tbl": "accountability_groups",
    "conname": "accountability_groups_pkey",
    "contype": "p",
    "def": "PRIMARY KEY (id)"
  },
  {
    "tbl": "accountability_group_members",
    "conname": "accountability_group_members_group_id_fkey",
    "contype": "f",
    "def": "FOREIGN KEY (group_id) REFERENCES accountability_groups(id) ON DELETE CASCADE"
  },
  {
    "tbl": "accountability_group_members",
    "conname": "accountability_group_members_group_id_user_id_key",
    "contype": "u",
    "def": "UNIQUE (group_id, user_id)"
  },
  {
    "tbl": "accountability_group_members",
    "conname": "accountability_group_members_pkey",
    "contype": "p",
    "def": "PRIMARY KEY (id)"
  },
  {
    "tbl": "accountability_group_members",
    "conname": "accountability_group_members_user_id_fkey",
    "contype": "f",
    "def": "FOREIGN KEY (user_id) REFERENCES profiles(id) ON DELETE CASCADE"
  },
  {
    "tbl": "accountability_partner_requests",
    "conname": "accountability_partner_requests_pairing_goal_check",
    "contype": "c",
    "def": "CHECK ((pairing_goal = ANY (ARRAY['discipline'::text, 'same_exam'::text, 'mock_review'::text, 'revision'::text])))"
  },
  {
    "tbl": "accountability_partner_requests",
    "conname": "accountability_partner_requests_partner_id_fkey",
    "contype": "f",
    "def": "FOREIGN KEY (partner_id) REFERENCES profiles(id) ON DELETE CASCADE"
  },
  {
    "tbl": "accountability_partner_requests",
    "conname": "accountability_partner_requests_pkey",
    "contype": "p",
    "def": "PRIMARY KEY (id)"
  },
  {
    "tbl": "accountability_partner_requests",
    "conname": "accountability_partner_requests_requester_id_fkey",
    "contype": "f",
    "def": "FOREIGN KEY (requester_id) REFERENCES profiles(id) ON DELETE CASCADE"
  },
  {
    "tbl": "study_groups",
    "conname": "study_groups_check",
    "contype": "c",
    "def": "CHECK (((group_type = 'behavior'::text) OR (exam_id IS NOT NULL)))"
  },
  {
    "tbl": "study_groups",
    "conname": "study_groups_created_by_fkey",
    "contype": "f",
    "def": "FOREIGN KEY (created_by) REFERENCES profiles(id)"
  },
  {
    "tbl": "study_groups",
    "conname": "study_groups_frozen_by_fkey",
    "contype": "f",
    "def": "FOREIGN KEY (frozen_by) REFERENCES profiles(id) ON DELETE SET NULL"
  },
  {
    "tbl": "study_groups",
    "conname": "study_groups_group_type_check",
    "contype": "c",
    "def": "CHECK ((group_type = ANY (ARRAY['behavior'::text, 'exam_specific'::text])))"
  },
  {
    "tbl": "study_groups",
    "conname": "study_groups_max_members_check",
    "contype": "c",
    "def": "CHECK (((max_members >= 2) AND (max_members <= 50)))"
  },
  {
    "tbl": "study_groups",
    "conname": "study_groups_pkey",
    "contype": "p",
    "def": "PRIMARY KEY (id)"
  },
  {
    "tbl": "study_groups",
    "conname": "study_groups_status_check",
    "contype": "c",
    "def": "CHECK ((status = ANY (ARRAY['active'::text, 'archived'::text])))"
  },
  {
    "tbl": "study_groups",
    "conname": "study_groups_visibility_check",
    "contype": "c",
    "def": "CHECK ((visibility = ANY (ARRAY['private'::text, 'invite'::text, 'public'::text])))"
  },
  {
    "tbl": "study_group_members",
    "conname": "study_group_members_group_id_fkey",
    "contype": "f",
    "def": "FOREIGN KEY (group_id) REFERENCES study_groups(id) ON DELETE CASCADE"
  },
  {
    "tbl": "study_group_members",
    "conname": "study_group_members_group_id_user_id_key",
    "contype": "u",
    "def": "UNIQUE (group_id, user_id)"
  },
  {
    "tbl": "study_group_members",
    "conname": "study_group_members_pkey",
    "contype": "p",
    "def": "PRIMARY KEY (id)"
  },
  {
    "tbl": "study_group_members",
    "conname": "study_group_members_role_check",
    "contype": "c",
    "def": "CHECK ((role = ANY (ARRAY['member'::text, 'admin'::text, 'owner'::text])))"
  },
  {
    "tbl": "study_group_members",
    "conname": "study_group_members_status_check",
    "contype": "c",
    "def": "CHECK ((status = ANY (ARRAY['active'::text, 'left'::text, 'removed'::text])))"
  },
  {
    "tbl": "study_group_members",
    "conname": "study_group_members_user_id_fkey",
    "contype": "f",
    "def": "FOREIGN KEY (user_id) REFERENCES profiles(id) ON DELETE CASCADE"
  }
]
-- Q10: triggers on the same tables (anything enforcing status/role on insert)
SELECT event_object_table, trigger_name, action_timing, event_manipulation, action_statement
FROM information_schema.triggers
WHERE event_object_schema = 'public'
  AND event_object_table IN ('study_group_members','accountability_group_members',
                             'accountability_partner_requests','study_groups','accountability_groups')
ORDER BY 1,2;
Success. No rows returned


-- Q11: SECURITY DEFINER functions callable by client roles via RPC
SELECT p.proname, pg_get_function_identity_arguments(p.oid) AS args,
  has_function_privilege('anon', p.oid, 'EXECUTE')          AS anon_exec,
  has_function_privilege('authenticated', p.oid, 'EXECUTE') AS auth_exec
FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
WHERE n.nspname = 'public' AND p.prosecdef
ORDER BY 1;
[
  {
    "proname": "_ca_insert_generation_run",
    "args": "p_document_id uuid, p_event_id uuid, p_candidate_id uuid, p_action text, p_run jsonb, p_adapter_version text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "accept_partner_request",
    "args": "p_request_id uuid, p_user_id uuid",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ca_claim_generation_job",
    "args": "p_lease_seconds integer, p_job_kinds text[]",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ca_complete_generation",
    "args": "p_job_id uuid, p_claim_token uuid, p_document_id uuid, p_events jsonb, p_generation_runs jsonb, p_adapter_version text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ca_eligible_bundle_question_ids",
    "args": "p_bundle uuid",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ca_eligible_retry_tail",
    "args": "p_user uuid, p_exam uuid",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ca_enqueue_generation_job",
    "args": "p_document_id uuid",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ca_enqueue_weekly_retry_items",
    "args": "p_attempt_id uuid, p_user uuid",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ca_fail_generation_job",
    "args": "p_job_id uuid, p_claim_token uuid, p_error text, p_backoff_seconds integer",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ca_guard_bundle_membership_mutation",
    "args": "",
    "anon_exec": true,
    "auth_exec": true
  },
  {
    "proname": "ca_promote_candidate",
    "args": "p_candidate_id uuid, p_expected_status text, p_expected_updated_at timestamp with time zone, p_reason text, p_actor_user_id uuid, p_actor_email text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ca_question_current_relevant",
    "args": "p_qid uuid",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ca_review_candidate",
    "args": "p_candidate_id uuid, p_expected_status text, p_expected_updated_at timestamp with time zone, p_new_status text, p_reason text, p_reviewer_notes text, p_actor_user_id uuid, p_actor_email text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ca_save_current_affairs_answer",
    "args": "p_attempt_id uuid, p_user uuid, p_question_id uuid, p_selected_option_id uuid, p_is_marked_for_review boolean, p_time_spent_sec integer, p_client_seq integer",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ca_start_current_affairs_attempt",
    "args": "p_user uuid, p_bundle uuid, p_exam uuid, p_template_snapshot jsonb, p_response_rows jsonb",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ca_start_monthly_current_affairs_attempt",
    "args": "p_user uuid, p_bundle uuid, p_exam uuid, p_template_snapshot jsonb, p_core_rows jsonb, p_retry_rows jsonb",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ca_start_monthly_current_affairs_attempt_guarded",
    "args": "p_user uuid, p_bundle uuid, p_exam uuid, p_template_snapshot jsonb, p_core_rows jsonb, p_retry_rows jsonb",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ca_submit_current_affairs_attempt",
    "args": "p_attempt_id uuid, p_user uuid",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ca_sweep_expired_current_events",
    "args": "",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ca_sweep_expired_retry_items",
    "args": "",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ca_sweep_stale_generation_jobs",
    "args": "p_lease_seconds integer",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "claim_eligibility_queue",
    "args": "p_limit integer",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "claim_mock_mastery_retry",
    "args": "p_attempt_id uuid, p_flag_state text, p_lease_until timestamp with time zone",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "cms_activate_content_card",
    "args": "p_card_id uuid, p_expected_updated_at timestamp with time zone, p_reason text, p_actor_user_id uuid, p_actor_email text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "cms_activate_writing_prompt",
    "args": "p_prompt_id uuid, p_expected_updated_at timestamp with time zone, p_reason text, p_exercise_runtime_allowlist text[], p_actor_user_id uuid, p_actor_email text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "cms_bulk_upsert_writing_prompts",
    "args": "p_subject_id uuid, p_rows jsonb, p_reason text, p_actor_user_id uuid, p_actor_email text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "cms_create_answer_structure_draft",
    "args": "p_question_id uuid, p_payload jsonb, p_generated_by text, p_generation_meta jsonb, p_reason text, p_actor_user_id uuid, p_actor_email text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "cms_create_writing_prompt",
    "args": "p_payload jsonb, p_reason text, p_actor_user_id uuid, p_actor_email text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "cms_deactivate_content_card",
    "args": "p_card_id uuid, p_expected_updated_at timestamp with time zone, p_reason text, p_actor_user_id uuid, p_actor_email text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "cms_deactivate_writing_prompt",
    "args": "p_prompt_id uuid, p_expected_updated_at timestamp with time zone, p_reason text, p_actor_user_id uuid, p_actor_email text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "cms_link_document_to_pyq_paper",
    "args": "p_document_id text, p_paper_id text, p_actor_id text, p_actor_email text, p_reason text, p_was_verified boolean",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "cms_propose_writing_prompt_target",
    "args": "p_prompt_id uuid, p_is_global boolean, p_exam_family_id uuid, p_exam_id uuid, p_exam_phase_id uuid, p_priority numeric, p_reason text, p_actor_user_id uuid, p_actor_email text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "cms_pyq_onboarding",
    "args": "p_actor_id text, p_actor_email text, p_reason text, p_exam_id text, p_exam_cycle_id text, p_exam_phase_id text, p_source jsonb, p_paper jsonb, p_document_id text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "cms_remove_writing_prompt_target",
    "args": "p_target_id uuid, p_expected_updated_at timestamp with time zone, p_reason text, p_actor_user_id uuid, p_actor_email text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "cms_reopen_candidate_count_for_edit",
    "args": "p_count_id uuid, p_reviewer_notes text, p_actor_user_id uuid, p_actor_email text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "cms_reopen_competition_metric_for_edit",
    "args": "p_metric_id uuid, p_reviewer_notes text, p_actor_user_id uuid, p_actor_email text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "cms_review_answer_structure",
    "args": "p_id uuid, p_expected_status text, p_expected_updated_at timestamp with time zone, p_new_status text, p_review_notes text, p_actor_user_id uuid, p_actor_email text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "cms_review_candidate_count",
    "args": "p_count_id uuid, p_expected_status text, p_new_status text, p_reviewer_notes text, p_actor_user_id uuid, p_actor_email text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "cms_review_competition_metric",
    "args": "p_metric_id uuid, p_expected_status text, p_new_status text, p_reviewer_notes text, p_actor_user_id uuid, p_actor_email text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "cms_review_content_card",
    "args": "p_card_id uuid, p_expected_status text, p_expected_updated_at timestamp with time zone, p_new_status text, p_reviewer_notes text, p_reason text, p_actor_user_id uuid, p_actor_email text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "cms_review_exam_topic_snapshot",
    "args": "p_snapshot_id uuid, p_expected_status text, p_new_status text, p_reviewer_notes text, p_actor_user_id uuid, p_actor_email text, p_current_model_version text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "cms_review_pyq_question_explanation",
    "args": "p_id text, p_expected_status text, p_target_status text, p_reviewer_notes text, p_actor_user_id text, p_actor_email text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "cms_review_pyq_source",
    "args": "p_source_id text, p_expected_status text, p_target_status text, p_reason text, p_actor_id text, p_actor_email text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "cms_review_writing_prompt",
    "args": "p_prompt_id uuid, p_expected_status text, p_expected_updated_at timestamp with time zone, p_new_status text, p_reason text, p_reviewer_notes text, p_actor_user_id uuid, p_actor_email text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "cms_review_writing_prompt_target",
    "args": "p_target_id uuid, p_expected_updated_at timestamp with time zone, p_new_status text, p_priority numeric, p_reason text, p_actor_user_id uuid, p_actor_email text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "cms_set_pyq_paper_provenance",
    "args": "p_paper_id text, p_actor_id text, p_actor_email text, p_patch jsonb, p_reason text, p_previous_provenance jsonb, p_was_verified boolean",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "cms_update_answer_structure",
    "args": "p_id uuid, p_expected_updated_at timestamp with time zone, p_patch jsonb, p_reason text, p_actor_user_id uuid, p_actor_email text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "cms_update_writing_prompt",
    "args": "p_prompt_id uuid, p_expected_updated_at timestamp with time zone, p_patch jsonb, p_reason text, p_actor_user_id uuid, p_actor_email text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "cms_write_topic_prerequisite",
    "args": "p_id uuid, p_topic_id uuid, p_prerequisite_topic_id uuid, p_relation_type text, p_strength numeric, p_source_basis text, p_created_by uuid, p_metadata jsonb, p_expected_status text, p_expected_updated_at timestamp with time zone",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "community_inc_reply_vote_count",
    "args": "p_reply_id uuid, p_delta integer",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "community_inc_resource_report_count",
    "args": "p_resource_id uuid, p_delta integer",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "community_inc_resource_upvote_count",
    "args": "p_resource_id uuid, p_delta integer",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "community_inc_thread_reply_count",
    "args": "p_thread_id uuid, p_delta integer",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "community_inc_thread_vote_count",
    "args": "p_thread_id uuid, p_delta integer",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "complete_mock_mastery_retry",
    "args": "p_job_id uuid",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "consume_profile_merge_claim",
    "args": "p_token_hash text, p_permanent_user_id uuid",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "create_calc_gym_session",
    "args": "p_user_id uuid, p_exam_id uuid, p_skill text, p_question_count integer, p_duration_sec integer, p_seed bigint, p_policy_version text, p_items jsonb, p_now timestamp with time zone",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "enqueue_eligibility_recompute",
    "args": "p_user_id uuid, p_recruitment_id uuid, p_reason text, p_metadata jsonb",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ensure_mock_correction_draft",
    "args": "p_mock_test_id uuid, p_user_id uuid, p_category text, p_topic text, p_title text, p_source_questions jsonb",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ensure_mock_correction_drafts",
    "args": "p_mock_test_id uuid, p_user_id uuid, p_drafts jsonb",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ewp_claim_evaluation_job",
    "args": "p_lease_seconds integer, p_job_kinds text[]",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ewp_claim_mastery_outbox",
    "args": "p_lease_seconds integer",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ewp_claim_review_correction_outbox",
    "args": "p_lease_seconds integer",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ewp_complete_language_evaluation",
    "args": "p_job_id uuid, p_claim_token uuid, p_evaluator_version text, p_issues jsonb, p_language_result jsonb, p_dimension_scores jsonb, p_needs_human_review boolean, p_mastery_flag text, p_mastery_idempotency_key text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ewp_complete_mastery_outbox",
    "args": "p_id uuid, p_claim_token uuid, p_evidence jsonb, p_shadow jsonb",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ewp_complete_mastery_outbox_batch",
    "args": "p_id uuid, p_claim_token uuid, p_pairs jsonb",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ewp_complete_review_correction",
    "args": "p_id uuid, p_claim_token uuid, p_evidence jsonb, p_shadow jsonb",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ewp_create_writing_session",
    "args": "p_user uuid, p_prompt uuid, p_study_task uuid, p_mode text, p_projection_revision integer, p_policy text, p_delay integer, p_unit_count integer, p_microtopic uuid, p_constraints jsonb",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ewp_enqueue_review_correction",
    "args": "p_review_event_id uuid",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ewp_error_lab",
    "args": "p_user uuid",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ewp_fail_evaluation_job",
    "args": "p_job_id uuid, p_claim_token uuid, p_error text, p_backoff_seconds integer",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ewp_fail_mastery_outbox",
    "args": "p_id uuid, p_claim_token uuid, p_error text, p_backoff_seconds integer",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ewp_finalize_writing_session",
    "args": "p_user uuid, p_session uuid",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ewp_record_language_evaluator_run",
    "args": "p_evaluation_id uuid, p_unit_version_id uuid, p_evaluation_revision integer, p_input_hash text, p_deterministic_evaluator_version text, p_deterministic_source_comparison text, p_deterministic_needs_human_review boolean, p_deterministic_issue_count integer, p_adapter_version text, p_status text, p_provider text, p_provider_model text, p_prompt_version text, p_semantic_source_comparison text, p_semantic_confidence numeric, p_semantic_needs_human_review boolean, p_semantic_issue_count integer, p_result_json jsonb, p_error_code text, p_error_message text, p_latency_ms integer, p_input_tokens integer, p_output_tokens integer, p_total_tokens integer, p_estimated_cost_usd numeric, p_metadata jsonb",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ewp_recover_evaluation",
    "args": "p_evaluation uuid",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ewp_reject_corrupt_version",
    "args": "p_job_id uuid, p_claim_token uuid, p_error text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ewp_reopen_writing_unit",
    "args": "p_user uuid, p_session uuid, p_unit uuid, p_expected_latest_version uuid",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ewp_submit_writing_unit",
    "args": "p_user uuid, p_session uuid, p_unit_number integer, p_answer text, p_client_wc integer, p_server_wc integer, p_content_hash text, p_expected_version integer, p_det_result jsonb, p_det_version text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ewp_sweep_stale_evaluation_jobs",
    "args": "p_lease_seconds integer",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "ewp_sweep_stale_mastery_outbox",
    "args": "p_lease_seconds integer",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "finalize_document_extraction",
    "args": "p_job_id uuid, p_document_id uuid, p_pages jsonb, p_status text, p_error_code text, p_error_message text, p_metrics jsonb, p_parser_engine text, p_parser_version text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "fn_block_projection_for_question",
    "args": "p_qid uuid, p_reason text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "fn_enqueue_eligibility_for_new_recruitment",
    "args": "",
    "anon_exec": true,
    "auth_exec": true
  },
  {
    "proname": "fn_fanout_alert_event",
    "args": "event_id uuid",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "fn_invalidate_projection_for_question",
    "args": "p_qid uuid",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "fn_invalidate_pyq_projection",
    "args": "",
    "anon_exec": true,
    "auth_exec": true
  },
  {
    "proname": "fn_profiles_protect_privileged_columns",
    "args": "",
    "anon_exec": true,
    "auth_exec": true
  },
  {
    "proname": "is_admin",
    "args": "uid uuid",
    "anon_exec": true,
    "auth_exec": true
  },
  {
    "proname": "project_pyq_question_to_mock_bank",
    "args": "p_pyq_question_id uuid, p_actor_id uuid, p_audit_reason text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "replace_document_pages",
    "args": "p_document_id uuid, p_parser_engine text, p_parser_version text, p_pages jsonb",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "replace_manual_mock_correction_drafts",
    "args": "p_mock_test_id uuid, p_user_id uuid, p_drafts jsonb",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "review_exam_cycle",
    "args": "p_cycle_id text, p_expected_status text, p_target_status text, p_reason text, p_actor_id text, p_actor_email text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "review_exam_eligibility_rule",
    "args": "p_rule_id text, p_expected_status text, p_target_status text, p_reason text, p_actor_id text, p_actor_email text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "review_pyq_paper",
    "args": "p_paper_id text, p_expected_status text, p_target_status text, p_reason text, p_actor_id text, p_actor_email text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "review_syllabus_document",
    "args": "p_document_id text, p_expected_status text, p_target_status text, p_reason text, p_actor_id text, p_actor_email text",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "start_attempt_from_blueprint",
    "args": "p_user uuid, p_exam uuid, p_exam_phase uuid, p_blueprint jsonb, p_template_snapshot jsonb, p_response_rows jsonb, p_expires_at timestamp with time zone",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "submit_calc_gym_session",
    "args": "p_session_id uuid, p_user_id uuid, p_answers jsonb, p_now timestamp with time zone",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "update_pyq_question_review_atomic",
    "args": "p_question_id uuid, p_reviewer_status text, p_reviewed_by uuid, p_reviewed_at timestamp with time zone",
    "anon_exec": false,
    "auth_exec": false
  },
  {
    "proname": "upsert_field_review",
    "args": "p_queue_id uuid, p_field_name text, p_entity_type text, p_entity_key text, p_status text, p_reviewed_by uuid, p_notes text, p_corrected_value jsonb, p_extracted_value jsonb, p_extraction_method text, p_document_id uuid",
    "anon_exec": false,
    "auth_exec": false
  }
]
```
