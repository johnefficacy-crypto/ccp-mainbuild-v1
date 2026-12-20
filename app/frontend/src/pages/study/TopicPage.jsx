/**
 * TopicPage — one topic's page (NOTES-3, N4-a): /app/study/topics/:topicId.
 *
 * Mounted UNDER StudyShell and inside RouteErrorBoundary, ABSENT from the
 * sidebar (no-new-surface rule). Entered from the subject hub tree
 * (SubjectTopicTree) and the syllabus roadmap's "Study" links.
 *
 * Source of truth: GET /api/study/topics/{id}/note (useTopicNote). Header:
 * breadcrumb, the roadmap state chip + Weak / Revise flags, "Practice this
 * topic" (interactive topic practice when `practice.kind` is `pyq_topic`, via
 * the useTopicPracticeStart data-layer hook; disabled with a note otherwise).
 * No generated topic mock here: the Mocks page starts those. Body: the Learn view when the server
 * lists it in `views_available`, else a quiet empty state. A macro topic lists
 * its subtopics as links. Reading never records progress.
 */
import React from "react";
import PropTypes from "prop-types";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import useTopicNote from "../../features/study/topic-note/useTopicNote";
import LearnView from "../../features/study/topic-note/LearnView";
import { topicHref } from "../../features/study/topic-note/paths";
import useTopicPracticeStart from "../../features/study/topic-note/useTopicPracticeStart";
import { setAttemptReturnContext } from "./mocks/attemptReturnContext";
import { FlagBadge, StateChip } from "./components/roadmap/SyllabusRoadmap";
import ExamNotReady from "../../features/study/components/ExamNotReady";

const PROGRESS_PATH = "/app/study/progress";
const VIEW_LABELS = { learn: "Learn" };
export const EMPTY_NOTE_COPY = "Notes for this topic are being prepared.";

export const PRACTICE_NONE_COPY =
  "Practice for this topic opens once its questions are mapped to your exam's papers.";
export const PRACTICE_ERROR_COPY = "Couldn't start practice. Try again.";

/**
 * "Practice this topic", by `practice.kind` (NOTES-3-FIX, TOPIC-ROUTE-1):
 *   pyq_topic → start interactive topic practice, open the attempt;
 *   none      → disabled, one line under it; no navigation.
 * A failed start shows an inline error and stays on the page. Never falls
 * back to the mocks list.
 */
export function PracticeButton({ practice, testId = "topic-practice" }) {
  const navigate = useNavigate();
  const location = useLocation();
  const { start, starting } = useTopicPracticeStart();
  const [error, setError] = React.useState("");
  const kind = practice?.kind;
  const startable = kind === "pyq_topic";

  async function onClick() {
    if (!startable || starting) return;
    setError("");
    const out = await start(practice);
    if (out.ok) {
      setAttemptReturnContext(out.attemptId, {
        return_to: `${location.pathname}${location.hash || ""}`,
        source_label: "Back to topic",
      });
      navigate(`/app/study/mocks/attempts/${out.attemptId}`);
      return;
    }
    setError(PRACTICE_ERROR_COPY);
  }

  const noteId = `${testId}-note`;
  return (
    <div data-practice-kind={kind || "none"}>
      <button
        type="button"
        className="btn btn-primary disabled:cursor-not-allowed disabled:opacity-60"
        onClick={onClick}
        disabled={!startable || starting}
        aria-describedby={!startable ? noteId : undefined}
        data-testid={testId}
      >
        {starting ? "Starting…" : "Practice this topic"}
      </button>
      {!startable ? (
        <p id={noteId} className="mt-2 text-[13px] text-clay-700" data-testid={noteId}>
          {PRACTICE_NONE_COPY}
        </p>
      ) : null}
      {error ? (
        <p className="mt-2 text-[13px] text-clay-700" role="alert" data-testid={`${testId}-error`}>
          {error}
        </p>
      ) : null}
    </div>
  );
}
PracticeButton.propTypes = {
  practice: PropTypes.shape({
    kind: PropTypes.oneOf(["pyq_topic", "none"]),
    launch: PropTypes.object,
    reason: PropTypes.string,
  }),
  testId: PropTypes.string,
};

