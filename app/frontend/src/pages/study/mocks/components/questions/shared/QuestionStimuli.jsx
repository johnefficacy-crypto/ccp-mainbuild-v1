import React, { useMemo } from "react";
import PropTypes from "prop-types";
import { useParams } from "react-router-dom";
import MathRenderer from "./MathRenderer";
import StimulusMedia, { MediaAltText } from "./StimulusMedia";
import { structureQuestion } from "./structureQuestionText";
import "./questionText.css";

const TYPE_LABEL = {
  passage: "Passage",
  caselet: "Caselet",
  table: "Table",
  directions: "Directions",
  image: "Image",
  chart: "Chart",
  diagram: "Diagram",
};

const MEDIA_TYPES = new Set(["image", "chart", "diagram"]);

// READ-1: how a text stimulus is given display-time structure. A table is
// left exactly as written (a flattened table is a data gap, not ours to rebuild).
const STRUCTURE_KIND = { passage: "passage", caselet: "caselet", directions: "default" };

function StimulusText({ type, text }) {
  const kind = STRUCTURE_KIND[type];
  const { markdown, structured } = useMemo(
    () => (kind ? structureQuestion(text, { kind }) : { markdown: text, structured: false }),
    [kind, text]
  );
  return (
    <div className={`qtext qtext--stimulus mt-1${structured ? " qtext--structured" : ""}`} dir="auto">
      <MathRenderer text={markdown} />
    </div>
  );
}

StimulusText.propTypes = { type: PropTypes.string, text: PropTypes.string };

/**
 * Renders the shared stimuli projected for a PYQ. Frozen into the attempt
 * snapshot at start, so this shows the same reference the learner saw regardless
 * of later edits to the source. Renders nothing for authored questions or
 * projected questions with no linked stimulus.
 *
 * Text stimuli (passage/caselet/table) render their `content_text` (PYQ v2
 * PR-5/6). A media stimulus (image/chart/diagram) that froze a reference
 * arrives with `media: { ref, alt_text, kind }` (MEDIA-1); `StimulusMedia`
 * exchanges the ref for a short-lived signed URL of this attempt and shows the
 * image. A media stimulus without one shows its alt text, so the item is never
 * blank or inaccessible.
 *
 * `attemptId` names the attempt the refs belong to. The mock player and the
 * review page carry it in their route; the practice shell passes it.
 */
export default function QuestionStimuli({ stimuli = [], attemptId }) {
  const params = useParams();
  const mediaAttemptId = attemptId || params?.attemptId || null;
  if (!Array.isArray(stimuli) || stimuli.length === 0) return null;
  return (
    <div className="question-stimuli" data-testid="question-stimuli">
      {stimuli.map((s, i) => {
        const isMedia = MEDIA_TYPES.has(s.stimulus_type);
        const altText = s.media?.alt_text || s.alt_text || "";
        return (
          <figure
            key={s.id || i}
            className="qstim"
            data-testid={`question-stimulus-${i}`}
            dir="auto"
          >
            <figcaption className="qtext-kicker">
              {TYPE_LABEL[s.stimulus_type] || "Reference"}
            </figcaption>
            {isMedia && s.media?.ref && mediaAttemptId ? (
              <StimulusMedia attemptId={mediaAttemptId} mediaRef={s.media.ref} alt={altText} index={i} />
            ) : isMedia && s.asset_url ? (
              <img
                src={s.asset_url}
                alt={altText}
                className="mt-1 max-w-full rounded"
                data-testid={`question-stimulus-media-${i}`}
                loading="lazy"
              />
            ) : isMedia ? (
              // Media stimulus with no resolvable asset: show the alt text so
              // the reference is never blank or unreadable by assistive tech.
              <MediaAltText alt={altText} index={i} />
            ) : (
              <StimulusText type={s.stimulus_type} text={s.content_text || ""} />
            )}
          </figure>
        );
      })}
    </div>
  );
}

QuestionStimuli.propTypes = {
  stimuli: PropTypes.arrayOf(
    PropTypes.shape({
      id: PropTypes.string,
      stimulus_type: PropTypes.string,
      content_text: PropTypes.string,
      asset_url: PropTypes.string,
      alt_text: PropTypes.string,
      media: PropTypes.shape({
        ref: PropTypes.string,
        alt_text: PropTypes.string,
        kind: PropTypes.string,
      }),
      display_order: PropTypes.number,
    })
  ),
  attemptId: PropTypes.string,
};
