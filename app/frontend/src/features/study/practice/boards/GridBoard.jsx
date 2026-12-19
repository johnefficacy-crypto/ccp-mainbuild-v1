/**
 * GridBoard — persons × attribute values (IPL-8, P10).
 *
 * Each cell is a button that cycles blank → ✓ → ✗ → blank. Arrow keys move
 * between cells of one attribute's table. Learner state only; "Check my
 * board" asks the server whether every ✓ is right and nothing is missing.
 */
import React, { useRef } from "react";
import PropTypes from "prop-types";

const NEXT = { undefined: "yes", yes: "no", no: undefined };
const MARK = { yes: "✓", no: "✗" };
const WORD = { yes: "yes", no: "no" };

export default function GridBoard({ tool, board, onChange, disabled, revealed }) {
  const cells = useRef({});
  const solution = revealed?.solution || null;

  const cycle = (row, attr, value) => {
    const cur = board?.[row]?.[attr]?.[value];
    const nextMark = NEXT[cur];
    const rowCells = { ...(board[row] || {}) };
    const attrCells = { ...(rowCells[attr] || {}) };
    if (nextMark) attrCells[value] = nextMark;
    else delete attrCells[value];
    rowCells[attr] = attrCells;
    onChange({ ...board, [row]: rowCells });
  };

  const move = (ev, a, r, v) => {
    const delta = { ArrowUp: [-1, 0], ArrowDown: [1, 0], ArrowLeft: [0, -1], ArrowRight: [0, 1] }[ev.key];
    if (!delta) return;
    ev.preventDefault();
    const attr = tool.attributes[a];
    const nr = Math.min(Math.max(r + delta[0], 0), tool.rows.length - 1);
    const nv = Math.min(Math.max(v + delta[1], 0), attr.values.length - 1);
    cells.current[`${a}-${nr}-${nv}`]?.focus();
  };

  return (
    <div className="bd-grid" data-testid="bd-grid">
      {tool.attributes.map((attr, a) => (
        <table key={attr.name} className="bd-grid-table">
          <caption className="ps-kicker">{attr.name}</caption>
          <thead>
            <tr>
              <th scope="col">
                <span className="ps-sr-only">Person</span>
              </th>
              {attr.values.map((v) => (
                <th key={v} scope="col">
                  {v}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {tool.rows.map((row, r) => (
              <tr key={row}>
                <th scope="row">{row}</th>
                {attr.values.map((v, vi) => {
                  const mark = board?.[row]?.[attr.name]?.[v];
                  const truth = solution && solution[row]?.[attr.name] === v;
                  return (
                    <td key={v} className={truth ? "bd-cell--truth" : undefined}>
                      <button
                        type="button"
                        ref={(el) => {
                          cells.current[`${a}-${r}-${vi}`] = el;
                        }}
                        className={`bd-cell${mark ? ` bd-cell--${mark}` : ""}`}
                        aria-label={`${row}, ${attr.name} ${v}: ${WORD[mark] || "blank"}`}
                        data-testid={`bd-cell-${row}-${attr.name}-${v}`}
                        disabled={disabled}
                        onClick={() => cycle(row, attr.name, v)}
                        onKeyDown={(ev) => move(ev, a, r, vi)}
                      >
                        {MARK[mark] || ""}
                      </button>
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      ))}
    </div>
  );
}

GridBoard.propTypes = {
  tool: PropTypes.shape({
    rows: PropTypes.arrayOf(PropTypes.string).isRequired,
    attributes: PropTypes.arrayOf(
      PropTypes.shape({ name: PropTypes.string, values: PropTypes.arrayOf(PropTypes.string) }),
    ).isRequired,
  }).isRequired,
  board: PropTypes.object.isRequired,
  onChange: PropTypes.func.isRequired,
  disabled: PropTypes.bool,
  revealed: PropTypes.object,
};
