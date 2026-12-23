import React, { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Flame, Play, X, Bell } from "lucide-react";
import { api } from "../../lib/api";
import ExamCycleTimeline from "../../features/study/components/ExamCycleTimeline";
import ExamJourneyCard from "../../features/study/components/ExamJourneyCard";
import PlanChangeLogCard from "../../features/study/components/PlanChangeLogCard";
import { ExamNotReadyGate } from "../../features/study/components/ExamNotReady";
import HowItWorksHeaderButton from "../../shared/components/HowItWorksHeaderButton";
import LaunchWritingPracticeButton from "../../features/study/english-practice/LaunchWritingPracticeButton";

// Typed launcher registry (GQR-1): a planner task carries a server-stamped
// `launch_type`. Instead of hard-coding the single English-writing branch, map the
// launch_type to its dedicated launcher component. A launch_type with no registered
// launcher (e.g. pyq_practice today) falls back to the generic "open plan" CTA.
// mission_control owns the stamping; the client never computes eligibility.
const LAUNCH_ENGLISH_WRITING_SESSION = "english_writing_session";

const LAUNCH_TYPE_LAUNCHERS = {
  [LAUNCH_ENGLISH_WRITING_SESSION]: LaunchWritingPracticeButton,
};

function launcherForTask(task) {
  return LAUNCH_TYPE_LAUNCHERS[task?.launch_type] || null;
}

const NUDGE_SEVERITY_CLASS = {
  high: "border-[#E8B9C1] bg-[#FCEBEC] text-[#7A1D2C]",
  medium: "border-[#F1DEAF] bg-[#FFF8E8] text-[#6A4A09]",
  low: "border-[#BCD9F4] bg-[#EEF7FF] text-[#164A7A]",
};

// NudgeStack renders the compact stack of backend-computed Study Home
// nudges (mission_control.nudges[]). Each entry is rendered verbatim;
// the only client behaviour is the dismiss click → POST + local hide.
function NudgeStack({ nudges, onDismiss }) {
  if (!Array.isArray(nudges) || nudges.length === 0) return null;
  return (
    <section
      className="soft-card rounded-2xl p-5"
      data-testid="study-home-nudges"
      aria-labelledby="study-home-nudges-heading"
    >
      <div className="flex items-center gap-2 mb-3">
        <Bell className="h-4 w-4 text-clay-700" aria-hidden="true" />
        <h2
          id="study-home-nudges-heading"
          className="text-[11px] uppercase tracking-[0.22em] text-muted-foreground font-semibold"
        >
          Nudges
        </h2>
      </div>
      <ul className="space-y-2">
        {nudges.map((n) => {
          const tone = NUDGE_SEVERITY_CLASS[n.severity] || NUDGE_SEVERITY_CLASS.low;
          return (
            <li
              key={n.code}
              className={`flex items-start justify-between gap-3 rounded-xl border px-3 py-2 text-[13px] ${tone}`}
              data-testid={`study-home-nudge-${n.code}`}
            >
              <div className="flex-1 min-w-0">
                <p className="leading-snug">{n.message}</p>
                {n.link ? (
                  <Link
                    to={n.link}
                    className="link-under text-[11.5px] mt-1 inline-block"
                  >
                    Open →
                  </Link>
                ) : null}
              </div>
              {n.dismissable ? (
                <button
                  type="button"
                  onClick={() => onDismiss(n.code)}
                  aria-label={`Dismiss nudge: ${n.code}`}
                  className="shrink-0 text-current opacity-70 hover:opacity-100"
                  data-testid={`study-home-nudge-dismiss-${n.code}`}
                >
                  <X className="h-4 w-4" />
                </button>
              ) : null}
            </li>
          );
        })}
      </ul>
    </section>
  );
}

// PR10: real Study Home. Vertical stack of cards.
// No new endpoints. Each card owns its loading / error / empty state
// and never invents data — when the backend returns nothing, the card
// shows the explicit empty copy from the spec.

// Per spec, no section may be labelled "Today". The hero card uses
// "Next study action"; the focus card uses "Focus session"; etc.

const INCOMPLETE_TASK_STATUSES = new Set([
  "planned",
  "in_progress",
  "pending",
  "carried_forward",
  "missed",
]);

function startOfToday() {
  const d = new Date();
  d.setHours(0, 0, 0, 0);
  return d;
}

