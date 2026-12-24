-- NOTES-CORR-1 -- correct one outdated figure in each of three LIVE Prelims economy notes.
-- WRITES to production. Not a migration. NOT EXECUTED BY AUTHOR.
--
-- Verified, active cards cannot be reloaded by scripts/load_topic_notes.py, so this edits the
-- figure in place. It changes one item of one `figures` block per note (value, as_of,
-- revised_at) and writes one public.admin_audit_logs row per note holding the old and the new
-- figure. It does not touch reviewer_status or is_active, so the new wording goes live at once
-- WITHOUT a Content Studio review: whoever runs it is approving the text below.
--
-- All or nothing: Block 1 is one statement. It stops, changing nothing, if a card is missing,
-- is not a topic_note, or its figure is neither the expected old one nor the new one.
-- Safe to run twice: a note that already has the new figure is skipped.
-- Run Block 1, then Block 2.

-- ── Block 1: the correction ──────────────────────────────────────────────────────────────
DO $fix$
DECLARE
  r record;
  v_id uuid;
  v_body jsonb;
  v_path text[];
  v_n int;
  v_found jsonb;
BEGIN
  FOR r IN
    SELECT * FROM (VALUES
      ('pre-eco-economic-planning-and-niti-aayog', 'niti-vc',
       $j${"key": "niti-vc", "claim": "Vice-Chairperson of NITI Aayog", "value": "Suman Bery (since 1 May 2022); confirm the current holder", "as_of": "2022-05-01", "revised_at": "2026-12-13T10:00:00+05:30", "stale_by": "2027-06-15", "institution": "NITI Aayog"}$j$::jsonb,
       $j${"key": "niti-vc", "claim": "Vice-Chairperson of NITI Aayog", "value": "Ashok Kumar Lahiri, appointed 24 April 2026 (succeeded Suman Bery)", "as_of": "2026-04-24", "revised_at": "2026-12-24T10:00:00+05:30", "stale_by": "2027-06-15", "institution": "NITI Aayog"}$j$::jsonb),
      ('pre-eco-digital-payments-and-payment-systems', 'upi-fy26',
       $j${"key": "upi-fy26", "claim": "UPI volume, 2025-26", "value": "About 218.6 billion transactions in the year; monthly volumes above 24 billion by August 2026", "as_of": "2026-03-31", "revised_at": "2026-12-13T10:00:00+05:30", "stale_by": "2027-06-15", "institution": "NPCI"}$j$::jsonb,
       $j${"key": "upi-fy26", "claim": "UPI volume, 2025-26", "value": "About 241.6 billion transactions worth about ₹314 lakh crore; monthly volumes above 24 billion by August 2026", "as_of": "2026-03-31", "revised_at": "2026-12-24T10:00:00+05:30", "stale_by": "2027-06-15", "institution": "NPCI"}$j$::jsonb),
      ('pre-eco-international-trade-and-wto', 'fta-watch',
       $j${"key": "fta-watch", "claim": "Recent trade agreements", "value": "EU FTA talks concluded January 2026 (signature pending); New Zealand FTA signed 27 April 2026; US talks continuing", "as_of": "2026-09-11", "revised_at": "2026-12-13T10:00:00+05:30", "stale_by": "2027-03-31", "institution": "Department of Commerce"}$j$::jsonb,
       $j${"key": "fta-watch", "claim": "Recent trade agreements", "value": "NZ FTA signed 27 April 2026; EU FTA signed 16 December 2026; US interim deal agreed 14 December 2026, not yet in force", "as_of": "2026-12-16", "revised_at": "2026-12-24T10:00:00+05:30", "stale_by": "2027-03-31", "institution": "Department of Commerce"}$j$::jsonb)
    ) AS t(card_code, fig_key, old_fig, new_fig)
  LOOP
    SELECT id, body INTO v_id, v_body
    FROM public.content_cards
    WHERE card_code = r.card_code AND content_type = 'topic_note'
    FOR UPDATE;
    IF NOT FOUND THEN
      RAISE EXCEPTION 'NOTES-CORR-1: no topic_note %', r.card_code;
    END IF;

    SELECT count(*), min(i.item::text)::jsonb,
           string_to_array(min(format('sections,%s,blocks,%s,items,%s', s.n - 1, b.n - 1, i.n - 1)), ',')
      INTO v_n, v_found, v_path
    FROM jsonb_array_elements(v_body -> 'sections') WITH ORDINALITY AS s(item, n)
    CROSS JOIN LATERAL jsonb_array_elements(s.item -> 'blocks') WITH ORDINALITY AS b(item, n)
    CROSS JOIN LATERAL jsonb_array_elements(
      CASE WHEN b.item ->> 'type' = 'figures' THEN b.item -> 'items' ELSE '[]'::jsonb END
    ) WITH ORDINALITY AS i(item, n)
    WHERE i.item ->> 'key' = r.fig_key;

    IF v_n <> 1 THEN
      RAISE EXCEPTION 'NOTES-CORR-1: % has % figures with key %, expected 1', r.card_code, v_n, r.fig_key;
    END IF;
    IF v_found = r.new_fig THEN
      RAISE NOTICE 'NOTES-CORR-1: % already corrected, skipped', r.card_code;
      CONTINUE;
    END IF;
    IF v_found <> r.old_fig THEN
      RAISE EXCEPTION 'NOTES-CORR-1: % figure % is not the expected text: %', r.card_code, r.fig_key, v_found;
    END IF;

    UPDATE public.content_cards
       SET body = jsonb_set(v_body, v_path, r.new_fig, false)
     WHERE id = v_id;

    INSERT INTO public.admin_audit_logs
      (actor_id, actor_email, action, entity_type, entity_id, old_value, new_value, notes)
    VALUES
      (NULL, 'operator-sql:NOTES-CORR-1', 'content_card.figure_correction', 'content_card', v_id::text,
       jsonb_build_object('card_code', r.card_code, 'figure', r.old_fig),
       jsonb_build_object('card_code', r.card_code, 'figure', r.new_fig), 'NOTES-CORR-1');
    RAISE NOTICE 'NOTES-CORR-1: % corrected', r.card_code;
  END LOOP;
