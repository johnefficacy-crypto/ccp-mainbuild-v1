import React from "react";
import { fireEvent, render, screen, within } from "@testing-library/react";

import ExamTimeline from "../ExamTimeline";
import { IBPS_CLERK_2026, PFRDA_GRADE_A_2026, TODAY, UPSC_CSE_2026 } from "../__fixtures__/timelineFixtures";

function mockMedia({ mobile = false, reduced = false } = {}) {
  window.matchMedia = jest.fn((q) => ({
    matches: (q.includes("max-width") && mobile) || (q.includes("reduced-motion") && reduced),
    media: q,
    addEventListener: jest.fn(),
    removeEventListener: jest.fn(),
  }));
}

const original = window.matchMedia;
afterEach(() => {
  window.matchMedia = original;
});

const renderTl = (timeline, props = {}) =>
  render(<ExamTimeline timeline={timeline} today={TODAY} examName="Exam" {...props} />);

test("U2 — segments and table rows use phase names; aria-label carries dates and status", () => {
  mockMedia();
  renderTl(UPSC_CSE_2026);
  const segs = screen.getAllByTestId("xt-segment");
  expect(segs.map((s) => s.getAttribute("aria-label"))).toEqual([
    "Prelims, 24 May 2026, Completed",
    "Mains, 21 Aug – 30 Aug 2026, Completed",
    "Personality Test, 7 Dec 2026 – 16 Apr 2027, Upcoming",
  ]);
  expect(screen.getByTestId("xt-track").textContent).not.toMatch(/\bPhase\b/);
});

test("U3 — summary counts down to the target stage and marks it with the accent", () => {
  mockMedia();
  renderTl(UPSC_CSE_2026);
  expect(screen.getByTestId("xt-days").textContent).toBe("4");
  expect(screen.getByTestId("xt-summary").textContent).toContain("days to Personality Test");
  expect(screen.getByTestId("xt-headline").textContent).toBe("Personality Test starts in 4 days");
  const target = screen.getAllByTestId("xt-segment")[2];
  expect(target).toHaveAttribute("data-target", "true");
});

test("U1a — the application window marker shows only when the payload carries one", () => {
  mockMedia();
  const { unmount } = renderTl(UPSC_CSE_2026);
  expect(screen.getByTestId("xt-application-window")).toBeInTheDocument();
  unmount();
  renderTl({ ...UPSC_CSE_2026, application_window: null });
  expect(screen.queryByTestId("xt-application-window")).not.toBeInTheDocument();
  expect(screen.getByTestId("xt-notification")).toBeInTheDocument();
});

test("U4 — under 21 days to an interview the footer shows one mode", () => {
  mockMedia();
  renderTl(UPSC_CSE_2026);
  expect(screen.getByTestId("xt-study-mode").textContent).toBe("Study plan: Interview prep");
});

test("U4 — 24 days to a written stage shows the split with day counts", () => {
  mockMedia();
  renderTl(IBPS_CLERK_2026);
  const mode = screen.getByTestId("xt-study-mode").textContent;
  expect(mode).toContain("Foundation 36d");
  expect(mode).toContain("Mocks 24d");
  expect(mode).not.toContain("Final sprint");
});

test("Exam-page variant has no study-plan footer but keeps the official notice", () => {
  mockMedia();
  renderTl(UPSC_CSE_2026, { showStudyPlan: false });
  expect(screen.getByTestId("xt-study-mode").textContent).toBe("");
  const link = screen.getByRole("link", { name: /official notice/i });
  expect(link).toHaveAttribute("href", UPSC_CSE_2026.source_url);
  expect(link).toHaveAttribute("target", "_blank");
});

