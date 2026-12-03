import React from "react";
import { render, screen, within } from "@testing-library/react";

import { api } from "../../lib/api";
import ReachabilityTrendCard, {
  axisMax,
  groupPapersByYear,
  paperAxisLabel,
  paperRowLabel,
} from "./ReachabilityTrendCard";
import { reachabilityCopyFor } from "./reachabilityConfig";

jest.mock("../../lib/api", () => ({ api: { get: jest.fn() } }));

const UPSC = "upsc-cse";

// The nine assessed UPSC Prelims GS Paper I papers, as the endpoint returns
// them: eight from phase 715de35f… plus 2026 from 6566d50e…, and 2025 — the
// paper tagged on 2026-09-04 that the old hardcoded config never showed.
const NINE_PAPERS = [
  { year: 2018, easy: 39, medium: 45, hard: 16 },
  { year: 2019, easy: 22, medium: 59, hard: 19 },
  { year: 2020, easy: 18, medium: 50, hard: 32 },
  { year: 2021, easy: 18, medium: 54, hard: 28 },
  { year: 2022, easy: 21, medium: 53, hard: 26 },
  { year: 2023, easy: 17, medium: 55, hard: 28 },
  { year: 2024, easy: 23, medium: 50, hard: 27 },
  { year: 2025, easy: 16, medium: 58, hard: 26 },
  { year: 2026, easy: 10, medium: 56, hard: 34 },
].map((p, i) => ({
  ...p,
  paper_id: `paper-${p.year}`,
  total: p.easy + p.medium + p.hard,
  phase_id: p.year === 2026 ? "6566d50e" : "715de35f",
  phase_name: "Prelims",
  paper_code: "GS-1",
  set_label: i === 7 ? "Set A" : null,
}));

function payload(papers, excluded = {}) {
  return {
    exam_id: "e-upsc",
    exam_slug: UPSC,
    verified_only: true,
    bands: ["easy", "medium", "hard"],
    papers,
    excluded: { not_assessed: 0, uniform: 0, unrecognised: 0, ...excluded },
    papers_considered: papers.length,
  };
}

function mockGet(body) {
  api.get.mockImplementation(() => Promise.resolve(body));
}

beforeEach(() => {
  api.get.mockReset();
});

