import React, { useEffect, useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ArrowRight, BarChart3, ExternalLink, FileText, ShieldCheck } from "lucide-react";
import { api } from "../../lib/api";
import CsatCompositionSection from "./CsatCompositionSection";
import OptionInsightsCard from "./OptionInsightsCard";
import PaperCompositionCard from "./PaperCompositionCard";
import ReachabilityTrendCard from "./ReachabilityTrendCard";
import TrapDrillLauncher from "./TrapDrillLauncher";

const CATEGORY_LABELS = {
  general: "General",
  obc: "OBC",
  sc: "SC",
  st: "ST",
  ews: "EWS",
  pwbd: "PwBD",
  ex_serviceman: "Ex-Servicemen",
};

const CATEGORY_COLORS = {
  general: "#54794E",
  obc: "#A68057",
  sc: "#524864",
  st: "#8A6846",
  ews: "#6C5038",
  pwbd: "#8F86A1",
  ex_serviceman: "#94B28A",
};

const DIFFICULTY_LABEL = {
  easy: "Easy",
  medium: "Medium",
  hard: "Hard",
  unknown: "Unknown",
};

function CategoryLabel({ k }) {
  return CATEGORY_LABELS[k] || k.toUpperCase();
}

function EmptyState({ icon: Icon, title, body }) {
  return (
    <div className="rounded-2xl border border-dashed border-clay-200 bg-clay-50/50 p-6 text-center" data-testid="exam-intel-empty">
      <Icon className="h-5 w-5 mx-auto text-clay-500" />
      <div className="mt-2 font-heading text-base font-semibold">{title}</div>
      <p className="mt-1 text-xs text-muted-foreground max-w-md mx-auto">{body}</p>
    </div>
  );
}

function paperOptionLabel(p) {
  return [p.year, p.phase_name, p.paper_code].filter(Boolean).join(" · ") || p.id;
}

// How many past papers show before the "Show all" toggle.
const PAST_PAPERS_PREVIEW = 12;

function PaperRow({ p }) {
  const title = [p.phase_name, p.year, p.subject_name].filter(Boolean).join(" · ") || "Paper";
  return (
    <li className="flex items-start justify-between gap-3 py-2 border-b border-clay-100/80 last:border-0">
      <div className="min-w-0">
        <div className="text-sm font-medium truncate">{title}</div>
        {p.paper_date ? (
          <div className="text-[11px] text-muted-foreground">{p.paper_date}</div>
        ) : null}
      </div>
      {p.source_url ? (
        <a
          href={p.source_url}
          target="_blank"
          rel="noopener noreferrer"
          className="text-xs text-clay-700 hover:underline inline-flex items-center gap-1 shrink-0"
        >
          Open <ExternalLink className="h-3 w-3" />
        </a>
      ) : null}
    </li>
  );
}

// A cutoff point is identified by (year, phase). Keying by year alone let a
// second phase of the same year overwrite the first, so each phase gets its
// own chart. A point with no phase (a cycle-level cutoff) is "Overall".
const OVERALL_PHASE_KEY = "__overall__";

