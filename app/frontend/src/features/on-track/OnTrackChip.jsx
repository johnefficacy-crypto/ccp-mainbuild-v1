import React from "react";
import { Link } from "react-router-dom";
import useOnTrack from "./useOnTrack";
import VerdictBadge from "./VerdictBadge";
import { headline, stripLabel, verdictStyle } from "./verdictStyle";

// CUT-1: the compact verdict line on Today. It links to the Progress page,
// where the full verdict card lives. Silent while loading or on error.
export const ON_TRACK_HREF = "/app/study/progress";

export default function OnTrackChip() {
  const { status, data } = useOnTrack();
  if (status !== "data") return null;
  const label = verdictStyle(data.status).label;
  return (
    <Link
      to={ON_TRACK_HREF}
      data-testid="on-track-chip"
      className="flex items-center gap-2 flex-wrap rounded-xl border border-border bg-white/70 px-3 py-2 text-[13px] text-clay-800 hover:bg-white"
    >
      <VerdictBadge status={data.status} testId="on-track-chip-verdict" />
      <span>{stripLabel(headline(data.next_step), label)}</span>
      <span className="ml-auto text-[12px] font-semibold link-under text-clay-700">See progress →</span>
    </Link>
  );
}