describe("assessed papers", () => {
  it("renders all nine UPSC points, including the 2025 paper", async () => {
    mockGet(payload(NINE_PAPERS));
    render(<ReachabilityTrendCard examSlug={UPSC} />);

    const card = await screen.findByTestId("reachability-trend-card");
    expect(screen.queryByTestId("reachability-trend-empty")).toBeNull();
    expect(within(card).getByText(/9 assessed papers/)).toBeInTheDocument();

    // Every year has an axis tick, 2025 included — the point the old
    // eight-paper config was missing.
    NINE_PAPERS.forEach((p) => {
      expect(within(card).getAllByText(String(p.year)).length).toBeGreaterThan(0);
    });

    expect(api.get).toHaveBeenCalledWith(
      `/api/exam-intelligence/exams/${UPSC}/reachability`
    );
  });

  it("draws exactly nine bars, one per paper, with no CSAT paper among them", async () => {
    // The endpoint pins the series to GS Paper I and reports what it left out;
    // a twelfth paper would show up here as a twelfth bar.
    mockGet(payload(NINE_PAPERS, { off_subject: 3 }));
    render(<ReachabilityTrendCard examSlug={UPSC} />);
    const card = await screen.findByTestId("reachability-trend-card");

    expect(within(card).getByText(/9 assessed papers/)).toBeInTheDocument();
    expect(within(card).queryByText(/12 assessed papers/)).toBeNull();
    expect(within(screen.getByTestId("reachability-chart")).getAllByRole("listitem")).toHaveLength(9);
  });

  it("groups papers under year headings, newest year first", async () => {
    mockGet(payload(NINE_PAPERS));
    render(<ReachabilityTrendCard examSlug={UPSC} />);
    const card = await screen.findByTestId("reachability-trend-card");
    const headings = within(card)
      .getAllByRole("heading", { level: 4 })
      .map((h) => h.textContent);
    expect(headings).toEqual(["2026", "2025", "2024", "2023", "2022", "2021", "2020", "2019", "2018"]);
  });

  it("stacks Easy, Medium and Hard counts in one bar per paper", async () => {
    mockGet(payload(NINE_PAPERS));
    render(<ReachabilityTrendCard examSlug={UPSC} />);
    const row = await screen.findByTestId("reachability-row-paper-2026");
    ["easy", "medium", "hard"].forEach((band) => {
      expect(within(row).getByTestId(`reachability-segment-${band}`)).toBeInTheDocument();
    });
    expect(within(row).getByTestId("reachability-row-counts")).toHaveTextContent(
      "Easy 10, Medium 56, Hard 34"
    );
    expect(within(row).getByRole("img")).toHaveAccessibleName(
      "Prelims: Easy 10, Medium 56, Hard 34"
    );
  });

  it("omits a segment for a band with no questions", async () => {
    mockGet(payload([{ ...NINE_PAPERS[0], hard: 0 }]));
    render(<ReachabilityTrendCard examSlug={UPSC} />);
    const row = await screen.findByTestId("reachability-row-paper-2018");
    expect(within(row).queryByTestId("reachability-segment-hard")).toBeNull();
    expect(within(row).getByTestId("reachability-row-counts")).toHaveTextContent("Hard 0");
  });

  it("carries exactly one legend, and no chart library output", async () => {
    mockGet(payload(NINE_PAPERS));
    render(<ReachabilityTrendCard examSlug={UPSC} />);
    const card = await screen.findByTestId("reachability-trend-card");
    expect(within(card).getAllByTestId("reachability-legend")).toHaveLength(1);
    expect(card.querySelector(".recharts-legend-wrapper")).toBeNull();
    expect(card.querySelector("svg.recharts-surface")).toBeNull();
  });

  it("scales the axis to the data instead of a fixed maximum", async () => {
    mockGet(payload(NINE_PAPERS));
    render(<ReachabilityTrendCard examSlug={UPSC} />);
    await screen.findByTestId("reachability-trend-card");
    // Every UPSC paper holds 100 questions.
    expect(screen.getByTestId("reachability-axis")).toHaveTextContent("050100");
    expect(axisMax([{ easy: 12, medium: 30, hard: 8 }])).toBe(50);
    expect(axisMax([{ easy: 3, medium: 9, hard: 2 }])).toBe(15);
    expect(axisMax([{ easy: 40, medium: 90, hard: 40 }])).toBe(200);
    expect(axisMax([])).toBe(10);
  });

  it("holds no counts in the frontend config", () => {
    const copy = reachabilityCopyFor(UPSC);
    expect(copy.papers).toBeUndefined();
    const serialised = JSON.stringify(copy);
    // The band counts used to live here. If any reappears, this notices.
    expect(serialised).not.toMatch(/"easy":\s*\d/);
    expect(serialised).not.toMatch(/"hard":\s*\d/);
  });

  it("labels the bands with the stored enum, not a display mapping", async () => {
    mockGet(payload(NINE_PAPERS));
    render(<ReachabilityTrendCard examSlug={UPSC} />);
    const card = await screen.findByTestId("reachability-trend-card");
    ["Easy", "Medium", "Hard"].forEach((label) => {
      expect(within(card).getAllByText(label).length).toBeGreaterThan(0);
    });
  });

  it("keeps the measure line and provenance visible whenever a chart renders", async () => {
    mockGet(payload(NINE_PAPERS));
    render(<ReachabilityTrendCard examSlug={UPSC} />);
    await screen.findByTestId("reachability-trend-card");
    expect(screen.getByTestId("reachability-measure-line")).toBeInTheDocument();
    const provenance = screen.getByTestId("reachability-provenance");
    expect(provenance).toHaveTextContent(/Classified by reading every question/);
    // The footnote explains the classification; it does not cite a repo path.
    expect(provenance.textContent).not.toMatch(/docs\/|\.md\b/);
  });

  it("flags prose written against a different number of papers", async () => {
    // The prose is editorial and quotes figures. If a tenth paper lands, the
    // sentences under the chart are stale and the card must say so rather than
    // sit quietly under fresh counts.
    mockGet(payload(NINE_PAPERS.slice(0, 8)));
    const stale = render(<ReachabilityTrendCard examSlug={UPSC} />);
    await screen.findByTestId("reachability-trend-card");
    expect(screen.getByTestId("reachability-analysis-stale")).toBeInTheDocument();
    stale.unmount();

    api.get.mockReset();
    mockGet(payload(NINE_PAPERS));
    render(<ReachabilityTrendCard examSlug={UPSC} />);
    await screen.findByTestId("reachability-trend-card");
    expect(screen.queryByTestId("reachability-analysis-stale")).toBeNull();
  });
});

