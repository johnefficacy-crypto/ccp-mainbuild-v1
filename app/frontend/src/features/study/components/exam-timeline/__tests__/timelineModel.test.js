import {
  deriveStages,
  describeCycle,
  focusInterval,
  makeScale,
  studyMode,
  visibleTickLabels,
  buildDomain,
  stageSpan,
  timingFor,
  nextStageText,
} from "../timelineModel";
import { IBPS_CLERK_2026, PFRDA_GRADE_A_2026, TODAY, UPSC_CSE_2026 } from "../__fixtures__/timelineFixtures";

const withTarget = (tl, days, extra = {}) => {
  const d = new Date(Date.UTC(2026, 11, 3 + days)).toISOString().slice(0, 10);
  return { ...tl, target: { ...tl.target, date: d, days, ...extra } };
};

describe("U2 — stages are labelled with the phase name", () => {
  test("names come from phases, never a generic 'Phase'", () => {
    const names = deriveStages(UPSC_CSE_2026, TODAY).map((s) => s.name);
    expect(names).toEqual(["Prelims", "Mains", "Personality Test"]);
  });
});

describe("U3 — the target is the header's target, past stages are completed", () => {
  test("countdown and headline point at the target stage, not the first stage", () => {
    const stages = deriveStages(UPSC_CSE_2026, TODAY);
    const out = describeCycle(UPSC_CSE_2026, stages, TODAY);
    expect(out.days).toBe(4);
    expect(out.daysUnit).toBe("days to Personality Test");
    expect(out.headline).toBe("Personality Test starts in 4 days");
    expect(stages.map((s) => s.statusLabel)).toEqual(["Completed", "Completed", "Upcoming"]);
    expect(stages[2].isTarget).toBe(true);
  });

  test("an ongoing target counts down to its end", () => {
    const tl = {
      ...IBPS_CLERK_2026,
      phases: [{ id: "c2", name: "Mains", start: "2026-12-01", end: "2026-12-05" }],
      target: { phase: "Mains", phase_id: "c2", date: "2026-12-05", kind: "end", days: 2 },
    };
    const stages = deriveStages(tl, TODAY);
    const out = describeCycle(tl, stages, TODAY);
    expect(stages[0].status).toBe("ongoing");
    expect(out.headline).toBe("Mains ends in 2 days");
    expect(out.current).toBe("Mains · ongoing");
    expect(timingFor(stages[0], TODAY).text).toBe("Ends in 2 days");
  });
});

describe("U4 — study-plan mode under 21 days", () => {
  test("20 days to a written stage → Final sprint", () => {
    expect(studyMode(withTarget(IBPS_CLERK_2026, 20), TODAY)).toEqual({ mode: "Final sprint", split: null });
  });
  test("21 days → the four-way split with day counts", () => {
    const out = studyMode(withTarget(IBPS_CLERK_2026, 21), TODAY);
    expect(out.mode).toBeNull();
    expect(out.split).toEqual([
      { name: "Foundation", days: 36 },
      { name: "Coverage", days: 36 },
      { name: "Revision", days: 24 },
      { name: "Mocks", days: 24 },
    ]);
  });
  test("an interview target under 21 days → Interview prep (kind or name)", () => {
    expect(studyMode(UPSC_CSE_2026, TODAY).mode).toBe("Interview prep");
    const byName = withTarget(UPSC_CSE_2026, 10, { phase_kind: null, phase: "Personality Test" });
    expect(studyMode(byName, TODAY).mode).toBe("Interview prep");
  });
  test("no target and no bands → no footer mode", () => {
    expect(studyMode(PFRDA_GRADE_A_2026, TODAY)).toBeNull();
  });
});

describe("U7 — undated stages", () => {
  test("shown as To be announced while the cycle runs; header names the stage", () => {
    const stages = deriveStages(PFRDA_GRADE_A_2026, TODAY);
    expect(stages[2].status).toBe("tba");
    expect(stages[2].statusLabel).toBe("To be announced");
    expect(stages[2].datesText).toBe("To be announced");
    const out = describeCycle(PFRDA_GRADE_A_2026, stages, TODAY);
    expect(out.headline).toBe("Interview dates to be announced");
    expect(out.headline).not.toMatch(/complete/i);
    expect(nextStageText(stages, 1)).toBe("Next: Interview · dates to be announced");
  });
  test("Date not available once the cycle is completed", () => {
    const done = { ...PFRDA_GRADE_A_2026, cycle_status: "completed" };
    const stages = deriveStages(done, TODAY);
    expect(stages[2].statusLabel).toBe("Date not available");
    expect(describeCycle(done, stages, TODAY).headline).toBe("Cycle complete");
  });
});

describe("U5d — focus zoom", () => {
  test("the focused span grows to ≥ 34% around its centre and still contains its original span", () => {
    for (const [a, b] of [[0.4, 0.45], [0.0, 0.02], [0.97, 1.0], [0.1, 0.6], [0.5, 0.51]]) {
      const [lo, hi] = focusInterval(a, b);
      expect(hi - lo).toBeGreaterThanOrEqual(Math.min(1, Math.max(0.34, b - a)) - 1e-9);
      expect(lo).toBeLessThanOrEqual(a + 1e-9);
      expect(hi).toBeGreaterThanOrEqual(b - 1e-9);
      expect(lo).toBeGreaterThanOrEqual(0);
      expect(hi).toBeLessThanOrEqual(1);
      const scale = makeScale([a, b]);
      expect(scale(a)).toBeCloseTo(lo);
      expect(scale(b)).toBeCloseTo(hi);
      expect(scale(0)).toBeCloseTo(a === 0 ? lo : 0);
      expect(scale(1)).toBeCloseTo(b === 1 ? hi : 1);
    }
  });
  test("a centred stage zooms symmetrically and the rest compresses monotonically", () => {
    const scale = makeScale([0.45, 0.55]);
    expect(scale(0.45)).toBeCloseTo(0.33);
    expect(scale(0.55)).toBeCloseTo(0.67);
    const xs = [0, 0.1, 0.3, 0.45, 0.5, 0.55, 0.8, 1];
    const ys = xs.map(scale);
    expect([...ys].sort((p, q) => p - q)).toEqual(ys);
  });
  test("no focus is the identity", () => {
    const scale = makeScale(null);
    expect(scale(0.37)).toBe(0.37);
  });
  test("the real CSE interview stage keeps its span inside the zoomed span", () => {
    const stages = deriveStages(UPSC_CSE_2026, TODAY);
    const domain = buildDomain(UPSC_CSE_2026, stages, TODAY);
    const [a, b] = stageSpan(stages[0], domain); // one-day Prelims
    const scale = makeScale([a, b]);
    expect(scale(b) - scale(a)).toBeGreaterThanOrEqual(0.34 - 1e-9);
    expect(scale(a)).toBeLessThanOrEqual(a + 1e-9);
    expect(scale(b)).toBeGreaterThanOrEqual(b - 1e-9);
  });
});

test("month labels closer than 34 px hide", () => {
  expect(visibleTickLabels([0, 0.02, 0.1, 0.11, 0.5], 400)).toEqual([true, false, true, false, true]);
});

test("a long edge label hides the next month it would run into", () => {
  const widths = [50, 19, 19];
  expect(visibleTickLabels([0, 0.05, 0.2], 1000, 34, widths, ["start", undefined, undefined])).toEqual([
    true,
    false,
    true,
  ]);
});
