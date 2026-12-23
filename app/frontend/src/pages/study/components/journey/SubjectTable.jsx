import React from "react";
import PropTypes from "prop-types";
import { Link } from "react-router-dom";
import { arrangeSubjectHref, daysAgo, pct, roadmapSubjectHref } from "../../../../features/journey/journeyLinks";

function Meter({ label, value, tone }) {
  const width = Math.max(0, Math.min(100, Number(value) || 0));
  return (
    <div className="min-w-[96px]">
      <div className="flex justify-between text-xs text-slate-700">
        <span>{label}</span>
        <span className="font-semibold">{pct(value)}</span>
      </div>
      <div className="mt-0.5 h-1.5 rounded-full bg-slate-200" role="progressbar" aria-label={label} aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(width)}>
        <div className={`h-1.5 rounded-full ${tone}`} style={{ width: `${width}%` }} />
      </div>
    </div>
  );
}
Meter.propTypes = { label: PropTypes.string, value: PropTypes.number, tone: PropTypes.string };

function Neglected({ row }) {
  return row.neglected ? (
    <span
      className="ml-2 rounded-full border border-amber-400 bg-amber-50 px-2 py-0.5 text-[11px] font-semibold text-amber-900"
      data-testid={`journey-neglected-${row.group_key}`}
    >
      Neglected
    </span>
  ) : null;
}
Neglected.propTypes = { row: PropTypes.object.isRequired };

function Links({ row }) {
  const arrange = arrangeSubjectHref(row.subject_id);
  return (
    <span className="flex flex-wrap gap-x-3 gap-y-1 text-xs font-semibold">
      <Link className="underline" to={roadmapSubjectHref(row.group_key)} data-testid={`journey-roadmap-link-${row.group_key}`}>
        Roadmap
      </Link>
      {arrange ? (
        <Link className="underline" to={arrange} data-testid={`journey-arrange-link-${row.group_key}`}>
          Arrange
        </Link>
      ) : null}
    </span>
  );
}
Links.propTypes = { row: PropTypes.object.isRequired };

// Questions 3 and 4: how many times have I revised, and what have I neglected?
// Cards under 640px, a table from there up.
export default function SubjectTable({ subjects }) {
  if (!subjects?.available) {
    return (
      <p className="text-sm text-slate-600" data-testid="journey-subjects-unavailable">
        {subjects?.reason === "syllabus_coming_soon"
          ? "Subjects appear once this exam's syllabus is ready."
          : "Your subjects aren't available right now."}
      </p>
    );
  }
  const rows = subjects.items || [];
  if (!rows.length) return <p className="text-sm text-slate-600">No subjects in this syllabus yet.</p>;
  return (
    <div data-testid="journey-subjects">
      <ul className="space-y-3 sm:hidden" data-testid="journey-subject-cards">
        {rows.map((row) => (
          <li key={row.group_key} className="rounded-xl border border-slate-200 bg-white p-3">
            <p className="text-sm font-semibold text-slate-900">
              {row.name}
              <Neglected row={row} />
            </p>
            <div className="mt-2 grid grid-cols-2 gap-3">
              <Meter label="Covered" value={row.pct_covered} tone="bg-emerald-600" />
              <Meter label="Mastered" value={row.pct_mastered} tone="bg-indigo-600" />
            </div>
            <p className="mt-2 text-xs text-slate-700">
              {row.round_label} · {row.weak_count} weak · {daysAgo(row.days_since_touched)}
            </p>
            <div className="mt-2">
              <Links row={row} />
            </div>
          </li>
        ))}
      </ul>
      <table className="hidden w-full text-left text-sm sm:table" data-testid="journey-subject-table">
        <thead className="text-xs text-slate-600">
          <tr>
            <th scope="col" className="py-2 pr-3 font-medium">Subject</th>
            <th scope="col" className="py-2 pr-3 font-medium">Covered</th>
            <th scope="col" className="py-2 pr-3 font-medium">Mastered</th>
            <th scope="col" className="py-2 pr-3 font-medium">Revision</th>
            <th scope="col" className="py-2 pr-3 font-medium">Weak</th>
            <th scope="col" className="py-2 pr-3 font-medium">Last touched</th>
            <th scope="col" className="py-2 font-medium">Open</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.group_key} className="border-t border-slate-200" data-testid={`journey-subject-${row.group_key}`}>
              <th scope="row" className="py-2 pr-3 font-semibold text-slate-900">
                {row.name}
                <Neglected row={row} />
              </th>
              <td className="py-2 pr-3"><Meter label="Covered" value={row.pct_covered} tone="bg-emerald-600" /></td>
              <td className="py-2 pr-3"><Meter label="Mastered" value={row.pct_mastered} tone="bg-indigo-600" /></td>
              <td className="py-2 pr-3">{row.round_label}</td>
              <td className="py-2 pr-3">{row.weak_count}</td>
              <td className="py-2 pr-3">{daysAgo(row.days_since_touched)}</td>
              <td className="py-2"><Links row={row} /></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

SubjectTable.propTypes = { subjects: PropTypes.object };
