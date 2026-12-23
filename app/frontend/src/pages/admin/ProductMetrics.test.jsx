import React from "react";
import { MemoryRouter } from "react-router-dom";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";

const mockService = { funnel: jest.fn(), daily: jest.fn(), retention: jest.fn() };
jest.mock("../../services/studyToolsService", () => ({
  __esModule: true,
  adminProductMetricsService: {
    funnel: (...a) => mockService.funnel(...a),
    daily: (...a) => mockService.daily(...a),
    retention: (...a) => mockService.retention(...a),
  },
}));
// jsdom has no layout, so recharts draws nothing; a stand-in shows what was asked for.
jest.mock("recharts", () => {
  const Pass = ({ children }) => <div>{children}</div>;
  return {
    __esModule: true,
    ResponsiveContainer: Pass,
    LineChart: ({ children, data }) => <div data-testid="line-chart" data-points={data.length}>{children}</div>,
    Line: ({ name }) => <span>{name}</span>,
    CartesianGrid: () => null,
    Legend: () => null,
    Tooltip: () => null,
    XAxis: () => null,
    YAxis: () => null,
  };
});

const ProductMetrics = require("./ProductMetrics").default;

const FUNNEL = {
  days: 7,
  rows: [
    { step: "signup_started", total: 200, share_of_signups: null },
    { step: "signed_up", total: 80, share_of_signups: 1 },
    { step: "consent_accepted", total: 76, share_of_signups: 0.95 },
    { step: "onboarding_completed", total: 60, share_of_signups: 0.75 },
    { step: "target_exam_set", total: 50, share_of_signups: 0.625 },
    { step: "plan_generated", total: 40, share_of_signups: 0.5 },
    { step: "first_practice_or_mock", total: 20, share_of_signups: 0.25 },
  ],
};
const day = (d, over = {}) => ({
  day: d, signups: 0, active_learners: 0, mocks_started: 0, mocks_submitted: 0, ai_messages_model: 0,
  ai_messages_limited: 0, otp_requested: 0, otp_verified: 0, otp_failed: 0, trials_started: 0,
  upgrade_prompts_shown: 0, checkouts_started: 0, payments_succeeded: 0, ...over,
});
const DAILY = {
  rows: [
    day("2026-12-21", { signups: 3, otp_requested: 10, otp_verified: 8, otp_failed: 1, trials_started: 2, upgrade_prompts_shown: 7 }),
    day("2026-12-22", { signups: 5, otp_requested: 10, otp_verified: 7, otp_failed: 2, checkouts_started: 3, payments_succeeded: 1 }),
  ],
};
const RETENTION = {
  rows: [
    { cohort_week: "2026-12-14", signups: 40, d1_due: 40, d1_active: 10, d1_share: 0.25, d7_due: 20, d7_active: 2, d7_share: 0.1, d30_due: 0, d30_active: 0, d30_share: null },
  ],
};

function renderPage() {
  return render(<MemoryRouter><ProductMetrics /></MemoryRouter>);
}

beforeEach(() => {
  mockService.funnel.mockReset().mockResolvedValue(FUNNEL);
  mockService.daily.mockReset().mockResolvedValue(DAILY);
  mockService.retention.mockReset().mockResolvedValue(RETENTION);
});

test("renders each section: funnel, daily, retention, OTP and Pro", async () => {
  renderPage();
  expect(screen.getByRole("heading", { level: 1, name: "Product metrics" })).toBeInTheDocument();

  const funnel = within(screen.getByTestId("pm-funnel"));
  expect(await funnel.findByTestId("pm-funnel-signup_started")).toHaveTextContent("Started sign-up");
  expect(funnel.getByTestId("pm-funnel-signup_started")).toHaveTextContent("200");
  expect(funnel.getByTestId("pm-funnel-signup_started")).not.toHaveTextContent("%"); // attempts, not people
  expect(funnel.getByTestId("pm-funnel-onboarding_completed")).toHaveTextContent("60 · 75%");
  expect(funnel.getByTestId("pm-funnel-first_practice_or_mock")).toHaveTextContent("First practice or mock");
  expect(within(funnel.getByTestId("pm-funnel-steps")).getAllByRole("listitem")).toHaveLength(7);

  const daily = within(screen.getByTestId("pm-daily"));
  expect(await daily.findByTestId("pm-chart-signups")).toHaveTextContent("Active learners");
  expect(daily.getByTestId("pm-chart-mocks")).toHaveTextContent("Submitted");
  expect(daily.getByTestId("pm-chart-ai")).toHaveTextContent("Limited");
  expect(daily.getAllByTestId("line-chart")[0]).toHaveAttribute("data-points", "2");

  const table = await screen.findByTestId("pm-retention-table");
  const cells = within(table).getAllByRole("cell").map((c) => c.textContent);
  expect(cells).toEqual(["40", "25%", "10%", "—"]); // day 30 not due yet: a dash, not 0%

  expect(await screen.findByTestId("pm-otp-rate")).toHaveTextContent("15 verified of 20 requested (75%), 3 failed.");
  expect(screen.getByTestId("pm-chart-otp")).toHaveTextContent("Requested");

  expect(screen.getByTestId("pm-pro-trials")).toHaveTextContent("2");
  expect(screen.getByTestId("pm-pro-prompts")).toHaveTextContent("7");
  expect(screen.getByTestId("pm-pro-checkouts")).toHaveTextContent("3");
  expect(screen.getByTestId("pm-pro-payments")).toHaveTextContent("1");

  expect(mockService.funnel).toHaveBeenCalledWith(7);
  expect(mockService.daily).toHaveBeenCalledWith(30);
  expect(mockService.retention).toHaveBeenCalledWith(8);
});

test("switching the funnel to 30 days reloads only the funnel", async () => {
  renderPage();
  await screen.findByTestId("pm-funnel-signed_up");
  fireEvent.click(screen.getByRole("button", { name: "Last 30 days" }));
  await waitFor(() => expect(mockService.funnel).toHaveBeenLastCalledWith(30));
  expect(screen.getByRole("button", { name: "Last 30 days" })).toHaveAttribute("aria-pressed", "true");
  expect(mockService.daily).toHaveBeenCalledTimes(1);
});

test("an empty period says so instead of drawing empty charts", async () => {
  mockService.funnel.mockResolvedValue({ rows: FUNNEL.rows.map((r) => ({ ...r, total: 0, share_of_signups: null })) });
  mockService.retention.mockResolvedValue({ rows: [] });
  renderPage();
  await waitFor(() => expect(screen.getAllByText("No events in this period yet.")).toHaveLength(2));
  expect(screen.queryByTestId("pm-funnel-steps")).toBeNull();
  expect(screen.queryByTestId("pm-retention-table")).toBeNull();
});

test("one section failing shows its error and leaves the others up", async () => {
  mockService.retention.mockRejectedValue(new Error("Request failed"));
  renderPage();
  expect(await within(screen.getByTestId("pm-retention")).findByRole("alert")).toHaveTextContent("Request failed");
  expect(await screen.findByTestId("pm-funnel-signed_up")).toBeInTheDocument();
  expect(screen.getByTestId("pm-pro-trials")).toBeInTheDocument();
});
