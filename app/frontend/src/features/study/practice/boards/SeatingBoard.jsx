/**
 * SeatingBoard — place people in seats (IPL-8, P3).
 *
 * Mouse: drag a name onto a seat. Touch and keyboard: pick a name (Enter or
 * Space), then a seat; a filled seat picked with nothing in hand lifts its
 * name back up; Delete or Backspace on a seat empties it. When the puzzle has
 * facing, each filled seat gets a facing control. Every change is announced.
 *
 * Learner state only: the solution never reaches the client before the set
 * is checked. "Check my board" asks the server one question.
 */
import React, { useState } from "react";
import PropTypes from "prop-types";

import { seatPositions } from "./boardKinds";

const LAYOUT_LABEL = {
  linear_one_side: "Row",
  linear_two_side: "Two facing rows",
  circle: "Circle",
  square: "Square table",
};

export default function SeatingBoard({ tool, board, onChange, disabled, revealed }) {
  const [held, setHeld] = useState(null);
  const [announce, setAnnounce] = useState("");
  const seats = board.seats || {};
  const facing = board.facing || {};
  const seatOf = (e) => Object.keys(seats).find((s) => seats[s] === e);
  const unplaced = tool.entities.filter((e) => !seatOf(e));
  const solution = revealed?.solution?.seats || null;

  const put = (seat, entity) => {
    const next = { ...seats };
    const from = seatOf(entity);
    if (from) delete next[from];
    const displaced = next[seat];
    next[seat] = entity;
    if (displaced && from) next[from] = displaced;
    onChange({ ...board, seats: next });
    setAnnounce(`${entity} placed in seat ${seat}.`);
  };
  const clear = (seat) => {
    if (!seats[seat]) return;
    const next = { ...seats };
    const who = next[seat];
    delete next[seat];
    const f = { ...facing };
    delete f[who];
    onChange({ ...board, seats: next, facing: f });
    setAnnounce(`Seat ${seat} emptied.`);
  };
  const activateSeat = (seat) => {
    if (disabled) return;
    if (held) {
      put(String(seat), held);
      setHeld(null);
    } else if (seats[seat]) {
      setHeld(seats[seat]);
      setAnnounce(`${seats[seat]} picked up. Choose a seat.`);
    }
  };
  const pick = (e) => {
    if (disabled) return;
    setHeld(held === e ? null : e);
    setAnnounce(held === e ? `${e} put back.` : `${e} picked up. Choose a seat.`);
  };

  const positions = seatPositions(tool.layout, tool.seat_count);
  return (
    <div className="bd-seating" data-testid="bd-seating">
      <div className="ps-kicker">
        {LAYOUT_LABEL[tool.layout]} · {tool.seat_count} seats
        {tool.layout === "circle" || tool.layout === "square" ? " · numbered clockwise" : " · numbered left to right"}
      </div>
      <div className="bd-tray" role="group" aria-label="People to seat">
        {unplaced.length === 0 && <span className="ps-hint">Everyone is seated.</span>}
        {unplaced.map((e) => (
          <button
            key={e}
            type="button"
            className="bd-chip"
            draggable={!disabled}
            onDragStart={(ev) => ev.dataTransfer.setData("text/plain", e)}
            aria-pressed={held === e}
            disabled={disabled}
            onClick={() => pick(e)}
            data-testid={`bd-entity-${e}`}
          >
            {e}
          </button>
        ))}
      </div>
      <div className={`bd-table bd-table--${tool.layout}`} role="group" aria-label="Seats">
        {positions.map(({ seat, left, top }) => {
          const who = seats[seat];
          const truth = solution ? Object.keys(solution).find((e) => solution[e] === seat) : null;
          return (
            <div key={seat} className="bd-seat-wrap" style={{ left: `${left}%`, top: `${top}%` }}>
              <button
                type="button"
                className={`bd-seat${who ? " bd-seat--filled" : ""}`}
                aria-label={`Seat ${seat}: ${who || "empty"}`}
                data-testid={`bd-seat-${seat}`}
                disabled={disabled}
                onClick={() => activateSeat(seat)}
                onKeyDown={(ev) => {
                  if (ev.key === "Delete" || ev.key === "Backspace") {
                    ev.preventDefault();
                    if (!disabled) clear(String(seat));
                  }
                }}
                onDragOver={(ev) => !disabled && ev.preventDefault()}
                onDrop={(ev) => {
                  ev.preventDefault();
                  const e = ev.dataTransfer.getData("text/plain");
                  if (!disabled && tool.entities.includes(e)) put(String(seat), e);
                }}
              >
                <span className="bd-seat-num">{seat}</span>
                <span className="bd-seat-name">{who || "·"}</span>
              </button>
              {tool.facing && who && (
                <select
                  className="bd-facing"
                  aria-label={`${who} faces`}
                  value={facing[who] || ""}
                  disabled={disabled}
                  onChange={(ev) => onChange({ ...board, facing: { ...facing, [who]: ev.target.value } })}
                >
                  <option value="">facing?</option>
                  {tool.facing_values.map((v) => (
                    <option key={v} value={v}>
                      {v}
                    </option>
                  ))}
                </select>
              )}
              {truth && (
                <span className="bd-truth" data-testid={`bd-truth-${seat}`}>
                  {truth}
                  {revealed.solution.facing ? ` · ${revealed.solution.facing[truth]}` : ""}
                </span>
              )}
            </div>
          );
        })}
      </div>
      <p className="ps-sr-only" aria-live="polite">
        {announce}
      </p>
    </div>
  );
}

SeatingBoard.propTypes = {
  tool: PropTypes.shape({
    layout: PropTypes.string.isRequired,
    seat_count: PropTypes.number.isRequired,
    entities: PropTypes.arrayOf(PropTypes.string).isRequired,
    facing: PropTypes.bool,
    facing_values: PropTypes.arrayOf(PropTypes.string),
  }).isRequired,
  board: PropTypes.shape({ seats: PropTypes.object, facing: PropTypes.object }).isRequired,
  onChange: PropTypes.func.isRequired,
  disabled: PropTypes.bool,
  revealed: PropTypes.object,
};
