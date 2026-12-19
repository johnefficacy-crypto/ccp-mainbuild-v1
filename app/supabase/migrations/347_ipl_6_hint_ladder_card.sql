-- 347_ipl_6_hint_ladder_card.sql
--
-- IPL-6 — hint ladders as reviewed content cards (INV-IPL-01 §Q4 P9).
--
-- Applied version = MAX(filesystem)+1 at authoring (346_ipl_5_text_answer).
-- Reconcile against the deployed state with:
--   SELECT MAX(version) FROM schema_migrations;
-- before applying to any environment. Migrations are immutable once merged.
--
-- WHAT THIS CHANGES
-- -----------------
-- A hint ladder is a content_cards row with content_type = 'hint_ladder',
-- card_subtype = 'ladder', and its ordered hints in the versioned body
-- envelope that migration 340 introduced:
--   body_schema = 'ccp.hint_ladder/v1'
--   body        = {"hints": [{"text": ..., "cost": 1|2|3}, ...]}   (1-4 hints)
-- The body is validated by app/backend/app/content/hint_ladder_validator.py
-- before it is written and again before it is served.
--
-- content_type ('hint_ladder') already passes 291's format check. The subtype
-- check already admits it (291/340 end in `else true`). One constraint blocks
-- it: content_cards_body_envelope_chk (340) requires body IS NULL for every
-- type except topic_note. So:
--
-- 1. content_cards_body_envelope_chk is recreated with one new branch:
--    a hint_ladder carries body_schema = 'ccp.hint_ladder/v1' and a JSON
--    object body. The topic_note branch and the "every other type carries
--    neither" branch are kept verbatim; the latter now excludes hint_ladder.
-- 2. content_cards_subtype_valid is recreated with one new branch:
--    'hint_ladder' -> card_subtype = 'ladder'. 291/340's branches are verbatim.
--
-- EXISTING ROWS
-- -------------
-- No existing row changes. A self-check refuses the migration if any
-- hint_ladder row already exists (none can be valid today: 340's envelope
-- forces their body to NULL). Every other row is checked by exactly the branch
-- that checked it before.
--
-- WHAT DOES NOT CHANGE
-- --------------------
-- Columns, RLS, grants, content_card_links, the review / activate /
-- deactivate RPCs, and is_active's default. Learners see a ladder only
-- when the card is verified and active and its question link is verified (the
-- hint route's reader filters all three).

begin;

do $$
declare
  v_existing bigint;
begin
  select count(*) into v_existing
  from public.content_cards
  where content_type = 'hint_ladder';
  if v_existing > 0 then
    raise exception
      'ipl-6 self-check: % hint_ladder card(s) already exist; this migration must not change existing rows',
      v_existing;
  end if;
end;
$$;

alter table public.content_cards
  drop constraint if exists content_cards_body_envelope_chk;
alter table public.content_cards
  add constraint content_cards_body_envelope_chk check (
    (content_type = 'topic_note'
       and body_schema = 'ccp.topic_note/v1'
       and body is not null
       and jsonb_typeof(body) = 'object')
    or
    (content_type = 'hint_ladder'
       and body_schema = 'ccp.hint_ladder/v1'
       and body is not null
       and jsonb_typeof(body) = 'object')
    or
    (content_type not in ('topic_note', 'hint_ladder')
       and body is null
       and body_schema is null)
  );

alter table public.content_cards
  drop constraint if exists content_cards_subtype_valid;
alter table public.content_cards
  add constraint content_cards_subtype_valid check (
    case content_type
      when 'quant_heuristic' then
        card_subtype in ('shortcut', 'standard_method', 'trap', 'estimation')
      when 'reasoning_strategy' then
        card_subtype in ('approach', 'pattern', 'elimination', 'diagram_method', 'set_method', 'trap')
      when 'topic_note' then
        card_subtype = 'note'
      when 'hint_ladder' then
        card_subtype = 'ladder'
      else true
    end
  );

comment on column public.content_cards.body_schema is
  'Schema id of body: ''ccp.topic_note/v1'' for topic_note (NOTES-1), ''ccp.hint_ladder/v1'' for hint_ladder (IPL-6); NULL for every other content type.';

commit;

select pg_notify('pgrst', 'reload schema');
