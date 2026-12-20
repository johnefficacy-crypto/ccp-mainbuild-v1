/**
 * CUT-1 — the cutoff card on a mock result and the on-track verdict card/chip.
 */
import React from "react";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import { render, screen, within } from "@testing-library/react";
import CutoffCompareCard from "../../../pages/study/components/reports/CutoffCompareCard";
import OnTrackCard from "../OnTrackCard";
import OnTrackChip, { ON_TRACK_HREF } from "../OnTrackChip";

const mockGet = jest.fn();
jest.mock("../../../lib/api", () => ({
  __esModule: true,
  api: { get: (...a) => mockGet(...a) },
}));

beforeEach(() => mockGet.mockReset());

const CUTOFF = {
  year: 2024, marks: 110, max_marks: 200, category_used: "obc", category_label: "OBC",
  category_fallback: false, fallback_reason: null, scaled: false, original_marks: 110,
  original_max_marks: 200, phase_slug: "prelims", phase_name: "Prelims",
};
const NOTE = "Based on last year's cutoff; this year's may differ.";

describe("CutoffCompareCard", () => {
  test("above the cutoff", () => {
    render(<CutoffCompareCard compare={{ score: 124.5, max_marks: 200, gap_marks: 14.5, cutoff: CUTOFF, note: NOTE }} />);
    const card = screen.getByTestId("cutoff-compare");
    expect(card).toHaveAttribute("data-direction", "above");
    expect(card).toHaveTextContent("Your score: 124.5 / 200");
    expect(card).toHaveTextContent("Last cutoff (2024, OBC): 110");
    expect(screen.getByTestId("cutoff-compare-verdict")).toHaveTextContent("You are 14.5 marks above");
    expect(card.className).toMatch(/emerald/);
    expect(card).toHaveTextContent(NOTE);
  });

  test("below the cutoff, scaled and on the UR/General fallback", () => {
    const cutoff = {
      ...CUTOFF, marks: 60, max_marks: 100, scaled: true, original_marks: 120, original_max_marks: 200,
      category_used: "general", category_label: "UR/General", category_fallback: true,
      fallback_reason: "category_not_published",
    };
    render(<CutoffCompareCard compare={{ score: 52, max_marks: 100, gap_marks: -8, cutoff, note: NOTE }} />);
    const card = screen.getByTestId("cutoff-compare");
    expect(card).toHaveAttribute("data-direction", "below");
    expect(screen.getByTestId("cutoff-compare-verdict")).toHaveTextContent("You are 8 marks below");
    expect(screen.getByTestId("cutoff-compare-scaled")).toHaveTextContent("scaled to this mock's marks from 120 / 200");
    expect(card).toHaveTextContent("UR/General — your category's cutoff isn't published");
    expect(card.className).toMatch(/rose/);
  });

  test("hidden when there is no cutoff", () => {
    const { container } = render(<CutoffCompareCard compare={undefined} />);
    expect(container).toBeEmptyDOMElement();
    expect(screen.queryByTestId("cutoff-compare")).toBeNull();
  });
});

const VERDICTS = {
  on_track: {
    status: "on_track", label: "On track", avg_pct: 70, cutoff_pct: 55, gap_points: 15, days_left: 64, mocks_used: 3,
    next_step: "On track: about 15 points above the last cutoff with 64 days left — keep one full mock a week and keep Quant sharp.",
  },
  close: {
    status: "close", label: "Close", avg_pct: 57, cutoff_pct: 55, gap_points: 2, days_left: 64, mocks_used: 2,
    next_step: "Close: about 2 points above the last cutoff with 64 days left — take 2 sectional mocks this week in your weakest subject (Quant).",
  },
  behind: {
    status: "behind", label: "Behind", avg_pct: 47, cutoff_pct: 55, gap_points: -8, days_left: 64, mocks_used: 3,
    next_step: "Behind: about 8 points below the last cutoff with 64 days left — take 2 sectional mocks this week in your weakest subject (Quant).",
  },
  not_enough_data: {
    status: "not_enough_data", label: "Not enough data", avg_pct: null, cutoff_pct: null, gap_points: null,
    days_left: 64, mocks_used: 1, reasons: ["fewer_than_2_full_mocks"],
    next_step: "Not enough data: take 1 more full mock for this exam to get a verdict.",
  },
};
const COLOUR = { on_track: /emerald/, close: /amber/, behind: /rose/, not_enough_data: /clay/ };
const LABEL = { on_track: "On track", close: "Close", behind: "Behind", not_enough_data: "Not enough data" };