function phaseLabel(point) {
  if (point.phase_slug == null) return "Overall";
  if (point.phase_name) return point.phase_name;
  return String(point.phase_slug)
    .split(/[-_]/)
    .filter(Boolean)
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

export function cutoffChartPhases(cutoffSeries) {
  const phases = new Map();
  Object.entries(cutoffSeries || {}).forEach(([category, points]) => {
    (points || []).forEach((p) => {
      if (!p || p.year == null) return;
      const key = p.phase_slug == null ? OVERALL_PHASE_KEY : String(p.phase_slug);
      if (!phases.has(key)) {
        phases.set(key, {
          key,
          label: phaseLabel(p),
          order: null,
          categories: [],
          byYear: new Map(),
        });
      }
      const phase = phases.get(key);
      if (typeof p.phase_order === "number" && (phase.order == null || p.phase_order > phase.order)) {
        phase.order = p.phase_order;
      }
      if (!phase.categories.includes(category)) phase.categories.push(category);
      if (!phase.byYear.has(p.year)) phase.byYear.set(p.year, { year: p.year });
      phase.byYear.get(p.year)[category] = p.marks;
    });
  });
  return Array.from(phases.values())
    .map(({ byYear, ...phase }) => ({
      ...phase,
      rows: Array.from(byYear.values()).sort((a, b) => a.year - b.year),
    }))
    .sort((a, b) => {
      // Stage order ascending; phases with no stage order ("Overall") first.
      const ao = a.order == null ? -Infinity : a.order;
      const bo = b.order == null ? -Infinity : b.order;
      if (ao !== bo) return ao - bo;
      return a.label.localeCompare(b.label);
    });
}

function heatmapIntensity(count, max) {
  if (!max || count === 0) return 0;
  return Math.min(1, count / max);
}

function heatmapColor(intensity) {
  // Map 0..1 to a clay-tinted gradient
  const a = Math.round(intensity * 0.85 * 100) / 100;
  return intensity === 0 ? "#F5EEE3" : `rgba(84, 121, 78, ${0.15 + a})`;
}

export default function ExamIntelligenceTab({ examSlug }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  // Lifted out of OptionInsightsCard so the same selection drives the
  // drill launcher below — one topic picker, two consumers.
  const [selectedTopicId, setSelectedTopicId] = useState(null);
  // Composition is a per-PAPER question, so the card needs one paper chosen.
  // null means "not chosen yet" and resolves to the newest paper below.
  const [selectedPaperId, setSelectedPaperId] = useState(null);
  const [showAllPapers, setShowAllPapers] = useState(false);

  useEffect(() => {
    // Reset when the user switches exams so a leftover t1 from UPSC
    // doesn't bleed into SSC's launcher.
    setSelectedTopicId(null);
    setSelectedPaperId(null);
  }, [examSlug]);

  useEffect(() => {
    let cancelled = false;
    if (!examSlug) {
      setLoading(false);
      return undefined;
    }
    setLoading(true);
    api
      .get(`/api/exam-intelligence/exams/${examSlug}`)
      .then((d) => {
        if (cancelled) return;
        setData(d);
        setError("");
      })
      .catch((e) => {
        if (cancelled) return;
        setError(e?.message || "Failed to load exam intelligence.");
        setData(null);
      })
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [examSlug]);

  const cutoffPhases = useMemo(() => cutoffChartPhases(data?.cutoff_series || {}), [data]);
  // No explicit choice -> the final stage (highest stage order, sorted last).
  const [cutoffPhaseKey, setCutoffPhaseKey] = useState(null);
  const activeCutoffPhase =
    cutoffPhases.find((p) => p.key === cutoffPhaseKey) ||
    cutoffPhases[cutoffPhases.length - 1] ||
    null;
  const vacancyData = useMemo(
    () => (data?.vacancy_series?.total || []).map((p) => ({ year: p.year, vacancies: p.count })),
    [data]
  );
  // pyq_papers arrives newest-first from verified_pyq_papers().
  const compositionPapers = useMemo(
    () => (data?.pyq_papers || []).filter((p) => p?.id),
    [data]
  );
  const activePaper = useMemo(
    () =>
      compositionPapers.find((p) => p.id === selectedPaperId) ||
      compositionPapers[0] ||
      null,
    [compositionPapers, selectedPaperId]
  );
  const heatmapMax = useMemo(() => {
    const rows = data?.difficulty_heatmap?.rows || [];
    let m = 0;
    rows.forEach((r) => Object.values(r.counts || {}).forEach((c) => { if (c > m) m = c; }));
    return m;
  }, [data]);

  if (!examSlug) {
    return (
      <EmptyState
        icon={BarChart3}
        title="No exam linked"
        body="This recruitment isn't connected to the exam taxonomy yet. Once an admin links it, historical PYQ, cutoff and vacancy intelligence will appear here."
      />
    );
  }

  if (loading) {
    return (
      <div className="soft-card rounded-2xl p-6" data-testid="exam-intel-loading">
        <div className="text-sm text-muted-foreground">Loading exam intelligence…</div>
      </div>
    );
  }

  if (error) {
    return (
      <EmptyState
        icon={BarChart3}
        title="Couldn't load exam intelligence"
        body={error}
      />
    );
  }

  if (!data?.available) {
    return (
      <EmptyState
        icon={ShieldCheck}
        title="Verified intelligence not available yet"
        body="Career Copilot only surfaces PYQ, cutoff and vacancy data once admins have reviewed and locked the underlying rows. Check back as more sources are verified."
      />
    );
  }

  return (
    <div className="space-y-6" data-testid="exam-intelligence-tab">
      <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
        <span className="pill pill-sage inline-flex items-center gap-1">
          <ShieldCheck className="h-3 w-3" /> Verified-only
        </span>
        <span>
          {data.competition_series?.length || 0} reviewed cycles ·{" "}
          {data.pyq_papers?.length || 0} verified PYQ papers ·{" "}
          {data.difficulty_heatmap?.verified_question_count || 0} verified questions
        </span>
      </div>

      {/* Aspirant study summary: what verified PYQ coverage exists, and a jump
          to the PYQ Explorer (which owns the actual practice-launch state).
          Replaces the operator-facing "PYQ availability trend" chart —
          readiness/ingestion trends belong in the admin exam workspace. These
          are verified-corpus counts, NOT a practice-launch readiness check
          (that predicate — active projection, non-expired, MCQ snapshot with
          options + correct_option_id — lives in start_pyq_practice), so the
          copy deliberately avoids claiming a paper can be practiced now. */}
      <div className="soft-card rounded-2xl p-5" data-testid="pyq-practice-summary">
        <div className="text-[11px] uppercase tracking-[0.22em] text-muted-foreground font-semibold">
          Verified PYQ coverage
        </div>
        {/* Single headline card only. This box is a teaser whose job is to
            prove real verified content exists before sending the aspirant to
            the full explorer below; "Verified papers" is already surfaced in
            PyqExplorerSection's own summary a scroll down (redundant here), and
            "Covered subjects" as a bare count with no subject names was
            low-value in this teaser. See PR body. */}
        <div className="mt-3">
          <div className="rounded-xl bg-clay-50/70 border border-clay-100 p-3 sm:max-w-xs">
            <div className="text-[10px] uppercase tracking-wider text-clay-700">Verified questions</div>
            <div className="font-heading text-2xl font-semibold mt-1" data-testid="verified-question-count">
              {(data.difficulty_heatmap?.verified_question_count || 0).toLocaleString("en-IN")}
            </div>
          </div>
        </div>
        <a
          href="#pyq-explorer"
          className="btn btn-primary inline-flex mt-4"
          data-testid="intel-start-pyq-cta"
        >
          Browse &amp; practice PYQs <ArrowRight className="h-4 w-4" />
        </a>
      </div>

      <div className="grid lg:grid-cols-2 gap-4">
        <div className="soft-card rounded-2xl p-5" data-testid="cutoff-trend-card">
          <div className="flex items-center justify-between">
            <div>
              <div className="text-[11px] uppercase tracking-[0.22em] text-muted-foreground font-semibold">
                Cutoff trend · marks by category
              </div>
              <div className="font-heading text-lg font-semibold mt-0.5">Cutoff history</div>
            </div>
          </div>
          {cutoffPhases.length > 1 ? (
            <div
              className="mt-3 flex flex-wrap gap-1.5"
              role="tablist"
              aria-label="Cutoff history by exam stage"
              data-testid="cutoff-phase-tabs"
            >
              {cutoffPhases.map((phase) => {
                const selected = phase.key === activeCutoffPhase?.key;
                return (
                  <button
                    key={phase.key}
                    type="button"
                    role="tab"
                    id={`cutoff-phase-tab-${phase.key}`}
                    aria-selected={selected}
                    aria-controls="cutoff-phase-panel"
                    tabIndex={selected ? 0 : -1}
                    onClick={() => setCutoffPhaseKey(phase.key)}
                    onKeyDown={(e) => {
                      if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
                      e.preventDefault();
                      const i = cutoffPhases.findIndex((p) => p.key === activeCutoffPhase?.key);
                      const step = e.key === "ArrowRight" ? 1 : -1;
                      const next = cutoffPhases[(i + step + cutoffPhases.length) % cutoffPhases.length];
                      setCutoffPhaseKey(next.key);
                      document.getElementById(`cutoff-phase-tab-${next.key}`)?.focus();
                    }}
                    className={`rounded-full border px-3 py-1 text-xs font-semibold transition-colors ${
                      selected
                        ? "border-foreground bg-foreground text-background"
                        : "border-border text-muted-foreground hover:text-foreground"
                    }`}
                    data-testid={`cutoff-phase-tab-${phase.key}`}
                  >
                    {phase.label}
                  </button>
                );
              })}
            </div>
          ) : null}
          {!activeCutoffPhase ? (
            <div className="mt-4 text-sm text-muted-foreground">No verified cutoff rows yet.</div>
          ) : (
            <div
              className="h-56 mt-4"
              id="cutoff-phase-panel"
              role={cutoffPhases.length > 1 ? "tabpanel" : undefined}
              aria-labelledby={
                cutoffPhases.length > 1 ? `cutoff-phase-tab-${activeCutoffPhase.key}` : undefined
              }
              data-testid="cutoff-chart"
              data-phase={activeCutoffPhase.label}
            >
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={activeCutoffPhase.rows}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E8DFD3" vertical={false} />
                  <XAxis dataKey="year" stroke="#7A6A55" fontSize={11} tickLine={false} axisLine={false} />
                  <YAxis stroke="#7A6A55" fontSize={11} tickLine={false} axisLine={false} />
                  <Tooltip />
                  <Legend iconSize={8} wrapperStyle={{ fontSize: 11 }} />
                  {activeCutoffPhase.categories.map((cat) => (
                    <Line
                      key={cat}
                      type="monotone"
                      dataKey={cat}
                      name={CATEGORY_LABELS[cat] || cat.toUpperCase()}
                      stroke={CATEGORY_COLORS[cat] || "#7A6A55"}
                      strokeWidth={2}
                      dot={{ r: 2 }}
                      connectNulls
                    />
                  ))}
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="soft-card rounded-2xl p-5" data-testid="vacancy-history-card">
          <div className="flex items-center justify-between">
            <div>
              <div className="text-[11px] uppercase tracking-[0.22em] text-muted-foreground font-semibold">
                Vacancies by year
              </div>
              <div className="font-heading text-lg font-semibold mt-0.5">Vacancy history</div>
            </div>
          </div>
          {vacancyData.length === 0 ? (
            <div className="mt-4 text-sm text-muted-foreground">No vacancy history yet.</div>
          ) : (
            <div className="h-56 mt-4">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={vacancyData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E8DFD3" vertical={false} />
                  <XAxis dataKey="year" stroke="#7A6A55" fontSize={11} tickLine={false} axisLine={false} />
                  <YAxis stroke="#7A6A55" fontSize={11} tickLine={false} axisLine={false} allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="vacancies" fill="#A68057" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
          {data.vacancy_series?.by_category && Object.keys(data.vacancy_series.by_category).length > 0 && (
            <div className="mt-3 grid grid-cols-2 sm:grid-cols-3 gap-2">
              {Object.entries(data.vacancy_series.by_category).map(([cat, points]) => {
                const latest = points[points.length - 1];
                if (!latest) return null;
                return (
                  <div key={cat} className="rounded-lg bg-clay-50 border border-clay-100 px-3 py-2">
                    <div className="text-[10px] uppercase tracking-wider text-clay-700">
                      <CategoryLabel k={cat} /> · {latest.year}
                    </div>
                    <div className="font-heading text-lg">{latest.count.toLocaleString("en-IN")}</div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        <div className="soft-card rounded-2xl p-5" data-testid="difficulty-heatmap-card">
          <div>
            <div className="text-[11px] uppercase tracking-[0.22em] text-muted-foreground font-semibold">
              Difficulty heatmap · subject × difficulty (verified PYQs)
            </div>
            <div className="font-heading text-lg font-semibold mt-0.5">Difficulty distribution</div>
          </div>
          {(data.difficulty_heatmap?.rows || []).length === 0 ? (
            <div className="mt-4 text-sm text-muted-foreground">No tagged questions yet.</div>
          ) : (
            <div className="mt-4 overflow-x-auto">
              <table className="text-xs w-full">
                <thead>
                  <tr className="text-muted-foreground">
                    <th className="text-left font-semibold py-1.5 pr-3">Subject</th>
                    {data.difficulty_heatmap.buckets.map((b) => (
                      <th key={b} className="text-center font-semibold py-1.5 px-2">
                        {DIFFICULTY_LABEL[b] || b}
                      </th>
                    ))}
                    <th className="text-right font-semibold py-1.5 pl-3">Total</th>
                  </tr>
                </thead>
                <tbody>
                  {data.difficulty_heatmap.rows.map((row) => (
                    <tr key={row.subject_id}>
                      <td className="py-1.5 pr-3 font-medium">{row.subject_name || row.subject_slug}</td>
                      {data.difficulty_heatmap.buckets.map((b) => {
                        const count = row.counts?.[b] || 0;
                        return (
                          <td
                            key={b}
                            className="text-center py-1.5 px-2 rounded"
                            style={{ backgroundColor: heatmapColor(heatmapIntensity(count, heatmapMax)) }}
                          >
                            {count}
                          </td>
                        );
                      })}
                      <td className="text-right py-1.5 pl-3 font-semibold">{row.total}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>

      {/* Reachability trend sits immediately under the "Difficulty distribution"
          table on purpose. Two things labelled difficulty on one page is a
          hazard, so they are adjacent rather than separated: the table counts
          every verified question's observed_difficulty INCLUDING the
          bulk-defaulted 'medium' from import, while this card plots only papers
          that went through a judging pass and says so in its own provenance
          line. See the PR body for the collision and the proposed resolution —
          the table is deliberately left untouched here. */}
      <ReachabilityTrendCard examSlug={examSlug} />

      {/* Immediately beneath the trend, and deliberately NOT on it. The
          reachability rubric was written for GS-I and does not transfer to
          CSAT — "reachable from an NCERT textbook" is meaningless for a
          percentages question — and CSAT's stored observed_difficulty was
          assigned by keyword rule rather than judged. So CSAT is excluded from
          the trend above and appears here instead, answering a different
          question off a different column: what each paper was MADE OF. This
          section presents no difficulty at all. It renders nothing for an exam
          with no CSAT series. */}
      <CsatCompositionSection examSlug={examSlug} />

      {/* Composition is a second, separate question about a SINGLE paper, off
          a different column (topic tags, not difficulty) and with its own
          eligibility — a paper can be tagged without ever being assessed, and
          most of Mains and three of the four CSAT papers are neither. It sits
          under the trend rather than inside it so the two are never read as
          two views of one dataset. */}
      {compositionPapers.length > 0 ? (
        <div className="space-y-2" data-testid="paper-composition-section">
          <label
            className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground"
            htmlFor="paper-composition-picker"
          >
            <span className="font-semibold uppercase tracking-[0.18em] text-[11px]">
              Paper
            </span>
            <select
              id="paper-composition-picker"
              data-testid="paper-composition-picker"
              className="rounded-lg border border-clay-200 bg-white px-2 py-1 text-xs"
              value={activePaper?.id || ""}
              onChange={(e) => setSelectedPaperId(e.target.value || null)}
            >
              {compositionPapers.map((p) => (
                <option key={p.id} value={p.id}>
                  {paperOptionLabel(p)}
                </option>
              ))}
            </select>
          </label>
          <PaperCompositionCard
            paperId={activePaper?.id || null}
            paperLabel={activePaper ? paperOptionLabel(activePaper) : null}
          />
        </div>
      ) : null}

      <div className="soft-card rounded-2xl p-5" data-testid="pyq-papers-card">
        <div className="flex items-center gap-2">
          <FileText className="h-4 w-4 text-clay-500" />
          <div>
            <div className="text-[11px] uppercase tracking-[0.22em] text-muted-foreground font-semibold">
              Verified PYQ papers
            </div>
            <div className="font-heading text-lg font-semibold mt-0.5">Past papers ({data.pyq_papers?.length || 0})</div>
          </div>
        </div>
        {(data.pyq_papers || []).length === 0 ? (
          <div className="mt-3 text-sm text-muted-foreground">No verified PYQ papers yet.</div>
        ) : (
          <>
            <ul className="mt-3" data-testid="past-papers-list">
              {(showAllPapers ? data.pyq_papers : data.pyq_papers.slice(0, PAST_PAPERS_PREVIEW)).map((p) => (
                <PaperRow key={p.id} p={p} />
              ))}
            </ul>
            {data.pyq_papers.length > PAST_PAPERS_PREVIEW ? (
              <button
                type="button"
                className="btn btn-ghost text-xs mt-2"
                onClick={() => setShowAllPapers((v) => !v)}
                aria-expanded={showAllPapers}
                data-testid="past-papers-toggle"
              >
                {showAllPapers ? "Show fewer" : `Show all ${data.pyq_papers.length}`}
              </button>
            ) : null}
          </>
        )}
      </div>

      <OptionInsightsCard
        examSlug={examSlug}
        topics={data.topics}
        onTopicChange={setSelectedTopicId}
      />

      <TrapDrillLauncher examSlug={examSlug} topicId={selectedTopicId} />

      <div className="text-[11px] text-muted-foreground">
        Source: deterministic Exam Intelligence engine. Only rows reviewed and locked by admins are surfaced here. AI never publishes intelligence claims.
      </div>
    </div>
  );
}
