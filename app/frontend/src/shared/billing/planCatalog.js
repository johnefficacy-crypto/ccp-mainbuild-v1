// PLAN-GATE-1: what Free and Pro include. One list, used by the Pricing page
// and the landing page, so the two can never disagree. Prices are not here:
// they come from GET /api/plans.

export const FREE_FEATURES = [
  "Eligibility checks, recruitments, tracker and alerts",
  "Exam pages and the PYQ explorer",
  "Study plan for 1 exam, with Today, focus timer and roadmap",
  "Notes, flashcards and revision",
  "25 practice questions a day",
  "2 full mocks and 4 short mocks a month",
  "Mock review with answers and explanations",
  "Mistake analysis on your latest mock",
  "5 AI messages a day",
  "Community, groups and partners",
];

export const PRO_FEATURES = [
  "Everything in Free",
  "Unlimited practice questions",
  "Unlimited full and short mocks",
  "The adaptive mock, built around your weak topics",
  "Mistake analysis on every mock",
  "50 AI messages a day",
  "Study plans for up to 3 exams",
  "Edit your plan by hand",
  "Priority support",
];

export const PRO_PLAN_CODES = ["pro_monthly", "pro_annual"];

// `cta` is how a buy button names the term ("Get Pro for 1 year — ₹3,000").
const TERM = {
  pro_monthly: { label: "30 days", cta: "30 days", days: 30 },
  pro_annual: { label: "365 days", cta: "1 year", days: 365 },
};

export function rupees(paise) {
  return `₹${(Number(paise || 0) / 100).toLocaleString("en-IN")}`;
}

// The two Pro plans from the /api/plans payload, monthly first. Anything else
// the table holds (legacy rows, a free row) is not offered.
export function proPlansFrom(plans) {
  const byCode = new Map((plans || []).map((p) => [p.plan_code || p.id, p]));
  return PRO_PLAN_CODES.filter((code) => byCode.has(code)).map((code) => {
    const plan = byCode.get(code);
    return {
      id: plan.id,
      code,
      price: rupees(plan.price_inr),
      price_inr: plan.price_inr,
      term: TERM[code].label,
      ctaTerm: TERM[code].cta,
      days: TERM[code].days,
    };
  });
}

// "18 January 2027", in IST — the one date format for plan and trial dates.
export function formatPlanDate(value) {
  if (!value) return "";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return "";
  return d.toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric", timeZone: "Asia/Kolkata" });
}
