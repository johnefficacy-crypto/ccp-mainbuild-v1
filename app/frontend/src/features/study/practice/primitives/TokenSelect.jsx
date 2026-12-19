/**
 * TokenSelect — spot the error in a sentence (IPL-5, P5).
 *
 * The sentence renders as its frozen tokens. Choosing a token (click, or the
 * arrow keys then Enter / Space) saves the option it maps to
 * (`mapTokensToOptions`); "No error" saves the leftover option when the paper
 * has one. Before a check the props carry no key. After a check the reveal's
 * `error_index` marks the wrong token (null: the sentence had no error).
 */
import React, { useRef, useState } from "react";
import PropTypes from "prop-types";

export default function TokenSelect({ tokens, map, selected, onChoose, locked, reveal, qid }) {
  const items = tokens.map((t, i) => ({ key: `t${i}`, label: t, optionId: map.tokenOptionIds[i], index: i }));
  if (map.noErrorOptionId) items.push({ key: "none", label: "No error", optionId: map.noErrorOptionId, index: null });
  const selPos = items.findIndex((it) => it.optionId === selected);
  const [focus, setFocus] = useState(selPos >= 0 ? selPos : 0);
  const refs = useRef([]);

  const revealed = reveal && Object.prototype.hasOwnProperty.call(reveal, "error_index");
  const errorIndex = revealed ? reveal.error_index : undefined;

  const move = (to) => {
    const next = (to + items.length) % items.length;
    setFocus(next);
    refs.current[next]?.focus();
  };
  const onKeyDown = (e, pos) => {
    if (e.key === "ArrowRight" || e.key === "ArrowDown") {
      e.preventDefault();
      move(pos + 1);
    } else if (e.key === "ArrowLeft" || e.key === "ArrowUp") {
      e.preventDefault();
      move(pos - 1);
    } else if (e.key === "Home") {
      e.preventDefault();
      move(0);
    } else if (e.key === "End") {
      e.preventDefault();
      move(items.length - 1);
    } else if ((e.key === "Enter" || e.key === " ") && !locked) {
      e.preventDefault();
      onChoose(items[pos].optionId);
    }
  };

  const state = (it) => {
    if (revealed) {
      const isError = it.index === null ? errorIndex == null : errorIndex === it.index;
      if (isError) return "answer";
      if (it.optionId === selected) return "wrong";
      return "";
    }
    return it.optionId === selected ? "selected" : "";
  };

  return (
    <div className="ps-tokens" data-testid={`ps-tokens-${qid}`}>
      <p className="ps-hint" id={`ps-tokens-help-${qid}`}>
        Choose the part with the error. Arrow keys move, Enter chooses.
      </p>
      <div
        role="radiogroup"
        aria-label="Sentence parts"
        aria-describedby={`ps-tokens-help-${qid}`}
        className="ps-token-row"
      >
        {items.map((it, pos) => {
          const st = state(it);
          return (
            <button
              key={it.key}
              ref={(el) => {
                refs.current[pos] = el;
              }}
              type="button"
              role="radio"
              aria-checked={it.optionId === selected}
              aria-disabled={locked || undefined}
              tabIndex={pos === focus ? 0 : -1}
              className={`ps-token${it.index === null ? " ps-token--none" : ""}${st ? ` ps-token--${st}` : ""}`}
              data-testid={it.index === null ? `ps-token-none-${qid}` : `ps-token-${qid}-${it.index}`}
              data-state={st || undefined}
              onClick={() => {
                setFocus(pos);
                if (!locked) onChoose(it.optionId);
              }}
              onKeyDown={(e) => onKeyDown(e, pos)}
            >
              {it.label}
              {st === "answer" && <span className="ps-sr-only"> (the error)</span>}
            </button>
          );
        })}
      </div>
    </div>
  );
}

TokenSelect.propTypes = {
  qid: PropTypes.string.isRequired,
  tokens: PropTypes.arrayOf(PropTypes.string).isRequired,
  map: PropTypes.shape({
    tokenOptionIds: PropTypes.arrayOf(PropTypes.string).isRequired,
    noErrorOptionId: PropTypes.string,
  }).isRequired,
  selected: PropTypes.string,
  onChoose: PropTypes.func.isRequired,
  locked: PropTypes.bool,
  reveal: PropTypes.shape({ error_index: PropTypes.number }),
};
