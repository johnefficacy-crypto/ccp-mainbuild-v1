-- 341_notes_2_card_link_section_key.sql
--
-- NOTES-2 — question → note-section links (decisions N1, N4-c), plus the link
-- review path those links need.
--
-- Applied version = MAX(filesystem)+1 at authoring (340_notes_1_topic_note_body).
-- Reconcile against the deployed state with:
--   SELECT MAX(version) FROM schema_migrations;
-- before applying to any environment. Migrations are immutable once merged.
--
-- DECISIONS
-- ---------
-- N1   A section key matches ^[a-z][a-z0-9-]{1,63}$ and is unique within a note.
--      Once the card is verified a key cannot change unless a section declares
--      replaces: [old_key]; links are then rewritten in the same transaction.
-- N4-c content_card_links gains section_key. Pending links are created from
--      authored MCQ metadata.source_note.{card_code, section_key}. Questions
--      with no verified link fall back to derive-at-read (match "topic").
--
-- WHAT THIS ADDS
-- --------------
-- A. content_card_links.section_key text, null for every existing link, with
--    the N1 key-format CHECK.
-- B. public.content_card_has_section_key(card_id, key): the single definition
--    of "this key is a live section of this topic_note card's stored body".
--    Used by the guard trigger and the review RPC. (The integrity trigger
--    checks the incoming NEW.body, so it inlines the same section walk.)
-- C. Trigger content_card_links_section_key_guard (BEFORE INSERT OR UPDATE OF
--    section_key, card_id on content_card_links): a non-null section_key must
--    name a section of a topic_note card. Null section_key: no-op, so the
--    existing strategy-card links are unaffected.
-- D. Trigger content_cards_section_key_integrity (BEFORE UPDATE OF body on
--    content_cards, topic_note rows): refuses a body update that would orphan a
--    non-rejected link's section_key. The database safety net for N1.
-- E. public.cms_rekey_topic_note(...): the loader's N1 rename path. Rewrites
--    links from each replaced key to its new key AND writes the new body in one
--    transaction. service_role only.
-- F. public.cms_review_content_card_link(...): the link review lifecycle RPC.
--    Before this migration a content_card_links row could only be moved out of
--    'pending' by an ad-hoc service-role UPDATE (see
--    validation/validate_reasoning_strategy_readiness.sql: "links carry their
--    own reviewer_status but have no separate RPC in v1"). NOTES-2 must not
--    create links that nobody can verify, so the review path ships here.
--    Posture mirrors cms_review_content_card (migration 291): security definer,
--    search_path pinned, actor required, status CAS, transition matrix, audit
--    row in admin_audit_logs (same table and shape). service_role only.
--
-- WHY THE RENAME PARKS LINKS AT NULL
-- ----------------------------------
-- The two triggers check opposite sides of a rename. Moving a link to the new
-- key first fails the guard (the stored body does not have it yet); writing the
-- body first fails the integrity trigger (the link still names the old key).
-- cms_rekey_topic_note therefore, inside one transaction: parks the affected
-- links at section_key = NULL (guard no-op), writes the body (integrity passes),
-- then sets each parked link to its new key (guard passes against the new
-- body). No trigger is bypassed or disabled, and no other session can observe
-- the parked state.
--
-- WHAT DOES NOT CHANGE
-- --------------------
-- RLS, table grants, the (question_id, card_id) unique index, and every
-- existing link (all keep section_key = NULL). No link is verified here.

begin;

-- ═════════════════════════════════════════════════════════════════════════
-- A. Column and format check
-- ═════════════════════════════════════════════════════════════════════════

alter table public.content_card_links
  add column if not exists section_key text;

alter table public.content_card_links
  drop constraint if exists content_card_links_section_key_format_chk;
alter table public.content_card_links
  add constraint content_card_links_section_key_format_chk
  check (section_key is null or section_key ~ '^[a-z][a-z0-9-]{1,63}$');

comment on column public.content_card_links.section_key is
  'NOTES-2 (N4-c): the topic_note section this link points at (DOM anchor #s-<key>). NULL = card-level link; every non-topic_note link is NULL.';

-- ═════════════════════════════════════════════════════════════════════════
-- B. The single "live section key" predicate
-- ═════════════════════════════════════════════════════════════════════════

create or replace function public.content_card_has_section_key(p_card_id uuid, p_key text)
returns boolean
language sql
stable
security invoker
set search_path = public
as $$
  select exists (
    select 1
    from public.content_cards c
    cross join lateral jsonb_array_elements(
      case when jsonb_typeof(c.body -> 'sections') = 'array'
           then c.body -> 'sections' else '[]'::jsonb end
    ) s
    where c.id = p_card_id
      and c.content_type = 'topic_note'
      and s ->> 'key' = p_key
  );
$$;

-- ═════════════════════════════════════════════════════════════════════════
-- C. Link guard: a section_key must name a section of a topic_note card
-- ═════════════════════════════════════════════════════════════════════════

create or replace function public.content_card_links_section_key_guard()
returns trigger
language plpgsql
security invoker
set search_path = public
as $$
declare
  v_type text;
begin
  if new.section_key is null then
    return new;
  end if;

  select content_type into v_type from public.content_cards where id = new.card_id;
  if v_type is distinct from 'topic_note' then
    raise exception 'section_key_invalid: section_key % is set but card % is not a topic_note (content_type=%)',
      new.section_key, new.card_id, coalesce(v_type, '<missing>') using errcode = 'P0422';
  end if;

  if not public.content_card_has_section_key(new.card_id, new.section_key) then
    raise exception 'section_key_missing: % is not a section key of card %', new.section_key, new.card_id
      using errcode = 'P0422';
  end if;

  return new;
end;
$$;

drop trigger if exists content_card_links_section_key_guard on public.content_card_links;
create trigger content_card_links_section_key_guard
  before insert or update of section_key, card_id on public.content_card_links
  for each row execute function public.content_card_links_section_key_guard();

-- ═════════════════════════════════════════════════════════════════════════
-- D. Card integrity: a body update must not orphan a live link (N1 safety net)
-- ═════════════════════════════════════════════════════════════════════════

create or replace function public.content_cards_section_key_integrity()
returns trigger
language plpgsql
security invoker
set search_path = public
as $$
declare
  v_orphan text;
begin
  select l.section_key into v_orphan
  from public.content_card_links l
  where l.card_id = new.id
    and l.reviewer_status <> 'rejected'
    and l.section_key is not null
    and not exists (
      select 1
      from jsonb_array_elements(
        case when jsonb_typeof(new.body -> 'sections') = 'array'
             then new.body -> 'sections' else '[]'::jsonb end
      ) s
      where s ->> 'key' = l.section_key
    )
  limit 1;

  if v_orphan is not null then
    raise exception 'section_key_orphaned: body update removes section key % which a non-rejected link on card % still uses; declare replaces[] (N1)',
      v_orphan, new.id using errcode = 'P0422';
  end if;

  return new;
end;
$$;

drop trigger if exists content_cards_section_key_integrity on public.content_cards;
create trigger content_cards_section_key_integrity
  before update of body on public.content_cards
  for each row when (new.content_type = 'topic_note')
  execute function public.content_cards_section_key_integrity();

-- ═════════════════════════════════════════════════════════════════════════
-- E. Loader rename path (N1): rekey links and write the body atomically
-- ═════════════════════════════════════════════════════════════════════════
-- p_renames is a JSON object {old_key: new_key}. The card must still be an
-- inactive, updatable topic_note (the loader's own guards, re-checked under the
-- row lock). Never touches reviewer_status or is_active.

create or replace function public.cms_rekey_topic_note(
    p_card_id       uuid,
    p_name          text,
    p_topic_id      uuid,
    p_microtopic_id uuid,
    p_body          jsonb,
    p_renames       jsonb
)
returns jsonb
language plpgsql
security definer
set search_path = public
as $$
declare
  v_row     public.content_cards%rowtype;
  v_bad     text;
  v_ids     uuid[];
  v_keys    text[];
  v_rekeyed integer := 0;
begin
  if p_renames is null or jsonb_typeof(p_renames) <> 'object' then
    raise exception 'invalid_renames: p_renames must be a JSON object {old_key: new_key}' using errcode = 'P0422';
  end if;
  select key into v_bad
  from jsonb_each(p_renames)
  where jsonb_typeof(value) <> 'string' or (value #>> '{}') !~ '^[a-z][a-z0-9-]{1,63}$'
  limit 1;
  if v_bad is not null then
    raise exception 'invalid_renames: new key for % is not a valid section key', v_bad using errcode = 'P0422';
  end if;

  select * into v_row from public.content_cards where id = p_card_id for update;
  if not found then
    raise exception 'not_found: content_card % does not exist', p_card_id using errcode = 'P0404';
  end if;
  if v_row.content_type <> 'topic_note' or v_row.is_active
     or v_row.reviewer_status not in ('pending', 'needs_correction') then
    raise exception 'concurrent_modification: card % is no longer an inactive pending/needs_correction topic_note', p_card_id
      using errcode = 'P0409';
  end if;

  -- 1. Park every link on a replaced key at NULL (the guard is a no-op on NULL),
  --    remembering which new key each one gets.
  select coalesce(array_agg(l.id order by l.id), '{}'),
         coalesce(array_agg(r.value #>> '{}' order by l.id), '{}')
    into v_ids, v_keys
  from public.content_card_links l
  join jsonb_each(p_renames) r on r.key = l.section_key
  where l.card_id = p_card_id;

  update public.content_card_links set section_key = null where id = any(v_ids);

  -- 2. Write the body (integrity trigger: parked links are NULL, so they pass).
  update public.content_cards
     set name = p_name,
         topic_id = p_topic_id,
         microtopic_id = p_microtopic_id,
         body = p_body,
         body_schema = 'ccp.topic_note/v1'
   where id = p_card_id;

  -- 3. Point each parked link at its new key (the guard checks the NEW body).
  update public.content_card_links l
     set section_key = m.new_key
    from unnest(v_ids, v_keys) as m(link_id, new_key)
   where l.id = m.link_id;
  get diagnostics v_rekeyed = row_count;

  return jsonb_build_object('ok', true, 'card_id', p_card_id, 'links_rekeyed', v_rekeyed);
end;
$$;

-- ═════════════════════════════════════════════════════════════════════════
-- F. Link review lifecycle RPC
-- ═════════════════════════════════════════════════════════════════════════
-- Transitions (a link has three states, never needs_correction — migration 292):
--   pending  -> verified | rejected
--   verified -> rejected
-- Everything else raises. A reason (8–500 chars) is required for -> rejected;
-- for -> verified it is optional but, when given, must be 8–500 chars. A link
-- with a section_key is verified only while that key is still a live section of
-- its card (the guard trigger does not fire on a status-only update, so the RPC
-- re-checks it with the same predicate).

create or replace function public.cms_review_content_card_link(
    p_link_id         uuid,
    p_expected_status text,
    p_new_status      text,
    p_actor           uuid,
    p_reason          text
)
returns jsonb
language plpgsql
security definer
set search_path = public
as $$
declare
  v_row      public.content_card_links%rowtype;
  v_reason   text := nullif(btrim(coalesce(p_reason, '')), '');
  v_audit_id uuid;
begin
  if p_actor is null then
    raise exception 'missing_actor_id: p_actor must not be NULL' using errcode = 'P0422';
  end if;

  if p_new_status not in ('verified', 'rejected') then
    raise exception 'invalid_target_status: % is not a permitted target status', p_new_status using errcode = 'P0422';
  end if;

  if p_new_status = 'rejected' and v_reason is null then
    raise exception 'invalid_reason: p_reason is required when rejecting a link' using errcode = 'P0422';
  end if;
  if v_reason is not null and (char_length(v_reason) < 8 or char_length(v_reason) > 500) then
    raise exception 'invalid_reason: p_reason must be 8–500 characters' using errcode = 'P0422';
  end if;

  select * into v_row from public.content_card_links where id = p_link_id for update;
  if not found then
    raise exception 'not_found: content_card_link % does not exist', p_link_id using errcode = 'P0404';
  end if;

  if v_row.reviewer_status is distinct from p_expected_status then
    raise exception 'concurrent_modification: expected status=% but found %. Re-fetch and retry.',
      p_expected_status, v_row.reviewer_status using errcode = 'P0409';
  end if;

  if not (
       (v_row.reviewer_status = 'pending'  and p_new_status in ('verified', 'rejected'))
    or (v_row.reviewer_status = 'verified' and p_new_status = 'rejected')
  ) then
    raise exception 'transition_not_allowed: % -> % is not a permitted transition',
      v_row.reviewer_status, p_new_status using errcode = 'P0422';
  end if;

  if p_new_status = 'verified' and v_row.section_key is not null
     and not public.content_card_has_section_key(v_row.card_id, v_row.section_key) then
    raise exception 'section_key_missing: % is no longer a section key of card %; the link cannot be verified',
      v_row.section_key, v_row.card_id using errcode = 'P0422';
  end if;

  update public.content_card_links
     set reviewer_status = p_new_status,
         reviewed_by = p_actor,
         reviewed_at = now()
   where id = p_link_id
  returning * into v_row;

  insert into public.admin_audit_logs (
      actor_id, actor_email, admin_user_id, action, entity_type, entity_id,
      old_value, new_value, notes
  ) values (
      p_actor, null, p_actor,
      'content_card_link_status_transition', 'content_card_link', p_link_id::text,
      jsonb_build_object('status', p_expected_status),
      jsonb_build_object('status', p_new_status,
                         'card_id', v_row.card_id,
                         'question_id', v_row.question_id,
                         'stimulus_id', v_row.stimulus_id,
                         'section_key', v_row.section_key,
                         'reason', v_reason),
      v_reason
  ) returning id into v_audit_id;

  return jsonb_build_object(
      'ok', true, 'audit_id', v_audit_id, 'link_id', p_link_id, 'card_id', v_row.card_id,
      'prev_status', p_expected_status, 'new_status', p_new_status
  );
end;
$$;

-- ═════════════════════════════════════════════════════════════════════════
-- G. EXECUTE: service_role only
-- ═════════════════════════════════════════════════════════════════════════

do $$
declare fn text;
begin
  foreach fn in array array[
    'public.content_card_has_section_key(uuid, text)',
    'public.cms_rekey_topic_note(uuid, text, uuid, uuid, jsonb, jsonb)',
    'public.cms_review_content_card_link(uuid, text, text, uuid, text)'
  ]
  loop
    execute format('revoke execute on function %s from public', fn);
    execute format('revoke execute on function %s from anon', fn);
    execute format('revoke execute on function %s from authenticated', fn);
    execute format('grant  execute on function %s to service_role', fn);
  end loop;
end $$;

commit;
