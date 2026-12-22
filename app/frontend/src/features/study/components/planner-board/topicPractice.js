/**
 * PLAN-PICK-1 (D2) — where "Practice" on a topic card goes. The ONE place the
 * rule lives; the sheet renders whatever this returns and decides nothing.
 *
 * In plain words:
 *   1. If the topic has no practice set yet, Practice is disabled and says so.
 *   2. Otherwise, if the topic's subject offers the interactive practice
 *      engine and this is a single topic (not a parent standing in for its
 *      subtopics), Practice opens the interactive engine on that topic.
 *   3. Otherwise Practice opens PYQ practice on the topic — for a parent
 *      topic, across its subtopics.
 *
 * Inputs are two reads that already exist:
 *   - `topicPractice` — `practice` from GET /api/study/topics/{id}/note. Its
 *     `kind` says whether the topic is practicable at all, and its `launch` is
 *     the PYQ practice request the server built.
 *   - `subjectModes` — `practice.modes` of the topic's subject from
 *     GET /api/study/subjects: what the Subject Practice Hub offers there.
 *
 * `subjectModes` unknown (the read failed or has not landed) falls through to
 * rule 3: PYQ practice needs nothing from it.
 */
export const INTERACTIVE_MODE = "interactive_practice";
export const PRACTICE_INTERACTIVE = "interactive";
export const PRACTICE_PYQ = "pyq";
export const PRACTICE_NONE = "none";

export const PRACTICE_NONE_REASON = "No practice set for this topic yet.";
export const PRACTICE_PENDING_REASON = "Checking what practice this topic has…";

export const PYQ_START_PATH = "/api/study/mocks/practice/start";

export function subjectStartPath(subjectId) {
  return `/api/study/subjects/${encodeURIComponent(subjectId)}/practice/start`;
}

export function resolveTopicPractice({ topicId, subjectId, topicPractice, subjectModes }) {
  if (!topicPractice) {
    return { kind: PRACTICE_NONE, reason: PRACTICE_PENDING_REASON };
  }
  const launch = topicPractice.kind === "pyq_topic" ? topicPractice.launch : null;
  if (!launch) {
    return { kind: PRACTICE_NONE, reason: PRACTICE_NONE_REASON };
  }
  const interactive = (subjectModes || []).some(
    (m) => m && m.route_type === "server_launch" && m.launch_mode === INTERACTIVE_MODE,
  );
  if (interactive && subjectId && topicId && launch.mode === "topic") {
    return {
      kind: PRACTICE_INTERACTIVE,
      path: subjectStartPath(subjectId),
      body: { mode: INTERACTIVE_MODE, topic_id: topicId },
    };
  }
  return { kind: PRACTICE_PYQ, path: PYQ_START_PATH, body: launch };
}

/** Where a started attempt lives, whichever endpoint started it. */
export function attemptRoute(response) {
  if (response?.route) return response.route;
  return response?.attempt_id ? `/app/study/mocks/attempts/${response.attempt_id}` : null;
}
