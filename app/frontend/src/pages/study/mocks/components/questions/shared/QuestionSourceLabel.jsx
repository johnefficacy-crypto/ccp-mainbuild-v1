import React from "react";
import PropTypes from "prop-types";

// Where a question comes from, read from the frozen attempt snapshot:
//   projected PYQ   → "PYQ · 2023", plus "· memory-based recall" when the
//                     source paper is a reconstruction from candidates' memory;
//   authored row    → "Practice question";
//   anything else   → no label.
// Snapshots frozen before `pyq_source_type` existed show the year-only form.
export function questionSourceLabel(question) {
  if (!question) return null;
  if (question.source_kind === "pyq") {
    const parts = ["PYQ"];
    if (question.pyq_year) parts.push(String(question.pyq_year));
    if (question.pyq_source_type === "memory_based") parts.push("memory-based recall");
    return parts.join(" · ");
  }
  if (question.source_kind === "authored") return "Practice question";
  return null;
}

export default function QuestionSourceLabel({ question, style, className }) {
  const label = questionSourceLabel(question);
  if (!label) return null;
  return (
    <div data-testid="question-source-label" style={style} className={className}>
      {label}
    </div>
  );
}

QuestionSourceLabel.propTypes = {
  question: PropTypes.shape({
    source_kind: PropTypes.string,
    pyq_year: PropTypes.number,
    pyq_source_type: PropTypes.string,
  }),
  style: PropTypes.object,
  className: PropTypes.string,
};
