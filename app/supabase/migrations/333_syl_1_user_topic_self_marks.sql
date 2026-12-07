-- 333_syl_1_user_topic_self_marks.sql — SYL-1 (L2)
--
-- Self-mark ledger: an aspirant's own "I have studied this topic" tick on the
-- syllabus roadmap. One row per (user, topic); presence = marked.
--
-- * Read by app/study_os/roadmap.py as one of four "studied" sources (task,
--   pyq, mock, self). It NEVER feeds mastery: nothing here touches
--   user_topic_mastery or user_topic_mastery_audit.
-- * Written only by FastAPI with the service role
--   (PUT/DELETE /api/study/roadmap/topics/{topic_id}/self-mark).
-- * RLS on with NO policies, and every privilege revoked from anon and
--   authenticated: the client never reads or writes this table directly
--   (SEC-FIX-1). service_role bypasses RLS.
--
-- Idempotent: if not exists / revoke are safe to re-run.

create table if not exists public.user_topic_self_marks (
  user_id   uuid        not null,
  topic_id  uuid        not null references public.topics(id),
  marked_at timestamptz not null default now(),
  primary key (user_id, topic_id)
);

comment on table public.user_topic_self_marks is
  'SYL-1: aspirant self-marked topics ("studied"). Roadmap studied source only; never mastery. Service-role writes via FastAPI; no client policies.';

create index if not exists idx_user_topic_self_marks_user
  on public.user_topic_self_marks (user_id);

alter table public.user_topic_self_marks enable row level security;

revoke all on table public.user_topic_self_marks from anon, authenticated;

-- Reload PostgREST schema cache so the service role sees the table at once.
select pg_notify('pgrst', 'reload schema');
