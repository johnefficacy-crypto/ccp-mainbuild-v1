/**
 * EliminationPanel — rule options out, with a reason (IPL-5, P12).
 *
 * Each option has a "Rule out" control that opens a reason picker from the
 * record's vocabulary. A ruled-out option greys out but stays selectable; the
 * learner still chooses one option, saved as `selected_option_id`. Each
 * rule-out is telemetry only (`onRuleOut` → an `elimination_reason` event);
 * nothing here is scored. After a check, each wrong option shows the reviewed
 * reason (`reveal.reasons`) next to the learner's.
 */
import React, { useState } from "react";
import PropTypes from "prop-types";

import MathRenderer from "../../../../pages/study/mocks/components/questions/shared/MathRenderer";
import { formatOptionLabel } from "../../../../pages/study/mocks/optionLabels";
import { orderedOptions, reasonLabel } from "./interaction";

export default function EliminationPanel({
  qid,
  options,
  vocabulary,
  selected,
  onChoose,
  ruledOut,
  onRuleOut,
  onRestore,
  locked,
  reveal,
  correctOptionId,
}) {
  const [picking, setPicking] = useState(null); // option id whose picker is open
  const ordered = orderedOptions(options);
  const reasons = (reveal && reveal.reasons) || null;

  return (
    <div className="ps-elim" data-testid={`ps-elim-${qid}`}>
      <p className="ps-hint">Rule out what you can, then choose. Ruled-out options stay selectable.</p>
      {ordered.map((o, pos) => {
        const out = ruledOut[o.id];
        const label = formatOptionLabel(o, pos);
        let st = "";
        if (reveal) {
          if (o.id === correctOptionId) st = "answer";
          else if (o.id === selected) st = "wrong";
        } else if (o.id === selected) st = "selected";
        const reviewed = reasons ? reasons[o.id] : null;
        return (
          <div
            key={o.id}
            className={`ps-elim-row${out ? " ps-elim-row--out" : ""}${st ? ` ps-elim-row--${st}` : ""}`}
            data-testid={`ps-elim-row-${qid}-${pos}`}
          >
            <button
              type="button"
              className="ps-elim-opt"
              aria-pressed={o.id === selected}
              disabled={!!locked}
              data-testid={`ps-elim-opt-${qid}-${pos}`}
              onClick={() => onChoose(o.id)}
            >
              <span className="ps-elim-key">{label}</span>
              <MathRenderer text={o.option_text || ""} inline />
              {out && <span className="ps-sr-only"> (ruled out)</span>}
            </button>
            {!locked && !out && picking !== o.id && (
              <button
                type="button"
                className="ps-btn ps-btn--sm"
                data-testid={`ps-elim-ruleout-${qid}-${pos}`}
                aria-label={`Rule out option ${label}`}
                onClick={() => setPicking(o.id)}
              >
                Rule out
              </button>
            )}
            {!locked && picking === o.id && (
              <select
                className="ps-elim-pick"
                autoFocus
                aria-label={`Why rule out option ${label}?`}
                data-testid={`ps-elim-reason-${qid}-${pos}`}
                defaultValue=""
                onKeyDown={(e) => e.key === "Escape" && setPicking(null)}
                onChange={(e) => {
                  if (!e.target.value) return;
                  onRuleOut(o.id, e.target.value);
                  setPicking(null);
                }}
                onBlur={() => setPicking(null)}
              >
                <option value="">Why?</option>
                {vocabulary.map((code) => (
                  <option key={code} value={code}>
                    {reasonLabel(code)}
                  </option>
                ))}
              </select>
            )}
            {out && (
              <span className="ps-elim-mine" data-testid={`ps-elim-mine-${qid}-${pos}`}>
                {reasonLabel(out)}
                {!locked && (
                  <button
                    type="button"
                    className="ps-link"
                    aria-label={`Bring back option ${label}`}
                    onClick={() => onRestore(o.id)}
                  >
                    Undo
                  </button>
                )}
              </span>
            )}
            {reviewed && (
              <span
                className={`ps-elim-reviewed${out === reviewed ? " ps-elim-reviewed--match" : ""}`}
                data-testid={`ps-elim-reviewed-${qid}-${pos}`}
              >
                <span className="ps-kicker">Why it’s wrong</span> {reasonLabel(reviewed)}
                {out === reviewed && " · matches yours"}
              </span>
            )}
          </div>
        );
      })}
    </div>
  );
}

EliminationPanel.propTypes = {
  qid: PropTypes.string.isRequired,
  options: PropTypes.arrayOf(PropTypes.object).isRequired,
  vocabulary: PropTypes.arrayOf(PropTypes.string).isRequired,
  selected: PropTypes.string,
  onChoose: PropTypes.func.isRequired,
  ruledOut: PropTypes.objectOf(PropTypes.string).isRequired,
  onRuleOut: PropTypes.func.isRequired,
  onRestore: PropTypes.func.isRequired,
  locked: PropTypes.bool,
  reveal: PropTypes.shape({ reasons: PropTypes.objectOf(PropTypes.string) }),
  correctOptionId: PropTypes.string,
};
