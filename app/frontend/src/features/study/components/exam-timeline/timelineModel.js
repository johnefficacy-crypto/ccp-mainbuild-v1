// Pure model for the shared exam timeline (CYC-UX-1). No React, no DOM:
// date maths, stage statuses, header copy, study-plan mode and the
// focus-zoom time scale all live here so they can be tested directly.
//
// Dates are ISO "YYYY-MM-DD" strings compared as UTC calendar days, so the
// timeline never shifts by the viewer's UTC offset.

const DAY = 86400000;
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

export const FOCUS_MIN_FRACTION = 0.34; // U5d: a focused stage gets ≥ 34% of the track
export const MONTH_LABEL_MIN_PX = 34; // U5d: month labels closer than this hide
export const SPRINT_THRESHOLD_DAYS = 21; // U4

const INTERVIEW_RE = /\b(interview|personality\s+test|viva)\b/i;

export function localTodayIso(now = new Date()) {
  const tz = now.getTimezoneOffset() * 60000;
  return new Date(now.getTime() - tz).toISOString().slice(0, 10);
}

export function toMs(iso) {
  if (!iso) return null;
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(iso));
  if (!m) return null;
  return Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
}

export function msToIso(ms) {
  return new Date(ms).toISOString().slice(0, 10);
}

export function daysBetween(fromIso, toIso) {
  const a = toMs(fromIso);
  const b = toMs(toIso);
  if (a == null || b == null) return null;
  return Math.round((b - a) / DAY);
}

export function fmtDate(iso, { year = true } = {}) {
  const ms = toMs(iso);
  if (ms == null) return "";
  const d = new Date(ms);
  const base = `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]}`;
  return year ? `${base} ${d.getUTCFullYear()}` : base;
}

export function fmtRange(start, end) {
  if (!start) return "";
  if (!end || end === start) return fmtDate(start);
  const s = new Date(toMs(start));
  const e = new Date(toMs(end));
  if (s.getUTCFullYear() === e.getUTCFullYear()) {
    return `${fmtDate(start, { year: false })} – ${fmtDate(end)}`;
  }
  return `${fmtDate(start)} – ${fmtDate(end)}`;
}

export function plural(n, word) {
  return `${n} ${word}${Math.abs(n) === 1 ? "" : "s"}`;
}

export function durationDays(start, end) {
  if (!start) return null;
  return (daysBetween(start, end || start) ?? 0) + 1;
}

export function isInterviewStage(stage) {
  if (!stage) return false;
  return stage.kind === "interview" || INTERVIEW_RE.test(stage.name || stage.phase || "");
}

function statusFor(start, end, today) {
  if (!start) return "tba";
  const last = end || start;
  if (last < today) return "done";
  if (start <= today) return "ongoing";
  return "upcoming";
}

/** True once the cycle is over: status completed and nothing dated is left. */
export function cycleIsCompleted(timeline, stages) {
  const dated = stages.filter((s) => s.start);
  return timeline?.cycle_status === "completed" && dated.every((s) => s.status === "done");
}

/**
 * Stages in phase order with a status recomputed for `today` (same rule as
 * the backend) and display labels. Undated stages are kept (U7).
 */
export function deriveStages(timeline, today) {
  const phases = Array.isArray(timeline?.phases) ? timeline.phases : [];
  const targetId = timeline?.target?.phase_id || null;
  const base = phases.map((p, i) => {
    const start = p.start || null;
    const end = p.end || p.start || null;
    return {
      id: p.id || `stage-${i}`,
      name: p.name || `Stage ${i + 1}`,
      kind: p.kind || null,
      start,
      end,
      order: i + 1,
      status: statusFor(start, end, today),
      isTarget: Boolean(p.is_target) || (targetId != null && p.id === targetId),
    };
  });
  const completed = cycleIsCompleted(timeline, base);
  const tbaText = completed ? "Date not available" : "To be announced";
  return base.map((s) => ({
    ...s,
    statusLabel:
      s.status === "tba"
        ? tbaText
        : s.status === "done"
          ? "Completed"
          : s.status === "ongoing"
            ? "Ongoing"
            : "Upcoming",
    datesText: s.start ? fmtRange(s.start, s.end) : tbaText,
  }));
}

/** "Starts in" / "Ends in" / "Ended" + value, for the popover and table. */
export function timingFor(stage, today) {
  if (stage.status === "tba") return { label: "Starts in", value: "—", text: "—" };
  if (stage.status === "done") {
    const n = daysBetween(stage.end, today);
    const value = n === 0 ? "today" : `${plural(n, "day")} ago`;
    return { label: "Ended", value, text: `Ended ${value}` };
  }
  if (stage.status === "ongoing") {
    const n = daysBetween(today, stage.end);
    const value = n === 0 ? "today" : plural(n, "day");
    return { label: "Ends in", value, text: n === 0 ? "Ends today" : `Ends in ${value}` };
  }
  const n = daysBetween(today, stage.start);
  const value = plural(n, "day");
  return { label: "Starts in", value, text: `Starts in ${value}` };
}

