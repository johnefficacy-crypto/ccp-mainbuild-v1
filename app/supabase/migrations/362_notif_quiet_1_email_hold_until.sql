-- 362_notif_quiet_1_email_hold_until.sql
-- NOTIF-QUIET-1 (T-NT-10) — let the notification dispatcher hold an alert's
-- email for quiet hours or a daily/weekly digest.
--
-- email_hold_until: the dispatcher leaves the alert's email unsent until this
-- time. NULL = not held (the default; every existing row stays NULL, so
-- nothing already queued changes). Set and cleared only by the backend
-- dispatcher through the service role; learners never write it.
--
-- NOTIF-FIX-1 additions (same migration, same PR):
--   D1  notification_preferences.email_enabled defaults to true, matching the
--       code ("no settings row" already means email on). Existing rows are
--       NOT changed: an "off" row may have been set on purpose.
--   D7  notification_alerts.email_status: the email's delivery state,
--       pending | sent | held | digest | skipped | expired. Backfill:
--       email_sent = true -> sent; everything else -> pending (the default).
--       email_sent / email_sent_at now mean "an email actually went out".
--
-- No new table and no policy change: notification_alerts already has RLS
-- (004_core_rls_policies) and learners have no UPDATE policy on it.

alter table public.notification_alerts
  add column if not exists email_hold_until timestamptz;

comment on column public.notification_alerts.email_hold_until is
  'NOTIF-QUIET-1: email held (quiet hours or digest) until this time; NULL = not held. Written only by the backend dispatcher.';

-- D1
alter table public.notification_preferences
  alter column email_enabled set default true;

-- D7
alter table public.notification_alerts
  add column if not exists email_status text not null default 'pending';

do $$
begin
  if not exists (
    select 1 from pg_constraint
    where conname = 'notification_alerts_email_status_check'
      and conrelid = 'public.notification_alerts'::regclass
  ) then
    alter table public.notification_alerts
      add constraint notification_alerts_email_status_check
      check (email_status in ('pending', 'sent', 'held', 'digest', 'skipped', 'expired'));
  end if;
end $$;

update public.notification_alerts
   set email_status = 'sent'
 where email_sent = true
   and email_status <> 'sent';

comment on column public.notification_alerts.email_status is
  'NOTIF-FIX-1: email delivery state: pending, sent, held (quiet hours), digest (waiting for the digest), skipped (learner settings), expired (too late). Reason for skipped/expired is in metadata.email. Written only by the backend dispatcher.';

-- The dispatcher reads open emails as email_status in ('pending','held','digest')
-- and (email_hold_until is null or email_hold_until <= now()). A new name:
-- idx_notification_alerts_email_pending already exists (migration 015).
create index if not exists idx_notification_alerts_email_open
  on public.notification_alerts (email_hold_until, priority desc, sent_at)
  where email_status in ('pending', 'held', 'digest');
