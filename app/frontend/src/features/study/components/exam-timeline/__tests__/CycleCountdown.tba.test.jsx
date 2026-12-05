import React from "react";
import { fireEvent, render, screen } from "@testing-library/react";

import CycleCountdown from "../../CycleCountdown";
import { PFRDA_GRADE_A_2026, UPSC_CSE_2026 } from "../__fixtures__/timelineFixtures";

test("U7 — with no countdown but an undated stage left, the line says its dates are to be announced", () => {
  render(<CycleCountdown timeline={PFRDA_GRADE_A_2026} />);
  expect(screen.getByTestId("cycle-countdown-toggle").textContent).toContain(
    "Interview dates to be announced",
  );
});

test("See the dates expands the shared timeline in place", () => {
  render(<CycleCountdown timeline={UPSC_CSE_2026} />);
  fireEvent.click(screen.getByTestId("cycle-countdown-toggle"));
  expect(screen.getByTestId("cycle-countdown-detail")).toContainElement(
    screen.getByTestId("exam-timeline"),
  );
});
