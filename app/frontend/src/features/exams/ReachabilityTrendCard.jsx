import React, { useEffect, useMemo, useState } from "react";
import { BarChart3, Info } from "lucide-react";
import PropTypes from "prop-types";

import { api } from "../../lib/api";
import {
  BAND_COLOR,
  BAND_LABEL,
  PROVENANCE_LINE,
  REACHABILITY_BANDS,
  SHARED_MEASURE_LINE,
  reachabilityCopyFor,
} from "./reachabilityConfig";

/**
 * Reachability trend — how reachable each paper's questions were from standard
 * preparation, per band. One stacked horizontal bar per paper (Easy / Medium /
 * Hard counts), grouped under year headings, newest year first.
 *
 * This is NOT a difficulty curve. No candidate response data exists for this
 * corpus; every question was read and classified against a fixed rubric. The
 * measure line, the band copy and the provenance note all exist to keep that
 * distinction in front of the reader, so none of them is optional and none is
 * behind a disclosure.
 *
 * Counts come from the reachability endpoint, which decides eligibility per
 * paper by computing it: every verified question must carry a non-NULL
 * observed_difficulty and the paper must hold more than one distinct band. An
 * exam whose corpus is entirely NULL (never assessed) or uniformly 'medium'
 * (the August 2026 bulk-import default) returns no papers and renders the empty
 * state, because charting either would be a chart of an import artefact dressed
 * as a finding. Only the per-exam editorial is local — see reachabilityConfig.
 *
 * Bands render as the stored `pyq_questions.observed_difficulty` enum —
 * Easy/Medium/Hard — with no display mapping layer. The Hard copy says
 * "not reachable", never "difficult".
 */

/**
 * A label that identifies one paper, used when a year holds more than one.
 *
 * Bare years cannot label a per-paper series: NABARD ran a morning and an
 * evening shift and two phases, so 2022 alone covers sixteen papers and the
 * axis read "2022, 2022, 2022 ...". Prefer the operator-typed set label, then
 * the phase, then whatever of the paper code is not already in the year.
 */
export function paperAxisLabel(row) {
  const year = row?.year == null ? "" : String(row.year);
  const set = (row?.set_label || "").trim();
  if (set) return year ? `${year} ${set}` : set;
  const code = (row?.paper_code || "").trim();
  if (code) {
    const tail = code
      .split("-")
      .filter((part) => part && part !== year)
      .slice(-2)
      .join(" ");
    if (tail) return year ? `${year} ${tail}` : tail;
  }
  const phase = (row?.phase_name || "").trim();
  if (phase) return year ? `${year} ${phase}` : phase;
  return year || row?.paper_id || "";
}

/**
 * The label an aspirant reads for one paper: "<Phase> · <paper short name>".
 *
 * The year is not repeated — papers sit under a year heading. The short name is
 * the paper's subject, supplied by the caller from the exam's paper list (the
 * reachability payload itself carries a phase name but no paper name). A set
 * label is appended when the operator typed one, since two sets of one paper
 * are otherwise indistinguishable. Only when neither a phase nor a name is
 * known does this fall back to the code-derived label.
 */
export function paperRowLabel(row, paperNames = null) {
  const phase = (row?.phase_name || "").trim();
  const name = ((paperNames && row?.paper_id && paperNames[row.paper_id]) || "").trim();
  const set = (row?.set_label || "").trim();
  const parts = [phase, name, set].filter(Boolean);
  if (phase || name) return parts.join(" · ");
  return paperAxisLabel({ ...row, year: null }) || set || "Paper";
}

/**
 * Papers grouped under their year, newest year first.
 *
 * The endpoint returns papers oldest-first for the trend this card used to
 * draw. Read as a list, the newest paper is the one an aspirant came for, so
 * the order is reversed here. Undated papers go last under one heading.
 */
