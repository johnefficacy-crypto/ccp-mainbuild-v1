import React from "react";
import { fireEvent, render, screen, within } from "@testing-library/react";

jest.mock("react-router-dom", () => ({ useNavigate: () => jest.fn() }));
jest.mock("../../lib/api", () => ({ api: { get: jest.fn(), post: jest.fn() } }));
// recharts draws nothing in jsdom (zero-size container), so expose what the
// chart was GIVEN: its rows and one marker per category line.
jest.mock("recharts", () => {
  const React = require("react");
  const Passthrough = ({ children }) => <div>{children}</div>;
  const Nothing = () => null;
  return {
    ResponsiveContainer: Passthrough,
    LineChart: ({ data, children }) => (
      <div data-testid="line-chart" data-rows={JSON.stringify(data)}>
        {children}
      </div>
    ),
    Line: ({ dataKey, name }) => <span data-testid={`line-${dataKey}`}>{name}</span>,
    BarChart: Passthrough,
    Bar: Nothing,
    CartesianGrid: Nothing,
    Legend: Nothing,
    Tooltip: Nothing,
    XAxis: Nothing,
    YAxis: Nothing,
  };
});
const { api } = require("../../lib/api");
const { default: ExamIntelligenceTab, cutoffChartPhases } = require("./ExamIntelligenceTab");

const PRELIMS = { phase_slug: "prelims", phase_name: "Prelims", phase_order: 1 };
const MAINS = { phase_slug: "mains", phase_name: "Mains", phase_order: 2 };
const OVERALL = { phase_slug: null, phase_name: null, phase_order: null };

function payload(cutoffSeries) {
  return {
    available: true,
    competition_series: [],
    cutoff_series: cutoffSeries,
    vacancy_series: { total: [], by_category: {} },
    topics: [],
    verified_pyq_counts: {},
    pyq_papers: [],
    difficulty_heatmap: { verified_question_count: 0, buckets: [], rows: [] },
  };
}

async function renderCard(cutoffSeries) {
  api.get.mockReset();
  api.get.mockResolvedValue(payload(cutoffSeries));
  render(<ExamIntelligenceTab examSlug="upsc-cse" />);
  return within(await screen.findByTestId("cutoff-trend-card"));
}

function chartRows(card) {
  return JSON.parse(card.getByTestId("line-chart").getAttribute("data-rows"));
}

const TWO_PHASES_SAME_YEAR = {
  general: [
    { year: 2022, marks: 88.22, ...PRELIMS },
    { year: 2023, marks: 75.41, ...PRELIMS },
    { year: 2023, marks: 741, ...MAINS },
  ],
  obc: [
    { year: 2023, marks: 74.75, ...PRELIMS },
    { year: 2023, marks: 712, ...MAINS },
  ],
};

describe("cutoffChartPhases", () => {
  test("keys points by (year, phase): same-year phases never overwrite each other", () => {
    const phases = cutoffChartPhases(TWO_PHASES_SAME_YEAR);
    expect(phases.map((p) => p.key)).toEqual(["prelims", "mains"]);
    expect(phases[0].rows).toEqual([
      { year: 2022, general: 88.22 },
      { year: 2023, general: 75.41, obc: 74.75 },
    ]);
    expect(phases[1].rows).toEqual([{ year: 2023, general: 741, obc: 712 }]);
  });

  test("orders by stage order, not by name or arrival order", () => {
    const phases = cutoffChartPhases({
      general: [
        { year: 2023, marks: 1, phase_slug: "interview", phase_name: "Interview", phase_order: 3 },
        { year: 2023, marks: 2, ...MAINS },
        { year: 2023, marks: 3, ...PRELIMS },
      ],
    });
    expect(phases.map((p) => p.label)).toEqual(["Prelims", "Mains", "Interview"]);
  });

  test("a null phase is 'Overall'; a slug with no name is humanised", () => {
    const phases = cutoffChartPhases({
      general: [
        { year: 2023, marks: 960, ...OVERALL },
        { year: 2023, marks: 50, phase_slug: "tier-1", phase_name: null, phase_order: 1 },
      ],
    });
    expect(phases.map((p) => p.label)).toEqual(["Overall", "Tier 1"]);
  });

  test("empty or missing series yields no phases", () => {
    expect(cutoffChartPhases({})).toEqual([]);
    expect(cutoffChartPhases(undefined)).toEqual([]);
  });
});

describe("cutoff history card", () => {
  test("two phases in the same year both render, one per tab; final stage is the default", async () => {
    const card = await renderCard(TWO_PHASES_SAME_YEAR);

    const tabs = card.getAllByRole("tab");
    expect(tabs.map((t) => t.textContent)).toEqual(["Prelims", "Mains"]);

    // Default tab = highest stage order (Mains).
    expect(card.getByRole("tab", { name: "Mains" })).toHaveAttribute("aria-selected", "true");
    expect(card.getByRole("tab", { name: "Prelims" })).toHaveAttribute("aria-selected", "false");
    expect(chartRows(card)).toEqual([{ year: 2023, general: 741, obc: 712 }]);

    // The Prelims 2023 row is still there — not overwritten by Mains 2023.
    fireEvent.click(card.getByRole("tab", { name: "Prelims" }));
    expect(card.getByRole("tab", { name: "Prelims" })).toHaveAttribute("aria-selected", "true");
    expect(chartRows(card)).toEqual([
      { year: 2022, general: 88.22 },
      { year: 2023, general: 75.41, obc: 74.75 },
    ]);
    // Category lines are unchanged within a tab.
    expect(card.getByTestId("line-general")).toHaveTextContent("General");
    expect(card.getByTestId("line-obc")).toHaveTextContent("OBC");
  });

  test("arrow keys move between phase tabs", async () => {
    const card = await renderCard(TWO_PHASES_SAME_YEAR);
    fireEvent.keyDown(card.getByRole("tab", { name: "Mains" }), { key: "ArrowLeft" });
    expect(card.getByRole("tab", { name: "Prelims" })).toHaveAttribute("aria-selected", "true");
    expect(card.getByRole("tabpanel")).toHaveAttribute("data-phase", "Prelims");
  });

  test("single-phase data renders the chart with no tabs", async () => {
    const card = await renderCard({
      general: [
        { year: 2022, marks: 88.22, ...PRELIMS },
        { year: 2023, marks: 75.41, ...PRELIMS },
      ],
    });
    expect(card.queryByRole("tablist")).not.toBeInTheDocument();
    expect(card.queryByRole("tab")).not.toBeInTheDocument();
    expect(chartRows(card)).toEqual([
      { year: 2022, general: 88.22 },
      { year: 2023, general: 75.41 },
    ]);
  });

  test("a null phase is labelled Overall", async () => {
    const card = await renderCard({
      general: [
        { year: 2023, marks: 960, ...OVERALL },
        { year: 2023, marks: 741, ...MAINS },
      ],
    });
    expect(card.getAllByRole("tab").map((t) => t.textContent)).toEqual(["Overall", "Mains"]);
    fireEvent.click(card.getByRole("tab", { name: "Overall" }));
    expect(chartRows(card)).toEqual([{ year: 2023, general: 960 }]);
  });

  test("no cutoff rows keeps the empty state and renders no tabs", async () => {
    const card = await renderCard({});
    expect(card.getByText("No verified cutoff rows yet.")).toBeInTheDocument();
    expect(card.queryByRole("tablist")).not.toBeInTheDocument();
  });
});
