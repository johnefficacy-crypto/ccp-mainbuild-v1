// SEO-1: browser-tab titles for the learner app ("Today · Career Copilot").
// Title only — these pages sit behind login, so they get no description or
// link preview. First match wins; keep specific patterns above general ones.
// appTitles.test.js checks every route in appRoutes.jsx resolves to a title.

const APP_TITLES = [
  [/^\/app\/today$/, "Today"],
  [/^\/app\/profile$/, "Profile"],
  [/^\/app\/help$/, "Help & support"],
  [/^\/app\/saved$/, "Saved"],
  [/^\/app\/eligibility\/recruitments(\/[^/]+)?$/, "Recruitments"],
  [/^\/app\/eligibility\/tracker$/, "Application tracker"],
  [/^\/app\/eligibility(\/.*)?$/, "Eligibility"],
  [/^\/app\/exam-intelligence(\/.*)?$/, "Exam Intelligence"],
  [/^\/app\/exams\/[^/]+\/notification\/[^/]+$/, "Official notification"],
  [/^\/app\/exams\/[^/]+$/, "Exam"],
  [/^\/app\/study$/, "Study"],
  [/^\/app\/study\/plan$/, "Study plan"],
  [/^\/app\/study\/learning$/, "Learning"],
  [/^\/app\/study\/progress$/, "Progress"],
  [/^\/app\/study\/practice\/english\/[^/]+$/, "English writing practice"],
  [/^\/app\/study\/current-affairs\/attempts\/[^/]+$/, "Current affairs"],
  [/^\/app\/study\/calculation-gym\/sessions\/[^/]+$/, "Calculation Gym"],
  [/^\/app\/study\/improvement-lab$/, "Improvement Lab"],
  [/^\/app\/study\/essay\/spine(\/[^/]+)?$/, "Essay spine"],
  [/^\/app\/study\/essay$/, "Essay ideas"],
  [/^\/app\/study\/answer-writing$/, "Answer writing"],
  [/^\/app\/study\/practice\/drills$/, "Daily mix"],
  [/^\/app\/study\/topics\/[^/]+$/, "Topic"],
  [/^\/app\/study\/focus$/, "Focus"],
  [/^\/app\/study\/mocks\/attempts\/[^/]+\/result$/, "Mock result"],
  [/^\/app\/study\/mocks\/attempts\/[^/]+\/review$/, "Mock review"],
  [/^\/app\/study\/mocks\/attempts\/[^/]+$/, "Mock attempt"],
  [/^\/app\/study\/mocks$/, "Mocks"],
  // PRACTICE-1: the old Subjects and English drills routes redirect here.
  [/^\/app\/study\/(practice|subjects|english-drills)$/, "Practice"],
  [/^\/app\/study\/review$/, "Report Card"],
  [/^\/app\/study\/compare$/, "Compare Effort"],
  [/^\/app\/study\/mistakes$/, "Mistakes"],
  [/^\/app\/study\/revision$/, "Revision"],
  [/^\/app\/notes$/, "Notes"],
  [/^\/app\/flashcards(\/[^/]+)?$/, "Flashcards"],
  [/^\/app\/reports$/, "Reports"],
  [/^\/app\/community(\/.*)?$/, "Community"],
  [/^\/app\/groups$/, "Groups"],
  [/^\/app\/(partners|accountability)$/, "Partners"],
  [/^\/app\/resources$/, "Resources"],
  [/^\/app\/marketplace\/[^/]+\/learn$/, "Course"],
  [/^\/app\/marketplace(\/[^/]+)?$/, "Marketplace"],
  [/^\/app\/mentors(\/[^/]+)?$/, "Mentors"],
  [/^\/app\/ai$/, "AI"],
  [/^\/app\/notifications\/preferences$/, "Notification preferences"],
  [/^\/app\/notifications$/, "Notifications"],
  [/^\/app\/pricing$/, "Pricing"],
];

export function appTitleFor(pathname) {
  const path = (pathname || "").replace(/\/+$/, "") || "/";
  const hit = APP_TITLES.find(([pattern]) => pattern.test(path));
  return hit ? hit[1] : null;
}