function dateOrNull(value) {
  if (!value) return null;
  const d = new Date(value);
  return Number.isNaN(d.valueOf()) ? null : d;
}

// Pick the next study action deterministically — overdue first (earliest
// past date), then earliest upcoming date, then stable by original index.
function pickNextAction(tasks) {
  if (!Array.isArray(tasks) || tasks.length === 0) return null;
  const today = startOfToday().getTime();
  const annotated = tasks
    .map((t, idx) => ({ t, idx }))
    .filter(({ t }) => {
      if (t?.done) return false;
      const status = (t?.status || "planned").toLowerCase();
      if (status === "completed" || status === "skipped" || status === "not_applicable") {
        return false;
      }
      return INCOMPLETE_TASK_STATUSES.has(status);
    })
    .map((row) => {
      const date = dateOrNull(row.t.due_date || row.t.scheduled_date);
      const ts = date ? date.getTime() : Number.POSITIVE_INFINITY;
      const overdue = date ? ts < today : false;
      return { ...row, ts, overdue };
    })
    .sort((a, b) => {
      if (a.overdue !== b.overdue) return a.overdue ? -1 : 1;
      if (a.ts !== b.ts) return a.ts - b.ts;
      return a.idx - b.idx;
    });
  return annotated[0] || null;
}

function formatDueRelative(dateLike) {
  const d = dateOrNull(dateLike);
  if (!d) return null;
  const today = startOfToday();
  const day = new Date(d);
  day.setHours(0, 0, 0, 0);
  const diffDays = Math.round((day.getTime() - today.getTime()) / (24 * 60 * 60 * 1000));
  if (diffDays === 0) return "Today";
  if (diffDays === 1) return "Tomorrow";
  if (diffDays === -1) return "Overdue 1d";
  if (diffDays < 0) return `Overdue ${Math.abs(diffDays)}d`;
  return `In ${diffDays}d`;
}

function CardShell({ title, eyebrow, right, children, testId }) {
  return (
    <section
      className="soft-card rounded-2xl p-5"
      data-testid={testId}
      aria-labelledby={testId ? `${testId}-heading` : undefined}
    >
      <div className="flex items-start justify-between gap-3 flex-wrap mb-3">
        <div>
          {eyebrow ? (
            <div className="text-[11px] uppercase tracking-[0.22em] text-muted-foreground font-semibold">
              {eyebrow}
            </div>
          ) : null}
          <h2
            id={testId ? `${testId}-heading` : undefined}
            className="font-heading text-lg font-semibold mt-1"
          >
            {title}
          </h2>
        </div>
        {right ? <div className="shrink-0">{right}</div> : null}
      </div>
      {children}
    </section>
  );
}

function CardSkeleton() {
  return (
    <div role="status" aria-live="polite" className="space-y-2">
      <div className="h-4 w-2/3 bg-clay-100 animate-pulse rounded" />
      <div className="h-4 w-1/2 bg-clay-100 animate-pulse rounded" />
      <span className="sr-only">Loading</span>
    </div>
  );
}

function CardError({ message, onRetry }) {
  return (
    <div className="text-sm text-rose-700">
      <p>{message}</p>
      {onRetry ? (
        <button type="button" onClick={onRetry} className="btn btn-ghost mt-2">
          Retry
        </button>
      ) : null}
    </div>
  );
}

function ActivePlanCard({ plan, tasks, loading, error, onRetry }) {
  return (
    <CardShell
      testId="study-home-plan"
      eyebrow="Active plan"
      title={plan?.target || plan?.name || (plan ? "Your study plan" : "No active plan")}
      right={
        plan ? (
          <Link to="/app/study/plan" className="btn btn-ghost" data-testid="study-home-plan-cta">
            Open plan
          </Link>
        ) : null
      }
    >
      {loading ? (
        <CardSkeleton />
      ) : error ? (
        <CardError message="Couldn't load your plan." onRetry={onRetry} />
      ) : !plan ? (
        <ExamNotReadyGate compact loadingFallback={<CardSkeleton />}>
          <div className="text-sm">
            <p className="text-muted-foreground">
              No active plan. Set a target and we'll build one.
            </p>
            <Link
              to="/app/study/plan"
              className="btn btn-primary mt-3 inline-flex"
              data-testid="study-home-plan-empty-cta"
            >
              Create plan
            </Link>
          </div>
        </ExamNotReadyGate>
      ) : (
        <div className="text-sm text-clay-800 space-y-1">
          {plan.target_exam ? (
            <div>
              <span className="text-muted-foreground">Target exam: </span>
              <span className="font-medium">{plan.target_exam}</span>
            </div>
          ) : null}
          {plan.week_number != null || plan.total_weeks != null ? (
            <div>
              <span className="text-muted-foreground">Week: </span>
              <span className="font-medium">
                {plan.week_number ?? "—"}
                {plan.total_weeks ? ` of ${plan.total_weeks}` : ""}
              </span>
            </div>
          ) : null}
          {plan.weekly_hours_target ? (
            <div>
              <span className="text-muted-foreground">Weekly target: </span>
              <span className="font-medium">{plan.weekly_hours_target}h</span>
            </div>
          ) : null}
          {Array.isArray(tasks) ? (
            <div className="text-muted-foreground">{tasks.length} tasks scheduled</div>
          ) : null}
        </div>
      )}
    </CardShell>
  );
}

