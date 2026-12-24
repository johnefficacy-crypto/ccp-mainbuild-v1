import React, { useMemo } from "react";
import PropTypes from "prop-types";
import MathRenderer from "./MathRenderer";
import { inferQuestionKind, structureQuestion } from "./structureQuestionText";
import "./questionText.css";

const TRUSTED = [window.location.hostname, "cdn.careercopilot.in"];

function safeUrl(src) {
  try {
    const u = new URL(src, window.location.origin);
    if (!["http:", "https:"].includes(u.protocol)) return null;
    return TRUSTED.includes(u.hostname) ? u.toString() : null;
  } catch {
    return null;
  }
}

/**
 * The question stem in the shared reading style (READ-1). One-line text is
 * given display-time structure (labels, lists, conditions, the question on its
 * own line) by `structureQuestionText`; text with author line breaks renders
 * as written. Stored text is never changed.
 *
 * `kind` overrides the inferred structure kind; `topic`/`subject` help infer it
 * when the surface has them. `afterStimulus` adds the "Question" kicker and the
 * rule before the options, for a stem that sits below a passage or caselet.
 */
export default function QuestionStem({ text, images = [], kind, topic, subject, afterStimulus = false, className = "" }) {
  const source = text || "";
  const { markdown, structured } = useMemo(() => {
    const k = kind || inferQuestionKind({ text: source, topic, subject });
    return structureQuestion(source, { kind: k });
  }, [source, kind, topic, subject]);
  return (
    <div
      className={`qstem${afterStimulus ? " qstem--after-stimulus" : ""}${className ? ` ${className}` : ""}`}
      data-testid="question-stem"
    >
      {afterStimulus && <span className="qtext-kicker">Question</span>}
      <div dir="auto" className={`qtext qtext--stem${structured ? " qtext--structured" : ""}`}>
        <MathRenderer text={markdown} />
      </div>
      {images.map((img, i) => {
        const src = safeUrl(img?.url || img?.src || "");
        if (!src) return null;
        return <img key={i} src={src} alt={img?.alt || `question-image-${i + 1}`} style={{ maxWidth: "100%" }} />;
      })}
    </div>
  );
}

QuestionStem.propTypes = {
  text: PropTypes.string,
  images: PropTypes.arrayOf(PropTypes.object),
  kind: PropTypes.oneOf(["default", "conditions", "caselet", "passage"]),
  topic: PropTypes.string,
  subject: PropTypes.string,
  afterStimulus: PropTypes.bool,
  className: PropTypes.string,
};