describe("ineligible corpora render the empty state, never a chart", () => {
  it("renders the empty state when every paper is unassessed", async () => {
    mockGet(payload([], { not_assessed: 4 }));
    render(<ReachabilityTrendCard examSlug="upsc-cse-mains" />);

    const empty = await screen.findByTestId("reachability-trend-empty");
    expect(screen.queryByTestId("reachability-trend-card")).toBeNull();
    expect(screen.queryByTestId("reachability-chart")).toBeNull();
    expect(empty).toHaveTextContent(/not yet been read against the reachability rubric/i);
  });

  it("says so specifically when the papers are assessed-looking but uniform", async () => {
    // The CSAT archive: 221 questions, every one 'medium' — the August 2026
    // bulk-import default, not a judgement. Charting it would show a flat
    // Medium line at 100 and read as a finding.
    mockGet(payload([], { uniform: 3 }));
    render(<ReachabilityTrendCard examSlug="upsc-cse-csat" />);

    const empty = await screen.findByTestId("reachability-trend-empty");
    expect(screen.queryByTestId("reachability-chart")).toBeNull();
    expect(empty).toHaveTextContent(/single difficulty value/i);
  });

  it("renders nothing at all without an exam slug", () => {
    const { container } = render(<ReachabilityTrendCard />);
    expect(container).toBeEmptyDOMElement();
    expect(api.get).not.toHaveBeenCalled();
  });
});

describe("band copy", () => {
  it("says Hard is NOT REACHABLE, never 'difficult'", () => {
    const copy = reachabilityCopyFor(UPSC);
    expect(copy.bandCopy.hard.toLowerCase()).toContain("not reachable");
    expect(copy.bandCopy.hard.toLowerCase()).not.toContain("difficult");
  });

  it("gives an exam with no editorial the same guarantee", () => {
    // Eligibility is computed now, so an exam can become eligible before
    // anyone writes copy for it. It must not fall back to bare labels.
    const copy = reachabilityCopyFor("some-exam-nobody-has-written-copy-for");
    expect(copy.bandCopy.hard.toLowerCase()).toContain("not reachable");
    expect(copy.bandCopy.easy).toBeTruthy();
    expect(copy.bandCopy.medium).toBeTruthy();
  });

  it("carries every band's meaning behind an info button", async () => {
    mockGet(payload(NINE_PAPERS));
    render(<ReachabilityTrendCard examSlug={UPSC} />);
    await screen.findByTestId("reachability-trend-card");
    ["easy", "medium", "hard"].forEach((band) => {
      expect(screen.getByTestId(`reachability-info-${band}`)).toBeInTheDocument();
    });
  });
});

describe("analysis prose", () => {
  const paragraphs = reachabilityCopyFor(UPSC).analysis.join(" ");

  it("describes all nine papers", () => {
    expect(paragraphs).toMatch(/nine papers/i);
    expect(reachabilityCopyFor(UPSC).analysisPaperCount).toBe(9);
  });

  it("states the movement as Easy converting into Hard", () => {
    expect(paragraphs).toMatch(/39 in 2018/);
    expect(paragraphs).toMatch(/10 in 2026/);
    expect(paragraphs).toMatch(/roughly doubled/i);
    expect(paragraphs).toMatch(/40 to 45 net/i);
    expect(paragraphs).toMatch(/about 72/i);
  });

  it("contains no imperative study advice", () => {
    // The line between "here is what the corpus shows" and "here is what you
    // should do about it" is what makes this publishable at all.
    const banned = [
      /\byou\b/i,
      /\byour\b/i,
      /\bshould\b/i,
      /\bmust\b/i,
      /\bfocus on\b/i,
      /\bskip\b/i,
      /\bprioriti[sz]e\b/i,
      /\battempt\s+(?:all|only|the)\b/i,
      /\bstudy\b/i,
      /\brevise\b/i,
      /\brecommend/i,
      /\bstrategy\b/i,
      /\bmake sure\b/i,
      /\bavoid\b/i,
      /\bpractice\b/i,
      /\bread\s+(?:the|more)\b/i,
      /\bNCERT\b/,
    ];
    banned.forEach((re) => expect(paragraphs).not.toMatch(re));
  });

  it("renders that prose under the chart", async () => {
    mockGet(payload(NINE_PAPERS));
    render(<ReachabilityTrendCard examSlug={UPSC} />);
    await screen.findByTestId("reachability-trend-card");
    expect(screen.getByTestId("reachability-analysis")).toBeInTheDocument();
  });
});

