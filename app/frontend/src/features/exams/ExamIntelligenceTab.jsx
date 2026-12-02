import React, { useEffect, useMemo, useRef, useState } from "react";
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
import { ArrowRight, BarChart3, ExternalLink, ShieldCheck } from "lucide-react";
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

// The one paper link a learner may be shown: the official question paper.
// Returns the URL only for a paper whose source is `official` and whose
// `source_url` is a real http(s) address. Coaching, aggregator and
// memory-based sources are never linked, and any other scheme (javascript:,
// data:, a relative path) is refused.
export function officialPaperUrl(paper) {
  if (!paper || paper.source_type !== "official") return null;
  const raw = typeof paper.source_url === "string" ? paper.source_url.trim() : "";
  if (!raw) return null;
  try {
    const url = new URL(raw);
    return url.protocol === "https:" || url.protocol === "http:" ? raw : null;
  } catch {
    return null;
  }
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

// ── Exam pattern (EI-UI-1) ───────────────────────────────────────────────────
// `pattern` comes from the exam-intelligence payload already shaped: one source
// (current cycle OR typical), absent fields omitted. Nothing is derived here —
// no summing of sections, no interpreting of the negative-marking text.
const hasValue = (v) => v !== undefined && v !== null && v !== "";

export function patternPhaseSummary(phase) {
  const parts = [phase?.phase_name || phase?.phase_slug || "Phase"];
  if (hasValue(phase?.total_questions)) parts.push(`${phase.total_questions} Q`);
  if (hasValue(phase?.total_marks)) parts.push(`${phase.total_marks} marks`);
  if (hasValue(phase?.duration_mins)) parts.push(`${phase.duration_mins} min`);
  return parts.join(" · ");
}

export function patternProvenance(pattern) {
  if (!pattern) return "";
  if (pattern.source === "cycle") {
    return pattern.cycle_name
      ? `As per ${pattern.cycle_name} notification`
      : "As per the current notification";
  }
  return "Typical pattern";
}

function PatternCell({ value, suffix = "" }) {
  return <td className="py-1.5 pr-3 align-top">{hasValue(value) ? `${value}${suffix}` : "—"}</td>;
}

export function ExamPatternCard({ pattern }) {
  const phases = pattern?.phases || [];
  return (
    <div
      className="soft-card rounded-2xl p-5 scroll-mt-28"
      id="exam-pattern"
      data-testid="exam-pattern-card"
    >
      <div className="text-[11px] uppercase tracking-[0.22em] text-muted-foreground font-semibold">
        Stages, sections and marking
      </div>
      <div className="font-heading text-lg font-semibold mt-0.5">Exam pattern</div>
      {phases.length === 0 ? (
        <div className="mt-4 text-sm text-muted-foreground" data-testid="exam-pattern-empty">
          Exam pattern not published yet.
        </div>
      ) : (
        <>
          <div className="mt-1 text-xs text-muted-foreground" data-testid="exam-pattern-provenance">
            {patternProvenance(pattern)}
          </div>
          <div className="mt-4 space-y-5">
            {phases.map((phase, i) => {
              const hasTotals =
                hasValue(phase.total_questions) ||
                hasValue(phase.total_marks) ||
                hasValue(phase.duration_mins) ||
                hasValue(phase.negative_marking);
              return (
                <div
                  key={`${phase.phase_slug}-${i}`}
                  className="overflow-x-auto"
                  data-testid={`exam-pattern-phase-${phase.phase_slug}`}
                >
                  <table className="w-full text-sm text-left">
                    <caption className="text-left font-heading font-semibold pb-2">
                      {patternPhaseSummary(phase)}
                    </caption>
                    <thead>
                      <tr className="text-[11px] uppercase tracking-widest text-muted-foreground border-b border-border">
                        <th scope="col" className="py-1.5 pr-3 font-semibold">Section</th>
                        <th scope="col" className="py-1.5 pr-3 font-semibold">Questions</th>
                        <th scope="col" className="py-1.5 pr-3 font-semibold">Marks</th>
                        <th scope="col" className="py-1.5 pr-3 font-semibold">Time</th>
                        <th scope="col" className="py-1.5 pr-3 font-semibold">Negative marking</th>
                      </tr>
                    </thead>
                    <tbody>
                      {(phase.sections || []).map((section, j) => (
                        <tr key={`${section.name}-${j}`} className="border-b border-border/60">
                          <th scope="row" className="py-1.5 pr-3 font-medium align-top">
                            {section.name || "—"}
                          </th>
                          <PatternCell value={section.question_count} />
                          <PatternCell value={section.marks} />
                          <PatternCell value={section.duration_mins} suffix=" min" />
                          <PatternCell value={section.negative_marking} />
                        </tr>
                      ))}
                      {hasTotals ? (
                        <tr data-testid={`exam-pattern-total-${phase.phase_slug}`}>
                          <th scope="row" className="py-1.5 pr-3 font-semibold align-top">
                            Total
                          </th>
                          <PatternCell value={phase.total_questions} />
                          <PatternCell value={phase.total_marks} />
                          <PatternCell value={phase.duration_mins} suffix=" min" />
                          <PatternCell value={phase.negative_marking} />
                        </tr>
                      ) : null}
                    </tbody>
                  </table>
                </div>
              );
            })}
          </div>
        </>
      )}
    </div>
  );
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

export default function ExamIntelligenceTab({ examSlug, onData }) {
  // The exam page reads the same payload (for its pattern summary) through
  // this callback instead of issuing a second request for it.
  const onDataRef = useRef(onData);
  onDataRef.current = onData;
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  // Lifted out of OptionInsightsCard so the same selection drives the
  // drill launcher below — one topic picker, two consumers.
  const [selectedTopicId, setSelectedTopicId] = useState(null);
  // Composition is a per-PAPER question, so the card needs one paper chosen.
  // null means "not chosen yet" and resolves to the newest paper below.
  const [selectedPaperId, setSelectedPaperId] = useState(null);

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
        onDataRef.current?.(d);
      })
      .catch((e) => {
        if (cancelled) return;
        setError(e?.message || "Failed to load exam intelligence.");
        setData(null);
        onDataRef.current?.(null);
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
  const activePaperUrl = officialPaperUrl(activePaper);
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
      <div className="space-y-6">
        {data?.pattern ? <ExamPatternCard pattern={data.pattern} /> : null}
        <EmptyState
          icon={ShieldCheck}
          title="Verified intelligence not available yet"
          body="Career Copilot only surfaces PYQ, cutoff and vacancy data once admins have reviewed and locked the underlying rows. Check back as more sources are verified."
        />
      </div>
    );
  }

  return (
    <div className="space-y-6" data-testid="exam-intelligence-tab">
      <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
        <span className="pill pill-sage inline-flex items-center gap-1">
          <ShieldCheck className="h-3 w-3" /> Verified-only
        </span>
        <span>{data.difficulty_heatmap?.verified_question_count || 0} verified questions</span>
      </div>

      <ExamPatternCard pattern={data.pattern} />

      {/* A jump to the PYQ Explorer, which owns the counts, the topic
          breakdown and the practice-launch state. No numbers here: the
          explorer shows them one scroll down. */}
      <div className="soft-card rounded-2xl p-5" data-testid="pyq-practice-summary">
        <div className="text-[11px] uppercase tracking-[0.22em] text-muted-foreground font-semibold">
          Verified PYQ coverage
        </div>
        <a
          href="#pyq-explorer"
          className="btn btn-primary inline-flex mt-3"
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
          <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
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
            {activePaperUrl ? (
              <a
                href={activePaperUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="text-xs text-clay-700 hover:underline inline-flex items-center gap-1"
                data-testid="official-paper-link"
              >
                Official question paper <ExternalLink className="h-3 w-3" aria-hidden="true" />
              </a>
            ) : null}
          </div>
          <PaperCompositionCard
            paperId={activePaper?.id || null}
            paperLabel={activePaper ? paperOptionLabel(activePaper) : null}
          />
        </div>
      ) : null}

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
