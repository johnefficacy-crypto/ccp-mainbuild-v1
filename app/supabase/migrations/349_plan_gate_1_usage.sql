-- PLAN-GATE-1: free-tier usage counters and payment receipt numbers.
--
-- * public.plan_usage — one counter per (user, feature, IST period).
--   Owner may read; every write goes through the service role (SEC-FIX-1:
--   client writes go through FastAPI).
-- * plan_usage_consume / plan_usage_release — atomic increment-and-check and
--   its undo, callable by the service role only.
-- * payment_history.receipt_no + a sequence behind next_receipt_no().
--
-- Idempotent. No data backfill.

--------------------------------------------------
-- USAGE COUNTERS
--------------------------------------------------

create table if not exists public.plan_usage (
  user_id uuid not null references auth.users(id) on delete cascade,
  feature text not null,
  period_key text not null,
  count integer not null default 0,
  updated_at timestamptz not null default now(),
  constraint plan_usage_feature_check
    check (feature in ('practice_q', 'mock_full', 'mock_short', 'ai_msg')),
  constraint plan_usage_count_check check (count >= 0),
  constraint plan_usage_user_feature_period_key
    unique (user_id, feature, period_key)
);

alter table public.plan_usage enable row level security;

drop policy if exists "plan_usage read own" on public.plan_usage;
create policy "plan_usage read own"
  on public.plan_usage for select
  to authenticated
  using (user_id = auth.uid());

revoke all on public.plan_usage from anon, authenticated;
grant select on public.plan_usage to authenticated;
grant all on public.plan_usage to service_role;

-- Take p_amount units if that keeps the counter within p_limit. The UPDATE
-- holds the row lock while it checks, so parallel calls cannot overshoot.
create or replace function public.plan_usage_consume(
  p_user_id uuid,
  p_feature text,
  p_period_key text,
  p_limit integer,
  p_amount integer default 1
)
returns table (allowed boolean, used integer)
language plpgsql
security definer
set search_path = public
as $$
declare
  v_count integer;
begin
  if p_amount is null or p_amount < 1 then
    raise exception 'plan_usage_consume: p_amount must be >= 1';
  end if;

  insert into public.plan_usage (user_id, feature, period_key, count)
  values (p_user_id, p_feature, p_period_key, 0)
  on conflict (user_id, feature, period_key) do nothing;

  update public.plan_usage pu
     set count = pu.count + p_amount,
         updated_at = now()
   where pu.user_id = p_user_id
     and pu.feature = p_feature
     and pu.period_key = p_period_key
     and pu.count + p_amount <= p_limit
  returning pu.count into v_count;

  if found then
    return query select true, v_count;
    return;
  end if;

  select pu.count into v_count
    from public.plan_usage pu
   where pu.user_id = p_user_id
     and pu.feature = p_feature
     and pu.period_key = p_period_key;
  return query select false, coalesce(v_count, 0);
end;
$$;

-- Give units back for a request that failed after it was counted.
create or replace function public.plan_usage_release(
  p_user_id uuid,
  p_feature text,
  p_period_key text,
  p_amount integer default 1
)
returns integer
language sql
security definer
set search_path = public
as $$
  update public.plan_usage pu
     set count = greatest(0, pu.count - greatest(0, coalesce(p_amount, 0))),
         updated_at = now()
   where pu.user_id = p_user_id
     and pu.feature = p_feature
     and pu.period_key = p_period_key
  returning pu.count;
$$;

revoke all on function public.plan_usage_consume(uuid, text, text, integer, integer) from public, anon, authenticated;
revoke all on function public.plan_usage_release(uuid, text, text, integer) from public, anon, authenticated;
grant execute on function public.plan_usage_consume(uuid, text, text, integer, integer) to service_role;
grant execute on function public.plan_usage_release(uuid, text, text, integer) to service_role;

--------------------------------------------------
-- RECEIPT NUMBERS
--------------------------------------------------

create sequence if not exists public.payment_receipt_seq;

alter table public.payment_history
  add column if not exists receipt_no text;

create unique index if not exists payment_history_receipt_no_key
  on public.payment_history(receipt_no)
  where receipt_no is not null;

-- One receipt per Razorpay payment, however many event rows it has.
create unique index if not exists payment_history_receipt_payment_key
  on public.payment_history(razorpay_payment_id)
  where receipt_no is not null;

-- CCP-RCPT-<YYYY>-<6-digit sequence>, the year in IST.
create or replace function public.next_receipt_no()
returns text
language sql
security definer
set search_path = public
as $$
  select 'CCP-RCPT-'
      || to_char(now() at time zone 'Asia/Kolkata', 'YYYY')
      || '-'
      || lpad(nextval('public.payment_receipt_seq')::text, 6, '0');
$$;

revoke all on function public.next_receipt_no() from public, anon, authenticated;
grant execute on function public.next_receipt_no() to service_role;
revoke all on sequence public.payment_receipt_seq from public, anon, authenticated;
grant usage, select on sequence public.payment_receipt_seq to service_role;

notify pgrst, 'reload schema';