function NextActionCard({ task, plan, loading, error, onRetry }) {
  const due = task ? formatDueRelative(task.due_date || task.scheduled_date) : null;
  const TypedLauncher = task ? launcherForTask(task) : null;
  return (
    <CardShell
      testId="study-home-next-action"
      eyebrow="Next study action"
      title={task ? task.title || task.topic || "Untitled task" : "Nothing queued"}
      right={
        task ? (
          TypedLauncher ? (
            // Typed launch: launch through the server-owned endpoint for this
            // launch_type and navigate to the returned practice route.
            <TypedLauncher task={task} />
          ) : (
            <Link
              to="/app/study/plan"
              className="btn btn-primary"
              data-testid="study-home-next-action-cta"
            >
              <Play className="h-4 w-4" />
              Start
            </Link>
          )
        ) : null
      }
    >
      {loading ? (
        <CardSkeleton />
      ) : error ? (
        <CardError message="Couldn't load your tasks." onRetry={onRetry} />
      ) : task ? (
        <div className="text-sm text-clay-800 flex flex-wrap items-center gap-2">
          {due ? (
            <span
              className={`pill ${
                due.startsWith("Overdue") ? "pill-rose" : "pill-sage"
              } inline-flex`}
              data-testid="study-home-next-action-due"
            >
              {due}
            </span>
          ) : null}
          {task.task_type ? (
            <span className="text-xs text-muted-foreground">{task.task_type}</span>
          ) : null}
        </div>
      ) : (
        <div className="text-sm">
          <p className="text-muted-foreground">
            {plan
              ? "All tasks on your plan are complete."
              : "Create or update your plan to see your next action."}
          </p>
          <Link
            to="/app/study/plan"
            className="btn btn-primary mt-3 inline-flex"
            data-testid="study-home-next-action-empty-cta"
          >
            {plan ? "Update plan" : "Create plan"}
          </Link>
        </div>
      )}
    </CardShell>
  );
}

function FocusCard({ focus, loading, error, onRetry }) {
  const today = focus?.week?.find?.((d) => d.isToday) || null;
  const todayMinutes =
    today?.minutes ?? (today?.hrs ? Math.round(today.hrs * 60) : null);
  const weekHours = focus?.total_hours_7d ?? null;
  return (
    <CardShell
      testId="study-home-focus"
      eyebrow="Focus session"
      title="Sit down for a focused block"
      right={
        <Link to="/app/study/focus" className="btn btn-primary" data-testid="study-home-focus-cta">
          <Flame className="h-4 w-4" />
          Start focus session
        </Link>
      }
    >
      {loading ? (
        <CardSkeleton />
      ) : error ? (
        <CardError message="Focus summary unavailable." onRetry={onRetry} />
      ) : (
        <div className="text-sm text-clay-800 grid grid-cols-2 gap-3">
          <div>
            <div className="text-[11px] uppercase tracking-[0.18em] text-muted-foreground">
              Today
            </div>
            <div className="num-mono text-xl font-semibold mt-0.5">
              {todayMinutes != null ? `${todayMinutes}m` : "0m"}
            </div>
          </div>
          <div>
            <div className="text-[11px] uppercase tracking-[0.18em] text-muted-foreground">
              Last 7 days
            </div>
            <div className="num-mono text-xl font-semibold mt-0.5">
              {weekHours != null ? `${weekHours}h` : "0h"}
            </div>
          </div>
        </div>
      )}
    </CardShell>
  );
}

