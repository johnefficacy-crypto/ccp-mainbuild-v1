import React from "react";
import PropTypes from "prop-types";
import { useParams } from "react-router-dom";
import MathRenderer from "./MathRenderer";
import StimulusMedia, { MediaAltText } from "./StimulusMedia";

const TYPE_LABEL = {
  passage: "Passage",
  caselet: "Caselet",
  table: "Table",
  image: "Image",
  chart: "Chart",
  diagram: "Diagram",
};

const MEDIA_TYPES = new Set(["image", "chart", "diagram"]);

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
            className="mb-3 rounded border border-gray-200 bg-gray-50 px-3 py-2"
            data-testid={`question-stimulus-${i}`}
            dir="auto"
          >
            <figcaption className="text-xs font-medium uppercase tracking-wide text-gray-500">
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
              <div className="mt-1 text-sm text-gray-800">
                <MathRenderer text={s.content_text || ""} />
              </div>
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
