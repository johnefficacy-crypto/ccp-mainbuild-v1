/**
 * EI-VC-5 — advertised vacancies (VC-D29) and "cutoffs not published"
 * (VC-D30) on the aspirant Exam Intelligence tab.
 */
import React from "react";
import { fireEvent, render, screen, within } from "@testing-library/react";

jest.mock("react-router-dom", () => ({ useNavigate: () => jest.fn() }));
jest.mock("../../lib/api", () => ({ api: { get: jest.fn(), post: jest.fn() } }));
// recharts draws nothing in jsdom: expose what each chart element was GIVEN.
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
    Bar: ({ dataKey, name, fill, stroke, strokeDasharray, stackId }) => (
      <span
        data-testid={`bar-${dataKey}`}
        data-name={name}
        data-fill={fill}
        data-stroke={stroke || ""}
        data-dash={strokeDasharray || ""}
        data-stack={stackId || ""}
      />
    ),
    Legend: () => <span data-testid="chart-legend" />,
    Tooltip: ({ content }) =>
      content ? <span data-testid="chart-tooltip" data-content={content.type.name} /> : null,
    CartesianGrid: Nothing,
    XAxis: Nothing,
    YAxis: Nothing,
  };
});
const { api } = require("../../lib/api");
const {
  default: ExamIntelligenceTab,
  ADVERTISED_LABEL,
  ADVERTISED_TOOLTIP,
  VacancyTooltip,
  cutoffNotices,
  cutoffNoticeText,
  noticeAppliesToPhase,
  vacancyBars,
} = require("./ExamIntelligenceTab");

const PRELIMS = { phase_slug: "prelims", phase_name: "Prelims", phase_order: 1 };
const MAINS = { phase_slug: "mains", phase_name: "Mains", phase_order: 2 };

function payload({ cutoffs = {}, vacancies = { total: [], by_category: {} }, series = [] } = {}) {
  return {
    available: true,
    competition_series: series,
    cutoff_series: cutoffs,
    vacancy_series: vacancies,
    topics: [],
    verified_pyq_counts: {},
    pyq_papers: [],
    difficulty_heatmap: { verified_question_count: 0, buckets: [], rows: [] },
  };
}

async function renderTab(data) {
  api.get.mockReset();
  api.get.mockResolvedValue(payload(data));
  render(<ExamIntelligenceTab examSlug="ifsca-grade-a" />);
  return {
    cutoff: within(await screen.findByTestId("cutoff-trend-card")),
    vacancy: within(screen.getByTestId("vacancy-history-card")),
  };
}

function rows(scope, testId) {
  return JSON.parse(scope.getByTestId(testId).getAttribute("data-rows"));
}

// A cycle-level competition_series entry, as competition.py emits it.
function cycleEntry(year, { phases = [], body = "IFSCA", stream = null } = {}) {
  return {
    cycle_id: `cyc-${year}`,
    cycle_year: year,
    phase_slug: null,
    stream_key: stream,
    vacancy_total: null,
    vacancy_basis: null,
    cutoffs_status: {
      status: "not_published",
      note: "Checked the results page and the notices archive.",
      phases,
      conducting_body: body,
    },
  };
}

// ── VC-D29: advertised vacancies ────────────────────────────────────────────

describe("vacancyBars", () => {
  test("an advertised point gets its own series key; final and unset stay 'vacancies'", () => {
    expect(
      vacancyBars([
        { year: 2023, count: 40, vacancy_basis: "final" },
        { year: 2024, count: 25, vacancy_basis: "advertised" },
        { year: 2025, count: 30 },
      ])
    ).toEqual([
      { year: 2023, vacancies: 40 },
      { year: 2024, advertised: 25 },
      { year: 2025, vacancies: 30 },
    ]);
    expect(vacancyBars(undefined)).toEqual([]);
  });
});

describe("VacancyTooltip", () => {
  test("an advertised bar says the final figure was not published", () => {
    render(<VacancyTooltip active label={2024} payload={[{ dataKey: "vacancies", value: null }, { dataKey: "advertised", value: 1250 }]} />);
    const tip = screen.getByTestId("vacancy-tooltip");
    expect(tip).toHaveTextContent("2024");
    expect(tip).toHaveTextContent("1,250 vacancies");
    expect(tip).toHaveTextContent(ADVERTISED_TOOLTIP);
    expect(ADVERTISED_TOOLTIP).toBe("Advertised — final figure not published");
  });

  test("a final bar carries no advertised caveat; an inactive tooltip renders nothing", () => {
    const { rerender } = render(<VacancyTooltip active label={2023} payload={[{ dataKey: "vacancies", value: 40 }]} />);
    expect(screen.getByTestId("vacancy-tooltip")).toHaveTextContent("40 vacancies");
    expect(screen.getByTestId("vacancy-tooltip")).not.toHaveTextContent(ADVERTISED_TOOLTIP);
    rerender(<VacancyTooltip active={false} label={2023} payload={[{ dataKey: "vacancies", value: 40 }]} />);
    expect(screen.queryByTestId("vacancy-tooltip")).not.toBeInTheDocument();
  });
});

