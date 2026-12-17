/**
 * ChainBuilder — build one inequality chain from the statements (IPL-8, P15).
 *
 * The statements and the terms are chips; the learner builds the chain term,
 * sign, term… with buttons (keyboard and touch alike), and can undo or clear.
 * After a check the reviewed chain and verdicts show beside it.
 */
import React, { useMemo, useState } from "react";
import PropTypes from "prop-types";

const SIGN = { ">": ">", ">=": "≥", "=": "=", "<": "<", "<=": "≤" };
const OPS = [">", ">=", "=", "<=", "<"];
const VERDICT_WORD = { follows: "Follows", does_not_follow: "Doesn’t follow" };

const rel = (p) => `${p.a} ${SIGN[p.op]} ${p.b}`;

export default function ChainBuilder({ tool, disabled, revealed }) {
  const terms = useMemo(() => {
    const out = [];
    tool.statements.forEach((p) => [p.a, p.b].forEach((t) => !out.includes(t) && out.push(t)));
    return out;
  }, [tool.statements]);
  const [chain, setChain] = useState([]);
  const wantTerm = chain.length % 2 === 0;
  const add = (tok) => setChain((c) => [...c, tok]);

  return (
    <div className="bd-chain" data-testid="bd-chain">
      <ul className="bd-chip-row" aria-label="Statements">
        {tool.statements.map((p, i) => (
          <li key={i} className="bd-chip bd-chip--static">
            {rel(p)}
          </li>
        ))}
      </ul>
      <div className="bd-chain-line" aria-live="polite" data-testid="bd-chain-line">
        <span className="ps-kicker">Your chain</span> {chain.length ? chain.map((t) => SIGN[t] || t).join(" ") : "—"}
      </div>
      <div className="bd-chip-row" role="group" aria-label={wantTerm ? "Add a term" : "Add a sign"}>
        {wantTerm
          ? terms.map((t) => (
              <button key={t} type="button" className="bd-chip" disabled={disabled} onClick={() => add(t)}>
                {t}
              </button>
            ))
          : OPS.map((o) => (
              <button
                key={o}
                type="button"
                className="bd-chip"
                aria-label={`sign ${SIGN[o]}`}
                disabled={disabled}
                onClick={() => add(o)}
              >
                {SIGN[o]}
              </button>
            ))}
        <button type="button" className="ps-btn" disabled={disabled || !chain.length} onClick={() => setChain((c) => c.slice(0, -1))}>
          Undo
        </button>
        <button type="button" className="ps-btn" disabled={disabled || !chain.length} onClick={() => setChain([])}>
          Clear
        </button>
      </div>
      {tool.conclusions.length > 0 && (
        <ol className="bd-statements" aria-label="Conclusions">
          {tool.conclusions.map((p, i) => (
            <li key={i}>
              {rel(p)}
              {Array.isArray(revealed?.verdicts) && (
                <span className="bd-verdict" data-testid={`bd-chain-verdict-${i}`}>
                  {" "}
                  — {VERDICT_WORD[revealed.verdicts[i]] || revealed.verdicts[i]}
                </span>
              )}
            </li>
          ))}
        </ol>
      )}
      {Array.isArray(revealed?.chain) && (
        <p className="bd-reveal" data-testid="bd-chain-reveal">
          <span className="ps-kicker">Chain</span> {revealed.chain.map((t) => SIGN[t] || t).join(" ")}
        </p>
      )}
    </div>
  );
}

ChainBuilder.propTypes = {
  tool: PropTypes.shape({
    statements: PropTypes.arrayOf(PropTypes.object).isRequired,
    conclusions: PropTypes.arrayOf(PropTypes.object).isRequired,
  }).isRequired,
  disabled: PropTypes.bool,
  revealed: PropTypes.object,
};