function TruthPanelCompact({ current, previous, loading, error, onRetry }) {
  const adherence = current?.scores?.plan_adherence_score;
  const prevAdherence = previous?.scores?.plan_adherence_score;
  const hasCurrent = adherence != null && Number.isFinite(Number(adherence));
  const hasPrev = prevAdherence != null && Number.isFinite(Number(prevAdherence));
  const delta = hasCurrent && hasPrev ? Math.round((adherence - prevAdherence) * 100) : null;
  // Highlights / corrections / next_actions ship pre-computed from the
  // backend (study_os/report_cards.py). The compact panel just renders the
  // first item from each list so StudyHome stays scannable; the full lists
  // live on /app/study/review.
  const highlights = Array.isArray(current?.highlights) ? current.highlights : [];
  const corrections = Array.isArray(current?.corrections) ? current.corrections : [];
  const nextActions = Array.isArray(current?.next_actions) ? current.next_actions : [];

  return (
    <CardShell
      testId="study-home-truth-panel"
      eyebrow="Truth panel"
      title="This week at a glance"
      right={
        <Link
          to="/app/study/review"
          className="btn btn-ghost"
          data-testid="study-home-truth-panel-cta"
        >
          View full report card
        </Link>
      }
    >
      {loading ? (
        <CardSkeleton />
      ) : error ? (
        <CardError message="Report card unavailable." onRetry={onRetry} />
      ) : hasCurrent ? (
        <div className="space-y-3">
          <div className="text-sm text-clay-800 flex items-center gap-3 flex-wrap">
            <span className="font-medium">
              Adherence: {Math.round(adherence * 100)}% this week
            </span>
            {delta != null ? (
              <span
                data-testid="study-home-truth-panel-delta"
                className={`pill inline-flex ${
                  delta >= 0 ? "pill-sage" : "pill-rose"
                }`}
              >
                {delta >= 0 ? "+" : ""}
                {delta} pts vs last week
              </span>
            ) : null}
          </div>
          {highlights[0] ? (
            <p
              className="text-xs text-clay-800"
              data-testid="study-home-truth-panel-highlight"
            >
              <span className="num-mono text-[10px] uppercase tracking-[0.18em] text-clay-700 mr-2">Win</span>
              {highlights[0].label}
            </p>
          ) : null}
          {corrections[0] ? (
            <p
              className="text-xs text-clay-800"
              data-testid="study-home-truth-panel-correction"
            >
              <span className="num-mono text-[10px] uppercase tracking-[0.18em] text-clay-700 mr-2">Fix</span>
              {corrections[0].label}
            </p>
          ) : null}
          {nextActions[0] ? (
            <p
              className="text-xs text-clay-800"
              data-testid="study-home-truth-panel-next-action"
            >
              <span className="num-mono text-[10px] uppercase tracking-[0.18em] text-clay-700 mr-2">Next</span>
              {nextActions[0].label}
            </p>
          ) : null}
        </div>
      ) : (
        <p className="text-sm text-muted-foreground">No weekly report card yet</p>
      )}
    </CardShell>
  );
}

