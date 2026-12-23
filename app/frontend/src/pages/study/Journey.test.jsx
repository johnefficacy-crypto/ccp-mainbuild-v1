import React from "react";
import fs from "fs";
import path from "path";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";

jest.mock("../../shared/config/env", () => ({
  __esModule: true,
  BACKEND_URL: "http://localhost",
  SUBSCRIPTIONS_ENABLED: false,
  default: { BACKEND_URL: "http://localhost" },
}));
jest.mock("../../lib/api", () => ({ api: { get: jest.fn() } }));
jest.mock("../../features/study/hooks/useExamAvailability", () => () => ({ status: "ready", data: null }));
jest.mock("../../features/study/hooks/useSwitchPrimaryExam", () => () => ({}));
jest.mock("./components/reports/ScoreTrendChart", () => ({
  __esModule: true,
  default: ({ data }) => <div data-testid="journey-trend">{data.length} points</div>,
}));

/* eslint-disable import/first */
import { api } from "../../lib/api";
import Journey, { JourneyView, clashText } from "./Journey";
import { actionLink } from "../../features/journey/journeyLinks";
import { projectionText } from "./components/journey/PaceBar";
/* eslint-enable import/first */

const card = (slug, name, extra = {}) => ({
  exam_id: `e-${slug}`, slug, name, is_primary: false, planner_ready: true, has_pyqs: true, has_mocks: true,
  exam_date: "2027-01-10", days_left: 60, pct_covered: 42.4, pct_mastered: 10, verdict: { status: "close", label: "Close" },
  ...extra,
});

const subject = (key, name, extra = {}) => ({
  group_key: key, subject_id: `sub-${key}`, name, pct_covered: 50, pct_mastered: 20, weak_count: 1,
  round: 1, round_label: "First reading", last_touched: "2026-11-01", days_since_touched: 12, neglected: false,
  ...extra,
});

const PHASES = ["Foundation", "Coverage", "Revision", "Mock-intensive", "Final sprint"].map((name, i) => ({
  name, start: `2026-1${i % 2}-01`, end: `2026-1${i % 2}-20`, current: i === 1,
}));

function focus(slug, name, extra = {}) {
  return {
    exam_id: `e-${slug}`, slug, name, planner_ready: true,
    pace: {
      available: true, pct_covered: 42.4, pct_time: 50, status: "behind", label: "Behind",
      projection: { status: "projected", finish_date: "2026-12-20", after_exam: false, per_week: 2 },
    },
    timeline: {
      available: true, start: "2026-09-01", today: "2026-11-11", exam_date: "2027-01-10", phases: PHASES,
      milestones: { mocks_taken: 3, revision_rounds_completed: 1, round_label: "Revision round 1" },
    },
    subjects: { available: true, items: [subject("quant", "Quant"), subject("eng", "English", { neglected: true, days_since_touched: 30 })] },
    actions: {
      available: true,
      items: [
        { kind: "due_revision", count: 4 },
        { kind: "neglected_subject", name: "English", group_key: "eng", days: 30 },
        { kind: "weak_topics", count: 2, topic_id: "t-1", name: "Ratio" },
      ],
    },
    verdict: {
      available: true, status: "close", label: "Close", next_step: "Close: about 2 points below.", exam_name: name,
      mocks_used: 3, avg_pct: 60, cutoff_pct: 62, days_left: 60, cutoff: null, note: "Based on last year's cutoff.",
    },
    trend: { available: true, mode: "full", items: [{ attempt_id: "a1", score_pct: 55 }, { attempt_id: "a2", score_pct: 60 }] },
    ...extra,
  };
}

function payload({ exams, focusOf, shared, clashes = [], addTile = false }) {
  return {
    today: "2026-11-11",
    exams: { available: true, items: exams, add_exam_tile: addTile },
    clashes, shared: shared || { available: true, groups: [] }, focus: focusOf,
  };
}

const SBI = card("sbi-po", "SBI PO", { is_primary: true });
const IBPS = card("ibps-po", "IBPS PO", { exam_date: null, days_left: null });
const RBI = card("rbi-grade-b", "RBI Grade B", { planner_ready: false, pct_covered: null, pct_mastered: null, has_mocks: false });