export function groupPapersByYear(rows, paperNames = null) {
  const byYear = new Map();
  (rows || []).forEach((row) => {
    const key = row?.year == null ? null : Number(row.year);
    if (!byYear.has(key)) byYear.set(key, []);
    byYear.get(key).push({ ...row, label: paperRowLabel(row, paperNames) });
  });
  return Array.from(byYear.entries())
    .sort(([a], [b]) => {
      if (a === null) return 1;
      if (b === null) return -1;
      return b - a;
    })
    .map(([year, papers]) => ({
      year,
      heading: year === null ? "Undated" : String(year),
      papers: papers.sort((x, y) => x.label.localeCompare(y.label)),
    }));
}

/** A round axis maximum at or above the largest paper, so the scale fits the data. */
export function axisMax(rows) {
  const largest = (rows || []).reduce((m, r) => {
    const total = REACHABILITY_BANDS.reduce((sum, b) => sum + (Number(r?.[b]) || 0), 0);
    return Math.max(m, total);
  }, 0);
  if (largest <= 0) return 10;
  const step = largest <= 20 ? 5 : largest <= 50 ? 10 : largest <= 120 ? 20 : 50;
  return Math.ceil(largest / step) * step;
}

function PaperBar({ paper, max }) {
  const counts = REACHABILITY_BANDS.map((band) => ({
    band,
    value: Number(paper[band]) || 0,
  }));
  const summary = counts.map((c) => `${BAND_LABEL[c.band]} ${c.value}`).join(", ");
  return (
    <li
      className="grid grid-cols-1 sm:grid-cols-[minmax(0,13rem)_minmax(0,1fr)] gap-x-3 gap-y-1 items-center"
      data-testid={`reachability-row-${paper.paper_id}`}
    >
      <div className="text-xs font-medium truncate" title={paper.label}>
        {paper.label}
      </div>
      <div>
        <div
          className="flex h-4 w-full rounded bg-clay-50 overflow-hidden"
          role="img"
          aria-label={`${paper.label}: ${summary}`}
        >
          {counts.map((c) =>
            c.value > 0 ? (
              <span
                key={c.band}
                title={`${BAND_LABEL[c.band]} ${c.value}`}
                data-testid={`reachability-segment-${c.band}`}
                className="h-full border-r border-white last:border-r-0"
                style={{
                  width: `${(c.value / max) * 100}%`,
                  backgroundColor: BAND_COLOR[c.band],
                }}
              />
            ) : null
          )}
        </div>
        {/* The counts in words, so identity never rests on hue alone. */}
        <div
          className="mt-0.5 text-[11px] text-muted-foreground"
          data-testid="reachability-row-counts"
        >
          {summary}
        </div>
      </div>
    </li>
  );
}

PaperBar.propTypes = {
  paper: PropTypes.object.isRequired,
  max: PropTypes.number.isRequired,
};

function BandInfo({ band, copy }) {
  const [open, setOpen] = useState(false);
  const label = BAND_LABEL[band];
  return (
    <div className="flex items-start gap-2">
      <span
        aria-hidden="true"
        className="mt-1 h-2.5 w-2.5 rounded-full shrink-0"
        style={{ backgroundColor: BAND_COLOR[band] }}
      />
      <div className="min-w-0">
        <div className="flex items-center gap-1.5">
          <span className="text-xs font-semibold">{label}</span>
          <button
            type="button"
            aria-label={`What ${label} means`}
            aria-expanded={open}
            onClick={() => setOpen((v) => !v)}
            className="text-muted-foreground hover:text-clay-700 rounded"
            data-testid={`reachability-info-${band}`}
          >
            <Info className="h-3.5 w-3.5" />
          </button>
        </div>
        {open ? (
          <p
            className="mt-1 text-[11px] leading-relaxed text-muted-foreground"
            data-testid={`reachability-info-copy-${band}`}
          >
            {copy}
          </p>
        ) : null}
      </div>
    </div>
  );
}

BandInfo.propTypes = {
  band: PropTypes.oneOf(REACHABILITY_BANDS).isRequired,
  copy: PropTypes.string.isRequired,
};

