/**
 * ExamNotReady — GATE-1. The one screen every study surface shows when the
 * learner's exam has no planner-ready syllabus yet (409 `not_planner_ready`,
 * or a surface that already knows `planner_ready === false`).
 *
 * It says what is true, offers what works for this exam today — each link
 * only when the availability read confirmed there is something behind it —
 * and offers up to three ready exams to study instead, through the existing
 * switch-primary flow. No date is promised and there is no "notify me".
 *
 * `ExamNotReady` is the container (reads useExamAvailability);
 * `ExamNotReadyView` is the pure view; `ExamNotReadyGate` renders the screen
 * only when the learner's exam is confirmed not ready, and its children
 * otherwise.
 */
import React from "react";
import PropTypes from "prop-types";
import { Link, useNavigate } from "react-router-dom";
import useExamAvailability from "../hooks/useExamAvailability";
import useSwitchPrimaryExam from "../hooks/useSwitchPrimaryExam";

export const PLAN_PATH = "/app/study/plan";

export function notReadyHeading(examName) {
  return `We're still building the full syllabus for ${examName || "your exam"}`;
}

export function worksTodayLinks(exam, availability) {
  const slug = exam?.slug;
  const links = [
    { key: "eligibility", label: "Eligibility check", to: "/app/eligibility/exams" },
    { key: "tracker", label: "Notifications and tracker", to: "/app/eligibility/tracker" },
  ];
  if (availability?.has_pyqs && slug) {
    links.push({
      key: "pyqs",
      label: "Previous year questions",
      to: `/app/exam-intelligence/exams/${encodeURIComponent(slug)}`,
    });
  }
  if (availability?.has_mocks) {
    links.push({ key: "mocks", label: "Mock tests", to: "/app/study/mocks" });
  }
  return links;
}

export function ExamNotReadyView({
  exam,
  availability,
  onSetPrimary,
  switchingId = null,
  switchError = "",
  compact = false,
}) {
  const links = worksTodayLinks(exam, availability);
  const related = (availability?.related_ready || []).slice(0, 3);
  const Heading = compact ? "h3" : "h2";
  return (
    <section
      className={`rounded-2xl border border-[#E7DECB] bg-[#FBF6EF] text-left ${compact ? "p-4" : "p-6"}`}
      aria-labelledby="exam-not-ready-heading"
      data-testid="exam-not-ready"
    >
      <Heading
        id="exam-not-ready-heading"
        className={`font-heading text-clay-900 ${compact ? "text-base font-semibold" : "text-xl font-semibold"}`}
      >
        {notReadyHeading(exam?.name)}
      </Heading>
      <p className="mt-1 text-sm text-clay-800">
        Topic pages, notes and your roadmap open once it is in place.
      </p>

      <div className="mt-4">
        <h4 className="text-[13px] font-semibold text-clay-900">What works today</h4>
        <ul className="mt-2 flex flex-wrap gap-2" data-testid="exam-not-ready-links">
          {links.map((l) => (
            <li key={l.key}>
              <Link
                to={l.to}
                className="inline-flex rounded-full border border-clay-300 bg-white px-3 py-1.5 text-[13px] text-clay-900 underline-offset-2 hover:underline"
                data-testid={`exam-not-ready-link-${l.key}`}
              >
                {l.label}
              </Link>
            </li>
          ))}
        </ul>
      </div>

      {related.length > 0 ? (
        <div className="mt-5" data-testid="exam-not-ready-related">
          <h4 className="text-[13px] font-semibold text-clay-900">Study a ready exam instead</h4>
          <ul className="mt-2 space-y-2">
            {related.map((e) => (
              <li
                key={e.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#E7DECB] bg-white px-3 py-2"
              >
                <span className="text-sm text-clay-900">{e.name}</span>
                <button
                  type="button"
                  className="btn btn-secondary disabled:cursor-not-allowed disabled:opacity-60"
                  onClick={() => onSetPrimary(e)}
                  disabled={Boolean(switchingId)}
                  aria-label={`Set ${e.name} as my primary exam`}
                  data-testid={`exam-not-ready-switch-${e.slug || e.id}`}
                >
                  {switchingId === e.id ? "Switching…" : "Set as my primary exam"}
                </button>
              </li>
            ))}
          </ul>
          {switchError ? (
            <p className="mt-2 text-[13px] text-clay-800" role="alert" data-testid="exam-not-ready-switch-error">
              {switchError}
            </p>
          ) : null}
        </div>
      ) : null}
    </section>
  );
}
const examShape = PropTypes.shape({
  id: PropTypes.string,
  slug: PropTypes.string,
  name: PropTypes.string,
});
ExamNotReadyView.propTypes = {
  exam: examShape,
  availability: PropTypes.shape({
    planner_ready: PropTypes.bool,
    has_pyqs: PropTypes.bool,
    has_mocks: PropTypes.bool,
    related_ready: PropTypes.arrayOf(examShape),
  }),
  onSetPrimary: PropTypes.func.isRequired,
  switchingId: PropTypes.string,
  switchError: PropTypes.string,
  compact: PropTypes.bool,
};

function Loading() {
  return (
    <p className="p-4 text-sm text-clay-700" role="status" data-testid="exam-not-ready-loading">
      Loading…
    </p>
  );
}

// Shared by the container and the gate: the switch flow plus the view.
function Connected({ exam, availability, compact, onSwitched }) {
  const navigate = useNavigate();
  const { switchTo, switchingId, error } = useSwitchPrimaryExam();
  async function setPrimary(next) {
    const out = await switchTo(next.id);
    if (!out.ok) return;
    if (onSwitched) onSwitched(next);
    else navigate(PLAN_PATH);
  }
  return (
    <ExamNotReadyView
      exam={exam}
      availability={availability}
      onSetPrimary={setPrimary}
      switchingId={switchingId}
      switchError={error}
      compact={compact}
    />
  );
}
Connected.propTypes = {
  exam: examShape,
  availability: PropTypes.object,
  compact: PropTypes.bool,
  onSwitched: PropTypes.func,
};

/**
 * The screen itself. Pass `examSlug` (+ `examName`) when the surface knows the
 * exam; omit both to use the learner's primary exam. `onSwitched(exam)`
 * replaces the default "go to the Plan page" after a successful switch.
 */
export default function ExamNotReady({ examSlug, examName, compact = false, onSwitched }) {
  const { status, exam, availability } = useExamAvailability(examSlug, { examName });
  if (status === "loading") return <Loading />;
  return (
    <Connected
      exam={exam || (examName ? { name: examName } : null)}
      availability={availability}
      compact={compact}
      onSwitched={onSwitched}
    />
  );
}
ExamNotReady.propTypes = {
  examSlug: PropTypes.string,
  examName: PropTypes.string,
  compact: PropTypes.bool,
  onSwitched: PropTypes.func,
};

/**
 * For a surface that came back empty rather than 409: show the screen when the
 * learner's primary exam is confirmed not ready, otherwise the surface's own
 * `children` (its normal empty state). Unknown readiness shows `children`.
 */
export function ExamNotReadyGate({ children, compact = false, loadingFallback = null }) {
  const { status, exam, availability } = useExamAvailability(undefined);
  if (status === "loading") return loadingFallback;
  if (status === "ready" && exam && availability.planner_ready === false) {
    return <Connected exam={exam} availability={availability} compact={compact} />;
  }
  return children;
}
ExamNotReadyGate.propTypes = {
  children: PropTypes.node,
  compact: PropTypes.bool,
  loadingFallback: PropTypes.node,
};