describe("vacancy history card", () => {
  test("advertised bars are a distinct, dashed series with the 'Advertised (notification)' legend", async () => {
    const { vacancy } = await renderTab({
      vacancies: {
        total: [
          { year: 2023, count: 40, vacancy_basis: "final" },
          { year: 2024, count: 25, vacancy_basis: "advertised" },
        ],
        by_category: {},
      },
    });
    expect(rows(vacancy, "bar-chart")).toEqual([
      { year: 2023, vacancies: 40 },
      { year: 2024, advertised: 25 },
    ]);
    const advertised = vacancy.getByTestId("bar-advertised");
    const final = vacancy.getByTestId("bar-vacancies");
    expect(advertised).toHaveAttribute("data-name", ADVERTISED_LABEL);
    expect(ADVERTISED_LABEL).toBe("Advertised (notification)");
    expect(advertised.getAttribute("data-fill")).not.toBe(final.getAttribute("data-fill"));
    expect(advertised.getAttribute("data-dash")).not.toBe("");
    expect(final.getAttribute("data-dash")).toBe("");
    // One bar a year: both series share a stack.
    expect(advertised.getAttribute("data-stack")).toBe(final.getAttribute("data-stack"));
    expect(vacancy.getByTestId("chart-legend")).toBeInTheDocument();
    expect(vacancy.getByTestId("chart-tooltip")).toHaveAttribute("data-content", "VacancyTooltip");
  });

  test("final-only history keeps one plain series and no legend", async () => {
    const { vacancy } = await renderTab({
      vacancies: { total: [{ year: 2024, count: 10, vacancy_basis: "final" }], by_category: {} },
    });
    expect(rows(vacancy, "bar-chart")).toEqual([{ year: 2024, vacancies: 10 }]);
    expect(vacancy.queryByTestId("bar-advertised")).not.toBeInTheDocument();
    expect(vacancy.queryByTestId("chart-legend")).not.toBeInTheDocument();
  });

  test("a category tile whose latest figure is advertised says so", async () => {
    const { vacancy } = await renderTab({
      vacancies: {
        total: [{ year: 2024, count: 25, vacancy_basis: "advertised" }],
        by_category: {
          general: [{ year: 2024, count: 12, vacancy_basis: "advertised" }],
          obc: [{ year: 2024, count: 7, vacancy_basis: "final" }],
        },
      },
    });
    const tiles = vacancy.getByTestId("vacancy-category-tiles");
    expect(tiles).toHaveTextContent("2024 · Advertised");
    expect(tiles.textContent.match(/Advertised/g)).toHaveLength(1);
  });
});

// ── VC-D30: cutoffs not published ───────────────────────────────────────────

describe("cutoff notices", () => {
  test("only cycle-level not_published entries become notices, by year", () => {
    const notices = cutoffNotices([
      cycleEntry(2024),
      cycleEntry(2022, { phases: [PRELIMS] }),
      { ...cycleEntry(2023), phase_slug: "mains" },
      { ...cycleEntry(2021), cutoffs_status: null },
      { ...cycleEntry(2020), cycle_year: null },
    ]);
    expect(notices.map((n) => n.year)).toEqual([2022, 2024]);
  });

  test("the message names the conducting body, the phases when listed, and falls back gracefully", () => {
    const [whole] = cutoffNotices([cycleEntry(2024)]);
    expect(cutoffNoticeText(whole)).toBe("Not published by IFSCA for this cycle");
    const [partial] = cutoffNotices([cycleEntry(2024, { phases: [PRELIMS, { phase_slug: "phase-ii", phase_name: null }] })]);
    expect(cutoffNoticeText(partial)).toBe("Prelims, Phase Ii: Not published by IFSCA for this cycle");
    const [nobody] = cutoffNotices([cycleEntry(2024, { body: null })]);
    expect(cutoffNoticeText(nobody)).toBe("Not published by the conducting body for this cycle");
  });

  test("a whole-cycle notice applies to every phase; a partial one only to its phases", () => {
    const [whole] = cutoffNotices([cycleEntry(2024)]);
    const [partial] = cutoffNotices([cycleEntry(2024, { phases: [PRELIMS] })]);
    expect(noticeAppliesToPhase(whole, "mains")).toBe(true);
    expect(noticeAppliesToPhase(partial, "prelims")).toBe(true);
    expect(noticeAppliesToPhase(partial, "mains")).toBe(false);
  });

  test("a stream's notice stays with its stream; an exam-wide notice holds for all", () => {
    const series = [cycleEntry(2023, { stream: "dr-general" }), cycleEntry(2024)];
    expect(cutoffNotices(series, "dr-depr").map((n) => n.year)).toEqual([2024]);
    expect(cutoffNotices(series, "dr-general").map((n) => n.year)).toEqual([2023, 2024]);
    expect(cutoffNotices(series, undefined).map((n) => n.year)).toEqual([2023, 2024]);
  });
});