export function nextStageText(stages, index) {
  const next = stages[index + 1];
  if (!next) return "Final stage of this cycle";
  return `Next: ${next.name} · ${next.start ? fmtRange(next.start, next.end) : "dates to be announced"}`;
}

/**
 * The header line and the "current stage" summary. The target is the
 * payload's target (U3) — the same one the plan header counts down to.
 */
export function describeCycle(timeline, stages, today) {
  const target = timeline?.target || null;
  const ongoing = stages.find((s) => s.status === "ongoing");
  const dated = stages.filter((s) => s.start);
  const undated = stages.filter((s) => !s.start);
  const allDatedDone = dated.length > 0 && dated.every((s) => s.status === "done");
  const completed = cycleIsCompleted(timeline, stages);

  let days = null;
  let daysUnit = "";
  if (target && target.date) {
    days = daysBetween(today, target.date);
    const name = target.phase || "exam";
    daysUnit =
      target.kind === "end"
        ? `${Math.abs(days) === 1 ? "day" : "days"} until ${name} ends`
        : `${Math.abs(days) === 1 ? "day" : "days"} to ${name}`;
  }

  let headline;
  let current;
  if (!stages.length) {
    headline = "Dates for this cycle are not published yet";
    current = "Dates not published yet";
  } else if (target && target.date && days != null && days >= 0) {
    const name = target.phase || "Exam";
    if (target.kind === "end") {
      headline = days === 0 ? `${name} ends today` : `${name} ends in ${plural(days, "day")}`;
    } else {
      headline = days === 0 ? `${name} is today` : `${name} starts in ${plural(days, "day")}`;
    }
    current = ongoing ? `${ongoing.name} · ongoing` : `Next: ${name}`;
  } else if (allDatedDone && undated.length && !completed) {
    // U7: dated stages done but a stage has no date — the cycle is not over.
    headline = `${undated[0].name} dates to be announced`;
    current = headline;
  } else if (!dated.length && undated.length) {
    headline = completed ? "Dates not available" : `${undated[0].name} dates to be announced`;
    current = headline;
  } else if (ongoing) {
    headline = `${ongoing.name} is ongoing`;
    current = `${ongoing.name} · ongoing`;
  } else if (allDatedDone) {
    headline = "Cycle complete";
    current = "All stages completed";
  } else {
    const nxt = stages.find((s) => s.status === "upcoming");
    headline = nxt ? `Next: ${nxt.name}` : "Cycle dates";
    current = headline;
  }

  // Progress: notification → last dated phase end (U5b).
  const lastEnd = dated.reduce((acc, s) => (s.end > acc ? s.end : acc), "");
  const from = timeline?.notification_date || (dated[0] && dated[0].start) || null;
  let progress = null;
  if (from && lastEnd && lastEnd > from) {
    const total = daysBetween(from, lastEnd);
    const done = Math.max(0, Math.min(total, daysBetween(from, today)));
    progress = Math.round((done / total) * 100);
  }

  return { days: days != null && days >= 0 ? days : null, daysUnit, headline, current, progress };
}

/**
 * U4 — the study-plan footer. Under 21 days to the target stage only one
 * mode is shown; otherwise the plan's band split with day counts.
 */
export function studyMode(timeline, today) {
  const target = timeline?.target || null;
  if (target && target.date) {
    const days = daysBetween(today, target.date);
    if (days != null && days >= 0 && days < SPRINT_THRESHOLD_DAYS) {
      const interview = isInterviewStage({ kind: target.phase_kind, name: target.phase });
      return { mode: interview ? "Interview prep" : "Final sprint", split: null };
    }
  }
  const bands = Array.isArray(timeline?.phase_bands) ? timeline.phase_bands : [];
  if (!bands.length) return null;
  const sum = (names) =>
    bands.filter((b) => names.includes(b.name)).reduce((acc, b) => acc + (Number(b.days) || 0), 0);
  const split = [
    { name: "Foundation", days: sum(["Foundation"]) },
    { name: "Coverage", days: sum(["Coverage"]) },
    { name: "Revision", days: sum(["Revision"]) },
    { name: "Mocks", days: sum(["Mock-intensive", "Final sprint"]) },
  ];
  return { mode: null, split };
}

// ───────────────────────────── time scale ────────────────────────────────