function CardShell({ testId, subtitle, children }) {
  return (
    <div className="soft-card rounded-2xl p-5" data-testid={testId}>
      <div className="text-[11px] uppercase tracking-[0.22em] text-muted-foreground font-semibold">
        {subtitle}
      </div>
      <div className="font-heading text-lg font-semibold mt-0.5">
        Reachability trend
      </div>
      {children}
    </div>
  );
}

/**
 * The empty state names WHICH exclusion applied. "Not assessed" and "assessed
 * but uniform" are different facts about the corpus, and collapsing them into
 * "no data" hides that the second one has rows an operator might mistake for
 * results.
 */
function emptyReason(excluded) {
  const notAssessed = excluded?.not_assessed || 0;
  const uniform = excluded?.uniform || 0;
  if (uniform > 0 && notAssessed === 0) {
    return (
      "Its papers carry a single difficulty value across every question — the " +
      "bulk-import default, not a judgement — so there is nothing to plot."
    );
  }
  if (uniform > 0) {
    return (
      "Its papers have either not been read against the reachability rubric, " +
      "or carry a single bulk-imported difficulty value across every " +
      "question, so there is nothing to plot."
    );
  }
  return (
    "Its papers have not yet been read against the reachability rubric, so " +
    "there is nothing to plot."
  );
}

