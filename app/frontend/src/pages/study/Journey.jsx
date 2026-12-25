/**
 * JOURNEY-1 — "My preparation": the big picture across every tracked exam.
 *
 * One read (GET /api/study/journey) answers four questions for the focused
 * exam — will I finish the syllabus, where am I, how many times have I
 * revised, what have I neglected — and shows a card for every tracked exam.
 * Every action is a link to a screen that already exists; the one thing
 * saved here is the learner's own target date (JOURNEY-2).
 */
import React, { Suspense, lazy } from "react";
import PropTypes from "prop-types";
import { Link, useSearchParams } from "react-router-dom";
import useJourney from "../../features/journey/useJourney";
import { PLAN_PATH } from "../../features/journey/journeyLinks";
import { worksTodayLinks } from "../../features/study/components/ExamNotReady";
import { OnTrackVerdictView } from "../../features/on-track/OnTrackCard";
import ExamStrip from "./components/journey/ExamStrip";
import TargetDate from "./components/journey/TargetDate";
import PaceBar from "./components/journey/PaceBar";
import JourneyTimeline from "./components/journey/JourneyTimeline";
import SubjectTable from "./components/journey/SubjectTable";
import SharedTopics from "./components/journey/SharedTopics";
import NextActions from "./components/journey/NextActions";

// TREND-1's chart, reused as it is; loaded only when there is a trend to draw.
const ScoreTrendChart = lazy(() => import("./components/reports/ScoreTrendChart"));

function Section({ title, testId, children }) {
  return (
    <section className="rounded-xl border border-slate-200 bg-white p-4" data-testid={testId}>
      <h3 className="mb-3 text-sm font-semibold text-slate-900">{title}</h3>
      {children}
    </section>
  );
}
Section.propTypes = { title: PropTypes.string.isRequired, testId: PropTypes.string, children: PropTypes.node };

export function clashText(clash) {
  const [a, b] = clash.exams;
  const gap = clash.days_apart === 0 ? "on the same day" : `${clash.days_apart} day${clash.days_apart === 1 ? "" : "s"} apart`;
  return `${a} and ${b} are ${gap}. Your plan follows your primary exam.`;
}

function NotReady({ card }) {
  const links = worksTodayLinks({ slug: card.slug }, card);
  return (
    <Section title={`Syllabus coming soon for ${card.name}`} testId="journey-not-ready">
      <p className="text-sm text-slate-700">Here is what works for this exam today.</p>
      <ul className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-sm font-semibold">
        {links.map((l) => (
          <li key={l.key}>
            <Link className="underline" to={l.to}>{l.label}</Link>
          </li>
        ))}
      </ul>
    </Section>
  );
}
NotReady.propTypes = { card: PropTypes.object.isRequired };

export function JourneyView({ data, onFocus, onChanged }) {
  const exams = data.exams?.available ? data.exams.items || [] : [];
  const focus = data.focus;
  if (!data.exams?.available) {
    return (
      <p className="text-sm text-slate-700" role="alert" data-testid="journey-exams-unavailable">
        Your exams aren&apos;t available right now.
      </p>
    );
  }
  if (!exams.length || !focus) {
    return (
      <p className="text-sm text-slate-700" data-testid="journey-no-exam">
        Choose your exam on the <Link to={PLAN_PATH} className="underline">Plan page</Link> to see your preparation.
      </p>
    );
  }
  const card = exams.find((e) => e.slug === focus.slug) || exams[0];
  return (
    <div className="space-y-4">
      <ExamStrip exams={exams} focusSlug={focus.slug} onFocus={onFocus} addExamTile={!!data.exams.add_exam_tile} />
      {(data.clashes || []).map((c) => (
        <p
          key={c.slugs.join("|")}
          className="rounded-lg border border-amber-300 bg-amber-50 px-3 py-2 text-sm text-amber-900"
          data-testid="journey-clash"
        >
          {clashText(c)}
        </p>
      ))}
      <SharedTopics shared={data.shared} />
      <h3 className="font-heading text-lg font-semibold" data-testid="journey-focus-name">{focus.name}</h3>
      {focus.target ? (
        <TargetDate key={focus.exam_id} examId={focus.exam_id} target={focus.target} today={data.today} onSaved={onChanged} />
      ) : null}
      {!focus.planner_ready ? <NotReady card={card} /> : null}
      {focus.planner_ready ? (
        <>
          <Section title="Next steps" testId="journey-section-actions">
            <NextActions actions={focus.actions} />
          </Section>
          <Section title="Will you finish the syllabus?" testId="journey-section-pace">
            <PaceBar pace={focus.pace} />
          </Section>
          <Section title="Where you are" testId="journey-section-timeline">
            <JourneyTimeline timeline={focus.timeline} />
          </Section>
          <Section title="Subjects" testId="journey-section-subjects">
            <SubjectTable subjects={focus.subjects} />
          </Section>
        </>
      ) : null}
      {focus.verdict?.available ? (
        <OnTrackVerdictView data={focus.verdict} />
      ) : (
        <p className="text-sm text-slate-600" data-testid="journey-verdict-unavailable">
          Your on-track verdict isn&apos;t available right now.
        </p>
      )}
      {focus.trend?.available && (focus.trend.items || []).length ? (
        <Suspense fallback={<p className="text-sm text-slate-600">Loading your mock trend…</p>}>
          <ScoreTrendChart data={focus.trend.items} height={220} dataTestId="journey-trend" />
        </Suspense>
      ) : null}
    </div>
  );
}
JourneyView.propTypes = { data: PropTypes.object.isRequired, onFocus: PropTypes.func.isRequired, onChanged: PropTypes.func };

export default function Journey() {
  const [params, setParams] = useSearchParams();
  const slug = params.get("exam") || null;
  const { status, data, retry } = useJourney(slug);
  const onFocus = (next) => setParams(next ? { exam: next } : {}, { replace: true });
  return (
    <section className="space-y-4" aria-labelledby="journey-heading" data-testid="journey-page">
      <h2 id="journey-heading" className="font-heading text-2xl font-semibold">My preparation</h2>
      {status === "loading" ? (
        <p role="status" className="text-sm text-slate-600" data-testid="journey-loading">Loading your preparation…</p>
      ) : null}
      {status === "error" ? (
        <div className="flex flex-wrap items-center gap-3" role="alert" data-testid="journey-error">
          <p className="text-sm text-slate-700">Your preparation didn&apos;t load.</p>
          <button type="button" className="rounded border px-2 py-1 text-sm" onClick={retry} data-testid="journey-retry">
            Try again
          </button>
        </div>
      ) : null}
      {data && status !== "error" ? <JourneyView data={data} onFocus={onFocus} onChanged={retry} /> : null}
    </section>
  );
}
