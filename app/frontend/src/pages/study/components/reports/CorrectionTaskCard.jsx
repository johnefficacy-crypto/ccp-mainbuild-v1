import PropTypes from "prop-types";

import { CorrectionTaskDraft } from "../../../../types/masteryEngine";

function humanizeTaskType(taskType) {
  if (!taskType) return "Correction task";
  return taskType
    .split("_")
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
}

const ORIGIN_BADGE = {
  platform_verified: { label: "Platform", className: "bg-[#EAF2EA] text-[#3A6B35]" },
  self_reported: { label: "Self-logged", className: "bg-slate-100 text-slate-500" },
  admin_verified: { label: "Admin", className: "bg-[#EAF0F8] text-[#2D5A8E]" },
};

// Renders either a mastery-engine CorrectionTaskDraft (`task`) or a persisted
// correction (CORR-1 mock result: `title` + `why`, no `task`). Persisted rows
// have no priority/trust/topic-id to show, so only the passed text renders.
export default function CorrectionTaskCard({
  task,
  title,
  why,
  onAccept,
  onDismiss,
  acceptLabel = "Accept",
  accepted = false,
  busy = false,
}) {
  if (!task && !title) return null;
  const draft = task || {};
  const topicLabel = draft.microtopic_id || draft.topic_id;
  const errorTypes = draft.evidence?.error_types ?? [];
  const sourceTrust = draft.evidence?.source_trust;
  const originBadge = sourceTrust ? (ORIGIN_BADGE[sourceTrust] || ORIGIN_BADGE.self_reported) : null;
  return (
    <article className="rounded-xl border border-slate-200 bg-white p-4" data-testid="correction-card">
      <div className="flex items-start justify-between gap-2">
        <h4 className="text-sm font-semibold text-slate-900">{title || humanizeTaskType(draft.task_type)}</h4>
        <div className="flex items-center gap-1.5">
          {originBadge && (
            <span className={`rounded px-2 py-0.5 text-xs font-medium ${originBadge.className}`}>
              {originBadge.label}
            </span>
          )}
          {typeof draft.priority === "number" ? (
            <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-700">P{draft.priority}</span>
          ) : null}
        </div>
      </div>
      {topicLabel ? <p className="mt-0.5 text-xs text-slate-500">{topicLabel}</p> : null}
      <p className="mt-1 text-sm text-slate-600">{why || draft.reason || "Needs correction review."}</p>
      {task ? (
        <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-slate-500">
          {typeof draft.estimated_minutes === "number" ? <span>~{draft.estimated_minutes} min</span> : null}
          {errorTypes.map((errorType) => (
            <span key={errorType} className="rounded bg-slate-100 px-2 py-0.5">{errorType}</span>
          ))}
        </div>
      ) : null}
      <div className="mt-3 flex gap-2">
        {accepted ? (
          <span className="text-xs font-medium text-[#3A6B35]" data-testid="correction-accepted" role="status">
            Added
          </span>
        ) : (
          <>
            <button
              type="button"
              onClick={onAccept}
              disabled={busy}
              className="rounded bg-slate-900 px-3 py-1 text-xs text-white disabled:opacity-60"
            >
              {acceptLabel}
            </button>
            <button
              type="button"
              onClick={onDismiss}
              disabled={busy}
              className="rounded border border-slate-300 px-3 py-1 text-xs disabled:opacity-60"
            >
              Dismiss
            </button>
          </>
        )}
      </div>
    </article>
  );
}

CorrectionTaskCard.propTypes = {
  task: CorrectionTaskDraft,
  title: PropTypes.string,
  why: PropTypes.string,
  onAccept: PropTypes.func,
  onDismiss: PropTypes.func,
  acceptLabel: PropTypes.string,
  accepted: PropTypes.bool,
  busy: PropTypes.bool,
};
