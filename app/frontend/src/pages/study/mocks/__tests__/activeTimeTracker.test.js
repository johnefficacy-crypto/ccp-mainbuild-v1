import { createActiveTimeTracker } from "../activeTimeTracker";

function clock(start = 1_000_000) {
  let t = start;
  return { now: () => t, advance: (ms) => { t += ms; } };
}

test("accumulates active time on one question", () => {
  const c = clock();
  const tr = createActiveTimeTracker({ now: c.now });
  tr.focus("q1");
  tr.resume();
  c.advance(4_000);
  expect(tr.seconds("q1")).toBe(4);
  c.advance(3_000);
  expect(tr.seconds("q1")).toBe(7);
});

test("pauses on question switch and resumes (accumulating) on revisit", () => {
  const c = clock();
  const tr = createActiveTimeTracker({ now: c.now });
  tr.focus("q1");
  tr.resume();
  c.advance(5_000);
  tr.focus("q2");
  c.advance(8_000);
  expect(tr.seconds("q1")).toBe(5);
  expect(tr.seconds("q2")).toBe(8);
  tr.focus("q1");
  c.advance(2_000);
  expect(tr.seconds("q1")).toBe(7);
  expect(tr.seconds("q2")).toBe(8);
});

test("pauses while the tab is hidden / after submit", () => {
  const c = clock();
  const tr = createActiveTimeTracker({ now: c.now });
  tr.focus("q1");
  tr.resume();
  c.advance(3_000);
  tr.pause(); // tab hidden
  c.advance(60_000);
  expect(tr.seconds("q1")).toBe(3);
  tr.resume(); // visible again
  c.advance(2_000);
  expect(tr.seconds("q1")).toBe(5);
  tr.pause(); // submit
  c.advance(10_000);
  expect(tr.seconds("q1")).toBe(5);
});

test("switching while paused does not start the clock", () => {
  const c = clock();
  const tr = createActiveTimeTracker({ now: c.now });
  tr.focus("q1");
  tr.focus("q2");
  c.advance(5_000);
  expect(tr.seconds("q2")).toBe(0);
  expect(tr.isRunning()).toBe(false);
});

test("sub-second intervals sum instead of each rounding to zero", () => {
  const c = clock();
  const tr = createActiveTimeTracker({ now: c.now });
  tr.focus("q1");
  tr.resume();
  for (let i = 0; i < 4; i += 1) {
    c.advance(400);
    tr.focus("q2");
    tr.focus("q1");
  }
  expect(tr.seconds("q1")).toBe(1); // 1.6 s
});

test("seeds recorded seconds on resume and caps at the time limit", () => {
  const c = clock();
  const tr = createActiveTimeTracker({ now: c.now });
  tr.setCap(10);
  tr.seed("q1", 6);
  tr.seed("q1", 2); // a lower seed never reduces
  tr.focus("q1");
  tr.resume();
  c.advance(2_000);
  expect(tr.seconds("q1")).toBe(8);
  c.advance(30_000);
  expect(tr.seconds("q1")).toBe(10);
});

test("unknown / empty question reads as 0", () => {
  const tr = createActiveTimeTracker();
  expect(tr.seconds(null)).toBe(0);
  expect(tr.seconds("nope")).toBe(0);
});
