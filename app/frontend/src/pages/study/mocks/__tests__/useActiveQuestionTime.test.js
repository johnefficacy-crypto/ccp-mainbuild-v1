/**
 * IPL-9 — useActiveQuestionTime: the TIME-1 measurement shared by the mock
 * shell and the practice shell. Only visible, active time on the current
 * question counts; switch, tab hidden and inactive pause; revisits accumulate.
 */
import { act, renderHook } from "@testing-library/react";

import { createActiveTimeTracker } from "../activeTimeTracker";
import useActiveQuestionTime from "../useActiveQuestionTime";

let visibility = "visible";
beforeAll(() => {
  Object.defineProperty(document, "visibilityState", { configurable: true, get: () => visibility });
});

let clock = 0;
const now = () => clock;
const tick = (sec) => {
  clock += sec * 1000;
};
function setVisibility(v) {
  visibility = v;
  act(() => {
    document.dispatchEvent(new Event("visibilitychange"));
  });
}

beforeEach(() => {
  clock = 0;
  visibility = "visible";
});

function mount(props) {
  const tracker = createActiveTimeTracker({ now });
  const hook = renderHook((p) => useActiveQuestionTime({ tracker, ...p }), { initialProps: props });
  return { tracker, ...hook };
}

test("counts only while the question is current, active and visible", () => {
  const { tracker, rerender } = mount({ questionId: "q1", active: true });
  tick(5);
  expect(tracker.seconds("q1")).toBe(5);

  setVisibility("hidden");
  tick(60); // hidden: not counted
  setVisibility("visible");
  tick(2);
  expect(tracker.seconds("q1")).toBe(7);

  rerender({ questionId: "q1", active: false });
  tick(30); // inactive (submitting / checked): not counted
  expect(tracker.seconds("q1")).toBe(7);

  rerender({ questionId: "q2", active: true });
  tick(4);
  rerender({ questionId: "q1", active: true });
  tick(1);
  expect(tracker.seconds("q2")).toBe(4);
  expect(tracker.seconds("q1")).toBe(8); // accumulates across revisits
});

test("visible again does not resume while inactive (default predicate)", () => {
  const { tracker } = mount({ questionId: "q1", active: false });
  setVisibility("hidden");
  setVisibility("visible");
  tick(10);
  expect(tracker.seconds("q1")).toBe(0);
});

test("resumeOnVisible overrides the default (mock shell keeps its submitting guard)", () => {
  let submitting = true;
  const { tracker } = mount({ questionId: "q1", active: true, resumeOnVisible: () => !submitting });
  setVisibility("hidden");
  setVisibility("visible");
  tick(3);
  expect(tracker.seconds("q1")).toBe(0);
  submitting = false;
  setVisibility("hidden");
  setVisibility("visible");
  tick(3);
  expect(tracker.seconds("q1")).toBe(3);
});

test("creates its own tracker when none is passed", () => {
  const { result } = renderHook(() => useActiveQuestionTime({ questionId: "q1", active: true }));
  expect(typeof result.current.seconds).toBe("function");
  expect(result.current.isRunning()).toBe(true);
});
