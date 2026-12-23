import React from "react";
import PropTypes from "prop-types";
import { StudyCard } from "../../../shared/ui/studyos";

// PACK-SEL-1 (E3): a qualifying section is scored on its own and is not part
// of the attempt's total, so its result sits apart from the score card and the
// section bars. Rows come from the result's `qualifying_sections`.

function fmtMarks(n) {
  const v = Number(n || 0);
  return Number.isInteger(v) ? String(v) : v.toFixed(2);
}

export default function QualifyingSections({ sections }) {
  if (!sections?.length) return null;
  return (
    <StudyCard data-testid="result-qualifying">
      <h3 className="font-heading text-lg">Qualifying sections</h3>
      <p className="text-[13px] text-clay-700 mt-1">
        Scored separately. These marks are not part of your total.
      </p>
      <ul className="mt-3 space-y-2">
        {sections.map((s) => (
          <li
            key={s.section_index}
            className="flex flex-wrap items-baseline justify-between gap-2 text-sm"
            data-testid={`result-qualifying-${s.section_index}`}
          >
            <span className="text-clay-900">{s.section_label || `Section ${s.section_index + 1}`}</span>
            <span className="text-clay-700">
              {fmtMarks(s.marks)} / {fmtMarks(s.max_marks)} marks · {s.correct} correct · {s.wrong} wrong ·{" "}
              {s.unattempted} unattempted
            </span>
          </li>
        ))}
      </ul>
    </StudyCard>
  );
}

QualifyingSections.propTypes = {
  sections: PropTypes.arrayOf(
    PropTypes.shape({
      section_index: PropTypes.number.isRequired,
      section_label: PropTypes.string,
      correct: PropTypes.number,
      wrong: PropTypes.number,
      unattempted: PropTypes.number,
      marks: PropTypes.number,
      max_marks: PropTypes.number,
    }),
  ),
};