END
$fix$;

-- ── Block 2: verify (read-only) ──────────────────────────────────────────────────────────
-- Expected: 3 rows, every result = 'ok', reviewer_status 'verified', is_active true, audit_rows 1.
WITH want(card_code, fig_key, fig) AS (VALUES
  ('pre-eco-economic-planning-and-niti-aayog', 'niti-vc', $j${"key": "niti-vc", "claim": "Vice-Chairperson of NITI Aayog", "value": "Ashok Kumar Lahiri, appointed 24 April 2026 (succeeded Suman Bery)", "as_of": "2026-04-24", "revised_at": "2026-12-24T10:00:00+05:30", "stale_by": "2027-06-15", "institution": "NITI Aayog"}$j$::jsonb),
  ('pre-eco-digital-payments-and-payment-systems', 'upi-fy26', $j${"key": "upi-fy26", "claim": "UPI volume, 2025-26", "value": "About 241.6 billion transactions worth about ₹314 lakh crore; monthly volumes above 24 billion by August 2026", "as_of": "2026-03-31", "revised_at": "2026-12-24T10:00:00+05:30", "stale_by": "2027-06-15", "institution": "NPCI"}$j$::jsonb),
  ('pre-eco-international-trade-and-wto', 'fta-watch', $j${"key": "fta-watch", "claim": "Recent trade agreements", "value": "NZ FTA signed 27 April 2026; EU FTA signed 16 December 2026; US interim deal agreed 14 December 2026, not yet in force", "as_of": "2026-12-16", "revised_at": "2026-12-24T10:00:00+05:30", "stale_by": "2027-03-31", "institution": "Department of Commerce"}$j$::jsonb)
)
SELECT w.card_code, c.reviewer_status, c.is_active,
       CASE WHEN c.body @> jsonb_build_object('sections', jsonb_build_array(jsonb_build_object(
                   'blocks', jsonb_build_array(jsonb_build_object('items', jsonb_build_array(w.fig))))))
            THEN 'ok' ELSE 'NOT CORRECTED' END AS result,
       (SELECT count(*) FROM public.admin_audit_logs a
         WHERE a.notes = 'NOTES-CORR-1' AND a.entity_id = c.id::text) AS audit_rows
FROM want w
LEFT JOIN public.content_cards c ON c.card_code = w.card_code
ORDER BY w.card_code;
