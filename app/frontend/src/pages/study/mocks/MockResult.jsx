import React, { lazy, Suspense, useEffect, useMemo, useState } from "react";
import PropTypes from "prop-types";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../../../lib/api";
import AttemptSummaryCard from "../components/reports/AttemptSummaryCard";
import CorrectionTaskCard from "../components/reports/CorrectionTaskCard";
import CutoffCompareCard from "../components/reports/CutoffCompareCard";
import SectionBreakdownBars from "../components/reports/SectionBreakdownBars";
import { getAttemptReturnContext } from "./attemptReturnContext";
import { errorTypeLabel } from "./errorTypeLabels";
import useAttemptCorrections, { correctionWhy } from "./useAttemptCorrections";
import UpgradePrompt from "../../../shared/billing/UpgradePrompt";
import WhyTheseTopics from "./WhyTheseTopics";
import QualifyingSections from "./QualifyingSections";
const AccuracyHeatmap = lazy(() => import("../components/reports/AccuracyHeatmap"));
const TimeDistributionChart = lazy(() => import("../components/reports/TimeDistributionChart"));
const ErrorTypeDonut = lazy(() => import("../components/reports/ErrorTypeDonut"));

const TABS = ["overview", "topic", "time", "error"];
const TAB_LABELS = { overview: "Overview", topic: "Topic", time: "Time", error: "Error" };
const DIFFICULTIES = ["easy", "medium", "hard"];
const TIME_BUCKETS = [
  { bucket: "0–30s", test: (s) => s < 30 },
  { bucket: "30–60s", test: (s) => s < 60 },
  { bucket: "1–2m", test: (s) => s < 120 },
  { bucket: "2–3m", test: (s) => s < 180 },
  { bucket: "3m+", test: () => true },
];

function fmtDuration(sec) {
  const s = Math.max(0, Math.round(Number(sec) || 0));
  const m = Math.floor(s / 60);
  const r = s % 60;
  return m > 0 ? `${m}m ${r}s` : `${r}s`;
}

function StatTile({ label, value, testId }) {
  return (
    <div className="rounded-xl bg-clay-50/70 border border-clay-100 p-3" data-testid={testId}>
      <div className="text-[10px] uppercase tracking-wider text-clay-700">{label}</div>
      <div className="font-heading text-2xl font-semibold mt-1">{value}</div>
    </div>
  );
}

const BAND_LABELS = { easy: "Easy", medium: "Medium", hard: "Hard" };