const view = (data, onFocus = jest.fn()) =>
  render(<MemoryRouter><JourneyView data={data} onFocus={onFocus} /></MemoryRouter>);

beforeEach(() => api.get.mockReset());

test("the strip with one exam: one card, no shared panel, no clash, no Pro tile", () => {
  view(payload({ exams: [SBI], focusOf: focus("sbi-po", "SBI PO") }));
  expect(within(screen.getByTestId("journey-strip")).getAllByRole("button")).toHaveLength(1);
  expect(screen.getByTestId("journey-card-primary")).toHaveTextContent("Primary");
  expect(screen.getByTestId("journey-card-date-sbi-po")).toHaveTextContent("60 days left");
  expect(screen.getByTestId("journey-card-verdict-sbi-po")).toHaveTextContent("Close");
  expect(screen.queryByTestId("journey-shared")).toBeNull();
  expect(screen.queryByTestId("journey-clash")).toBeNull();
  expect(screen.queryByTestId("journey-add-exam")).toBeNull();
});

test("the strip with three exams: date fallback, not-ready card, shared panel and clash line", () => {
  view(
    payload({
      exams: [SBI, IBPS, RBI],
      focusOf: focus("sbi-po", "SBI PO"),
      clashes: [{ exams: ["SBI PO", "RBI Grade B"], slugs: ["sbi-po", "rbi-grade-b"], days_apart: 12 }],
      shared: {
        available: true,
        groups: [{ exam_ids: ["e-sbi-po", "e-ibps-po"], exams: ["SBI PO", "IBPS PO"], topic_count: 14, covered: 7, mastered: 2, pct_covered: 50, pct_mastered: 14.3, topics: ["Percentages", "Ratio"] }],
      },
    }),
  );
  expect(within(screen.getByTestId("journey-strip")).getAllByRole("button")).toHaveLength(3);
  expect(screen.getByTestId("journey-card-date-ibps-po")).toHaveTextContent("Date not announced");
  expect(screen.getByTestId("journey-card-soon-rbi-grade-b")).toHaveTextContent("Syllabus coming soon");
  expect(screen.getByTestId("journey-shared")).toHaveTextContent("Study once, counts for: SBI PO, IBPS PO");
  expect(screen.getByTestId("journey-shared")).toHaveTextContent("14 topics · 50% covered · 14% mastered");
  expect(screen.getByTestId("journey-clash")).toHaveTextContent(
    "SBI PO and RBI Grade B are 12 days apart. Your plan follows your primary exam.",
  );
});

test("clicking a card asks to focus that exam, and the page refetches for it", async () => {
  api.get.mockImplementation((url) =>
    Promise.resolve(
      url.includes("exam=ibps-po")
        ? payload({ exams: [SBI, IBPS], focusOf: focus("ibps-po", "IBPS PO") })
        : payload({ exams: [SBI, IBPS], focusOf: focus("sbi-po", "SBI PO") }),
    ),
  );
  render(<MemoryRouter initialEntries={["/app/study/journey"]}><Journey /></MemoryRouter>);
  expect(await screen.findByTestId("journey-focus-name")).toHaveTextContent("SBI PO");
  expect(api.get).toHaveBeenCalledWith("/api/study/journey");
  fireEvent.click(screen.getByTestId("journey-card-ibps-po"));
  await waitFor(() => expect(screen.getByTestId("journey-focus-name")).toHaveTextContent("IBPS PO"));
  expect(api.get).toHaveBeenLastCalledWith("/api/study/journey?exam=ibps-po");
  expect(screen.getByTestId("journey-card-ibps-po")).toHaveAttribute("aria-pressed", "true");
});

test.each([
  ["ahead", "Ahead"],
  ["on_pace", "On pace"],
  ["behind", "Behind"],
])("pace label %s", (status, label) => {
  const f = focus("sbi-po", "SBI PO");
  f.pace = { ...f.pace, status, label };
  view(payload({ exams: [SBI], focusOf: f }));
  expect(screen.getByTestId("journey-pace-label")).toHaveTextContent(label);
  expect(screen.getByTestId("journey-pace-covered")).toHaveTextContent("42%");
  expect(screen.getByTestId("journey-pace-time")).toHaveTextContent("50%");
});

