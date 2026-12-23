-- 360_notif_quiet_1_email_hold_until.sql
-- NOTIF-QUIET-1 (T-NT-10) — let the notification dispatcher hold an alert's
-- email for quiet hours or a daily/weekly digest.
--
-- email_hold_until: the dispatcher leaves the alert's email unsent until this
-- time. NULL = not held (the default; every existing row stays NULL, so
-- nothing already queued changes). Set and cleared only by the backend
-- dispatcher through the service role; learners never write it.
--
-- ADDITIVE ONLY: one nullable column and one partial index. No backfill, no
-- policy change: notification_alerts already has RLS (004_core_rls_policies)
-- and learners have no UPDATE policy on it.

alter table public.notification_alerts
  add column if not exists email_hold_until timestamptz;

comment on column public.notification_alerts.email_hold_until is
  'NOTIF-QUIET-1: email held (quiet hours or digest) until this time; NULL = not held. Written only by the backend dispatcher.';

-- The dispatcher reads pending emails as email_sent = false and
-- (email_hold_until is null or email_hold_until <= now()).
create index if not exists idx_notification_alerts_email_pending
  on public.notification_alerts (email_hold_until)
  where email_sent = false;
