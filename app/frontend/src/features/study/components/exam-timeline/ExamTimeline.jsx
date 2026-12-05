import React, { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import PropTypes from "prop-types";

import "./examTimeline.css";
import useMediaQuery from "./useMediaQuery";
import {
  buildDomain,
  deriveStages,
  describeCycle,
  durationDays,
  fmtDate,
  fractionOf,
  localTodayIso,
  makeScale,
  monthTicks,
  nextStageText,
  plural,
  stageSpan,
  studyMode,
  timingFor,
  toMs,
  visibleTickLabels,
} from "./timelineModel";

const DAY = 86400000;
const FALLBACK_TRACK_PX = 720;

/**
 * ExamTimeline — the one exam-cycle timeline (CYC-UX-1, v3 design) used on
 * Study home, the Plan countdown and the Exam page.
 *
 * Reads the shared payload shape (`phases[]`, `target`, `notification_date`,
 * `application_window`, `source_url`, `cycle_status`; `phase_bands` for the
 * study-plan footer). It never invents a date: undated stages are shown as
 * "To be announced" (or "Date not available" once the cycle is over).
 */
export default function ExamTimeline({
  timeline,
  examName,
  cycleName,
  showStudyPlan = true,
  today: todayProp,
  "data-testid": testId = "exam-timeline",
}) {
  const today = todayProp || localTodayIso();
  const reducedMotion = useMediaQuery("(prefers-reduced-motion: reduce)");
  const mobile = useMediaQuery("(max-width: 639px)");

  const stages = useMemo(() => deriveStages(timeline, today), [timeline, today]);
  const summary = useMemo(() => describeCycle(timeline, stages, today), [timeline, stages, today]);
  const mode = useMemo(
    () => (showStudyPlan ? studyMode(timeline, today) : null),
    [showStudyPlan, timeline, today],
  );

  const [hovered, setHovered] = useState(null); // track hover/focus → popover + zoom
  const [rowHover, setRowHover] = useState(null); // table hover → highlight only
  const [pinned, setPinned] = useState(null); // click → pinned popover / sheet
  const [trackPx, setTrackPx] = useState(0);
  const trackRef = useRef(null);
  const scrollRef = useRef(null);

  useLayoutEffect(() => {
    const el = trackRef.current;
    if (!el) return undefined;
    const measure = () => setTrackPx(el.clientWidth || 0);
    measure();
    if (typeof ResizeObserver === "function") {
      const ro = new ResizeObserver(measure);
      ro.observe(el);
      return () => ro.disconnect();
    }
    window.addEventListener("resize", measure);
    return () => window.removeEventListener("resize", measure);
  }, [stages.length]);

  const domain = useMemo(
    () => (stages.length ? buildDomain(timeline, stages, today) : null),
    [timeline, stages, today],
  );

  const focusIndex = mobile ? null : hovered;
  const scale = useMemo(() => {
    if (!domain || focusIndex == null || !stages[focusIndex]) return makeScale(null);
    return makeScale(stageSpan(stages[focusIndex], domain));
  }, [domain, focusIndex, stages]);

  const todayFrac = domain ? fractionOf(toMs(today) + DAY / 2, domain) : 0;

  // Mobile: the track scrolls horizontally, centred on Today (U5i).
  useEffect(() => {
    const el = scrollRef.current;
    if (!mobile || !el) return;
    const inner = trackRef.current;
    const width = inner ? inner.scrollWidth || inner.clientWidth : 0;
    el.scrollLeft = Math.max(0, todayFrac * width - el.clientWidth / 2);
  }, [mobile, todayFrac]);

  const clear = useCallback(() => {
    setPinned(null);
    setHovered(null);
  }, []);

  const onKeyDown = useCallback(
    (e) => {
      if (e.key === "Escape") clear();
    },
    [clear],
  );

  const title = [examName || timeline?.exam_name || timeline?.exam?.name, cycleName || timeline?.cycle_name]
    .filter(Boolean)
    .join(" · ");

  const header = (
    <div className="px-5 pt-4 pb-3">
      <div className="xt-cell-label">Exam timeline</div>
      {title ? <div className="mt-1 text-[16px] font-semibold leading-snug">{title}</div> : null}
      <div className="mt-0.5 text-[13px]" style={{ color: "var(--xt-muted)" }} data-testid="xt-headline">
        {summary.headline}
      </div>
    </div>
  );

  if (!stages.length) {
    return (
      <section className="xt" data-testid={testId} data-empty="true">
        {header}
      </section>
    );
  }

  const pct = (x) => `${(x * 100).toFixed(3)}%`;
  const activeIndex = mobile ? null : hovered ?? pinned;
  const ticks = monthTicks(domain);
  const tickPos = ticks.map((t) => scale(fractionOf(t.ms, domain)));
  const tickEdge = tickPos.map((p) => (p < 0.04 ? "start" : p > 0.96 ? "end" : undefined));
  const tickShow = visibleTickLabels(
    tickPos,
    trackPx || FALLBACK_TRACK_PX,
    undefined,
    ticks.map((t) => t.label.length * 6.2),
    tickEdge,
  );
  const notifFrac = timeline?.notification_date ? fractionOf(toMs(timeline.notification_date), domain) : null;
  const win = timeline?.application_window;
  const winStart = win ? fractionOf(toMs(win.start), domain) : null;
  const winEnd = win ? fractionOf(toMs(win.end) + DAY, domain) : null;

  const detail = (stage, i) => {
    const timing = timingFor(stage, today);
    const dur = durationDays(stage.start, stage.end);
    return (
      <>
        <div className="text-[11px]" style={{ color: "var(--xt-quiet)" }}>
          Stage {i + 1} of {stages.length}
        </div>
        <div className="mt-0.5 flex items-center justify-between gap-2">
          <div className="text-[15px] font-semibold">{stage.name}</div>
          <span className="xt-badge" data-status={stage.status} data-target={String(stage.isTarget)}>
            {stage.statusLabel}
          </span>
        </div>
        <dl className="xt-cells">
          <div>
            <dt>Dates</dt>
            <dd className="xt-mono">{stage.datesText}</dd>
          </div>
          <div>
            <dt>Duration</dt>
            <dd className="xt-mono">{dur ? plural(dur, "day") : "—"}</dd>
          </div>
          <div>
            <dt>{timing.label}</dt>
            <dd className="xt-mono">{timing.value}</dd>
          </div>
        </dl>
        <div className="mt-2.5 pt-2 text-[12px]" style={{ borderTop: "1px solid var(--xt-line-soft)", color: "var(--xt-muted)" }}>
          {nextStageText(stages, i)}
        </div>
      </>
    );
  };

  const popoverStage = activeIndex != null ? stages[activeIndex] : null;
  let popoverLeft = 50;
  if (popoverStage) {
    const [a, b] = stageSpan(popoverStage, domain);
    popoverLeft = Math.min(80, Math.max(20, ((scale(a) + scale(b)) / 2) * 100));
  }

  return (
    <section
      className="xt"
      data-testid={testId}
      data-mobile={String(mobile)}
      data-reduced-motion={String(reducedMotion)}
      onKeyDown={onKeyDown}
    >
      {header}

      <div className="xt-summary" data-testid="xt-summary">
        <div className="xt-cell">
          <div className="xt-cell-label">Countdown</div>
          {summary.days != null ? (
            <div className="mt-1 flex items-baseline gap-1.5">
              <span className="xt-big xt-mono" data-testid="xt-days">
                {summary.days}
              </span>
              <span className="text-[12px]" style={{ color: "var(--xt-muted)" }}>
                {summary.daysUnit}
              </span>
            </div>
          ) : (
            <div className="mt-1 text-[14px] font-semibold" data-testid="xt-days">
              {stages.some((s) => s.status === "tba") && summary.headline.endsWith("announced") ? "TBA" : "—"}
            </div>
          )}
        </div>
        <div className="xt-cell">
          <div className="xt-cell-label">Current stage</div>
          <div className="mt-1 text-[14px] font-semibold" data-testid="xt-current">
            {summary.current}
          </div>
        </div>
        <div className="xt-cell">
          <div className="xt-cell-label">Cycle progress</div>
          {summary.progress != null ? (
            <>
              <div className="mt-1 text-[13px] xt-mono">{summary.progress}%</div>
              <div
                className="xt-progress"
                role="progressbar"
                aria-label="Cycle progress"
                aria-valuemin={0}
                aria-valuemax={100}
                aria-valuenow={summary.progress}
              >
                <span style={{ width: `${summary.progress}%` }} />
              </div>
            </>
          ) : (
            <div className="mt-1 text-[13px]" style={{ color: "var(--xt-muted)" }}>
              —
            </div>
          )}
        </div>
      </div>

      <div className="xt-track-scroll pt-3" ref={scrollRef}>
        <div
          className="xt-track"
          ref={trackRef}
          role="group"
          aria-label="Cycle stages on a timeline"
          data-testid="xt-track"
          onMouseLeave={() => setHovered(null)}
        >
          {ticks.map((t, i) => (
            <React.Fragment key={t.ms}>
              <div className="xt-grid xt-pos" style={{ left: pct(tickPos[i]) }} aria-hidden="true" />
              <div
                className="xt-month xt-pos"
                style={{ left: pct(tickPos[i]), opacity: tickShow[i] ? 1 : 0 }}
                data-edge={tickEdge[i]}
                aria-hidden="true"
                data-testid="xt-month"
                data-visible={String(tickShow[i])}
              >
                {t.label}
              </div>
            </React.Fragment>
          ))}

          {notifFrac != null ? (
            <div data-testid="xt-notification">
              <span
                className={`xt-marker-label xt-pos${scale(notifFrac) > 0.8 ? " xt-edge-end" : ""}`}
                style={{ left: pct(scale(notifFrac)) }}
              >
                Notified {fmtDate(timeline.notification_date, { year: false })}
              </span>
              <span className="xt-marker-dot xt-pos" style={{ left: pct(scale(notifFrac)) }} aria-hidden="true" />
            </div>
          ) : null}
          {win ? (
            <>
              <div
                className="xt-window xt-pos"
                style={{ left: pct(scale(winStart)), width: pct(Math.max(0.004, scale(winEnd) - scale(winStart))) }}
                data-testid="xt-application-window"
                aria-hidden="true"
              />
              <div
                className={`xt-window-label xt-pos${scale(winStart) > 0.8 ? " xt-edge-end" : ""}`}
                style={{ left: pct(scale(winStart)) }}
              >
                Apps open {fmtDate(win.start, { year: false })} · close {fmtDate(win.end, { year: false })}
              </div>
            </>
          ) : null}

          <div className="xt-band" aria-hidden="true">
            <div className="xt-fill xt-pos" style={{ width: pct(scale(todayFrac)) }} data-testid="xt-fill" />
            <div className="xt-sweep" />
          </div>

          {stages.map((s, i) => {
            const [a, b] = stageSpan(s, domain);
            const left = scale(a);
            const width = Math.max(0, scale(b) - left);
            const active = activeIndex === i || rowHover === i || pinned === i;
            // Names only fit on segments wide enough to read; the aria-label,
            // popover and table always carry the name.
            const showName = width * (trackPx || FALLBACK_TRACK_PX) >= 64;
            return (
              <button
                key={s.id}
                type="button"
                className="xt-seg xt-pos"
                style={{ left: pct(left), width: pct(width) }}
                data-status={s.status}
                data-target={String(s.isTarget)}
                data-active={String(active)}
                data-testid="xt-segment"
                aria-label={`${s.name}, ${s.datesText}, ${s.statusLabel}`}
                aria-pressed={pinned === i}
                onMouseEnter={() => !mobile && setHovered(i)}
                onFocus={() => !mobile && setHovered(i)}
                onBlur={() => setHovered((h) => (h === i ? null : h))}
                onClick={() => setPinned((p) => (p === i ? null : i))}
              >
                {showName ? <span aria-hidden="true">{s.name}</span> : null}
              </button>
            );
          })}

          <div className="xt-today xt-pos" style={{ left: pct(scale(todayFrac)) }} data-testid="xt-today">
            <span className="xt-today-dot">
              <span className="xt-halo" />
            </span>
          </div>
          <div className="xt-today-chip xt-pos" style={{ left: pct(scale(todayFrac)) }} aria-hidden="true">
            Today
          </div>

          {popoverStage ? (
            <div
              className="xt-pop"
              style={{ left: `${popoverLeft}%` }}
              role="dialog"
              aria-label={`${popoverStage.name} details`}
              data-testid="xt-popover"
            >
              {detail(popoverStage, activeIndex)}
            </div>
          ) : null}
        </div>
      </div>

      {mobile ? (
        <ul className="xt-table mt-3 mb-4" data-testid="xt-table">
          {stages.map((s, i) => (
            <li key={s.id}>
              <button
                type="button"
                className="xt-card"
                data-active={String(pinned === i)}
                data-testid="xt-row"
                onClick={() => setPinned(i)}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold">
                    <span className="xt-swatch" data-status={s.status} data-target={String(s.isTarget)} />
                    {s.name}
                  </span>
                  <span className="xt-badge" data-status={s.status} data-target={String(s.isTarget)}>
                    {s.statusLabel}
                  </span>
                </div>
                <div className="mt-1 xt-mono text-[12px]" style={{ color: "var(--xt-muted)" }}>
                  {s.datesText}
                  {s.start ? ` · ${plural(durationDays(s.start, s.end), "day")}` : ""}
                </div>
                <div className="mt-0.5 text-[12px]" style={{ color: "var(--xt-muted)" }}>
                  {timingFor(s, today).text}
                </div>
              </button>
            </li>
          ))}
        </ul>
      ) : (
        <div className="mt-3 mb-3" data-testid="xt-table">
          <div className="xt-table" aria-hidden="true">
            <div className="xt-row xt-row-head">
              <span>Stage</span>
              <span>Dates</span>
              <span>Duration</span>
              <span>Timing</span>
              <span>Status</span>
            </div>
          </div>
          <ul className="xt-table">
            {stages.map((s, i) => (
              <li key={s.id}>
                <button
                  type="button"
                  className="xt-row"
                  data-active={String(rowHover === i || pinned === i)}
                  data-testid="xt-row"
                  aria-label={`${s.name}, ${s.datesText}, ${s.statusLabel}`}
                  onMouseEnter={() => setRowHover(i)}
                  onMouseLeave={() => setRowHover(null)}
                  onFocus={() => setRowHover(i)}
                  onBlur={() => setRowHover(null)}
                  onClick={() => setPinned((p) => (p === i ? null : i))}
                >
                  <span className="font-medium">
                    <span className="xt-swatch" data-status={s.status} data-target={String(s.isTarget)} />
                    {s.name}
                  </span>
                  <span className="xt-mono text-[12px]">{s.datesText}</span>
                  <span className="xt-mono text-[12px]">
                    {s.start ? plural(durationDays(s.start, s.end), "day") : "—"}
                  </span>
                  <span className="text-[12px]">{timingFor(s, today).text}</span>
                  <span>
                    <span className="xt-badge" data-status={s.status} data-target={String(s.isTarget)}>
                      {s.statusLabel}
                    </span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}

      {(mode || timeline?.source_url) && (
        <div className="xt-footer" data-testid="xt-footer">
          <div data-testid="xt-study-mode">
            {mode?.mode ? (
              <>
                Study plan: <strong style={{ color: "var(--xt-ink)" }}>{mode.mode}</strong>
              </>
            ) : mode?.split ? (
              <span className="flex flex-wrap gap-x-3 gap-y-1">
                <span>Study plan:</span>
                {mode.split.map((b) => (
                  <span key={b.name}>
                    {b.name} <span className="xt-mono">{b.days}d</span>
                  </span>
                ))}
              </span>
            ) : null}
          </div>
          {timeline?.source_url ? (
            <a className="xt-link" href={timeline.source_url} target="_blank" rel="noopener noreferrer">
              Official notice ↗
            </a>
          ) : null}
        </div>
      )}

      {mobile && pinned != null && stages[pinned] ? (
        <>
          <div className="xt-sheet-scrim" onClick={clear} aria-hidden="true" />
          <div
            className="xt-sheet"
            role="dialog"
            aria-modal="true"
            aria-label={`${stages[pinned].name} details`}
            data-testid="xt-sheet"
          >
            {detail(stages[pinned], pinned)}
            <button type="button" className="xt-link mt-3 text-[13px]" onClick={clear}>
              Close
            </button>
          </div>
        </>
      ) : null}
    </section>
  );
}

ExamTimeline.propTypes = {
  timeline: PropTypes.shape({
    phases: PropTypes.arrayOf(
      PropTypes.shape({
        id: PropTypes.string,
        name: PropTypes.string,
        kind: PropTypes.string,
        start: PropTypes.string,
        end: PropTypes.string,
        status: PropTypes.string,
        is_target: PropTypes.bool,
        order: PropTypes.number,
      }),
    ),
    target: PropTypes.shape({
      phase: PropTypes.string,
      phase_id: PropTypes.string,
      phase_kind: PropTypes.string,
      date: PropTypes.string,
      kind: PropTypes.oneOf(["start", "end"]),
      days: PropTypes.number,
    }),
    notification_date: PropTypes.string,
    application_window: PropTypes.shape({ start: PropTypes.string, end: PropTypes.string }),
    source_url: PropTypes.string,
    cycle_status: PropTypes.string,
    cycle_name: PropTypes.string,
    phase_bands: PropTypes.array,
  }),
  examName: PropTypes.string,
  cycleName: PropTypes.string,
  showStudyPlan: PropTypes.bool,
  today: PropTypes.string,
  "data-testid": PropTypes.string,
};