export default function ReachabilityTrendCard({
  examSlug = null,
  phaseId = null,
  paperNames = null,
}) {
  const [payload, setPayload] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    if (!examSlug) {
      setPayload(null);
      return undefined;
    }
    setLoading(true);
    const qs = phaseId ? `?phase_id=${encodeURIComponent(phaseId)}` : "";
    api
      .get(`/api/exam-intelligence/exams/${examSlug}/reachability${qs}`)
      .then((d) => {
        if (cancelled) return;
        setPayload(d);
        setError("");
      })
      .catch((e) => {
        if (cancelled) return;
        setPayload(null);
        setError(e?.message || "Failed to load the reachability trend.");
      })
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [examSlug, phaseId]);

  const copy = useMemo(() => reachabilityCopyFor(examSlug), [examSlug]);
  const rows = useMemo(() => {
    const papers = payload?.papers;
    return Array.isArray(papers) ? papers : [];
  }, [payload]);

  if (!examSlug) return null;

  if (loading) {
    return (
      <CardShell
        testId="reachability-trend-loading"
        subtitle="Question reachability · by paper"
      >
        <div className="mt-4 text-sm text-muted-foreground" aria-busy="true">
          Loading the reachability trend…
        </div>
      </CardShell>
    );
  }

  if (error) {
    return (
      <CardShell
        testId="reachability-trend-error"
        subtitle="Question reachability · by paper"
      >
        <p className="mt-4 text-sm text-muted-foreground" role="alert">
          {error}
        </p>
      </CardShell>
    );
  }

  // No assessed papers for this exam. The corpus almost certainly HAS rows for
  // it — bulk-defaulted to 'medium' at import, or never assessed at all — and
  // charting those would be a chart of the import default dressed as a finding.
  if (rows.length === 0) {
    return (
      <CardShell
        testId="reachability-trend-empty"
        subtitle="Question reachability · by paper"
      >
        <div className="mt-4 flex items-start gap-3">
          <BarChart3 className="h-5 w-5 text-clay-500 shrink-0" />
          <p className="text-sm text-muted-foreground">
            Difficulty assessment is pending for this exam.{" "}
            {emptyReason(payload?.excluded)} {SHARED_MEASURE_LINE}
          </p>
        </div>
      </CardShell>
    );
  }

  const years = groupPapersByYear(rows, paperNames);
  const max = axisMax(rows);
  const axisTicks = [0, max / 2, max];
  // The prose is editorial, written against a corpus of a known size. If the
  // endpoint now returns a different number of papers, say so rather than
  // letting stale sentences sit silently under fresh counts.
  const proseStale =
    copy.analysis &&
    copy.analysisPaperCount != null &&
    copy.analysisPaperCount !== rows.length;

  return (
    <div className="soft-card rounded-2xl p-5" data-testid="reachability-trend-card">
      <div className="text-[11px] uppercase tracking-[0.22em] text-muted-foreground font-semibold">
        Question reachability · {copy.seriesLabel} · {rows.length} assessed papers
      </div>
      <div className="font-heading text-lg font-semibold mt-0.5">
        Reachability trend
      </div>

      <div className="mt-4 grid lg:grid-cols-[minmax(0,1fr)_15rem] gap-4">
        <div data-testid="reachability-chart">
          <div className="space-y-4">
            {years.map((group) => (
              <section key={group.heading} data-testid={`reachability-year-${group.heading}`}>
                <h4 className="text-sm font-semibold">{group.heading}</h4>
                <ul className="mt-2 space-y-2.5">
                  {group.papers.map((paper) => (
                    <PaperBar key={paper.paper_id} paper={paper} max={max} />
                  ))}
                </ul>
              </section>
            ))}
          </div>
          <div
            className="mt-3 grid grid-cols-1 sm:grid-cols-[minmax(0,13rem)_minmax(0,1fr)] gap-x-3"
            aria-hidden="true"
            data-testid="reachability-axis"
          >
            <div className="hidden sm:block" />
            <div>
              <div className="flex justify-between border-t border-clay-200 pt-1 text-[11px] text-muted-foreground">
                {axisTicks.map((tick) => (
                  <span key={tick}>{tick}</span>
                ))}
              </div>
              <div className="text-center text-[11px] text-muted-foreground">Questions</div>
            </div>
          </div>
        </div>

        <div className="space-y-3">
          <p
            className="text-xs leading-relaxed text-muted-foreground"
            data-testid="reachability-measure-line"
          >
            {SHARED_MEASURE_LINE}
          </p>
          <div className="space-y-2.5 pt-1" data-testid="reachability-legend">
            {REACHABILITY_BANDS.map((band) => (
              <BandInfo key={band} band={band} copy={copy.bandCopy[band]} />
            ))}
          </div>
        </div>
      </div>

      {copy.analysis ? (
        <div
          className="mt-5 space-y-3 text-sm leading-relaxed text-muted-foreground"
          data-testid="reachability-analysis"
        >
          {copy.analysis.map((para) => (
            <p key={para.slice(0, 40)}>{para}</p>
          ))}
          {proseStale ? (
            <p
              className="text-[11px] text-clay-700"
              data-testid="reachability-analysis-stale"
            >
              Written against {copy.analysisPaperCount} papers; {rows.length} are
              now assessed. The figures quoted above have not been revisited.
            </p>
          ) : null}
        </div>
      ) : null}

      {copy.caveat ? (
        <p
          className="mt-4 text-xs leading-relaxed text-clay-700 bg-clay-50/70 border border-clay-100 rounded-lg px-3 py-2"
          data-testid="reachability-caveat"
        >
          {copy.caveat}
        </p>
      ) : null}

      <p
        className="mt-3 text-[11px] leading-relaxed text-muted-foreground"
        data-testid="reachability-provenance"
      >
        {PROVENANCE_LINE}
      </p>
    </div>
  );
}

ReachabilityTrendCard.propTypes = {
  /** Exam slug. Resolved server-side; counts are never held in the frontend. */
  examSlug: PropTypes.string,
  /**
   * Optional narrowing filter. Read the phase-scoping note in
   * reachabilityConfig.js first — `exam_phases` has no unique constraint and
   * UPSC's nine assessed papers span two phase ids, so passing one here splits
   * a continuous series.
   */
  phaseId: PropTypes.string,
  /**
   * `{paper_id: short name}` for the row labels — the paper's subject, taken
   * from the exam's paper list. Optional: without it a row is labelled by its
   * phase alone.
   */
  paperNames: PropTypes.objectOf(PropTypes.string),
};
