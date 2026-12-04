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
  cutoffChartPhases,
  streamOptions,
} = require("./ExamIntelligenceTab");

const PRELIMS = { phase_slug: "prelims", phase_name: "Prelims", phase_order: 1 };
const MAINS = { phase_slug: "mains", phase_name: "Mains", phase_order: 2 };
const OVERALL = { phase_slug: null, phase_name: null, phase_order: null };

function payload(cutoffSeries, vacancySeries = { total: [], by_category: {} }) {
  return {
    available: true,
    competition_series: [],
    cutoff_series: cutoffSeries,
    vacancy_series: vacancySeries,
    topics: [],
    verified_pyq_counts: {},
    pyq_papers: [],
    difficulty_heatmap: { verified_question_count: 0, buckets: [], rows: [] },
  };
}

async function renderCard(cutoffSeries, vacancySeries) {
  api.get.mockReset();
  api.get.mockResolvedValue(payload(cutoffSeries, vacancySeries));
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

// ── EI-VC-2: streams, horizontal categories, qualifying marks, score basis ──

const GEN = { stream_id: "st-gen", stream_key: "dr-general", stream_name: "DR General" };
const DEPR = { stream_id: "st-depr", stream_key: "dr-depr", stream_name: "DR DEPR" };
const PHASE_I = { phase_slug: "phase-i", phase_name: "Phase I", phase_order: 1 };
const PHASE_II = { phase_slug: "phase-ii", phase_name: "Phase II", phase_order: 2 };

// Two streams × two phases, every (phase, stream) present in 2024.
const TWO_STREAMS_TWO_PHASES = {
  general: [
    { year: 2023, marks: 58, ...PHASE_I, ...GEN },
    { year: 2024, marks: 60, ...PHASE_I, ...GEN },
    { year: 2024, marks: 150, ...PHASE_II, ...GEN },
    { year: 2024, marks: 70, ...PHASE_I, ...DEPR },
    { year: 2024, marks: 160, ...PHASE_II, ...DEPR },
  ],
  obc: [
    { year: 2024, marks: 55, ...PHASE_I, ...GEN },
    { year: 2024, marks: 65, ...PHASE_I, ...DEPR },
  ],
};

describe("cutoffChartPhases with streams", () => {
  test("groups by (phase, stream): two streams of one phase/year never overwrite", () => {
    const groups = cutoffChartPhases(TWO_STREAMS_TWO_PHASES);
    expect(groups.map((g) => [g.phaseKey, g.streamKey])).toEqual([
      ["phase-i", "dr-depr"],
      ["phase-i", "dr-general"],
      ["phase-ii", "dr-depr"],
      ["phase-ii", "dr-general"],
    ]);
    const byKey = Object.fromEntries(groups.map((g) => [g.key, g.rows]));
    expect(byKey["phase-i--dr-general"]).toEqual([
      { year: 2023, general: 58 },
      { year: 2024, general: 60, obc: 55 },
    ]);
    expect(byKey["phase-i--dr-depr"]).toEqual([{ year: 2024, general: 70, obc: 65 }]);
    expect(byKey["phase-ii--dr-general"]).toEqual([{ year: 2024, general: 150 }]);
    expect(byKey["phase-ii--dr-depr"]).toEqual([{ year: 2024, general: 160 }]);
    expect(groups[1].streamLabel).toBe("DR General");
  });

  test("qualifying-only points get their own series key, not the merit one", () => {
    const [group] = cutoffChartPhases({
      general: [{ year: 2024, marks: 60, ...PHASE_I }],
      sc: [{ year: 2024, marks: 33, qualifying_only: true, ...PHASE_I }],
    });
    expect(group.categories).toEqual(["general"]);
    expect(group.qualifyingCategories).toEqual(["sc"]);
    expect(group.rows).toEqual([{ year: 2024, general: 60, sc__qualifying: 33 }]);
  });

  test("stream options: named streams by name, exam-wide last; none when only one", () => {
    expect(streamOptions(TWO_STREAMS_TWO_PHASES, undefined).map((o) => o.label)).toEqual([
      "DR DEPR",
      "DR General",
    ]);
    expect(
      streamOptions({ general: [{ year: 2024, marks: 1, ...PHASE_I }] }, {
        total: [{ year: 2024, count: 5, ...GEN }],
      }).map((o) => o.label)
    ).toEqual(["DR General", "All streams"]);
    expect(streamOptions({ general: [{ year: 2024, marks: 1, ...PHASE_I, ...GEN }] }, undefined)).toEqual([]);
  });
});

describe("cutoff history card with streams", () => {
  test("stream selector defaults to the first stream by name and switches the chart", async () => {
    const card = await renderCard(TWO_STREAMS_TWO_PHASES);
    const select = screen.getByLabelText("Stream");
    expect(select).toHaveValue("dr-depr");
    // Default phase = final stage of the selected stream.
    expect(card.getByRole("tab", { name: "Phase II" })).toHaveAttribute("aria-selected", "true");
    expect(chartRows(card)).toEqual([{ year: 2024, general: 160 }]);

    fireEvent.click(card.getByRole("tab", { name: "Phase I" }));
    expect(chartRows(card)).toEqual([{ year: 2024, general: 70, obc: 65 }]);

    fireEvent.change(select, { target: { value: "dr-general" } });
    fireEvent.click(card.getByRole("tab", { name: "Phase I" }));
    expect(chartRows(card)).toEqual([
      { year: 2023, general: 58 },
      { year: 2024, general: 60, obc: 55 },
    ]);
  });

  test("no stream selector for a single-stream exam", async () => {
    await renderCard(TWO_PHASES_SAME_YEAR);
    expect(screen.queryByTestId("stream-selector")).not.toBeInTheDocument();
  });

  test("horizontal categories are offered and hidden until picked", async () => {
    const card = await renderCard({
      general: [{ year: 2024, marks: 60, ...PRELIMS }],
      pwbd_1: [{ year: 2024, marks: 40, ...PRELIMS }],
      esm: [{ year: 2024, marks: 45, ...PRELIMS }],
    });
    expect(card.getByTestId("cutoff-category-pwbd_1")).toHaveTextContent("PwBD-1");
    expect(card.getByTestId("cutoff-category-esm")).toHaveAttribute("aria-pressed", "false");
    expect(card.queryByTestId("line-pwbd_1")).not.toBeInTheDocument();
    expect(card.getByTestId("line-general")).toBeInTheDocument();

    fireEvent.click(card.getByTestId("cutoff-category-pwbd_1"));
    expect(card.getByTestId("line-pwbd_1")).toHaveTextContent("PwBD-1");
    expect(card.getByTestId("line-general")).toBeInTheDocument();
  });

  test("a qualifying-only entry renders as a labelled qualifying line", async () => {
    const card = await renderCard({
      general: [{ year: 2024, marks: 60, ...PRELIMS }],
      sc: [{ year: 2024, marks: 33, qualifying_only: true, ...PRELIMS }],
    });
    expect(card.queryByTestId("line-sc")).not.toBeInTheDocument();
    expect(card.getByTestId("line-sc__qualifying")).toHaveTextContent("SC · qualifying mark");
  });

  test("normalised marks carry the compare-with-care badge; raw marks do not", async () => {
    let card = await renderCard({
      general: [{ year: 2024, marks: 150, score_basis: "normalised", ...PRELIMS }],
    });
    expect(card.getByTestId("cutoff-normalised-badge")).toHaveTextContent(
      "Normalised marks — compare across years with care"
    );
    document.body.innerHTML = "";
    card = await renderCard({ general: [{ year: 2024, marks: 150, score_basis: "raw", ...PRELIMS }] });
    expect(card.queryByTestId("cutoff-normalised-badge")).not.toBeInTheDocument();
  });

  test("vacancies follow the selected stream", async () => {
    await renderCard(TWO_STREAMS_TWO_PHASES, {
      total: [
        { year: 2024, count: 10, ...DEPR },
        { year: 2024, count: 40, ...GEN },
      ],
      by_category: { general: [{ year: 2024, count: 20, ...GEN }] },
    });
    const vacancy = within(screen.getByTestId("vacancy-history-card"));
    const bars = () => JSON.parse(vacancy.getByTestId("bar-chart").getAttribute("data-rows"));
    expect(bars()).toEqual([{ year: 2024, vacancies: 10 }]);
    expect(vacancy.queryByTestId("vacancy-category-tiles")).not.toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Stream"), { target: { value: "dr-general" } });
    expect(bars()).toEqual([{ year: 2024, vacancies: 40 }]);
    expect(vacancy.getByTestId("vacancy-category-tiles")).toHaveTextContent("20");
  });
});
