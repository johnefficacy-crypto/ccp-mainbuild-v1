/**
 * DirectionPlot — step through the moves on a grid (IPL-8, P17).
 *
 * Step / Back / Reset buttons walk the public moves one at a time; the path
 * so far draws on a square grid with north up. After a check the reviewed
 * final point, distance and direction show.
 */
import React, { useMemo, useState } from "react";
import PropTypes from "prop-types";

import { DIRECTION_WORDS, plotMoves } from "./boardKinds";

const SIZE = 200;

function moveText(m) {
  if (m.text) return m.text;
  if (m.dir) return `${DIRECTION_WORDS[m.dir]} ${m.distance}`;
  return m.turn === "none" ? `Ahead ${m.distance}` : `Turn ${m.turn}, ${m.distance}`;
}

export default function DirectionPlot({ tool, revealed }) {
  const pts = useMemo(() => plotMoves(tool.start_facing, tool.moves), [tool.start_facing, tool.moves]);
  const [step, setStep] = useState(0);
  const span = Math.max(1, ...pts.map((p) => Math.max(Math.abs(p.x), Math.abs(p.y))));
  const scale = (SIZE / 2 - 16) / span;
  const sx = (x) => SIZE / 2 + x * scale;
  const sy = (y) => SIZE / 2 - y * scale;
  const shown = pts.slice(0, step + 1);
  const here = shown[shown.length - 1];
  const answer = revealed?.answer;

  return (
    <div className="bd-direction" data-testid="bd-direction">
      <ol className="bd-statements">
        {tool.moves.map((m, i) => (
          <li key={i} className={i < step ? "bd-done" : undefined} aria-current={i === step - 1 ? "step" : undefined}>
            {moveText(m)}
          </li>
        ))}
      </ol>
      <svg viewBox={`0 0 ${SIZE} ${SIZE}`} className="bd-plot" role="img" aria-label={`Path after ${step} of ${tool.moves.length} moves`}>
        {[...Array(9)].map((_, i) => (
          <g key={i}>
            <line x1={(i * SIZE) / 8} y1="0" x2={(i * SIZE) / 8} y2={SIZE} className="bd-plot-grid" />
            <line x1="0" y1={(i * SIZE) / 8} x2={SIZE} y2={(i * SIZE) / 8} className="bd-plot-grid" />
          </g>
        ))}
        <text x={SIZE / 2} y="10" textAnchor="middle" className="bd-plot-n">
          N
        </text>
        <polyline points={shown.map((p) => `${sx(p.x)},${sy(p.y)}`).join(" ")} className="bd-plot-path" />
        <circle cx={sx(0)} cy={sy(0)} r="3" className="bd-plot-start" />
        <circle cx={sx(here.x)} cy={sy(here.y)} r="4" className="bd-plot-here" />
      </svg>
      <div className="bd-row">
        <button type="button" className="ps-btn" disabled={step === 0} onClick={() => setStep((s) => s - 1)}>
          Back
        </button>
        <button
          type="button"
          className="ps-btn"
          disabled={step >= tool.moves.length}
          onClick={() => setStep((s) => s + 1)}
          data-testid="bd-step"
        >
          Step
        </button>
        <button type="button" className="ps-btn" disabled={step === 0} onClick={() => setStep(0)}>
          Reset
        </button>
        <span className="ps-hint" aria-live="polite" data-testid="bd-step-count">
          Move {step} of {tool.moves.length}
        </span>
      </div>
      {answer && (
        <p className="bd-reveal" data-testid="bd-direction-reveal">
          <span className="ps-kicker">Final point</span> {answer.distance} from the start
          {answer.direction ? `, ${DIRECTION_WORDS[answer.direction]}` : ""}
        </p>
      )}
    </div>
  );
}

DirectionPlot.propTypes = {
  tool: PropTypes.shape({
    start_facing: PropTypes.string,
    moves: PropTypes.arrayOf(PropTypes.object).isRequired,
  }).isRequired,
  revealed: PropTypes.object,
};
