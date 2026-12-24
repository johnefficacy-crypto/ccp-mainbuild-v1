/**
 * The English Language subject id and the English tab route, kept apart from
 * the mapping module so the router and the Learning hub can name them without
 * loading it.
 *
 * ENG-HUB-1: English practice lives in Practice's English tab. The old drill
 * routes (/app/study/english-drills and /app/study/practice/drills) redirect
 * here.
 */
export const ENGLISH_SUBJECT_ID = "55555555-5555-5555-5555-555555555552";

export const ENGLISH_TAB_ROUTE = `/app/study/practice?subject=${ENGLISH_SUBJECT_ID}`;