function Breadcrumb({ topic }) {
  return (
    <nav aria-label="Breadcrumb" className="text-[13px] text-clay-700" data-testid="topic-breadcrumb">
      <ol className="flex flex-wrap items-center gap-1">
        {topic.subject?.name ? <li>{topic.subject.name}</li> : null}
        {topic.parent ? (
          <li>
            <span aria-hidden="true">› </span>
            <Link to={topicHref(topic.parent.id)} className="underline-offset-2 hover:underline">
              {topic.parent.name}
            </Link>
          </li>
        ) : null}
        <li aria-current="page">
          <span aria-hidden="true">› </span>
          {topic.name}
        </li>
      </ol>
    </nav>
  );
}
Breadcrumb.propTypes = { topic: PropTypes.object.isRequired };

function Subtopics({ items }) {
  if (!items?.length) return null;
  return (
    <section className="mt-8" data-testid="topic-subtopics">
      <h2 className="font-heading text-lg text-clay-900">Subtopics</h2>
      <ul className="mt-2 grid gap-1 sm:grid-cols-2">
        {items.map((c) => (
          <li key={c.id}>
            <Link to={topicHref(c.id)} className="text-[14px] text-sky-800 underline-offset-2 hover:underline">
              {c.name}
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
Subtopics.propTypes = { items: PropTypes.array };

function ViewSwitcher({ views, value }) {
  if (!views || views.length < 2) return null;
  return (
    <div role="tablist" aria-label="Views" className="flex gap-1" data-testid="topic-view-switcher">
      {views.map((v) => (
        <span key={v} role="tab" aria-selected={v === value} className="rounded px-3 py-1 text-[13px] font-semibold">
          {VIEW_LABELS[v] || v}
        </span>
      ))}
    </div>
  );
}
ViewSwitcher.propTypes = { views: PropTypes.array, value: PropTypes.string };

export function TopicPageView({ data }) {
  const { topic, state, notes = [], views_available: views = [], practice } = data;
  const hasLearn = views.includes("learn") && notes.length > 0;
  return (
    <div className="mx-auto max-w-5xl p-4" data-testid="topic-page">
      <header className="mb-6 space-y-3 border-b border-[#E7DECB] pb-5">
        <Breadcrumb topic={topic} />
        <h1 className="font-heading text-[28px] leading-tight text-clay-900 sm:text-[34px]">{topic.name}</h1>
        <div className="flex flex-wrap items-center gap-2" data-testid="topic-state">
          <StateChip state={state?.state} />
          {state?.weak ? <FlagBadge testId="topic-weak-badge">Weak</FlagBadge> : null}
          {state?.revise ? <FlagBadge testId="topic-revise-badge">Revise</FlagBadge> : null}
        </div>
        <PracticeButton practice={practice} />
      </header>

      <ViewSwitcher views={views} value="learn" />

      {hasLearn ? (
        <LearnView
          notes={notes}
          footer={
            <div className="border-t border-[#E7DECB] pt-4">
              <PracticeButton practice={practice} testId="topic-practice-footer" />
            </div>
          }
        />
      ) : (
        <p className="text-[15px] text-clay-800" data-testid="topic-note-empty">
          {EMPTY_NOTE_COPY}
        </p>
      )}

      <Subtopics items={topic.children} />
    </div>
  );
}
TopicPageView.propTypes = { data: PropTypes.object.isRequired };

export default function TopicPage() {
  const { topicId } = useParams();
  const { status, data, retry } = useTopicNote(topicId);

  if (status === "loading") {
    return (
      <p className="p-4 text-sm text-clay-700" role="status" data-testid="topic-page-loading">
        Loading topic…
      </p>
    );
  }
  if (status === "not_ready") {
    return (
      <div className="mx-auto max-w-3xl p-4" data-testid="topic-page-not-ready">
        <ExamNotReady />
      </div>
    );
  }
  if (status === "not_found") {
    return (
      <div className="p-4 text-sm text-clay-800" data-testid="topic-page-not-found">
        This topic isn&apos;t on your study plan.{" "}
        <Link to={PROGRESS_PATH} className="underline underline-offset-2">
          Open your syllabus roadmap
        </Link>
      </div>
    );
  }
  if (status === "error") {
    return (
      <div className="p-4 text-sm text-clay-800" role="alert" data-testid="topic-page-error">
        Couldn&apos;t load this topic.{" "}
        <button type="button" onClick={retry} className="underline underline-offset-2">
          Try again
        </button>
      </div>
    );
  }
  return <TopicPageView data={data} />;
}
