# SOCIAL-FIX-1 — real Community spaces and partner matching (migration 368)

Reusable procedure. Record each execution as an evidence file and link it from
the `social-fix-1` gate in `docs/operator-validation/registry.json`.

## What the migration does

- Seeds seven Community spaces, matched by slug and left alone if a space with
  that slug already exists: `upsc-state-psc`, `ssc`, `banking-insurance`,
  `railways`, `regulatory`, `teaching`, `general`. All are active.
- Gives each space the channels General, Strategy & doubts, Mock reviews and
  Current affairs. Teaching and General get no Current affairs. That makes 26
  channels. `created_by` stays NULL: these are platform channels.
- Adds no posts and no users.
- Creates `public.partner_match_preferences`: one row per learner with the
  answers to the partner wizard and an `opted_in` flag. RLS is on, with an
  owner SELECT policy only; every write goes through FastAPI.
- Ends with a self-check. If the counts are wrong, RLS is off, or a client
  write policy exists, the self-check raises and the whole migration rolls
  back.

## Steps

1. Open `app/supabase/migrations/368_social_fix_1_spaces_and_partner_matching.sql`,
   paste the whole file into the SQL editor and run it.
   - Expected: success, with the notice
     `social-fix-1 self-check: passed (7 spaces, 26 channels)`.
   - Running it a second time must succeed with the same notice and add no
     rows.
2. Run this check:

   ```sql
   select (select count(*) from public.community_spaces where is_active) as spaces,
          (select count(*) from public.community_channels c join public.community_spaces s on s.id = c.space_id
            where s.slug in ('upsc-state-psc','ssc','banking-insurance','railways','regulatory','teaching','general')) as channels,
          (select relrowsecurity from pg_class where oid = 'public.partner_match_preferences'::regclass) as rls_on,
          (select string_agg(policyname || ':' || cmd, ', ') from pg_policies where tablename = 'partner_match_preferences') as policies;
   ```

   Expected: `spaces` ≥ 7, `channels` = 26, `rls_on` = true, and
   `policies` = `partner_match_preferences_owner_select:SELECT`.
3. Deploy the backend and frontend from the merged `main`.
4. Sign in as a test learner. Open `/app/community` and confirm that the seven
   spaces are listed, that each opens its channels, and that no sample person
   appears anywhere: Kavya, Aarav, Arjun or any other.
5. Open `/app/partners` and confirm that no sample person appears and that the
   text "Matching is coming soon" and "saved on this device" is gone.
   - Save the wizard with matching on. Reload the page and confirm the answers
     are still there.
   - The matches card reads "No one preparing for {exam} has opted in yet."
6. Sign in as a second test learner, opt in for the same exam, and confirm
   that each learner appears in the other's matches with only a display name,
   exam, stage, check-in time and language. Invite one from the other, then
   accept the invite on the other account.
7. Open `/app/mentors` and confirm it reads "Mentors are joining soon." with a
   Become a mentor link, and that "You as mentor" shows no sample earnings.

## Rollback

There is no rollback for the seed: spaces and channels with no posts can be
archived from the admin console. If the table must go, run
`drop table public.partner_match_preferences;` after taking the backend
routes out of service.
