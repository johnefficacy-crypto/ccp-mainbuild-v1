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
import { BarChart3, ExternalLink, ShieldCheck } from "lucide-react";
import { api } from "../../lib/api";
import CsatCompositionSection from "./CsatCompositionSection";
import PaperCompositionCard from "./PaperCompositionCard";
import ReachabilityTrendCard from "./ReachabilityTrendCard";

const CATEGORY_LABELS = {
  general: "General",
  obc: "OBC",
  sc: "SC",
  st: "ST",
  ews: "EWS",
  pwbd: "PwBD",
  ex_serviceman: "Ex-Servicemen",
  pwbd_1: "PwBD-1",
  pwbd_2: "PwBD-2",
  pwbd_3: "PwBD-3",
  pwbd_4: "PwBD-4",
  pwbd_5: "PwBD-5",
  esm: "Ex-Servicemen",
};

// Horizontal reservation categories (EI-VC-2 VC-D4). They overlap the
// vertical split, so they start hidden and the learner opts in.
const HORIZONTAL_ORDER = ["pwbd_1", "pwbd_2", "pwbd_3", "pwbd_4", "pwbd_5", "esm"];
const HORIZONTAL_CATEGORIES = new Set(HORIZONTAL_ORDER);
const VERTICAL_ORDER = ["general", "ews", "obc", "sc", "st"];

const CATEGORY_COLORS = {
  general: "#54794E",
  obc: "#A68057",
  sc: "#524864",
  st: "#8A6846",
  ews: "#6C5038",
  pwbd: "#8F86A1",
  ex_serviceman: "#94B28A",
  pwbd_1: "#8F86A1",
  pwbd_2: "#7A7091",
  pwbd_3: "#655B80",
  pwbd_4: "#A49BB4",
  pwbd_5: "#B9B1C6",
  esm: "#94B28A",
};

function categoryOrder(k) {
  const v = VERTICAL_ORDER.indexOf(k);
  if (v !== -1) return v;
  const h = HORIZONTAL_ORDER.indexOf(k);
  return h !== -1 ? 100 + h : 50;
}

// State-scoped categories (CAT-STATE-1: br_ebc, ka_2a, ...) have no fixed
// colour. Each takes one from this palette by its position among the chart's
// codes that have no fixed colour (compareCategories order), so no series is
// drawn without a colour and no two on one chart share one: the state guard
// allows one state's codes per exam, and no state has more than five.
const STATE_CATEGORY_PALETTE = [
  "#B5704F",
  "#5E7F8C",
  "#8C7A3E",
  "#7D5A7A",
  "#4F7F6A",
  "#A0525A",
  "#6B6FA0",
  "#9A7B5C",
];

export function categoryColor(k, unfixedCodes = []) {
  if (CATEGORY_COLORS[k]) return CATEGORY_COLORS[k];
  const i = Math.max(unfixedCodes.indexOf(k), 0);
  return STATE_CATEGORY_PALETTE[i % STATE_CATEGORY_PALETTE.length];
}

// Label order: the API label (reservation_categories, CAT-STATE-1 CS-e),
// then the local map, then the upper-cased code.
export function categoryLabel(k, labels) {
  return labels?.[k]?.label || CATEGORY_LABELS[k] || String(k).toUpperCase();
}

// Central five first, state codes next (ordered by label), horizontal last.
export function compareCategories(a, b, labels) {
  return (
    categoryOrder(a) - categoryOrder(b) ||
    categoryLabel(a, labels).localeCompare(categoryLabel(b, labels)) ||
    a.localeCompare(b)
  );
}

const DIFFICULTY_LABEL = {
  easy: "Easy",
  medium: "Medium",
  hard: "Hard",
  unknown: "Unknown",
};

