/**
 * TextEntry — type the answer (IPL-5, P11).
 *
 * One input, capped at the record's `max_len`. The tenant saves the text as
 * `text_answer`; the server grades it against the frozen accepted forms
 * (case, spacing and edge punctuation ignored). After a check the reveal's
 * `answer` shows beside the learner's text.
 */
import React from "react";
import PropTypes from "prop-types";

import { TEXT_ANSWER_MAX } from "./interaction";

export default function TextEntry({ qid, maxLen, value, onChange, locked, reveal, isCorrect }) {
  const cap = Math.min(maxLen, TEXT_ANSWER_MAX);
  const id = `ps-text-${qid}`;
  return (
    <div className="ps-text" data-testid={`ps-text-wrap-${qid}`}>
      <label htmlFor={id} className="ps-kicker">
        Your answer
      </label>
      <input
        id={id}
        type="text"
        className={`ps-text-input${reveal ? (isCorrect ? " ps-text-input--ok" : " ps-text-input--bad") : ""}`}
        data-testid={id}
        value={value || ""}
        maxLength={cap}
        autoComplete="off"
        autoCapitalize="off"
        spellCheck={false}
        readOnly={!!locked}
        aria-describedby={`${id}-hint`}
        onChange={(e) => !locked && onChange(e.target.value)}
      />
      <span className="ps-hint" id={`${id}-hint`}>
        {reveal ? "" : `Up to ${cap} characters. Case and spacing don’t matter.`}
      </span>
      {reveal && typeof reveal.answer === "string" && (
        <p className="ps-text-reveal" data-testid={`ps-text-reveal-${qid}`}>
          <span className="ps-kicker">Accepted answer</span> {reveal.answer}
        </p>
      )}
    </div>
  );
}

TextEntry.propTypes = {
  qid: PropTypes.string.isRequired,
  maxLen: PropTypes.number.isRequired,
  value: PropTypes.string,
  onChange: PropTypes.func.isRequired,
  locked: PropTypes.bool,
  reveal: PropTypes.shape({ answer: PropTypes.string }),
  isCorrect: PropTypes.bool,
};
