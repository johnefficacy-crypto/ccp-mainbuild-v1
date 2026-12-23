import React from "react";
import PropTypes from "prop-types";
import { pct } from "../../../../features/journey/journeyLinks";

// Topics that sit in more than one tracked exam's syllabus. Renders nothing
// with one exam or no overlap.
export default function SharedTopics({ shared }) {
  if (!shared?.available) {
    return shared ? (
      <p className="text-sm text-slate-600" data-testid="journey-shared-unavailable">
        The topics your exams share aren&apos;t available right now.
      </p>
    ) : null;
  }
  const groups = shared.groups || [];
  if (!groups.length) return null;
  return (
    <section className="rounded-xl border border-slate-200 bg-white p-4" aria-labelledby="journey-shared-title" data-testid="journey-shared">
      <h3 id="journey-shared-title" className="text-sm font-semibold text-slate-900">Shared across your exams</h3>
      <ul className="mt-3 space-y-3">
        {groups.map((g) => (
          <li key={g.exam_ids.join("|")} data-testid="journey-shared-group">
            <p className="text-sm text-slate-900">
              <span className="font-semibold">Study once, counts for:</span> {g.exams.join(", ")}
            </p>
            <p className="text-xs text-slate-700">
              {g.topic_count} topic{g.topic_count === 1 ? "" : "s"} · {pct(g.pct_covered)} covered · {pct(g.pct_mastered)} mastered
            </p>
            {g.topics?.length ? (
              <p className="mt-1 text-xs text-slate-600">
                {g.topics.join(", ")}
                {g.topic_count > g.topics.length ? ` and ${g.topic_count - g.topics.length} more` : ""}
              </p>
            ) : null}
          </li>
        ))}
      </ul>
    </section>
  );
}

SharedTopics.propTypes = { shared: PropTypes.object };