describe("cutoff history card with a not-published cycle", () => {
  const CUTOFFS = {
    general: [
      { year: 2022, marks: 60, ...PRELIMS },
      { year: 2022, marks: 140, ...MAINS },
      { year: 2023, marks: 62, ...PRELIMS },
    ],
  };

  test("the cycle is explained in words and keeps its year with no value — never a zero", async () => {
    const { cutoff } = await renderTab({ cutoffs: CUTOFFS, series: [cycleEntry(2024)] });
    expect(cutoff.getByTestId("cutoff-not-published-2024")).toHaveTextContent(
      "2024 · Not published by IFSCA for this cycle"
    );
    expect(rows(cutoff, "line-chart")).toEqual([{ year: 2022, general: 140 }, { year: 2024 }]);
    fireEvent.click(cutoff.getByRole("tab", { name: "Prelims" }));
    expect(rows(cutoff, "line-chart")).toEqual([
      { year: 2022, general: 60 },
      { year: 2023, general: 62 },
      { year: 2024 },
    ]);
    expect(cutoff.getByTestId("cutoff-not-published-2024")).toBeInTheDocument();
    // The curator's search note is provenance, not learner copy.
    expect(cutoff.queryByText(/notices archive/)).not.toBeInTheDocument();
  });

  test("a phase-specific notice shows under that phase's tab only, naming the phase", async () => {
    const { cutoff } = await renderTab({
      cutoffs: CUTOFFS,
      series: [cycleEntry(2023, { phases: [MAINS] })],
    });
    // Default tab is Mains (final stage).
    expect(cutoff.getByTestId("cutoff-not-published-2023")).toHaveTextContent(
      "Mains: Not published by IFSCA for this cycle"
    );
    expect(rows(cutoff, "line-chart")).toEqual([{ year: 2022, general: 140 }, { year: 2023 }]);

    fireEvent.click(cutoff.getByRole("tab", { name: "Prelims" }));
    expect(cutoff.queryByTestId("cutoff-not-published")).not.toBeInTheDocument();
    expect(rows(cutoff, "line-chart")).toEqual([
      { year: 2022, general: 60 },
      { year: 2023, general: 62 },
    ]);
  });

  test("a notice for a phase with no tab of its own is still shown", async () => {
    const { cutoff } = await renderTab({
      cutoffs: { general: [{ year: 2022, marks: 60, ...PRELIMS }] },
      series: [cycleEntry(2024, { phases: [{ phase_slug: "interview", phase_name: "Interview" }] })],
    });
    expect(cutoff.getByTestId("cutoff-not-published-2024")).toHaveTextContent(
      "Interview: Not published by IFSCA for this cycle"
    );
    expect(rows(cutoff, "line-chart")).toEqual([{ year: 2022, general: 60 }]);
  });

  test("with no cutoff rows at all, the notice replaces the empty state", async () => {
    const { cutoff } = await renderTab({ series: [cycleEntry(2024), cycleEntry(2023, { phases: [PRELIMS] })] });
    expect(cutoff.queryByText("No verified cutoff rows yet.")).not.toBeInTheDocument();
    expect(cutoff.queryByTestId("line-chart")).not.toBeInTheDocument();
    expect(cutoff.getByTestId("cutoff-not-published-2023")).toHaveTextContent(
      "Prelims: Not published by IFSCA for this cycle"
    );
    expect(cutoff.getByTestId("cutoff-not-published-2024")).toHaveTextContent(
      "Not published by IFSCA for this cycle"
    );
  });

  test("no not-published cycle leaves the card exactly as before", async () => {
    const { cutoff } = await renderTab({ cutoffs: CUTOFFS });
    expect(cutoff.queryByTestId("cutoff-not-published")).not.toBeInTheDocument();
    expect(rows(cutoff, "line-chart")).toEqual([{ year: 2022, general: 140 }]);
  });
});