test("the projection never shows a date past the exam without saying so", () => {
  expect(projectionText({ status: "projected", finish_date: "2027-02-01", after_exam: true })).toMatch(/after your exam\.$/);
  expect(projectionText({ status: "projected", finish_date: "2026-12-01", after_exam: false })).not.toMatch(/after your exam/);
  expect(projectionText({ status: "not_enough_data" })).toBe("Not enough data yet to project a finish date.");
  const f = focus("sbi-po", "SBI PO");
  f.pace.projection = { status: "projected", finish_date: "2027-02-01", after_exam: true };
  view(payload({ exams: [SBI], focusOf: f }));
  expect(screen.getByTestId("journey-projection")).toHaveTextContent("after your exam");
});

test("the timeline with phases marks where you are", () => {
  view(payload({ exams: [SBI], focusOf: focus("sbi-po", "SBI PO") }));
  const stops = within(screen.getByTestId("journey-timeline-stops")).getAllByRole("listitem");
  expect(stops).toHaveLength(7); // start + 5 phases + exam day
  expect(within(screen.getByTestId("journey-stop-phase-Coverage")).getByTestId("journey-you-are-here")).toBeInTheDocument();
  expect(screen.getAllByTestId("journey-you-are-here")).toHaveLength(1);
  expect(screen.getByTestId("journey-mocks-taken")).toHaveTextContent("3");
  expect(screen.getByTestId("journey-rounds-done")).toHaveTextContent("1");
});

test("the timeline without phases is start, today, exam day", () => {
  const f = focus("sbi-po", "SBI PO");
  f.timeline = { ...f.timeline, phases: [] };
  view(payload({ exams: [SBI], focusOf: f }));
  const stops = within(screen.getByTestId("journey-timeline-stops")).getAllByRole("listitem");
  expect(stops.map((li) => li.getAttribute("data-testid"))).toEqual([
    "journey-stop-start", "journey-stop-today", "journey-stop-exam",
  ]);
  expect(within(screen.getByTestId("journey-stop-today")).getByTestId("journey-you-are-here")).toBeInTheDocument();
});

test("the subject table flags a neglected subject and links out per subject", () => {
  view(payload({ exams: [SBI], focusOf: focus("sbi-po", "SBI PO") }));
  expect(screen.getAllByTestId("journey-neglected-eng").length).toBeGreaterThan(0);
  expect(screen.queryByTestId("journey-neglected-quant")).toBeNull();
  const row = screen.getByTestId("journey-subject-eng");
  expect(row).toHaveTextContent("30 days ago");
  expect(within(row).getByTestId("journey-roadmap-link-eng")).toHaveAttribute("href", "/app/study/progress?subject=eng");
  expect(within(row).getByTestId("journey-arrange-link-eng")).toHaveAttribute(
    "href", "/app/study/plan?tab=arrange&subject_id=sub-eng",
  );
});

test("the mobile layout renders: a scrolling strip, subject cards and a stacked timeline", () => {
  view(payload({ exams: [SBI, IBPS], focusOf: focus("sbi-po", "SBI PO") }));
  expect(screen.getByTestId("journey-strip").className).toMatch(/overflow-x-auto/);
  const cards = screen.getByTestId("journey-subject-cards");
  expect(cards.className).toMatch(/sm:hidden/);
  expect(within(cards).getAllByRole("listitem")).toHaveLength(2);
  expect(screen.getByTestId("journey-subject-table").className).toMatch(/hidden.*sm:table/);
  expect(screen.getByTestId("journey-timeline-stops").className).toMatch(/flex-col.*sm:flex-row/);
});