function CategoryLabel({ k, labels }) {
  return categoryLabel(k, labels);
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

// A readable name for one paper: year, phase and the paper's subject. The raw
// paper code is the last resort, for a paper whose subject does not resolve.
export function paperOptionLabel(p) {
  return (
    [p.year, p.phase_name, p.subject_name || p.paper_code].filter(Boolean).join(" · ") || p.id
  );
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

// A cutoff point is identified by (year, phase, stream). Keying by year alone
// let a second phase of the same year overwrite the first, so each phase gets
// its own chart; two streams of one phase (RBI DR-General vs DR-DEPR, an SSC
// post group) are separate groups too. A point with no phase (a cycle-level
// cutoff) is "Overall"; a point with no stream is exam-wide (streamKey null).
const OVERALL_PHASE_KEY = "__overall__";
// A qualifying-only threshold is drawn as its own line, never as the merit cutoff.
export const QUALIFYING_SUFFIX = "__qualifying";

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
  const groups = new Map();
  Object.entries(cutoffSeries || {}).forEach(([category, points]) => {
    (points || []).forEach((p) => {
      if (!p || p.year == null) return;
      const phaseKey = p.phase_slug == null ? OVERALL_PHASE_KEY : String(p.phase_slug);
      const streamKey = p.stream_key == null ? null : String(p.stream_key);
      const key = streamKey == null ? phaseKey : `${phaseKey}--${streamKey}`;
      if (!groups.has(key)) {
        groups.set(key, {
          key,
          phaseKey,
          label: phaseLabel(p),
          streamKey,
          streamLabel: streamKey == null ? null : p.stream_name || streamKey,
          order: null,
          categories: [],
          qualifyingCategories: [],
          normalised: false,
          byYear: new Map(),
        });
      }
      const group = groups.get(key);
      if (typeof p.phase_order === "number" && (group.order == null || p.phase_order > group.order)) {
        group.order = p.phase_order;
      }
      if (p.score_basis === "normalised") group.normalised = true;
      const qualifying = p.qualifying_only === true;
      const list = qualifying ? group.qualifyingCategories : group.categories;
      if (!list.includes(category)) list.push(category);
      if (!group.byYear.has(p.year)) group.byYear.set(p.year, { year: p.year });
      group.byYear.get(p.year)[qualifying ? `${category}${QUALIFYING_SUFFIX}` : category] = p.marks;
    });
  });
  return Array.from(groups.values())
    .map(({ byYear, ...group }) => ({
      ...group,
      rows: Array.from(byYear.values()).sort((a, b) => a.year - b.year),
    }))
    .sort((a, b) => {
      // Stage order ascending; phases with no stage order ("Overall") first.
      const ao = a.order == null ? -Infinity : a.order;
      const bo = b.order == null ? -Infinity : b.order;
      if (ao !== bo) return ao - bo;
      return (
        a.label.localeCompare(b.label) ||
        (a.streamLabel || "").localeCompare(b.streamLabel || "")
      );
    });
}

const EXAM_WIDE = "__exam_wide__";

// The streams a learner can pick between, across cutoffs and vacancies:
// named streams by name, then exam-wide rows ("All streams") last. Empty
// when there is at most one option — no selector is shown then.
export function streamOptions(cutoffSeries, vacancySeries) {
  const seen = new Map();
  const add = (p) => {
    if (!p) return;
    const value = p.stream_key == null ? EXAM_WIDE : String(p.stream_key);
    if (!seen.has(value)) {
      seen.set(value, value === EXAM_WIDE ? "All streams" : p.stream_name || p.stream_key);
    }
  };
  Object.values(cutoffSeries || {}).forEach((pts) => (pts || []).forEach(add));
  (vacancySeries?.total || []).forEach(add);
  Object.values(vacancySeries?.by_category || {}).forEach((pts) => (pts || []).forEach(add));
  const options = Array.from(seen, ([value, label]) => ({ value, label }));
  options.sort((a, b) => {
    if (a.value === EXAM_WIDE) return 1;
    if (b.value === EXAM_WIDE) return -1;
    return a.label.localeCompare(b.label);
  });
  return options.length > 1 ? options : [];
}

function inStream(point, stream) {
  if (stream == null) return true;
  const value = point?.stream_key == null ? EXAM_WIDE : String(point.stream_key);
  return value === stream;
}

// ── Advertised vacancies (EI-VC-5, VC-D29) ───────────────────────────────────
// A vacancy point whose basis is "advertised" is the notification's figure: the
// final figure was not published. It is its own series so it gets its own
// style and legend entry; a year has one bar either way.
export const ADVERTISED_LABEL = "Advertised (notification)";
export const ADVERTISED_TOOLTIP = "Advertised — final figure not published";
const VACANCY_COLOR = "#A68057";

export function vacancyBars(points) {
  return (points || []).map((p) =>
    p.vacancy_basis === "advertised"
      ? { year: p.year, advertised: p.count }
      : { year: p.year, vacancies: p.count }
  );
}

export function VacancyTooltip({ active, payload, label }) {
  const item = active ? (payload || []).find((p) => p && p.value != null) : null;
  if (!item) return null;
  return (
    <div
      className="rounded-lg border border-border bg-background px-2.5 py-1.5 text-xs shadow-sm"
      data-testid="vacancy-tooltip"
    >
      <div className="font-semibold">{label}</div>
      <div>{Number(item.value).toLocaleString("en-IN")} vacancies</div>
      {item.dataKey === "advertised" ? (
        <div className="text-muted-foreground">{ADVERTISED_TOOLTIP}</div>
      ) : null}
    </div>
  );
}

// ── Cutoffs not published (EI-VC-5, VC-D30) ─────────────────────────────────
// A cycle-level competition_series entry may say the conducting body published
// no cutoff for the cycle (phases empty) or for some of its phases. Such a year
// is explained in words, never drawn as a zero or left as a silent gap.
export function cutoffNotices(competitionSeries, stream) {
  const out = [];
  (competitionSeries || []).forEach((e) => {
    const status = e?.cutoffs_status;
    if (!status || status.status !== "not_published") return;
    if (e.cycle_year == null || e.phase_slug != null) return;
    const streamKey = e.stream_key == null ? null : String(e.stream_key);
    // An exam-wide notice holds for every stream; a stream's only for that stream.
    if (stream != null && streamKey != null && streamKey !== stream) return;
    out.push({
      key: `${e.cycle_id || e.cycle_year}--${streamKey || ""}`,
      year: e.cycle_year,
      streamKey,
      phases: (status.phases || []).filter((p) => p && p.phase_slug),
      body: status.conducting_body || null,
    });
  });
  return out.sort((a, b) => a.year - b.year);
}

export function noticeAppliesToPhase(notice, phaseKey) {
  if (!notice.phases.length) return true;
  return notice.phases.some((p) => String(p.phase_slug) === phaseKey);
}

export function cutoffNoticeText(notice) {
  const sentence = `Not published by ${notice.body || "the conducting body"} for this cycle`;
  if (!notice.phases.length) return sentence;
  return `${notice.phases.map(phaseLabel).join(", ")}: ${sentence}`;
}

function CutoffNotices({ notices }) {
  if (!notices.length) return null;
  return (
    <ul className="mt-3 space-y-1 text-xs text-muted-foreground" data-testid="cutoff-not-published">
      {notices.map((n) => (
        <li key={n.key} data-testid={`cutoff-not-published-${n.year}`}>
          <span className="font-semibold text-foreground">{n.year}</span> · {cutoffNoticeText(n)}
        </li>
      ))}
    </ul>
  );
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
  // Composition is a per-PAPER question, so the card needs one paper chosen.
  // null means "not chosen yet" and resolves to the newest paper below.
  const [selectedPaperId, setSelectedPaperId] = useState(null);

  useEffect(() => {
    // Reset when the user switches exams so one exam's paper choice does not
    // bleed into the next.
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

  const streams = useMemo(
    () => streamOptions(data?.cutoff_series, data?.vacancy_series),
    [data]
  );
  // No explicit choice -> the first stream by name. null = no selector (one stream).
  const [streamChoice, setStreamChoice] = useState(null);
  useEffect(() => setStreamChoice(null), [examSlug]);
  const activeStream = streams.length
    ? (streams.find((o) => o.value === streamChoice) || streams[0]).value
    : null;
  const categoryLabels = data?.category_labels;
  const cutoffPhases = useMemo(
    () =>
      cutoffChartPhases(data?.cutoff_series || {}).filter((g) =>
        inStream({ stream_key: g.streamKey }, activeStream)
      ),
    [data, activeStream]
  );
  // No explicit choice -> the final stage (highest stage order, sorted last).
  const [cutoffPhaseKey, setCutoffPhaseKey] = useState(null);
  const activeCutoffPhase =
    cutoffPhases.find((p) => p.phaseKey === cutoffPhaseKey) ||
    cutoffPhases[cutoffPhases.length - 1] ||
    null;
  const cutoffCategories = useMemo(() => {
    if (!activeCutoffPhase) return [];
    const all = [...activeCutoffPhase.categories, ...activeCutoffPhase.qualifyingCategories];
    return Array.from(new Set(all)).sort((a, b) => compareCategories(a, b, categoryLabels));
  }, [activeCutoffPhase, categoryLabels]);
  // Codes without a fixed colour, in chart order: their palette positions.
  const unfixedCutoffCategories = useMemo(
    () => cutoffCategories.filter((c) => !CATEGORY_COLORS[c]),
    [cutoffCategories]
  );
  // null = default selection: every vertical category shown, horizontal ones
  // (PwBD, ESM) hidden until picked. All shown when there is no vertical one.
  const [shownCategories, setShownCategories] = useState(null);
  const visibleCategories = useMemo(() => {
    if (shownCategories) return cutoffCategories.filter((c) => shownCategories.includes(c));
    const vertical = cutoffCategories.filter((c) => !HORIZONTAL_CATEGORIES.has(c));
    return vertical.length ? vertical : cutoffCategories;
  }, [cutoffCategories, shownCategories]);
  const toggleCategory = (cat) =>
    setShownCategories((prev) => {
      const current = prev || visibleCategories;
      return current.includes(cat) ? current.filter((c) => c !== cat) : [...current, cat];
    });
  const notices = useMemo(
    () => cutoffNotices(data?.competition_series, activeStream),
    [data, activeStream]
  );
  // Notices for the tab on screen, plus any naming only phases that have no
  // tab of their own (so they are never hidden behind a missing tab).
  const phaseNotices = useMemo(() => {
    if (!activeCutoffPhase) return notices;
    const tabbed = new Set(cutoffPhases.map((p) => p.phaseKey));
    return notices.filter(
      (n) =>
        noticeAppliesToPhase(n, activeCutoffPhase.phaseKey) ||
        (n.phases.length > 0 && !n.phases.some((p) => tabbed.has(String(p.phase_slug))))
    );
  }, [notices, activeCutoffPhase, cutoffPhases]);
  // A not-published year keeps its place on the axis, with no value.
  const cutoffRows = useMemo(() => {
    if (!activeCutoffPhase) return [];
    const rows = [...activeCutoffPhase.rows];
    notices
      .filter((n) => noticeAppliesToPhase(n, activeCutoffPhase.phaseKey))
      .forEach((n) => {
        if (!rows.some((r) => r.year === n.year)) rows.push({ year: n.year });
      });
    return rows.sort((a, b) => a.year - b.year);
  }, [activeCutoffPhase, notices]);
  const vacancyData = useMemo(
    () => vacancyBars((data?.vacancy_series?.total || []).filter((p) => inStream(p, activeStream))),
    [data, activeStream]
  );
  const hasAdvertised = vacancyData.some((row) => row.advertised != null);
  const vacancyByCategory = useMemo(
    () =>
      Object.entries(data?.vacancy_series?.by_category || {})
        .map(([cat, points]) => [cat, (points || []).filter((p) => inStream(p, activeStream))])
        .filter(([, points]) => points.length > 0)
        .sort(([a], [b]) => compareCategories(a, b, data?.category_labels)),
    [data, activeStream]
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
  // The reachability payload names a paper's phase but not the paper itself, so
  // its row labels borrow the subject from the paper list already loaded here.
  const paperNames = useMemo(() => {
    const names = {};
    compositionPapers.forEach((p) => {
      if (p.subject_name) names[p.id] = p.subject_name;
    });
    return names;
  }, [compositionPapers]);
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

      {streams.length > 0 ? (
        <div className="flex flex-wrap items-center gap-2 text-sm" data-testid="stream-selector">
          <label htmlFor="exam-intel-stream" className="text-xs font-semibold text-muted-foreground">
            Stream
          </label>
          <select
            id="exam-intel-stream"
            value={activeStream || ""}
            onChange={(e) => {
              setStreamChoice(e.target.value);
              setCutoffPhaseKey(null);
            }}
            className="rounded-lg border border-border bg-background px-2 py-1 text-sm"
          >
            {streams.map((o) => (
              <option key={o.value} value={o.value}>
                {o.label}
              </option>
            ))}
          </select>
        </div>
      ) : null}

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
                    onClick={() => setCutoffPhaseKey(phase.phaseKey)}
                    onKeyDown={(e) => {
                      if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
                      e.preventDefault();
                      const i = cutoffPhases.findIndex((p) => p.key === activeCutoffPhase?.key);
                      const step = e.key === "ArrowRight" ? 1 : -1;
                      const next = cutoffPhases[(i + step + cutoffPhases.length) % cutoffPhases.length];
                      setCutoffPhaseKey(next.phaseKey);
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
          {activeCutoffPhase && cutoffCategories.length > 1 ? (
            <div className="mt-3 flex flex-wrap gap-1.5" role="group" aria-label="Categories shown" data-testid="cutoff-category-selector">
              {cutoffCategories.map((cat) => {
                const shown = visibleCategories.includes(cat);
                return (
                  <button
                    key={cat}
                    type="button"
                    aria-pressed={shown}
                    onClick={() => toggleCategory(cat)}
                    className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold transition-colors ${
                      shown
                        ? "border-foreground bg-foreground text-background"
                        : "border-border text-muted-foreground hover:text-foreground"
                    }`}
                    data-testid={`cutoff-category-${cat}`}
                  >
                    {categoryLabel(cat, categoryLabels)}
                  </button>
                );
              })}
            </div>
          ) : null}
          {activeCutoffPhase?.normalised ? (
            <div className="mt-3 text-xs text-muted-foreground" data-testid="cutoff-normalised-badge">
              <span className="pill">Normalised marks — compare across years with care</span>
            </div>
          ) : null}
          {!activeCutoffPhase ? (
            notices.length ? (
              <CutoffNotices notices={notices} />
            ) : (
              <div className="mt-4 text-sm text-muted-foreground">No verified cutoff rows yet.</div>
            )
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
                <LineChart data={cutoffRows}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E8DFD3" vertical={false} />
                  <XAxis dataKey="year" stroke="#7A6A55" fontSize={11} tickLine={false} axisLine={false} />
                  <YAxis stroke="#7A6A55" fontSize={11} tickLine={false} axisLine={false} />
                  <Tooltip />
                  <Legend iconSize={8} wrapperStyle={{ fontSize: 11 }} />
                  {activeCutoffPhase.categories
                    .filter((cat) => visibleCategories.includes(cat))
                    .map((cat) => (
                      <Line
                        key={cat}
                        type="monotone"
                        dataKey={cat}
                        name={categoryLabel(cat, categoryLabels)}
                        stroke={categoryColor(cat, unfixedCutoffCategories)}
                        strokeWidth={2}
                        dot={{ r: 2 }}
                        connectNulls
                      />
                    ))}
                  {activeCutoffPhase.qualifyingCategories
                    .filter((cat) => visibleCategories.includes(cat))
                    .map((cat) => (
                      <Line
                        key={`${cat}${QUALIFYING_SUFFIX}`}
                        type="monotone"
                        dataKey={`${cat}${QUALIFYING_SUFFIX}`}
                        name={`${categoryLabel(cat, categoryLabels)} · qualifying mark`}
                        stroke={categoryColor(cat, unfixedCutoffCategories)}
                        strokeWidth={1.5}
                        strokeDasharray="4 4"
                        dot={{ r: 2 }}
                        connectNulls
                      />
                    ))}
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
          {activeCutoffPhase ? <CutoffNotices notices={phaseNotices} /> : null}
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
                  <Tooltip content={<VacancyTooltip />} />
                  {hasAdvertised ? <Legend iconSize={8} wrapperStyle={{ fontSize: 11 }} /> : null}
                  <Bar
                    dataKey="vacancies"
                    name="Final"
                    stackId="vacancy"
                    fill={VACANCY_COLOR}
                    radius={[6, 6, 0, 0]}
                  />
                  {hasAdvertised ? (
                    <Bar
                      dataKey="advertised"
                      name={ADVERTISED_LABEL}
                      stackId="vacancy"
                      fill="#F3E7D7"
                      stroke={VACANCY_COLOR}
                      strokeDasharray="4 3"
                      radius={[6, 6, 0, 0]}
                    />
                  ) : null}
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
          {vacancyByCategory.length > 0 && (
            <div className="mt-3 grid grid-cols-2 sm:grid-cols-3 gap-2" data-testid="vacancy-category-tiles">
              {vacancyByCategory.map(([cat, points]) => {
                const latest = points[points.length - 1];
                if (!latest) return null;
                return (
                  <div key={cat} className="rounded-lg bg-clay-50 border border-clay-100 px-3 py-2">
                    <div className="text-[10px] uppercase tracking-wider text-clay-700">
                      <CategoryLabel k={cat} labels={categoryLabels} /> · {latest.year}
                      {latest.vacancy_basis === "advertised" ? " · Advertised" : ""}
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
      <ReachabilityTrendCard examSlug={examSlug} paperNames={paperNames} />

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

      <div className="text-[11px] text-muted-foreground">
        Source: deterministic Exam Intelligence engine. Only rows reviewed and locked by admins are surfaced here. AI never publishes intelligence claims.
      </div>
    </div>
  );
}
