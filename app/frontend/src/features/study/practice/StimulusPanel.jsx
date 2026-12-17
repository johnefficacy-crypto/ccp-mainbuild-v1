/**
 * StimulusPanel — a set's shared stimulus, shown once (IPL-3, IPL-c).
 *
 * Wraps the mock player's `QuestionStimuli` so passages and tables render the
 * same way in both players. Beside the set's questions on wide screens
 * (sticky, scrolls on its own) and above them on narrow ones; the layout is
 * owned by practiceShell.css. Media stimuli are a follow-up: the frozen
 * snapshot carries no asset URL yet, so `QuestionStimuli` shows their alt text.
 *
 * Evidence pinning (IPL-5): with `pin`, the stimulus that question's
 * `evidence_pin` record names renders through EvidencePin (plain text, so
 * selections map onto `content_text` offsets); the others render as before.
 */
import React from "react";
import PropTypes from "prop-types";

import QuestionStimuli from "../../../pages/study/mocks/components/questions/shared/QuestionStimuli";
import EvidencePin from "./primitives/EvidencePin";

function byDisplayOrder(a, b) {
  return (a?.display_order ?? 0) - (b?.display_order ?? 0);
}

export default function StimulusPanel({ stimuli, caption, pin }) {
  const list = (stimuli || []).filter(Boolean).slice().sort(byDisplayOrder);
  if (!list.length) return null;
  const target = pin ? list.find((s) => String(s.id) === String(pin.stimulusId)) : null;
  return (
    <aside className="ps-stimulus" aria-label={caption || "Passage"} data-testid="ps-stimulus" tabIndex={0}>
      {caption && <div className="ps-kicker">{caption}</div>}
      {target ? (
        list.map((s) =>
          s === target ? (
            <EvidencePin
              key={s.id}
              qid={pin.qid}
              label={pin.label}
              text={s.content_text || ""}
              pins={pin.pins}
              onPin={pin.onPin}
              onRemove={pin.onRemove}
              locked={pin.locked}
              reveal={pin.reveal}
            />
          ) : (
            <QuestionStimuli key={s.id} stimuli={[s]} />
          ),
        )
      ) : (
        <QuestionStimuli stimuli={list} />
      )}
    </aside>
  );
}

StimulusPanel.propTypes = {
  stimuli: PropTypes.arrayOf(PropTypes.object),
  caption: PropTypes.string,
  pin: PropTypes.shape({
    qid: PropTypes.string.isRequired,
    stimulusId: PropTypes.string.isRequired,
    label: PropTypes.string.isRequired,
    pins: PropTypes.arrayOf(PropTypes.object).isRequired,
    onPin: PropTypes.func.isRequired,
    onRemove: PropTypes.func.isRequired,
    locked: PropTypes.bool,
    reveal: PropTypes.object,
  }),
};
