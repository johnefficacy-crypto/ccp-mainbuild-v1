import React from "react";
import useOnTrack from "./useOnTrack";
import VerdictBadge from "./VerdictBadge";
import { fmtNum, stripLabel, verdictStyle } from "./verdictStyle";

// CUT-1: the one "are you on track?" verdict, on the Progress page. Days left,
// the last full mocks and the last published cutoff — deterministic, no AI.
export default function OnTrackCard() {
  const { status, data } = useOnTrack();
  if (status === "loading") {
    return (
      <article role="status" aria-live="polite" className="rounded-xl border border-slate-200 bg-white p-4 text-sm text-slate-500" data-testid="on-track-loading">
        Checking whether you're on track…
      </article>
    );
  }
  if (status === "error") {
    return (
      <article role="status" className="rounded-xl border border-slate-200 bg-white p-4 text-sm text-slate-500" data-testid="on-track-error">
        Your on-track verdict isn't available right now.
      </article>
    );
  }
  return <OnTrackVerdictView data={data} />;
}

// The verdict card itself, for a verdict already in hand (JOURNEY-1 shows one
// per tracked exam from its own read).
export function OnTrackVerdictView({ data }) {
  const label = verdictStyle(data.status).label;
  const cutoff = data.cutoff;
  return (
    <article className="rounded-xl border border-slate-200 bg-white p-4" data-testid="on-track-card" aria-labelledby="on-track-title">
      <div className="flex items-center justify-between gap-3 flex-wrap">
        <h3 id="on-track-title" className="text-sm font-semibold text-slate-800">
          Are you on track{data.exam_name ? ` for ${data.exam_name}` : ""}?
        </h3>
        <VerdictBadge status={data.status} testId="on-track-verdict" />
      </div>
      <p className="mt-2 text-sm text-slate-800" data-testid="on-track-next-step">
        {stripLabel(data.next_step, label)}
      </p>
      {data.status !== "not_enough_data" ? (
        <dl className="mt-3 grid grid-cols-3 gap-3 text-sm">
          <div>
            <dt className="text-slate-500">Last {data.mocks_used} full mocks</dt>
            <dd className="font-semibold">{fmtNum(data.avg_pct)}%</dd>
          </div>
          <div>
            <dt className="text-slate-500">
              Last cutoff{cutoff ? ` (${cutoff.year}, ${cutoff.category_label})` : ""}
            </dt>
            <dd className="font-semibold">{fmtNum(data.cutoff_pct)}%</dd>
          </div>
          <div>
            <dt className="text-slate-500">{data.date_source === "estimate" ? "Time left" : "Days left"}</dt>
            <dd className="font-semibold">{data.date_source === "estimate" ? data.time_left : fmtNum(data.days_left)}</dd>
          </div>
        </dl>
      ) : null}
      {cutoff && cutoff.category_fallback ? (
        <p className="mt-2 text-xs text-slate-500" data-testid="on-track-category-fallback">
          {cutoff.fallback_reason === "no_category"
            ? "Compared with the UR/General cutoff — add your category in your profile."
            : "Compared with the UR/General cutoff — your category's cutoff isn't published."}
        </p>
      ) : null}
      {data.status !== "not_enough_data" ? (
        <p className="mt-2 text-xs text-slate-500" data-testid="on-track-note">{data.note}</p>
      ) : null}
    </article>
  );
}