// MOCK-SIZE-1: accuracy per difficulty band for a topic / subject test.
function DifficultyBreakdown({ bands }) {
  if (!bands?.length) return null;
  return (
    <section className="space-y-2" data-testid="result-difficulty" aria-labelledby="result-difficulty-heading">
      <h3 id="result-difficulty-heading" className="font-heading text-base font-semibold">
        Accuracy by difficulty
      </h3>
      <div className="grid grid-cols-3 gap-3 sm:max-w-xl">
        {bands.map((b) => (
          <div
            key={b.band}
            className="rounded-xl bg-clay-50/70 border border-clay-100 p-3"
            data-testid={`result-difficulty-${b.band}`}
          >
            <div className="text-[10px] uppercase tracking-wider text-clay-700">
              {BAND_LABELS[b.band] || b.band}
            </div>
            <div className="font-heading text-2xl font-semibold mt-1">
              {b.accuracy_pct == null ? "—" : `${Math.round(b.accuracy_pct)}%`}
            </div>
            <div className="text-[12px] text-clay-700 mt-1">
              {b.correct} of {b.questions} correct
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}

DifficultyBreakdown.propTypes = {
  bands: PropTypes.arrayOf(
    PropTypes.shape({
      band: PropTypes.string.isRequired,
      questions: PropTypes.number,
      correct: PropTypes.number,
      accuracy_pct: PropTypes.number,
    }),
  ),
};

const TEST_KIND_LABELS = { topic_10: "Topic test", subject_25: "Subject test" };

// CORR-1: corrections this attempt opened or added evidence to. Renders
// nothing until there is at least one.
function AttemptCorrections({ attemptId }) {
  const { items, status, busy, apply, dismiss } = useAttemptCorrections(attemptId);
  if (status !== "live" || items.length === 0) return null;
  return (
    <section className="space-y-2" data-testid="result-corrections" aria-labelledby="result-corrections-heading">
      <h3 id="result-corrections-heading" className="font-heading text-base font-semibold">
        What to fix next
      </h3>
      <div className="grid gap-2 sm:grid-cols-2">
        {items.map((c) => (
          <CorrectionTaskCard
            key={c.id}
            title={c.title}
            why={correctionWhy(c)}
            acceptLabel="Add to plan"
            accepted={c.state === "applied"}
            busy={busy}
            onAccept={() => apply(c.id)}
            onDismiss={() => dismiss(c.id)}
          />
        ))}
      </div>
    </section>
  );
}

AttemptCorrections.propTypes = {
  attemptId: PropTypes.string.isRequired,
};

export default function MockResult() {
  const { attemptId } = useParams();
  const navigate = useNavigate();
  const returnCtx = useMemo(() => getAttemptReturnContext(attemptId), [attemptId]);
  const [result, setResult] = useState(null);
  const [analytics, setAnalytics] = useState(null);
  const [tab, setTab] = useState("overview");

  useEffect(() => {
    api.get(`/api/study/mocks/attempts/${attemptId}/result`).then(setResult);
  }, [attemptId]);
  useEffect(() => {
    if (tab !== "overview") {
      api.get(`/api/study/mocks/attempts/${attemptId}/analytics`).then(setAnalytics).catch(() => setAnalytics({}));
    }
  }, [attemptId, tab]);

  // Aggregate by raw classifier code, then map to a learner-friendly label for
  // display — raw codes (silly_mistake, …) must never reach the chart/tooltip.
  const donut = useMemo(
    () =>
      Object.entries(
        (analytics?.response_classification || []).reduce((a, r) => {
          a[r.error_type] = (a[r.error_type] || 0) + 1;
          return a;
        }, {}),
      ).map(([code, value]) => ({ label: errorTypeLabel(code), code, value })),
    [analytics],
  );

  // Topic heatmap: real names (backend-enriched `topic_name`) + per-difficulty
  // accuracy cells derived from each topic row's `difficulty_breakdown`
  // ({easy|medium|hard}:{att,corr}). Only emit a cell where the learner
  // actually attempted questions of that difficulty.
  const topicRows = useMemo(() => analytics?.topic_breakdown || [], [analytics]);
  const heatmapTopics = useMemo(
    () =>
      topicRows.map((t, i) => ({
        topic_id: t.topic_id || `t${i}`,
        topic_name: t.topic_name || "General",
      })),
    [topicRows],
  );
  const heatmapCells = useMemo(
    () =>
      topicRows.flatMap((t, i) => {
        const tid = t.topic_id || `t${i}`;
        const db = t.difficulty_breakdown || {};
        return DIFFICULTIES.map((d) => {
          const cell = db[d] || {};
          const att = Number(cell.att || 0);
          if (!att) return null;
          return { topic_id: tid, difficulty: d, accuracy_pct: (Number(cell.corr || 0) / att) * 100 };
        }).filter(Boolean);
      }),
    [topicRows],
  );

  // Per-question dwell histogram for the Time tab — bucketed from the result's
  // per-question `time_spent_sec`. Skipped/never-dwelt questions (0s) are
  // excluded so the first bucket isn't inflated by unattempted items.
  const timeBuckets = useMemo(() => {
    const counts = TIME_BUCKETS.map((b) => ({ bucket: b.bucket, count: 0 }));
    (result?.per_question || []).forEach((q) => {
      const s = Number(q.time_spent_sec || 0);
      if (s <= 0) return;
      const idx = TIME_BUCKETS.findIndex((b) => b.test(s));
      if (idx >= 0) counts[idx].count += 1;
    });
    return counts;
  }, [result]);
  const hasDwellDistribution = timeBuckets.some((b) => b.count > 0);

  if (!result) return <div data-testid="result-loading">Loading…</div>;

  const timeUsed = Number(result.time_used_sec || 0);
  const avgPerQ = Number(result.avg_time_per_q_sec || 0);
  const hasTiming = timeUsed > 0;
  // PACK-SEL-1 (E3): qualifying sections are shown apart from the scored ones.
  const qualifying = result.qualifying_sections || [];
  const qualifyingIdx = new Set(qualifying.map((s) => s.section_index));

  return (
    <div className="p-4 space-y-4" data-testid="result-page">
      {returnCtx ? (
        <Link
          to={returnCtx.return_to}
          data-testid="result-back-source"
          className="inline-flex items-center gap-1 text-sm text-clay-700 hover:underline"
        >
          ← {returnCtx.source_label}
        </Link>
      ) : null}

      <CutoffCompareCard compare={result.cutoff_compare} />

      <div data-testid="result-summary" data-score={result.score_percentage ?? ""}>
        <AttemptSummaryCard
          scorePct={result.score_percentage}
          accuracyPct={
            ((result.total_correct || 0) /
              Math.max((result.total_correct || 0) + (result.total_wrong || 0), 1)) *
            100
          }
          timeUsed={hasTiming ? fmtDuration(timeUsed) : "—"}
          label={TEST_KIND_LABELS[result.test_kind]}
        />
      </div>

      {result.test_kind ? <DifficultyBreakdown bands={result.difficulty_breakdown} /> : null}

      {result.mode === "adaptive" ? <WhyTheseTopics plan={result.adaptive_plan} /> : null}

      <SectionBreakdownBars
        data={(result.section_breakdown || []).filter((s) => !qualifyingIdx.has(s.section_index)).map((s) => ({
          section: s.section_name || `Section ${s.section_index + 1}`,
          correct: s.correct,
          wrong: s.wrong,
          unattempted: s.unattempted,
        }))}
      />

      <QualifyingSections sections={qualifying} />

      <AttemptCorrections attemptId={attemptId} />

      {/* Segmented control (title-case labels). */}
      <div
        className="inline-flex rounded-lg border border-border bg-white p-1"
        role="tablist"
        data-testid="result-tabs"
      >
        {TABS.map((t) => (
          <button
            key={t}
            type="button"
            role="tab"
            aria-selected={tab === t}
            data-testid={`result-tab-${t}`}
            onClick={() => setTab(t)}
            className={`px-3 py-1.5 text-sm rounded-md transition ${
              tab === t ? "bg-clay-900 text-white" : "text-clay-700 hover:bg-clay-100"
            }`}
          >
            {TAB_LABELS[t]}
          </button>
        ))}
      </div>

      {tab === "topic" && (
        <Suspense fallback={<div data-testid="chart-loading">Loading chart…</div>}>
          <div data-testid="result-chart-topic">
            <AccuracyHeatmap topics={heatmapTopics} cells={heatmapCells} />
          </div>
        </Suspense>
      )}

      {tab === "time" &&
        (hasTiming ? (
          <div data-testid="result-time-panel" className="space-y-3">
            <div className="grid grid-cols-2 gap-3 sm:max-w-md">
              <StatTile label="Total time used" value={fmtDuration(timeUsed)} testId="result-time-total" />
              <StatTile label="Avg per question" value={fmtDuration(avgPerQ)} testId="result-time-avg" />
            </div>
            {hasDwellDistribution ? (
              <Suspense fallback={<div data-testid="chart-loading">Loading chart…</div>}>
                <div data-testid="result-chart-time">
                  <TimeDistributionChart data={timeBuckets} />
                </div>
              </Suspense>
            ) : null}
          </div>
        ) : (
          <div
            data-testid="result-time-unavailable"
            className="rounded-xl border border-dashed border-clay-200 bg-clay-50/50 p-6 text-sm text-muted-foreground"
          >
            Time tracking unavailable for this attempt. Start a new attempt after the latest timing
            update to see dwell analysis.
          </div>
        ))}

      {tab === "error" && analytics?.analysis_locked ? (
        // PLAN-GATE-1: mistake categories for an older mock are part of Pro.
        <UpgradePrompt inline detail={{ feature: "analysis_history" }} />
      ) : null}
      {tab === "error" && !analytics?.analysis_locked && (
        <Suspense fallback={<div data-testid="chart-loading">Loading chart…</div>}>
          <div data-testid="result-chart-error">
            <ErrorTypeDonut data={donut} />
          </div>
        </Suspense>
      )}

      <button
        data-testid="result-review-btn"
        className="btn btn-primary"
        onClick={() => navigate(`/app/study/mocks/attempts/${attemptId}/review`)}
      >
        Review Questions
      </button>
    </div>
  );
}