function payload(status, extra = {}) {
  return { ...VERDICTS[status], exam_name: "SSC CGL", note: NOTE, weakest_subject: "Quant",
    cutoff: status === "not_enough_data" ? null : { ...CUTOFF }, ...extra };
}

describe("OnTrackCard", () => {
  test.each(Object.keys(VERDICTS))("%s renders its text label and its colour", async (status) => {
    mockGet.mockResolvedValue(payload(status));
    render(<OnTrackCard />);
    const badge = await screen.findByTestId("on-track-verdict");
    expect(badge).toHaveTextContent(LABEL[status]);
    expect(badge.className).toMatch(COLOUR[status]);
    expect(mockGet).toHaveBeenCalledWith("/api/study/on-track");
    const next = screen.getByTestId("on-track-next-step");
    expect(next.textContent).not.toMatch(new RegExp(`^${LABEL[status]}:`));
    if (status === "not_enough_data") {
      expect(next).toHaveTextContent("Take 1 more full mock for this exam to get a verdict.");
      expect(screen.queryByTestId("on-track-note")).toBeNull();
    } else {
      expect(screen.getByTestId("on-track-note")).toHaveTextContent(NOTE);
      expect(screen.getByTestId("on-track-card")).toHaveTextContent("Last cutoff (2024, OBC)");
    }
  });

  test("behind names the weakest subject from analytics", async () => {
    mockGet.mockResolvedValue(payload("behind"));
    render(<OnTrackCard />);
    expect(await screen.findByTestId("on-track-next-step")).toHaveTextContent(
      "About 8 points below the last cutoff with 64 days left — take 2 sectional mocks this week in your weakest subject (Quant).",
    );
  });

  test("labels the UR/General fallback", async () => {
    mockGet.mockResolvedValue(payload("close", {
      cutoff: { ...CUTOFF, category_label: "UR/General", category_fallback: true, fallback_reason: "no_category" },
    }));
    render(<OnTrackCard />);
    expect(await screen.findByTestId("on-track-category-fallback")).toHaveTextContent(
      "Compared with the UR/General cutoff — add your category in your profile.",
    );
  });

  test("error state says so, quietly", async () => {
    mockGet.mockRejectedValue(new Error("boom"));
    render(<OnTrackCard />);
    expect(await screen.findByTestId("on-track-error")).toBeInTheDocument();
  });
});

describe("OnTrackChip on Today", () => {
  test("links to the progress page where the verdict card lives", async () => {
    mockGet.mockResolvedValue(payload("behind"));
    render(
      <MemoryRouter initialEntries={["/app/today"]}>
        <Routes>
          <Route path="/app/today" element={<OnTrackChip />} />
        </Routes>
      </MemoryRouter>,
    );
    const chip = await screen.findByTestId("on-track-chip");
    expect(ON_TRACK_HREF).toBe("/app/study/progress");
    expect(chip).toHaveAttribute("href", "/app/study/progress");
    expect(within(chip).getByTestId("on-track-chip-verdict")).toHaveTextContent("Behind");
    expect(chip).toHaveTextContent("About 8 points below the last cutoff with 64 days left");
    expect(chip).not.toHaveTextContent("sectional mocks");
  });

  test("renders nothing when the verdict can't be read", async () => {
    mockGet.mockRejectedValue(new Error("boom"));
    const { container } = render(<MemoryRouter><OnTrackChip /></MemoryRouter>);
    await new Promise((r) => setTimeout(r, 0));
    expect(container).toBeEmptyDOMElement();
  });
});
