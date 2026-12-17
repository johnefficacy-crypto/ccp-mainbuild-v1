/**
 * CodeMapTable — word ↔ code pairs and the learner's inferred map (IPL-8, P18).
 *
 * The given pairs show in a table; below, one text field per word (or
 * letter) seen in the pairs for the learner's inferred code. After a check
 * the reviewed map shows beside each entry.
 */
import React, { useMemo, useState } from "react";
import PropTypes from "prop-types";

import { codeTokens } from "./boardKinds";

export default function CodeMapTable({ tool, disabled, revealed }) {
  const tokens = useMemo(() => codeTokens(tool.unit, tool.pairs), [tool.unit, tool.pairs]);
  const [guess, setGuess] = useState({});
  const map = revealed?.map
    ? Object.fromEntries(Object.entries(revealed.map).map(([k, v]) => [k.toLowerCase(), v]))
    : null;
  const unitWord = tool.unit === "word" ? "Word" : "Letter";

  return (
    <div className="bd-code" data-testid="bd-code">
      <table className="bd-grid-table">
        <caption className="ps-kicker">Given</caption>
        <thead>
          <tr>
            <th scope="col">Plain</th>
            <th scope="col">Code</th>
          </tr>
        </thead>
        <tbody>
          {tool.pairs.map((p, i) => (
            <tr key={i}>
              <td>{p.plain}</td>
              <td>{p.code}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <table className="bd-grid-table">
        <caption className="ps-kicker">Your map</caption>
        <thead>
          <tr>
            <th scope="col">{unitWord}</th>
            <th scope="col">Code</th>
            {map && <th scope="col">Answer</th>}
          </tr>
        </thead>
        <tbody>
          {tokens.map((t) => (
            <tr key={t}>
              <th scope="row">{t}</th>
              <td>
                <input
                  type="text"
                  className="bd-input"
                  aria-label={`Code for ${t}`}
                  value={guess[t] || ""}
                  maxLength={tool.unit === "letter" ? 1 : 20}
                  disabled={disabled}
                  onChange={(e) => setGuess((g) => ({ ...g, [t]: e.target.value }))}
                />
              </td>
              {map && <td data-testid={`bd-code-reveal-${t}`}>{map[t] ?? "—"}</td>}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

CodeMapTable.propTypes = {
  tool: PropTypes.shape({
    unit: PropTypes.string.isRequired,
    pairs: PropTypes.arrayOf(PropTypes.object).isRequired,
  }).isRequired,
  disabled: PropTypes.bool,
  revealed: PropTypes.object,
};
