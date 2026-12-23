/**
 * The English Language subject id and the Daily mix route, kept apart from
 * drillModules.js so the router and the Practice page can name them without
 * loading the drill module table.
 *
 * PRACTICE-1: the Practice page's English tab builds its tree from the exam
 * syllabus (GET /api/study/subjects/:id/topics); drillModules.js topic ids
 * drive only the Daily mix drill runtime, which is unchanged.
 */
export const ENGLISH_SUBJECT_ID = "55555555-5555-5555-5555-555555555552";

// The existing drill runtime, mounted under Practice. /app/study/english-drills
// now redirects to the English tab.
export const DAILY_MIX_ROUTE = "/app/study/practice/drills";

export const ENGLISH_TAB_ROUTE = `/app/study/practice?subject=${ENGLISH_SUBJECT_ID}`;
