/**
 * BoardPanel — the reasoning board or tool for one question or set (IPL-8).
 *
 * Loaded lazily by the practice shell, only when a question carries a usable
 * board record. Seating and grid boards belong to a set and offer "Check my
 * board": the server answers complete-and-correct or not, nothing more. In
 * Practise, before the first board check on a set with unchecked questions,
 * one line says the check takes those questions out of progress (IPL-f).
 *
 * Boards never answer the question: it still grades on its MCQ key.
 */
import React, { useState } from "react";
import PropTypes from "prop-types";

import { BOARD_KINDS, SET_BOARDS } from "./boardKinds";
import ChainBuilder from "./ChainBuilder";
import CodeMapTable from "./CodeMapTable";
import DirectionPlot from "./DirectionPlot";
import FamilyTreeBoard from "./FamilyTreeBoard";
import GridBoard from "./GridBoard";
import SeatingBoard from "./SeatingBoard";
import SyllogismViewer from "./SyllogismViewer";
import "./boards.css";

export const BOARD_WARNING = "Checking your board means the questions in this set won’t count toward your progress.";

const TITLE = {
  [BOARD_KINDS.SEATING]: "Seating board",
  [BOARD_KINDS.GRID]: "Grid board",
  [BOARD_KINDS.SYLLOGISM]: "Possible cases",
  [BOARD_KINDS.CHAIN]: "Chain builder",
  [BOARD_KINDS.FAMILY]: "Family tree",
  [BOARD_KINDS.DIRECTION]: "Direction plot",
  [BOARD_KINDS.CODE]: "Code map",
};

export default function BoardPanel({
  tool,
  qid,
  revealed,
  disabled,
  presentationMode,
  setOpen,
  boardCheck,
  onBoardCheck,
}) {
  const [board, setBoard] = useState({});
  const isSetBoard = SET_BOARDS.has(tool.kind);
  const busy = boardCheck?.status === "checking";
  const verdict = boardCheck?.result;
  const warn = isSetBoard && presentationMode === "practise" && setOpen && verdict == null && !boardCheck?.done;

  const body = (() => {
    switch (tool.kind) {
      case BOARD_KINDS.SEATING:
        return <SeatingBoard tool={tool} board={board} onChange={setBoard} disabled={disabled} revealed={revealed} />;
      case BOARD_KINDS.GRID:
        return <GridBoard tool={tool} board={board} onChange={setBoard} disabled={disabled} revealed={revealed} />;
      case BOARD_KINDS.SYLLOGISM:
        return <SyllogismViewer tool={tool} qid={qid} disabled={disabled} revealed={revealed} />;
      case BOARD_KINDS.CHAIN:
        return <ChainBuilder tool={tool} disabled={disabled} revealed={revealed} />;
      case BOARD_KINDS.FAMILY:
        return <FamilyTreeBoard tool={tool} disabled={disabled} revealed={revealed} />;
      case BOARD_KINDS.DIRECTION:
        return <DirectionPlot tool={tool} revealed={revealed} />;
      case BOARD_KINDS.CODE:
        return <CodeMapTable tool={tool} disabled={disabled} revealed={revealed} />;
      default:
        return null;
    }
  })();
  if (!body) return null;

  return (
    <section className="bd-panel" aria-label={TITLE[tool.kind]} data-testid={`bd-panel-${qid}`}>
      <div className="ps-kicker">{TITLE[tool.kind]}</div>
      {Array.isArray(tool.clues) && (
        <ol className="bd-statements" aria-label="Clues">
          {tool.clues.map((c, i) => (
            <li key={i}>{c}</li>
          ))}
        </ol>
      )}
      {body}
      {isSetBoard && !revealed && (
        <div className="ps-checkbar">
          <button
            type="button"
            className="ps-btn"
            data-testid={`bd-check-${qid}`}
            disabled={busy || disabled}
            onClick={() => onBoardCheck(qid, board)}
          >
            {busy ? "Checking…" : "Check my board"}
          </button>
          {warn && (
            <span className="ps-hint" data-testid={`bd-warning-${qid}`}>
              {BOARD_WARNING}
            </span>
          )}
          {verdict != null && (
            <span role="status" className="ps-hint" data-testid={`bd-result-${qid}`}>
              {verdict ? "Your board is complete and correct." : "Not yet — your board is incomplete or has a mistake."}
            </span>
          )}
          {boardCheck?.error && (
            <p className="ps-note ps-note--bad" role="alert" data-testid={`bd-error-${qid}`}>
              {boardCheck.error}
            </p>
          )}
        </div>
      )}
    </section>
  );
}

BoardPanel.propTypes = {
  tool: PropTypes.shape({ kind: PropTypes.string.isRequired, clues: PropTypes.arrayOf(PropTypes.string) }).isRequired,
  qid: PropTypes.string.isRequired,
  revealed: PropTypes.object,
  disabled: PropTypes.bool,
  presentationMode: PropTypes.string,
  setOpen: PropTypes.bool,
  boardCheck: PropTypes.shape({
    status: PropTypes.string,
    result: PropTypes.bool,
    error: PropTypes.string,
    done: PropTypes.bool,
  }),
  onBoardCheck: PropTypes.func,
};
