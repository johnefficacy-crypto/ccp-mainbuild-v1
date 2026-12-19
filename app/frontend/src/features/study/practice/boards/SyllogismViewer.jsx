/**
 * SyllogismViewer — possible cases and conclusion marking (IPL-8, P4/P13).
 *
 * The cases are computed here from the public statements (they reveal
 * nothing beyond them): every Venn world in which the statements hold with
 * each term non-empty. "All cases" shades the regions that must be empty and
 * marks those that must hold someone; the case tabs show sample worlds. The
 * learner marks each conclusion; after a check the reviewed verdicts show.
 */
import React, { useMemo, useState } from "react";
import PropTypes from "prop-types";

import { sampleCases, syllogismCases } from "./boardKinds";

const Q_WORD = { all: "All", some: "Some", no: "No", some_not: "Some" };
export function sentence(p) {
  return p.q === "some_not" ? `Some ${p.a} are not ${p.b}.` : `${Q_WORD[p.q]} ${p.a} ${p.q === "no" ? "is" : "are"} ${p.b}.`;
}
const VERDICT_WORD = { follows: "Follows", does_not_follow: "Doesn’t follow", possible: "Possible" };

// Three-circle layout; with two terms the third circle is not drawn.
const CIRCLES = [
  { cx: 80, cy: 75 },
  { cx: 140, cy: 75 },
  { cx: 110, cy: 125 },
];
// A representative point inside each region of a 2- or 3-term diagram.
const REGION_POINT = {
  2: { 1: [55, 75], 2: [165, 75], 3: [110, 75] },
  3: { 1: [60, 60], 2: [160, 60], 3: [110, 55], 4: [110, 150], 5: [80, 115], 6: [140, 115], 7: [110, 95] },
};

function regionWord(terms, r) {
  const ins = terms.filter((_, i) => (r >> i) & 1);
  const outs = terms.filter((_, i) => !((r >> i) & 1));
  return `${ins.join(" and ")} only${outs.length ? ` (not ${outs.join(", ")})` : ""}`;
}

function Diagram({ terms, state, label }) {
  if (terms.length > 3) {
    return (
      <ul className="bd-regions" aria-label={label}>
        {Object.entries(state).map(([r, s]) => (
          <li key={r}>
            {regionWord(terms, Number(r))}: {s === "empty" ? "empty" : s === "occupied" ? "has members" : "may have members"}
          </li>
        ))}
      </ul>
    );
  }
  const pts = REGION_POINT[terms.length] || {};
  return (
    <svg viewBox="0 0 220 190" className="bd-venn" role="img" aria-label={label}>
      {terms.map((t, i) => (
        <g key={t}>
          <circle cx={CIRCLES[i].cx} cy={CIRCLES[i].cy} r="50" className="bd-venn-circle" />
          <text x={CIRCLES[i].cx + (i === 0 ? -45 : i === 1 ? 45 : 0)} y={i === 2 ? 185 : 18} textAnchor="middle">
            {t}
          </text>
        </g>
      ))}
      {Object.entries(pts).map(([r, [x, y]]) => {
        const s = state[r];
        if (!s) return null;
        return (
          <text key={r} x={x} y={y} textAnchor="middle" className={`bd-venn-mark bd-venn-mark--${s}`}>
            {s === "empty" ? "∅" : s === "occupied" ? "●" : "?"}
          </text>
        );
      })}
    </svg>
  );
}

Diagram.propTypes = {
  terms: PropTypes.arrayOf(PropTypes.string).isRequired,
  state: PropTypes.object.isRequired,
  label: PropTypes.string.isRequired,
};

export default function SyllogismViewer({ tool, qid, disabled, revealed }) {
  const cases = useMemo(() => syllogismCases(tool.statements), [tool.statements]);
  const samples = useMemo(() => sampleCases(cases.worlds), [cases.worlds]);
  const [tab, setTab] = useState("all");
  const [marks, setMarks] = useState({});
  const verdicts = Array.isArray(revealed?.verdicts) ? revealed.verdicts : null;

  const allState = Object.fromEntries(cases.regions.map((g) => [g.region, g.state]));
  const worldState = (w) =>
    Object.fromEntries(cases.regions.map((g) => [g.region, (w >> g.region) & 1 ? "occupied" : "empty"]));

  return (
    <div className="bd-syllogism" data-testid="bd-syllogism">
      <ol className="bd-statements">
        {tool.statements.map((p, i) => (
          <li key={i}>{sentence(p)}</li>
        ))}
      </ol>
      {cases.worlds.length > 0 && (
        <>
          <div className="bd-tabs" role="tablist" aria-label="Possible cases">
            <button
              type="button"
              role="tab"
              aria-selected={tab === "all"}
              className="ps-btn"
              onClick={() => setTab("all")}
            >
              All cases
            </button>
            {samples.map((w, i) => (
              <button
                key={w}
                type="button"
                role="tab"
                aria-selected={tab === w}
                className="ps-btn"
                data-testid={`bd-case-${i + 1}`}
                onClick={() => setTab(w)}
              >
                Case {i + 1}
              </button>
            ))}
          </div>
          <div role="tabpanel">
            {tab === "all" ? (
              <Diagram terms={cases.terms} state={allState} label="What every case shares" />
            ) : (
              <Diagram terms={cases.terms} state={worldState(tab)} label="One possible case" />
            )}
            <p className="ps-hint">∅ empty · ● has members{tab === "all" ? " · ? differs between cases" : ""}</p>
          </div>
        </>
      )}
      <fieldset className="bd-conclusions">
        <legend className="ps-kicker">Conclusions</legend>
        {tool.conclusions.map((p, i) => (
          <div key={i} className="bd-conclusion" role="radiogroup" aria-label={`Conclusion ${i + 1}: ${sentence(p)}`}>
            <span>
              {i + 1}. {sentence(p)}
            </span>
            {(tool.verdict_values || ["follows", "does_not_follow", "possible"]).map((v) => (
              <label key={v} className="bd-radio">
                <input
                  type="radio"
                  name={`bd-syl-${qid}-${i}`}
                  value={v}
                  checked={marks[i] === v}
                  disabled={disabled}
                  onChange={() => setMarks((m) => ({ ...m, [i]: v }))}
                />
                {VERDICT_WORD[v] || v}
              </label>
            ))}
            {verdicts && (
              <span
                className={`bd-verdict${marks[i] && marks[i] !== verdicts[i] ? " bd-verdict--off" : ""}`}
                data-testid={`bd-syl-verdict-${i}`}
              >
                {VERDICT_WORD[verdicts[i]] || verdicts[i]}
              </span>
            )}
          </div>
        ))}
      </fieldset>
    </div>
  );
}

SyllogismViewer.propTypes = {
  tool: PropTypes.shape({
    statements: PropTypes.arrayOf(PropTypes.object).isRequired,
    conclusions: PropTypes.arrayOf(PropTypes.object).isRequired,
    verdict_values: PropTypes.arrayOf(PropTypes.string),
  }).isRequired,
  qid: PropTypes.string.isRequired,
  disabled: PropTypes.bool,
  revealed: PropTypes.object,
};