test("U7 — an undated interview is shown dashed as To be announced and the header says so", () => {
  mockMedia();
  renderTl(PFRDA_GRADE_A_2026);
  const segs = screen.getAllByTestId("xt-segment");
  expect(segs[2]).toHaveAttribute("data-status", "tba");
  expect(segs[2].getAttribute("aria-label")).toBe("Interview, To be announced, To be announced");
  expect(screen.getByTestId("xt-headline").textContent).toBe("Interview dates to be announced");
  expect(screen.getByTestId("xt-days").textContent).toBe("TBA");
});

test("U5e/j — keyboard focus on a stage opens its popover; Escape closes it", () => {
  mockMedia();
  renderTl(UPSC_CSE_2026);
  const seg = screen.getAllByTestId("xt-segment")[1];
  fireEvent.focus(seg);
  const pop = screen.getByTestId("xt-popover");
  expect(pop.textContent).toContain("Stage 2 of 3");
  expect(pop.textContent).toContain("Mains");
  expect(pop.textContent).toContain("10 days");
  expect(pop.textContent).toContain("Ended");
  expect(pop.textContent).toContain("Next: Personality Test · 7 Dec 2026 – 16 Apr 2027");
  fireEvent.keyDown(seg, { key: "Escape" });
  expect(screen.queryByTestId("xt-popover")).not.toBeInTheDocument();
});

test("U5d — hovering a stage zooms it; leaving the track restores the linear scale", () => {
  mockMedia();
  renderTl(UPSC_CSE_2026);
  const prelims = screen.getAllByTestId("xt-segment")[0];
  const before = prelims.style.width;
  fireEvent.mouseEnter(prelims);
  expect(prelims.style.width).not.toBe(before);
  expect(parseFloat(prelims.style.width.match(/([\d.]+)%/)[1])).toBeGreaterThanOrEqual(34);
  fireEvent.mouseLeave(screen.getByTestId("xt-track"));
  expect(prelims.style.width).toBe(before);
});

test("U5e/f — click pins a stage; table rows are buttons that pin too", () => {
  mockMedia();
  renderTl(UPSC_CSE_2026);
  const rows = within(screen.getByTestId("xt-table")).getAllByRole("button");
  expect(rows).toHaveLength(3);
  fireEvent.click(rows[0]);
  expect(screen.getByTestId("xt-popover").textContent).toContain("Stage 1 of 3");
  fireEvent.mouseEnter(rows[2]);
  expect(screen.getAllByTestId("xt-segment")[2]).toHaveAttribute("data-active", "true");
  fireEvent.click(rows[0]);
  expect(screen.queryByTestId("xt-popover")).not.toBeInTheDocument();
});

test("U5h — reduced motion flags the card so fill, sweep, halo and zoom do not animate", () => {
  mockMedia({ reduced: true });
  renderTl(UPSC_CSE_2026);
  expect(screen.getByTestId("exam-timeline")).toHaveAttribute("data-reduced-motion", "true");
});

test("U5i — mobile: stacked stage cards and a tap-to-open bottom sheet (snapshot)", () => {
  mockMedia({ mobile: true });
  renderTl(UPSC_CSE_2026);
  const card = screen.getByTestId("exam-timeline");
  expect(card).toHaveAttribute("data-mobile", "true");
  const table = screen.getByTestId("xt-table");
  expect(table).toMatchSnapshot();
  fireEvent.mouseEnter(screen.getAllByTestId("xt-segment")[0]);
  expect(screen.queryByTestId("xt-popover")).not.toBeInTheDocument();
  fireEvent.click(within(table).getAllByRole("button")[2]);
  const sheet = screen.getByTestId("xt-sheet");
  expect(sheet).toHaveAttribute("aria-modal", "true");
  expect(sheet.textContent).toContain("Final stage of this cycle");
});

test("no phases → calm empty card", () => {
  mockMedia();
  renderTl({ phases: [] });
  expect(screen.getByTestId("exam-timeline")).toHaveAttribute("data-empty", "true");
  expect(screen.getByTestId("xt-headline").textContent).toBe("Dates for this cycle are not published yet");
});