test("next actions link to real routes", () => {
  const actions = [
    { kind: "due_revision", count: 4 },
    { kind: "neglected_subject", name: "English", group_key: "eng", days: 30 },
    { kind: "weak_topics", count: 2, topic_id: "t-1", name: "Ratio" },
    { kind: "next_topic", topic_id: "t-2", name: "Syllogism" },
    { kind: "take_mock", days: 20 },
  ];
  const links = actions.map(actionLink);
  expect(links.map((l) => l.to)).toEqual([
    "/app/study/revision",
    "/app/study/progress?subject=eng",
    "/app/study/topics/t-1",
    "/app/study/plan?tab=arrange&topic_id=t-2",
    "/app/study/mocks",
  ]);
  // Every target is a path the app's router declares (read from its source).
  const source = fs.readFileSync(path.join(__dirname, "../../routes/appRoutes.jsx"), "utf8");
  const declared = [...source.matchAll(/path="([^"]+)"/g)].map((m) =>
    m[1].startsWith("/") ? m[1] : `/app/study/${m[1]}`,
  );
  links.forEach((l) => {
    const target = l.to.split("?")[0];
    const hit = declared.some((d) => new RegExp(`^${d.replace(/:[^/]+/g, "[^/]+")}$`).test(target));
    expect([target, hit]).toEqual([target, true]);
  });
  expect(actionLink({ kind: "unknown" })).toBeNull();

  view(payload({ exams: [SBI], focusOf: focus("sbi-po", "SBI PO") }));
  expect(screen.getByTestId("journey-action-0")).toHaveAttribute("href", "/app/study/revision");
  expect(screen.getByTestId("journey-action-0")).toHaveTextContent("Revise 4 items due today");
});

test("the Pro tile shows only when the server says subscriptions are on", () => {
  const { unmount } = view(payload({ exams: [SBI], focusOf: focus("sbi-po", "SBI PO"), addTile: false }));
  expect(screen.queryByTestId("journey-add-exam")).toBeNull();
  unmount();
  view(payload({ exams: [SBI], focusOf: focus("sbi-po", "SBI PO"), addTile: true }));
  expect(screen.getByTestId("journey-add-exam")).toHaveTextContent("Add another exam (Pro)");
  expect(screen.getByTestId("journey-add-exam")).toHaveAttribute("href", "/app/pricing");
});

test("a not-ready exam shows what works today, never an error", () => {
  const f = focus("rbi-grade-b", "RBI Grade B", { planner_ready: false });
  ["pace", "timeline", "subjects", "actions"].forEach((k) => {
    f[k] = { available: false, reason: "syllabus_coming_soon" };
  });
  view(payload({ exams: [SBI, RBI], focusOf: f }));
  const box = screen.getByTestId("journey-not-ready");
  expect(box).toHaveTextContent("Syllabus coming soon for RBI Grade B");
  expect(within(box).getByText("Previous year questions")).toHaveAttribute(
    "href", "/app/exam-intelligence/exams/rbi-grade-b",
  );
  expect(within(box).queryByText("Mock tests")).toBeNull();
  expect(screen.queryByRole("alert")).toBeNull();
  expect(screen.getByTestId("on-track-card")).toBeInTheDocument();
});

test("one unavailable section does not take the others down", () => {
  const f = focus("sbi-po", "SBI PO", { timeline: { available: false }, verdict: { available: false } });
  view(payload({ exams: [SBI], focusOf: f, shared: { available: false } }));
  expect(screen.getByTestId("journey-timeline-unavailable")).toBeInTheDocument();
  expect(screen.getByTestId("journey-verdict-unavailable")).toBeInTheDocument();
  expect(screen.getByTestId("journey-shared-unavailable")).toBeInTheDocument();
  expect(screen.getByTestId("journey-pace")).toBeInTheDocument();
  expect(screen.getByTestId("journey-subjects")).toBeInTheDocument();
});

test("load failure offers a retry; no tracked exam points to the Plan page", async () => {
  api.get.mockRejectedValueOnce(new Error("down"));
  api.get.mockResolvedValueOnce(payload({ exams: [], focusOf: null }));
  render(<MemoryRouter><Journey /></MemoryRouter>);
  fireEvent.click(await screen.findByTestId("journey-retry"));
  expect(await screen.findByTestId("journey-no-exam")).toHaveTextContent("Choose your exam");
});

test("clash text for the same day", () => {
  expect(clashText({ exams: ["A", "B"], days_apart: 0 })).toBe("A and B are on the same day. Your plan follows your primary exam.");
});
