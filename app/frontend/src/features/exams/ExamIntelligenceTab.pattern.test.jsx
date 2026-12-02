import React from "react";
import { render, screen, within } from "@testing-library/react";

jest.mock("react-router-dom", () => ({ useNavigate: () => jest.fn() }));
jest.mock("../../lib/api", () => ({ api: { get: jest.fn(), post: jest.fn() } }));
const { api } = require("../../lib/api");
const {
  default: ExamIntelligenceTab,
  patternPhaseSummary,
  patternProvenance,
} = require("./ExamIntelligenceTab");

// Shaped exactly like GET /api/exam-intelligence/exams/{slug} `pattern`
// (app/backend/app/exam_intelligence/pattern.py): absent fields are omitted.
const UPSC_PATTERN = {
  source: "cycle",
  cycle_name: "CSE 2026",
  phases: [
    {
      phase_slug: "prelims",
      phase_name: "Prelims",
      phase_order: 1,
      sections: [
        {
          name: "General Studies (Paper I)",
          question_count: 100,
          marks: 200,
          duration_mins: 120,
          negative_marking: "1/3rd of marks per wrong answer",
        },
        { name: "CSAT (Paper II)", question_count: 80, marks: 200, duration_mins: 120 },
      ],
    },
    { phase_slug: "mains", phase_name: "Mains", phase_order: 2, total_marks: 1750, sections: [] },
  ],
};

function payload(pattern, available = true) {
  return {
    available,
    competition_series: [],
    cutoff_series: {},
    vacancy_series: { total: [], by_category: {} },
    topics: [],
    verified_pyq_counts: {},
    pyq_papers: [],
    difficulty_heatmap: { verified_question_count: 0, buckets: [], rows: [] },
    pattern,
  };
}

async function renderCard(pattern, { available = true, onData } = {}) {
  api.get.mockReset();
  api.get.mockResolvedValue(payload(pattern, available));
  render(<ExamIntelligenceTab examSlug="upsc-cse" onData={onData} />);
  return within(await screen.findByTestId("exam-pattern-card"));
}

function rowCells(row) {
  return within(row)
    .getAllByRole("cell")
    .map((c) => c.textContent);
}

describe("exam pattern card", () => {
  test("renders one real table per phase with its sections and the provenance line", async () => {
    const card = await renderCard(UPSC_PATTERN);

    expect(card.getByText("Exam pattern")).toBeInTheDocument();
    expect(card.getByTestId("exam-pattern-provenance")).toHaveTextContent(
      "As per CSE 2026 notification"
    );

    const tables = card.getAllByRole("table");
    expect(tables).toHaveLength(2);

    const prelims = within(card.getByRole("table", { name: "Prelims" }));
    expect(prelims.getAllByRole("columnheader").map((h) => h.textContent)).toEqual([
      "Section",
      "Questions",
      "Marks",
      "Time",
      "Negative marking",
    ]);
    const gs = prelims.getByRole("rowheader", { name: "General Studies (Paper I)" }).closest("tr");
    // negative_marking is shown verbatim — never reinterpreted.
    expect(rowCells(gs)).toEqual(["100", "200", "120 min", "1/3rd of marks per wrong answer"]);
    // A field the payload omits renders as an em dash, not a guess.
    const csat = prelims.getByRole("rowheader", { name: "CSAT (Paper II)" }).closest("tr");
    expect(rowCells(csat)).toEqual(["80", "200", "120 min", "—"]);
    // Sections present but no phase-level totals -> no Total row (nothing is summed).
    expect(prelims.queryByRole("rowheader", { name: "Total" })).not.toBeInTheDocument();
  });

  test("a phase with only phase-level fields renders its totals row", async () => {
    const card = await renderCard(UPSC_PATTERN);
    const mains = within(card.getByRole("table", { name: "Mains · 1750 marks" }));
    const total = mains.getByRole("rowheader", { name: "Total" }).closest("tr");
    expect(rowCells(total)).toEqual(["—", "1750", "—", "—"]);
    expect(mains.getAllByRole("row")).toHaveLength(2); // header + Total
  });

  test("template phases are labelled 'Typical pattern'", async () => {
    const card = await renderCard({
      source: "template",
      cycle_name: null,
      phases: [
        {
          phase_slug: "tier-1",
          phase_name: "Tier I",
          phase_order: 1,
          total_questions: 100,
          duration_mins: 60,
          negative_marking: "0.50 for each wrong answer",
          sections: [{ name: "Quantitative Aptitude", question_count: 25, marks: 50 }],
        },
      ],
    });
    expect(card.getByTestId("exam-pattern-provenance")).toHaveTextContent("Typical pattern");
    const table = within(card.getByRole("table", { name: "Tier I · 100 Q · 60 min" }));
    const total = table.getByRole("rowheader", { name: "Total" }).closest("tr");
    expect(rowCells(total)).toEqual(["100", "—", "60 min", "0.50 for each wrong answer"]);
  });

  test("no pattern shows the empty state and no table", async () => {
    const card = await renderCard(null);
    expect(card.getByText("Exam pattern not published yet.")).toBeInTheDocument();
    expect(card.queryByRole("table")).not.toBeInTheDocument();
    expect(card.queryByTestId("exam-pattern-provenance")).not.toBeInTheDocument();
  });

  test("pattern still renders when no other verified intelligence exists", async () => {
    const card = await renderCard(UPSC_PATTERN, { available: false });
    expect(card.getAllByRole("table")).toHaveLength(2);
    expect(screen.getByText("Verified intelligence not available yet")).toBeInTheDocument();
  });

  test("hands the loaded payload to the page through onData", async () => {
    const onData = jest.fn();
    await renderCard(UPSC_PATTERN, { onData });
    expect(onData).toHaveBeenCalledTimes(1);
    expect(onData.mock.calls[0][0].pattern).toEqual(UPSC_PATTERN);
  });
});

describe("pattern helpers", () => {
  test("patternPhaseSummary lists only the totals that exist", () => {
    expect(
      patternPhaseSummary({ phase_name: "Prelims", total_questions: 100, duration_mins: 120 })
    ).toBe("Prelims · 100 Q · 120 min");
    expect(patternPhaseSummary({ phase_name: "Mains", total_marks: 1750 })).toBe("Mains · 1750 marks");
    expect(patternPhaseSummary({ phase_name: "Interview" })).toBe("Interview");
  });

  test("patternProvenance follows the source", () => {
    expect(patternProvenance({ source: "cycle", cycle_name: "CGL 2026" })).toBe(
      "As per CGL 2026 notification"
    );
    expect(patternProvenance({ source: "template", cycle_name: null })).toBe("Typical pattern");
    expect(patternProvenance(null)).toBe("");
  });
});