export default function StudyHome() {
  const [plan, setPlan] = useState({ data: null, loading: true, error: null });
  const [focus, setFocus] = useState({ data: null, loading: true, error: null });
  const [report, setReport] = useState({
    current: null,
    previous: null,
    loading: true,
    error: null,
  });
  // Just the first truth_panel.corrections[] line so ExamJourneyCard can
  // render "one next correction" without re-fetching mission-control.
  const [nextCorrection, setNextCorrection] = useState("");
  // Compact nudge stack from mission_control.nudges[]. Dismissals are
  // persisted server-side (study_nudge_dismissals, migration 136) with a
  // 24h TTL; the local state hides the row immediately so the optimistic
  // UI matches what mission-control will return on the next refresh.
  const [nudges, setNudges] = useState([]);
  const [reloadKey, setReloadKey] = useState(0);

  async function dismissNudge(code) {
    setNudges((prev) => prev.filter((n) => n.code !== code));
    try {
      await api.post(`/api/study/nudges/${code}/dismiss`, {});
    } catch (e) {
      if (process.env.NODE_ENV !== "production") console.error(e);
    }
  }

  useEffect(() => {
    let cancelled = false;

    // Study Home reads from /api/study/mission-control — the strongest
    // Study OS contract (see AGENTS.md "Study OS frontend contract").
    // One call hydrates both the active-plan + today-tasks card and the
    // focus card. The report card stays a separate fetch because MC does
    // not include it.
    async function loadMissionControl() {
      setPlan({ data: null, loading: true, error: null });
      setFocus({ data: null, loading: true, error: null });
      try {
        const d = await api.get("/api/study/mission-control");
        if (cancelled) return;
        setPlan({
          data: {
            plan: d?.plan || null,
            tasks: Array.isArray(d?.today_tasks) ? d.today_tasks : [],
          },
          loading: false,
          error: null,
        });
        const focusBlock = d?.focus || {};
        setFocus({
          data: {
            total_hours_7d: focusBlock.total_hours_7d ?? 0,
            week: Array.isArray(focusBlock.week) ? focusBlock.week : [],
          },
          loading: false,
          error: null,
        });
        const corrections = Array.isArray(d?.truth_panel?.corrections)
          ? d.truth_panel.corrections
          : [];
        setNextCorrection(typeof corrections[0] === "string" ? corrections[0] : "");
        setNudges(Array.isArray(d?.nudges) ? d.nudges : []);
      } catch (e) {
        if (!cancelled) {
          setPlan({ data: null, loading: false, error: e });
          setFocus({ data: null, loading: false, error: e });
          setNextCorrection("");
          setNudges([]);
        }
      }
    }

    async function loadReport() {
      setReport({ current: null, previous: null, loading: true, error: null });
      try {
        // history?limit=2 returns the two most recent rows. The current week
        // (mid-progress or just rolled) is usually items[0]; the previous
        // week (or older) is items[1] when present.
        const [current, history] = await Promise.all([
          api.get("/api/study/report-card?period=weekly").catch(() => null),
          api
            .get("/api/study/report-card/history?period=weekly&limit=2")
            .catch(() => ({ items: [] })),
        ]);
        if (cancelled) return;
        const items = Array.isArray(history?.items) ? history.items : [];
        const previous =
          items.find((row) =>
            current?.period_start && row.period_start
              ? row.period_start !== current.period_start
              : true,
          ) || items[1] || null;
        setReport({ current: current || null, previous, loading: false, error: null });
      } catch (e) {
        if (!cancelled) {
          setReport({ current: null, previous: null, loading: false, error: e });
        }
      }
    }

    loadMissionControl();
    loadReport();
    return () => {
      cancelled = true;
    };
  }, [reloadKey]);

  const nextTask = useMemo(() => pickNextAction(plan.data?.tasks), [plan.data]);

  return (
    <div className="space-y-5" data-testid="study-home-page">
      <div className="flex justify-end">
        <HowItWorksHeaderButton
          defaultTopic="study_home"
          pageName="Study Home"
        />
      </div>
      <NudgeStack nudges={nudges} onDismiss={dismissNudge} />
      <ActivePlanCard
        plan={plan.data?.plan}
        tasks={plan.data?.tasks}
        loading={plan.loading}
        error={plan.error}
        onRetry={() => setReloadKey((k) => k + 1)}
      />
      <NextActionCard
        task={nextTask?.t}
        plan={plan.data?.plan}
        loading={plan.loading}
        error={plan.error}
        onRetry={() => setReloadKey((k) => k + 1)}
      />
      <FocusCard
        focus={focus.data}
        loading={focus.loading}
        error={focus.error}
        onRetry={() => setReloadKey((k) => k + 1)}
      />
      <ExamJourneyCard correction={nextCorrection} />
      <Link
        to="/app/study/journey"
        data-testid="study-home-journey-link"
        className="inline-block text-[13px] font-semibold link-under text-clay-700"
      >
        My preparation: the big picture across your exams →
      </Link>
      <CardShell
        testId="study-home-cycle"
        eyebrow="Exam cycle"
        title="Where you are in the cycle"
      >
        <ExamCycleTimeline />
      </CardShell>
      <TruthPanelCompact
        current={report.current}
        previous={report.previous}
        loading={report.loading}
        error={report.error}
        onRetry={() => setReloadKey((k) => k + 1)}
      />
      <CardShell
        testId="study-home-changelog"
        eyebrow="Recent plan changes"
        title="What the engine changed lately"
      >
        <PlanChangeLogCard />
      </CardShell>
    </div>
  );
}

// Exports for unit-test reuse.
export { pickNextAction, formatDueRelative };
