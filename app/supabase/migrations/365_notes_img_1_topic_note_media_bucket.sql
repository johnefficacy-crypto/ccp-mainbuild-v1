-- 365_notes_img_1_topic_note_media_bucket.sql
--
-- NOTES-IMG-1 — storage for the photos and maps inside topic notes.
--
-- A ccp.topic_note/v1 `image` block names a WebP file at
--   notes/<card_code>/<key>.webp        (full, at most 1,280 px wide, 300 KB)
--   notes/<card_code>/<key>.thumb.webp  (thumbnail, at most 480 px wide, 60 KB)
-- in the bucket created here. No table and no column is added: the block lives
-- in content_cards.body (migration 340) and follows that card's review
-- lifecycle.
--
-- PRIVATE, and no storage.objects policy is created for it. storage.objects has
-- row level security enabled by Supabase, so with no policy naming this bucket
-- neither `anon` nor `authenticated` can read, list, write or delete its
-- objects. Only the service role (which bypasses RLS) can:
--   * write  — the operator upload of prepare_media.py output;
--   * read   — the backend, which signs a short-lived URL for a learner after
--              the topic page's own gate (plan coverage, verified active note),
--              the MEDIA-1 pattern. Nothing is served over a public URL.
-- The bucket itself enforces the format and the larger size limit, whoever
-- writes.
--
-- Idempotent. Apply BEFORE any note with an image block is loaded.

BEGIN;

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('topic-note-media', 'topic-note-media', false, 307200, array['image/webp'])
on conflict (id) do update
  set public = false,
      file_size_limit = 307200,
      allowed_mime_types = array['image/webp'];

COMMIT;
