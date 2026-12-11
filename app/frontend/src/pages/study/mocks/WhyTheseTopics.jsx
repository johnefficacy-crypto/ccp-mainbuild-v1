import React from "react";
import PropTypes from "prop-types";
import { Pill } from "../../../shared/ui/studyos";

// ADAPT-1 — "Why these topics" for an adaptive mock: the topics the mock picked
// for this aspirant and a reason chip for each, read from the attempt's frozen
// adaptive_plan. Sections the mock could not adapt are simply left out.

export const REASON_CHIPS = {
  weak: "weak",
  due_for_revision: "due for revision",
  not_yet_tested: "not yet tested",
  new: "new",
};

const CHIP_TONE = {
  weak: "rose",
  due_for_revision: "amber",
  not_yet_tested: "dusk",
  new: "sage",
};

export function planTopics(plan) {
  const out = [];
  (plan || []).forEach((section) => {
    (section?.topics || []).forEach((t) => {
      if (!t?.topic_id || !REASON_CHIPS[t.reason]) return;
      const existing = out.find((o) => o.topic_id === t.topic_id);
      if (existing) existing.count += t.count || 0;
      else out.push({ topic_id: t.topic_id, name: t.topic_name || "Topic", reason: t.reason, count: t.count || 0 });
    });
  });
  return out;
}

export default function WhyTheseTopics({ plan, className = "" }) {
  const topics = planTopics(plan);
  if (!topics.length) return null;
  return (
    <details className={`rounded-xl border border-clay-100 bg-white px-3 py-2 text-sm ${className}`} data-testid="why-these-topics">
      <summary className="cursor-pointer font-medium">Why these topics</summary>
      <ul className="mt-2 space-y-1">
        {topics.map((t) => (
          <li key={t.topic_id} className="flex items-center justify-between gap-2" data-testid="why-topic">
            <span>
              {t.name}
              <span className="text-clay-700"> · {t.count} {t.count === 1 ? "question" : "questions"}</span>
            </span>
            <span data-testid={`why-chip-${t.reason}`}>
              <Pill tone={CHIP_TONE[t.reason]}>{REASON_CHIPS[t.reason]}</Pill>
            </span>
          </li>
        ))}
      </ul>
    </details>
  );
}

WhyTheseTopics.propTypes = {
  plan: PropTypes.arrayOf(
    PropTypes.shape({
      section_id: PropTypes.string,
      eligible: PropTypes.bool,
      topics: PropTypes.arrayOf(
        PropTypes.shape({
          topic_id: PropTypes.string,
          topic_name: PropTypes.string,
          reason: PropTypes.string,
          count: PropTypes.number,
        }),
      ),
    }),
  ),
  className: PropTypes.string,
};
