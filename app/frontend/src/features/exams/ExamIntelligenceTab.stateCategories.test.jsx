import React from "react";
import { cleanup, render, screen, within } from "@testing-library/react";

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
    Line: ({ dataKey, name, stroke }) => (
      <span data-testid={`line-${dataKey}`} data-stroke={stroke}>
        {name}
      </span>
    ),
    BarChart: ({ data, children }) => (
      <div data-testid="bar-chart" data-rows={JSON.stringify(data)}>
        {children}
      </div>
    ),
    Bar: Nothing,
    CartesianGrid: Nothing,
    Legend: Nothing,
    Tooltip: Nothing,
    XAxis: Nothing,
    YAxis: Nothing,
  };
});
const { api } = require("../../lib/api");
const {
  default: ExamIntelligenceTab,
  categoryColor,
  categoryLabel,
  compareCategories,
} = require("./ExamIntelligenceTab");

const PRELIMS = { phase_slug: "prelims", phase_name: "Prelims", phase_order: 1 };

// CAT-STATE-1 (CS-e): state-scoped codes take their label from the API's
// category_labels, sort after the central five, and always get a colour.
const SERIES = {
  st: [{ year: 2024, marks: 90, ...PRELIMS }],
  ka_2a: [{ year: 2024, marks: 110, ...PRELIMS }],
  general: [{ year: 2024, marks: 120, ...PRELIMS }],
  obc: [{ year: 2024, marks: 105, ...PRELIMS }],
  ka_3b: [{ year: 2024, marks: 108, ...PRELIMS }],
  sc: [{ year: 2024, marks: 95, ...PRELIMS }],
  ews: [{ year: 2024, marks: 115, ...PRELIMS }],
};
const LABELS = {
  ka_2a: { label: "Category 2A (Karnataka)", axis: "vertical" },
  ka_3b: { label: "Category 3B (Karnataka)", axis: "vertical" },
  general: { label: "General", axis: "vertical" },
};

async function renderCard(labels = LABELS) {
  api.get.mockReset();
  api.get.mockResolvedValue({
    available: true,
    competition_series: [],
    cutoff_series: SERIES,
    vacancy_series: { total: [], by_category: { ka_2a: [{ year: 2024, count: 12 }] } },
    category_labels: labels,
    pyq_papers: [],
    difficulty_heatmap: { verified_question_count: 0, buckets: [], rows: [] },
  });
  render(<ExamIntelligenceTab examSlug="kpsc-kas" />);
  return within(await screen.findByTestId("cutoff-trend-card"));
}

const KA_CODES = ["ka_c1", "ka_2a", "ka_2b", "ka_3a", "ka_3b"];

async function renderKarnataka() {
  const series = { general: [{ year: 2024, marks: 120, ...PRELIMS }] };
  KA_CODES.forEach((c, i) => {
    series[c] = [{ year: 2024, marks: 100 + i, ...PRELIMS }];
  });
  api.get.mockReset();
  api.get.mockResolvedValue({
    available: true,
    competition_series: [],
    cutoff_series: series,
    vacancy_series: { total: [], by_category: {} },
    category_labels: {},
    pyq_papers: [],
    difficulty_heatmap: { verified_question_count: 0, buckets: [], rows: [] },
  });
  render(<ExamIntelligenceTab examSlug="kpsc-kas" />);
  return within(await screen.findByTestId("cutoff-trend-card"));
}

describe("state-scoped categories", () => {
  test("the API label renders and the upper-cased code never does", async () => {
    const card = await renderCard();
    expect(card.getByTestId("line-ka_2a")).toHaveTextContent("Category 2A (Karnataka)");
    expect(screen.getAllByText(/Category 2A \(Karnataka\)/).length).toBeGreaterThan(0);
    expect(screen.queryByText(/KA_2A/)).not.toBeInTheDocument();
  });

  test("a state code gets a defined colour on the chart", async () => {
    const card = await renderCard();
    expect(card.getByTestId("line-ka_2a").getAttribute("data-stroke")).toMatch(/^#[0-9A-F]{6}$/i);
    expect(categoryColor("general")).toBe("#54794E");
  });

  test("general plus five Karnataka codes draw six distinct colours", async () => {
    const card = await renderKarnataka();
    const strokes = ["general", ...KA_CODES].map((c) =>
      card.getByTestId(`line-${c}`).getAttribute("data-stroke")
    );
    strokes.forEach((s) => expect(s).toMatch(/^#[0-9A-F]{6}$/i));
    expect(new Set(strokes).size).toBe(6);
  });

  test("the same input gives the same colours on re-render", async () => {
    const strokesOf = (card) =>
      ["general", ...KA_CODES].map((c) => card.getByTestId(`line-${c}`).getAttribute("data-stroke"));
    const first = strokesOf(await renderKarnataka());
    cleanup();
    const second = strokesOf(await renderKarnataka());
    expect(second).toEqual(first);
  });

  test("br_ebc never takes a central category's colour", () => {
    const central = ["general", "obc", "sc", "st", "ews"].map((c) => categoryColor(c));
    expect(central.includes(categoryColor("br_ebc", ["br_ebc"]))).toBe(false);
    expect(central.includes(categoryColor("br_ebc"))).toBe(false);
  });

  test("central five keep their order; state codes follow, by label", async () => {
    const card = await renderCard();
    const order = within(card.getByTestId("cutoff-category-selector"))
      .getAllByRole("button")
      .map((el) => el.getAttribute("data-testid").replace("cutoff-category-", ""));
    expect(order).toEqual(["general", "ews", "obc", "sc", "st", "ka_2a", "ka_3b"]);
  });

  test("label falls back to the local map, then the upper-cased code", () => {
    expect(categoryLabel("ka_2a", LABELS)).toBe("Category 2A (Karnataka)");
    expect(categoryLabel("obc", {})).toBe("OBC");
    expect(categoryLabel("xx_new", undefined)).toBe("XX_NEW");
    expect(["st", "general", "ka_3b", "ka_2a", "pwbd_1"].sort((a, b) => compareCategories(a, b, LABELS)))
      .toEqual(["general", "st", "ka_2a", "ka_3b", "pwbd_1"]);
  });
});
