/**
 * PracticeTools — the tools row under a subject tab (PRACTICE-1 L5): the
 * subject's own launchers (Calculation Gym, weekly current affairs) as served
 * by the runtime policy, and Improvement Lab on every tab. Routes are
 * unchanged; only the way in moved here.
 *
 * ENG-HUB-1: English's Daily mix and Sentence practice live in the English
 * tab itself (EnglishPractice.jsx), so this row never shows them.
 */
import React, { useState } from "react";
import PropTypes from "prop-types";
import { Link, useNavigate } from "react-router-dom";

import { toolModes, usePracticeStart } from "./practiceData";

const IMPROVEMENT_LAB_ROUTE = "/app/study/improvement-lab";

// Launchers that live elsewhere: Sentence practice is in the English tab's
// Writing section (ENG-HUB-1, one place each).
const ELSEWHERE = new Set(["english_writing"]);

const DESCRIPTIONS = {
  calculation_gym: "Short timed drills for calculation speed.",
  weekly_current_affairs: "This week's current-affairs set.",
};

// Weekly current-affairs outcomes with nothing to run this cycle.
const CA_STATE_COPY = {
  no_bundle: "No current-affairs set is published for your exam yet. Check back soon.",
  empty_bundle: "This week's current-affairs set has no questions yet.",
  bundle_degraded: "This week's current-affairs set is being refreshed. Check back soon.",
  already_submitted: "You've already completed this week's current-affairs practice.",
};

const CARD =
  "flex min-h-[44px] flex-col items-start gap-0.5 rounded-xl border border-slate-200 bg-white px-4 py-3 text-left hover:border-clay-300 focus:outline-none focus-visible:ring-2 focus-visible:ring-clay-500 disabled:opacity-60";

function ToolLink({ to, title, description, testId }) {
  return (
    <Link to={to} className={CARD} data-testid={testId}>
      <span className="text-sm font-medium text-slate-900">{title}</span>
      <span className="text-xs text-slate-500">{description}</span>
    </Link>
  );
}

ToolLink.propTypes = {
  to: PropTypes.string.isRequired,
  title: PropTypes.string.isRequired,
  description: PropTypes.string.isRequired,
  testId: PropTypes.string.isRequired,
};

export default function PracticeTools({ subject }) {
  const navigate = useNavigate();
  const subjectId = subject.subject_id;
  const { post, busy } = usePracticeStart(subjectId);
  const [pending, setPending] = useState(null);
  const [note, setNote] = useState("");
  const launchers = toolModes(subject).filter((m) => m.route_type === "server_launch" && !ELSEWHERE.has(m.type));

  const launch = async (mode) => {
    if (busy) return;
    setPending(mode.type);
    setNote("");
    const out = await post({ mode: mode.launch_mode, topic_id: mode.target_topic_id ?? null });
    setPending(null);
    if (out.failed) return;
    if (out.route) {
      navigate(out.route);
      return;
    }
    setNote(CA_STATE_COPY[out.outcome] || "Nothing is ready to start here yet.");
  };

  return (
    <section aria-label="Tools" className="space-y-2" data-testid={`practice-tools-${subjectId}`}>
      <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">Tools</h3>
      <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
        {launchers.map((mode) => (
          <button
            key={mode.type}
            type="button"
            onClick={() => launch(mode)}
            disabled={busy}
            aria-busy={busy && pending === mode.type}
            className={CARD}
            data-testid={`practice-tool-${mode.type}`}
          >
            <span className="text-sm font-medium text-slate-900">
              {busy && pending === mode.type ? "Starting…" : mode.label}
            </span>
            <span className="text-xs text-slate-500">{DESCRIPTIONS[mode.type] || ""}</span>
          </button>
        ))}
        <ToolLink
          to={IMPROVEMENT_LAB_ROUTE}
          title="Improvement Lab"
          description="Work back through the questions you missed."
          testId="practice-tool-improvement-lab"
        />
      </div>
      {note ? (
        <p className="text-xs text-clay-700" role="status" data-testid={`practice-tools-note-${subjectId}`}>
          {note}
        </p>
      ) : null}
    </section>
  );
}

PracticeTools.propTypes = {
  subject: PropTypes.shape({
    subject_id: PropTypes.string.isRequired,
    practice: PropTypes.shape({ available: PropTypes.bool, modes: PropTypes.array }),
  }).isRequired,
};
