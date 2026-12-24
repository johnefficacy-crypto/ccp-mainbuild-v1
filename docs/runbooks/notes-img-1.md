# NOTES-IMG-1 — photos and maps in topic notes (bucket, upload, live read)

Use this runbook (gate `notes-img-1`) after the NOTES-IMG-1 code is merged and deployed. It covers the three things code inspection cannot prove: the storage bucket, an upload, and a learner reading an image through a signed URL.

What the code does:

- `ccp.topic_note/v1` has an `image` block. Its `asset` is always `notes/<card_code>/<key>.webp`; the thumbnail is the sibling `notes/<card_code>/<key>.thumb.webp`.
- Migration 365 creates the private bucket `topic-note-media` (WebP only, 300 KB per object) and no `storage.objects` policy. Only the service role reads or writes it.
- `GET /api/study/topics/{topic_id}/note/media/{card_code}/{key}` returns `{thumb_url, full_url, expires_in}`: signed URLs that live at most ten minutes. It applies the topic page's gate (plan coverage, planner-ready exam, verified active note) and answers 404 otherwise.
- `scripts/load_topic_notes.py` blocks a note whose image or thumbnail is not in the bucket.

Do not mark the gate passed from this document. Attach an evidence record with the outputs below.

## 1. Bucket (Supabase SQL editor)

1. Apply `app/supabase/migrations/365_notes_img_1_topic_note_media_bucket.sql`.
2. Check the bucket:

   ```sql
   select id, public, file_size_limit, allowed_mime_types from storage.buckets where id = 'topic-note-media';
   ```

   Expected: one row, `public = false`, `file_size_limit = 307200`, `allowed_mime_types = {image/webp}`.
3. Check that no policy opens it. List every policy on `storage.objects` and read each `qual` / `with_check`:

   ```sql
   select policyname, roles, cmd, qual, with_check from pg_policies where schemaname = 'storage' and tablename = 'objects';
   ```

   Expected: no policy names `topic-note-media`, and no policy applies to every bucket for `anon` or `authenticated`.
4. With the anon key, request `GET <supabase-url>/storage/v1/object/public/topic-note-media/notes/x/y.webp` and `GET <supabase-url>/storage/v1/object/topic-note-media/notes/x/y.webp`. Expected: neither returns an image (400 or 404).

## 2. Upload (service role, one test image)

1. In a notes folder with a reviewed `credits.csv`, run `python workbench/notes-gen/prepare_media.py <folder>` and then `python workbench/notes-gen/check_mains.py <folder>`.
2. Before uploading, run the loader dry run and record that the row is blocked with "not found in bucket":

   ```bash
   python scripts/load_topic_notes.py <folder>/notes
   ```

3. Upload `<folder>/media/notes/` to the bucket, keeping the paths (`notes/<card_code>/<key>.webp` and `.thumb.webp`), with content type `image/webp`, using the service role (dashboard upload or `supabase storage cp`).
4. Run the dry run again. Expected: the row is no longer blocked for media.

## 3. Live read (after the note is loaded, reviewed to verified and activated in Content Studio)

1. As a learner whose plan covers the note's topic, open the topic page. Expected: a small image inside its section with caption and credit under it; the page does not shift when it loads; tap or Enter opens the larger view; Escape closes it and focus returns to the thumbnail.
2. Call the media route with that learner's token and record the status and `expires_in` (expected 200, at most 600). Call it for a `card_code` that is not on that topic and for a learner whose plan does not cover the topic. Expected: 404 both times.
3. Wait past `expires_in` and request the old `thumb_url`. Expected: it no longer returns the image.
4. Deactivate the note in Content Studio and call the media route again. Expected: 404.
