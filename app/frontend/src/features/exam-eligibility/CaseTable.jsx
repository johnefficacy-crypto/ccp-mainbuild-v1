import React from "react";
import PropTypes from "prop-types";
import { formatIsoDate } from "./ruleText";
import { attemptsText, levelLabel } from "./requirementsText";

/* The requirement for every category, shown when the aspirant's own category
 * is not on file (C2): nothing is assumed, so every case is laid out. Values
 * come straight from the requirements endpoint. */
export default function CaseTable({ cases, columns, caption }) {
  const rows = (cases || []).filter((c) => !c.pwbd);
  const pwbd = (cases || []).filter((c) => c.pwbd);
  if (!rows.length) return null;
  const cell = (c, col) => {
    if (col === "age") return c.age?.born_on_or_after ? formatIsoDate(c.age.born_on_or_after) : "—";
    if (col === "marks") {
      const paths = (c.education?.paths || []).filter((p) => p.required_pct);
      return paths.length ? paths.map((p) => `${levelLabel(p.level)} ${Number(p.required_pct)}%`).join(" or ") : "No minimum";
    }
    if (col === "attempts") return attemptsText(c.attempts);
    return "—";
  };
  const head = { age: "Born on or after", marks: "Marks needed", attempts: "Attempts" };
  return (
    <div className="overflow-x-auto" data-testid="case-table">
      <table className="w-full text-sm">
        <caption className="text-left text-[12px] text-clay-700 pb-1">{caption}</caption>
        <thead>
          <tr className="text-left text-[11px] uppercase tracking-wide text-muted-foreground">
            <th scope="col" className="py-1 pr-3 font-medium">Category</th>
            {columns.map((col) => <th scope="col" key={col} className="py-1 pr-3 font-medium">{head[col]}</th>)}
            {columns.map((col) => <th scope="col" key={`${col}-pwbd`} className="py-1 pr-3 font-medium">{head[col]} (PwBD)</th>)}
          </tr>
        </thead>
        <tbody>
          {rows.map((c) => {
            const p = pwbd.find((x) => x.category === c.category);
            return (
              <tr key={c.category} className="border-t border-border" data-testid={`case-row-${c.category}`}>
                <th scope="row" className="py-1 pr-3 font-medium text-left">{c.label}</th>
                {columns.map((col) => <td key={col} className="py-1 pr-3">{cell(c, col)}</td>)}
                {columns.map((col) => <td key={`${col}-pwbd`} className="py-1 pr-3">{p ? cell(p, col) : "—"}</td>)}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

CaseTable.propTypes = {
  cases: PropTypes.arrayOf(PropTypes.object),
  columns: PropTypes.arrayOf(PropTypes.oneOf(["age", "marks", "attempts"])).isRequired,
  caption: PropTypes.string.isRequired,
};
