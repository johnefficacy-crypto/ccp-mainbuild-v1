import React from "react";
import PropTypes from "prop-types";

// Compact learner-facing overview for the PYQ Explorer: three tiles and the
// by-year / by-phase bars. Driven entirely by
// GET /api/exam-intelligence/exams/{slug}/pyq-summary. Uses lightweight CSS
// bars (no chart runtime) so it renders cheaply and legibly.

function Bar({ label, value, max, tone = "sage" }) {
  const pct = max > 0 ? Math.round((value / max) * 100) : 0;
  const bg = tone === "clay" ? "bg-clay-400" : tone === "dusk" ? "bg-dusk-400" : "bg-sage-500";
  return (
    <div className="flex items-center gap-2">
      <div className="w-28 shrink-0 text-xs text-muted-foreground truncate" title={label}>
        {label}
      </div>
      <div className="flex-1 h-3 rounded bg-clay-100 overflow-hidden">
        <div className={`h-full ${bg}`} style={{ width: `${pct}%` }} />
      </div>
      <div className="w-10 shrink-0 text-right font-mono text-xs font-medium tabular-nums">{value}</div>
    </div>
  );
}

Bar.propTypes = {
  label: PropTypes.string.isRequired,
  value: PropTypes.number.isRequired,
  max: PropTypes.number.isRequired,
  tone: PropTypes.string,
};

// A chart that covers only part of the corpus says so once, quietly, at the
// bottom — and says nothing about what is missing or why.
export function basisNote(counted, total) {
  if (!Number.isFinite(counted) || !Number.isFinite(total)) return null;
  if (counted <= 0 || counted >= total) return null;
  return `Based on ${counted.toLocaleString("en-IN")} of ${total.toLocaleString("en-IN")} questions.`;
}

function Block({ title, rows, tone, testId, total }) {
  if (!rows || rows.length === 0) return null;
  const max = rows.reduce((m, r) => Math.max(m, r.value), 0);
  const note = basisNote(rows.reduce((s, r) => s + r.value, 0), total);
  return (
    <div className="soft-card rounded-2xl p-4" data-testid={testId}>
      <div className="text-[11px] uppercase tracking-[0.18em] text-muted-foreground font-semibold">{title}</div>
      <div className="mt-3 space-y-1.5">
        {rows.map((r) => (
          <Bar key={r.key} label={r.label} value={r.value} max={max} tone={tone} />
        ))}
      </div>
      {note ? (
        <div className="mt-3 text-[11px] text-muted-foreground" data-testid={`${testId}-basis`}>
          {note}
        </div>
      ) : null}
    </div>
  );
}

Block.propTypes = {
  title: PropTypes.string.isRequired,
  rows: PropTypes.arrayOf(
    PropTypes.shape({ key: PropTypes.string.isRequired, label: PropTypes.string.isRequired, value: PropTypes.number.isRequired })
  ),
  tone: PropTypes.string,
  testId: PropTypes.string.isRequired,
  total: PropTypes.number,
};

function Tile({ label, value, detail, testId }) {
  return (
    <div className="rounded-xl bg-clay-50/70 border border-clay-100 p-3" data-testid={testId}>
      <div className="text-[10px] uppercase tracking-wider text-clay-700">{label}</div>
      <div className="font-heading text-2xl font-semibold mt-1">{value}</div>
      {detail ? <div className="font-mono text-[11px] text-muted-foreground mt-0.5">{detail}</div> : null}
    </div>
  );
}

Tile.propTypes = {
  label: PropTypes.string.isRequired,
  value: PropTypes.string.isRequired,
  detail: PropTypes.string,
  testId: PropTypes.string.isRequired,
};

export default function PyqSummaryCharts({ summary }) {
  if (!summary) return null;
  const total = summary.totals?.questions || 0;
  const years = (summary.years_available || []).filter((y) => y != null);
  const subjects = (summary.by_subject || []).filter((r) => r.subject_id && r.subject_name);

  const byYear = (summary.by_year || [])
    .filter((r) => r.year != null)
    .map((r) => ({ key: String(r.year), label: String(r.year), value: r.questions }));
  const byPhase = (summary.by_phase || [])
    .filter((r) => r.phase_key && r.phase_name)
    .map((r) => ({ key: r.phase_key, label: r.phase_name, value: r.questions }));

  const yearSpan =
    years.length === 0 ? null : years.length === 1 ? String(years[0]) : `${years[0]}–${years[years.length - 1]}`;

  return (
    <div className="space-y-4" data-testid="pyq-summary-charts">
      <div className="grid grid-cols-3 gap-3">
        <Tile label="PYQs" value={total.toLocaleString("en-IN")} testId="summary-tile-pyqs" />
        <Tile
          label="Years covered"
          value={years.length.toLocaleString("en-IN")}
          detail={yearSpan}
          testId="summary-tile-years"
        />
        <Tile label="Subjects" value={subjects.length.toLocaleString("en-IN")} testId="summary-tile-subjects" />
      </div>

      <div className="grid md:grid-cols-2 gap-3">
        <Block title="By year" rows={byYear} tone="sage" testId="summary-by-year" total={total} />
        <Block title="By phase" rows={byPhase} tone="dusk" testId="summary-by-phase" total={total} />
      </div>
    </div>
  );
}

PyqSummaryCharts.propTypes = {
  summary: PropTypes.shape({
    totals: PropTypes.shape({ questions: PropTypes.number }),
    years_available: PropTypes.arrayOf(PropTypes.number),
    by_year: PropTypes.array,
    by_phase: PropTypes.array,
    by_subject: PropTypes.array,
  }),
};