// ── Exams with more than one paper in a year ─────────────────────────────────
// NABARD ran a morning and an evening shift and two phases, so a bare year
// cannot identify a point. Before this, the axis repeated "2022" once per paper
// and the three series doubled back on themselves.
const NABARD = "national-nabard-grade-a";
const SHIFT_PAPERS = [
  { year: 2021, paper_code: "NABARD-P1-REASONING-2021", easy: 12, medium: 30, hard: 8 },
  { year: 2022, paper_code: "NABARD-P1-REASONING-2022-MORNING", easy: 10, medium: 31, hard: 9 },
  { year: 2022, paper_code: "NABARD-P1-REASONING-2022-EVENING", easy: 9, medium: 30, hard: 11 },
  { year: 2023, paper_code: "NABARD-P1-REASONING-2023", easy: 8, medium: 29, hard: 13 },
].map((p, i) => ({
  ...p,
  paper_id: `nab-${i}`,
  total: p.easy + p.medium + p.hard,
  phase_id: "ph-1",
  phase_name: "Phase I",
  set_label: null,
}));

const NABARD_NAMES = {
  "nab-0": "Reasoning",
  "nab-1": "Reasoning",
  "nab-2": "Reasoning",
  "nab-3": "Reasoning",
};

describe("an exam with several papers in one year", () => {
  it("puts both 2022 papers under one 2022 heading", async () => {
    mockGet({ ...payload(SHIFT_PAPERS), exam_slug: NABARD });
    render(<ReachabilityTrendCard examSlug={NABARD} paperNames={NABARD_NAMES} />);
    const year = await screen.findByTestId("reachability-year-2022");
    expect(within(year).getAllByRole("listitem")).toHaveLength(2);
    expect(screen.getAllByRole("heading", { level: 4 }).map((h) => h.textContent)).toEqual([
      "2023",
      "2022",
      "2021",
    ]);
  });

  it("labels a paper '<Phase> · <paper short name>', never by raw code", async () => {
    mockGet({ ...payload(SHIFT_PAPERS), exam_slug: NABARD });
    render(<ReachabilityTrendCard examSlug={NABARD} paperNames={NABARD_NAMES} />);
    const card = await screen.findByTestId("reachability-trend-card");
    expect(within(card).getAllByText("Phase I · Reasoning")).toHaveLength(4);
    expect(card.textContent).not.toMatch(/NABARD-P1|REASONING-20/);
  });
});

describe("paper row labels", () => {
  it("joins phase, paper name and set", () => {
    const row = { paper_id: "p", phase_name: "Phase II", paper_code: "PFRDA-GA-2021-P2P2-COMM" };
    expect(paperRowLabel(row, { p: "Commerce" })).toBe("Phase II · Commerce");
    expect(paperRowLabel({ ...row, set_label: "Set B" }, { p: "Commerce" })).toBe(
      "Phase II · Commerce · Set B"
    );
  });

  it("uses the phase alone when no paper name is known", () => {
    expect(paperRowLabel({ paper_id: "p", phase_name: "Prelims", paper_code: "GS-1" })).toBe(
      "Prelims"
    );
  });

  it("falls back to the existing code-derived label only with no phase and no name", () => {
    expect(paperRowLabel({ paper_id: "p", year: 2022, paper_code: "X-2022-P1-ENG" })).toBe(
      "P1 ENG"
    );
  });

  it("orders undated papers last", () => {
    const groups = groupPapersByYear([
      { paper_id: "a", year: null, phase_name: "Phase I" },
      { paper_id: "b", year: 2020, phase_name: "Phase I" },
      { paper_id: "c", year: 2024, phase_name: "Phase I" },
    ]);
    expect(groups.map((g) => g.heading)).toEqual(["2024", "2020", "Undated"]);
  });
});

describe("code-derived fallback label", () => {
  it("labels a paper by its set when the operator typed one", () => {
    expect(paperAxisLabel({ year: 2025, set_label: "Set A" })).toBe("2025 Set A");
  });

  it("falls back to the phase when there is no set or code", () => {
    expect(paperAxisLabel({ year: 2024, phase_name: "Phase II" })).toBe("2024 Phase II");
  });
});
