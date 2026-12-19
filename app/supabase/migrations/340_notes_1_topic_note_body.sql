-- 340_notes_1_topic_note_body.sql
--
-- NOTES-1 — store authored topic notes in content_cards (decision N4-b).
--
-- Applied version = MAX(filesystem)+1 at authoring (339_spine_2_mock_review_mastery).
-- Reconcile against the deployed state with:
--   SELECT MAX(version) FROM schema_migrations;
-- before applying to any environment. Migrations are immutable once merged.
--
-- WHAT THIS ADDS
-- --------------
-- 1. content_cards.body jsonb and content_cards.body_schema text.
-- 2. content_cards_body_envelope_chk: a topic_note card MUST carry
--    body_schema = 'ccp.topic_note/v1' and a non-null JSON object body; every
--    other content type MUST carry neither.
-- 3. content_cards_subtype_valid recreated with one new branch:
--    'topic_note' -> card_subtype = 'note'. Every branch from migration 291 is
--    kept verbatim.
--
-- WHY A jsonb BODY, GIVEN THAT 291 REJECTED A jsonb EXTRAS BAG
-- -----------------------------------------------------------
-- 291 rejected an UNTYPED extras bag: a jsonb column with no schema, no single
-- reader and no validator, where type-specific fields would drift unread (its
-- example was applicability_rule, stored and never read). That reasoning still
-- holds and is not reversed here.
--
-- body is a different thing: a VERSIONED, SCHEMA-VALIDATED ENVELOPE with a
-- single reader and a single validator.
--   * Versioned: body_schema names the exact contract ('ccp.topic_note/v1'),
--     and this CHECK ties it to content_type, so a body can never be read
--     without knowing which schema it obeys.
--   * Schema-validated: every body is validated server-side against the one
--     canonical JSON Schema, app/backend/app/content/schemas/topic_note.v1.json,
--     by app/backend/app/content/topic_note_validator.py (decision Q1) before
--     it is written. scripts/load_topic_notes.py is the only writer and refuses
--     to write anything that fails validation.
--   * Single validator/reader: one implementation, in the backend package.
--
-- The flat typed columns do not fit a topic note. A note is an ordered list of
-- SECTIONS, each with an authored key (N1) and its own ordered BLOCKS
-- (paragraphs, bullets, tables, formulas, worked examples, confusion pairs,
-- nested subsections), plus dated FIGURES with staleness and inline SVG
-- figures, plus a remember[] list of recall items (N2). That is nested, ordered
-- and variable-length; flattening it into nullable text columns would either
-- lose the structure or re-invent this schema in column names.
--
-- WHAT DOES NOT CHANGE
-- --------------------
-- * is_active keeps its default of TRUE. Other content types rely on it. A
--   topic_note is loaded with is_active = false explicitly by the loader
--   (decision D7, pinned by a loader test); publishing is verified + explicit
--   activation through cms_activate_content_card, never by the loader.
-- * RLS, grants and the cms_review_content_card / cms_activate_content_card /
--   cms_deactivate_content_card RPCs.
-- * Existing rows: all have body IS NULL and body_schema IS NULL, and none is a
--   topic_note, so the envelope CHECK holds for them as added.

begin;

alter table public.content_cards
  add column if not exists body jsonb,
  add column if not exists body_schema text;

comment on column public.content_cards.body is
  'NOTES-1 (N4-b): versioned, schema-validated envelope. Set only for content_type=''topic_note'', validated against app/content/schemas/topic_note.v1.json before write. Not an extras bag.';
comment on column public.content_cards.body_schema is
  'NOTES-1 (N4-b): schema id of body. ''ccp.topic_note/v1'' for topic_note; NULL for every other content type.';

alter table public.content_cards
  drop constraint if exists content_cards_body_envelope_chk;
alter table public.content_cards
  add constraint content_cards_body_envelope_chk check (
    (content_type = 'topic_note'
       and body_schema = 'ccp.topic_note/v1'
       and body is not null
       and jsonb_typeof(body) = 'object')
    or
    (content_type <> 'topic_note'
       and body is null
       and body_schema is null)
  );

-- Subtype vocabulary: 291's branches verbatim, plus topic_note -> note.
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
      else true
    end
  );

commit;