/**
 * Linear domain for the track: notification, application window, every
 * dated stage and today, padded. Undated stages get equal slots in a tail
 * after the last date so they stay visible (dashed) without a fake date.
 */
export function buildDomain(timeline, stages, today) {
  const pts = [];
  const add = (iso) => {
    const ms = toMs(iso);
    if (ms != null) pts.push(ms);
  };
  add(timeline?.notification_date);
  add(timeline?.application_window?.start);
  add(timeline?.application_window?.end);
  stages.forEach((s) => {
    add(s.start);
    add(s.end);
  });
  add(today);
  let min = Math.min(...pts);
  let max = Math.max(...pts);
  if (max - min < 30 * DAY) max = min + 30 * DAY;
  const pad = (max - min) * 0.03;
  min -= pad;
  max += pad;
  const datedMax = max;
  const undated = stages.filter((s) => !s.start);
  const slots = {};
  if (undated.length) {
    const span = max - min;
    const slot = Math.max(10 * DAY, (span * 0.16) / undated.length);
    let cursor = max;
    undated.forEach((s) => {
      slots[s.id] = { start: cursor + slot * 0.12, end: cursor + slot * 0.88 };
      cursor += slot;
    });
    max = cursor;
  }
  return { min, max, datedMax, slots };
}

export function fractionOf(ms, domain) {
  if (ms == null) return null;
  return Math.max(0, Math.min(1, (ms - domain.min) / (domain.max - domain.min)));
}

/** [a, b] of a stage in linear fraction space (end is the end of its last day). */
export function stageSpan(stage, domain) {
  if (!stage.start) {
    const slot = domain.slots[stage.id];
    return [fractionOf(slot.start, domain), fractionOf(slot.end, domain)];
  }
  return [fractionOf(toMs(stage.start), domain), fractionOf(toMs(stage.end || stage.start) + DAY, domain)];
}

/**
 * U5d — where the focused span [a, b] goes: at least `minFrac` wide,
 * centred on its original centre, clamped to [0, 1].
 */
export function focusInterval(a, b, minFrac = FOCUS_MIN_FRACTION) {
  const width = Math.min(1, Math.max(minFrac, b - a));
  const centre = (a + b) / 2;
  let lo = centre - width / 2;
  let hi = centre + width / 2;
  if (lo < 0) {
    hi -= lo;
    lo = 0;
  }
  if (hi > 1) {
    lo -= hi - 1;
    hi = 1;
  }
  return [Math.max(0, lo), Math.min(1, hi)];
}

/**
 * A piecewise-linear map of [0, 1]: with no focus it is the identity; with a
 * focus span [a, b] the span maps onto focusInterval(a, b) and the rest of
 * the track compresses proportionally on either side.
 */
export function makeScale(focus) {
  if (!focus) return (x) => x;
  const [a, b] = focus;
  const [lo, hi] = focusInterval(a, b);
  return (x) => {
    if (x <= a) return a <= 0 ? lo : (x / a) * lo;
    if (x >= b) return b >= 1 ? hi : hi + ((x - b) / (1 - b)) * (1 - hi);
    return b === a ? lo : lo + ((x - a) / (b - a)) * (hi - lo);
  };
}

/** First-of-month gridlines inside the dated part of the domain. */
export function monthTicks(domain) {
  const ticks = [];
  const d = new Date(domain.min);
  let y = d.getUTCFullYear();
  let m = d.getUTCMonth() + 1;
  for (let guard = 0; guard < 240; guard += 1) {
    if (m > 11) {
      m = 0;
      y += 1;
    }
    const ms = Date.UTC(y, m, 1);
    if (ms >= (domain.datedMax ?? domain.max)) break;
    ticks.push({ ms, label: m === 0 ? `${MONTHS[m]} ${y}` : MONTHS[m] });
    m += 1;
  }
  return ticks;
}

/**
 * Hide month labels that would sit closer than `minPx` to the last shown one
 * (U5d). With `widths` (approx. label widths in px) and `edges`
 * ("start" | "end" | undefined) the gap is measured between label edges, so a
 * long "Jan 2027" never runs into the next month.
 */
export function visibleTickLabels(positions, widthPx, minPx = MONTH_LABEL_MIN_PX, widths = null, edges = null) {
  let lastRight = -Infinity;
  let lastCentre = -Infinity;
  return positions.map((p, i) => {
    const px = p * widthPx;
    const w = widths ? widths[i] : 0;
    const edge = edges ? edges[i] : undefined;
    const left = edge === "start" ? px : edge === "end" ? px - w : px - w / 2;
    const centre = left + w / 2;
    if (centre - lastCentre < minPx || left - lastRight < 6) return false;
    lastCentre = centre;
    lastRight = left + w;
    return true;
  });
}
