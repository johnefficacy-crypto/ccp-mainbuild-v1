/**
 * StimulusPanel — a set's shared stimulus, shown once (IPL-3, IPL-c).
 *
 * Wraps the mock player's `QuestionStimuli` so passages and tables render the
 * same way in both players. Beside the set's questions on wide screens
 * (sticky, scrolls on its own) and above them on narrow ones; the layout is
 * owned by practiceShell.css. Media stimuli are a follow-up: the frozen
 * snapshot carries no asset URL yet, so `QuestionStimuli` shows their alt text.
 */
import React from "react";
import PropTypes from "prop-types";

import QuestionStimuli from "../../../pages/study/mocks/components/questions/shared/QuestionStimuli";

function byDisplayOrder(a, b) {
  return (a?.display_order ?? 0) - (b?.display_order ?? 0);
}

export default function StimulusPanel({ stimuli, caption }) {
  const list = (stimuli || []).filter(Boolean).slice().sort(byDisplayOrder);
  if (!list.length) return null;
  return (
    <aside className="ps-stimulus" aria-label={caption || "Passage"} data-testid="ps-stimulus" tabIndex={0}>
      {caption && <div className="ps-kicker">{caption}</div>}
      <QuestionStimuli stimuli={list} />
    </aside>
  );
}

StimulusPanel.propTypes = {
  stimuli: PropTypes.arrayOf(PropTypes.object),
  caption: PropTypes.string,
};
