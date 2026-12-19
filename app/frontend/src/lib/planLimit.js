// PLAN-GATE-1: the one channel a 402 `plan_limit` travels on.
//
// The api client emits here for every refused request; UpgradePromptHost
// listens and shows the prompt. Kept free of React and of the api client so
// both can import it.

const listeners = new Set();

export function onPlanLimit(listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function emitPlanLimit(detail) {
  listeners.forEach((listener) => {
    try {
      listener(detail);
    } catch {
      // a broken listener must not break the request that hit the limit
    }
  });
}

// What ran out, in the learner's words. `limit` is the free allowance.
const COPY = {
  practice_q: (d) => ({
    title: "You've used today's practice questions",
    body: `The free plan includes ${d.limit} practice questions a day. Pro has no daily limit.`,
  }),
  mock_full: (d) => ({
    title: "You've used this month's full mocks",
    body: `The free plan includes ${d.limit} full mocks a month. Pro has no monthly limit.`,
  }),
  mock_short: (d) => ({
    title: "You've used this month's short mocks",
    body: `The free plan includes ${d.limit} short mocks a month. Pro has no monthly limit.`,
  }),
  ai_msg: (d) => ({
    title: "You've used today's AI messages",
    body:
      d.limit >= 50
        ? `Pro includes ${d.limit} AI messages a day.`
        : `The free plan includes ${d.limit} AI messages a day. Pro includes 50.`,
  }),
  mock_adaptive: () => ({
    title: "The adaptive mock is part of Pro",
    body: "It builds each mock around your weak topics, revision due and a few new ones.",
  }),
  analysis_history: () => ({
    title: "Deep analysis of older mocks is part of Pro",
    body: "On the free plan, mistake categories and corrections cover your most recent mock. Answers and explanations stay open for every mock.",
  }),
  tracked_exams: (d) => ({
    title: d.limit > 1 ? `Pro plans for up to ${d.limit} exams` : "The free plan covers one exam",
    body: d.limit > 1 ? "Remove an exam to add another." : "Pro plans for up to 3 exams at once.",
  }),
  plan_manual_override: () => ({
    title: "Editing your plan by hand is part of Pro",
    body: "Pro lets you add, move and remove tasks on your plan.",
  }),
};

export function planLimitCopy(detail) {
  const make = COPY[detail?.feature];
  return make
    ? make(detail)
    : { title: "This is part of Pro", body: "You've reached what the free plan includes." };
}

export function planLimitMessage(detail) {
  return planLimitCopy(detail).title + ".";
}

// "today at 12:00 am" style is noise: say when in plain words.
export function formatResetsAt(resetsAt, now = new Date()) {
  if (!resetsAt) return "";
  const at = new Date(resetsAt);
  if (Number.isNaN(at.getTime())) return "";
  const hours = (at.getTime() - now.getTime()) / 3600000;
  if (hours <= 0) return "";
  if (hours <= 24) return "Resets at midnight (IST).";
  const date = at.toLocaleDateString("en-IN", { day: "numeric", month: "long", timeZone: "Asia/Kolkata" });
  return `Resets on ${date}.`;
}
