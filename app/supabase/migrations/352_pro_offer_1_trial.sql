-- PRO-OFFER-1: the 1-month free Pro trial.
--
-- * user_subscriptions.is_trial — marks the trial row. A trial is an ordinary
--   'active' subscription row for 30 days with no payment behind it, so the
--   entitlement, renewal and refund rules need no change.
-- * user_subscriptions_user_trial_idx — one trial row per account, ever (the
--   row is kept after it ends).
-- * public.trial_claims — one trial per verified phone number, ever. Holds
--   only a keyed hash of the number (the key is the server-side
--   TRIAL_PHONE_PEPPER), never the number. No foreign key on user_id, so the
--   claim outlives a deleted account. Service role only.
-- * start_pro_trial — checks eligibility and creates the trial in one
--   transaction; callable by the service role only.
--
-- Idempotent. No data backfill.

--------------------------------------------------
-- TRIAL MARKER
--------------------------------------------------

alter table public.user_subscriptions
  add column if not exists is_trial boolean not null default false;

create unique index if not exists user_subscriptions_user_trial_idx
  on public.user_subscriptions (user_id)
  where is_trial;

--------------------------------------------------
-- PHONE CLAIMS
--------------------------------------------------

create table if not exists public.trial_claims (
  phone_hash text primary key,
  user_id uuid not null,
  claimed_at timestamptz not null default now()
);

-- RLS on with no policy: no client role can read or write a claim.
alter table public.trial_claims enable row level security;

revoke all on public.trial_claims from public, anon, authenticated;
grant all on public.trial_claims to service_role;

--------------------------------------------------
-- START A TRIAL
--------------------------------------------------

-- outcome: 'started'     the trial row was created
--          'existing'    this account's trial is still running (repeat call)
--          'used'        this account's trial has ended
--          'paid_before' this account has had a paid subscription
--          'phone_used'  another account already took a trial with this phone
--          'no_plan'     the pro_monthly plan row does not exist
create or replace function public.start_pro_trial(
  p_user_id uuid,
  p_phone_hash text default null,
  p_days integer default 30
)
returns table (outcome text, period_start timestamptz, period_end timestamptz)
language plpgsql
security definer
set search_path = public
as $$
declare
  v_now timestamptz := now();
  v_plan uuid;
  v_start timestamptz;
  v_end timestamptz;
  v_owner uuid;
begin
  if p_user_id is null then
    raise exception 'start_pro_trial: p_user_id is required';
  end if;
  if p_days is null or p_days < 1 then
    raise exception 'start_pro_trial: p_days must be >= 1';
  end if;

  -- One start at a time per account; a double tap waits here and then finds
  -- the row the first call wrote.
  perform pg_advisory_xact_lock(hashtextextended('pro_trial:' || p_user_id::text, 0));

  select us.current_period_start, us.current_period_end
    into v_start, v_end
    from public.user_subscriptions us
   where us.user_id = p_user_id and us.is_trial
   limit 1;
  if found then
    return query select case when v_end > v_now then 'existing' else 'used' end, v_start, v_end;
    return;
  end if;

  -- Unpaid orders ('created', 'failed') are not a paid subscription.
  if exists (
    select 1 from public.user_subscriptions us
     where us.user_id = p_user_id
       and not us.is_trial
       and us.status not in ('created', 'failed')
  ) then
    return query select 'paid_before'::text, null::timestamptz, null::timestamptz;
    return;
  end if;

  select sp.id into v_plan
    from public.subscription_plans sp
   where sp.plan_code = 'pro_monthly'
   limit 1;
  if v_plan is null then
    return query select 'no_plan'::text, null::timestamptz, null::timestamptz;
    return;
  end if;

  if p_phone_hash is not null and p_phone_hash <> '' then
    -- A parallel claim of the same phone by another account waits on the
    -- primary key, then sees the winner's row.
    insert into public.trial_claims (phone_hash, user_id, claimed_at)
    values (p_phone_hash, p_user_id, v_now)
    on conflict (phone_hash) do nothing;

    select tc.user_id into v_owner
      from public.trial_claims tc
     where tc.phone_hash = p_phone_hash;
    if v_owner is distinct from p_user_id then
      return query select 'phone_used'::text, null::timestamptz, null::timestamptz;
      return;
    end if;
  end if;

  v_start := v_now;
  v_end := v_now + make_interval(days => p_days);
  insert into public.user_subscriptions
    (user_id, plan_id, status, is_trial, amount_paid_inr, current_period_start, current_period_end)
  values
    (p_user_id, v_plan, 'active', true, 0, v_start, v_end);

  return query select 'started'::text, v_start, v_end;
end;
$$;

revoke all on function public.start_pro_trial(uuid, text, integer) from public, anon, authenticated;
grant execute on function public.start_pro_trial(uuid, text, integer) to service_role;

notify pgrst, 'reload schema';
