import React from "react";
import { render, screen } from "@testing-library/react";

import WeekTruth, { STUDY_PLAN_ROUTE, weekTruthLines } from "./WeekTruth";

function line(review, key) {
  return weekTruthLines(review).find((l) => l.key === key);
}

describe("mocks this week", () => {
  it("lists only this week's scores, never the longer history", () => {
    render(
      <WeekTruth
        review={{
          mocks_taken: 2,
          mocks_this_week: [
            { id: "a", name: "Mock A", percentage: 80 },
            { id: "b", name: "Mock B", percentage: 60 },
          ],
          mock_trend: [
            { id: "old", name: "Old mock", percentage: 41 },
            { id: "a", name: "Mock A", percentage: 80 },
            { id: "b", name: "Mock B", percentage: 60 },
          ],
        }}
      />,
    );
    expect(screen.getByTestId("week-truth-mocks").textContent).toBe(
      "You took 2 mocks this week: 80%, 60%.",
    );
  });

  it("drops the scores when none of this week's mocks was scored", () => {
    expect(line({ mocks_taken: 1, mocks_this_week: [] }, "mocks").text).toBe(
      "You took 1 mock this week.",
    );
    // An older payload without the field must not fall back to the history.
    expect(
      line({ mocks_taken: 2, mock_trend: [{ percentage: 55 }, { percentage: 70 }] }, "mocks").text,
    ).toBe("You took 2 mocks this week.");
  });

  it("never prints an unscored mock as a score", () => {
    const text = line(
      {
        mocks_taken: 2,
        mocks_this_week: [{ name: "Abandoned" }, { name: "Scored", percentage: 72.5 }],
      },
      "mocks",
    ).text;
    expect(text).toBe("You took 2 mocks this week: 72.5%.");
  });

  it("renders no mock line when no mock was taken", () => {
    expect(line({ mocks_taken: 0, mocks_this_week: [] }, "mocks")).toBeUndefined();
  });
});

describe("recent mock scores", () => {
  it("is a separate line, with each mock's name on hover", () => {
    render(
      <WeekTruth
        review={{
          mocks_taken: 1,
          mocks_this_week: [{ id: "b", name: "Mock B", percentage: 60 }],
          mock_trend: [
            { id: "old", name: "Old mock", percentage: 41 },
            { id: "b", name: "Mock B", percentage: 60 },
          ],
        }}
      />,
    );
    const history = screen.getByTestId("week-truth-mock-history");
    expect(history.textContent).toBe("Recent mock scores: 41%, 60%.");
    expect(screen.getByTitle("Old mock").textContent).toBe("41%");
    expect(screen.getByTitle("Mock B").textContent).toBe("60%");
  });

  it("is omitted when the history says nothing this week's line does not", () => {
    const review = {
      mocks_taken: 1,
      mocks_this_week: [{ id: "b", name: "Mock B", percentage: 60 }],
      mock_trend: [{ id: "b", name: "Mock B", percentage: 60 }],
    };
    expect(line(review, "mock-history")).toBeUndefined();
  });
});

describe("backlog", () => {
  it("says how many study blocks are unfinished and links to the study plan", () => {
    render(<WeekTruth review={{ backlog_end: 3 }} />);
    expect(screen.getByTestId("week-truth-backlog").textContent).toBe(
      "3 study blocks from earlier days are unfinished. Reschedule",
    );
    const link = screen.getByRole("link", { name: "Reschedule" });
    expect(link).toHaveAttribute("href", STUDY_PLAN_ROUTE);
    expect(STUDY_PLAN_ROUTE).toBe("/app/study/plan");
  });

  it("uses the singular for one block", () => {
    expect(line({ backlog_end: 1 }, "backlog").text).toBe(
      "1 study block from earlier days is unfinished.",
    );
  });

  it("offers no reschedule link when nothing is left over", () => {
    render(<WeekTruth review={{ backlog_end: 0 }} />);
    expect(screen.getByTestId("week-truth-backlog").textContent).toBe(
      "Nothing is left over from earlier days.",
    );
    expect(screen.queryByRole("link", { name: "Reschedule" })).toBeNull();
  });
});
