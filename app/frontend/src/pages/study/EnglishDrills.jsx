/**
 * English verbal drills — route /app/study/practice/drills (PRACTICE-1: the
 * English tab's "Daily mix" tool; /app/study/english-drills redirects to the
 * English tab).
 *
 * Mounted UNDER StudyShell + inside RouteErrorBoundary and ABSENT from the
 * sidebar (no-new-surface rule).
 * Client-only: sample question bank + localStorage progress, no API calls.
 */
import React from "react";

import EnglishDrillsSurface from "../../features/study/english-drills/EnglishDrills";

export default function EnglishDrills() {
  return (
    <section data-testid="english-drills-page" aria-label="English verbal drills">
      <EnglishDrillsSurface />
    </section>
  );
}
