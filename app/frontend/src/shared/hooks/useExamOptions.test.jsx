/**
 * Tests for useExamOptions:
 * - fetches from /api/exams, maps slug→value / name→label
 * - select renders options with slug as the option value (not free text)
 * - selecting an option writes the slug, not the display label
 */
import React, { useState } from "react";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";

jest.mock("../../lib/api", () => ({
  __esModule: true,
  api: { get: jest.fn() },
}));

const { api } = require("../../lib/api");
const useExamOptions = require("./useExamOptions").default;

const EXAM_ITEMS = [
  { slug: "upsc-cse", name: "UPSC CSE" },
  { slug: "ssc-cgl", name: "SSC CGL" },
];

function ExamSelect() {
  const options = useExamOptions();
  const [value, setValue] = useState("");
  return (
    <select
      data-testid="exam-select"
      value={value}
      onChange={(e) => setValue(e.target.value)}
    >
      <option value="">Not provided</option>
      {options.map((o) => (
        <option key={o.value} value={o.value}>
          {o.label}
        </option>
      ))}
    </select>
  );
}

beforeEach(() => {
  api.get.mockReset();
});

test("fetches /api/exams and renders one <option> per exam", async () => {
  api.get.mockResolvedValue({ items: EXAM_ITEMS });
  render(<ExamSelect />);

  // Both exam names appear as option text.
  expect(await screen.findByText("UPSC CSE")).toBeTruthy();
  expect(screen.getByText("SSC CGL")).toBeTruthy();

  // The API was called with the exams endpoint.
  expect(api.get).toHaveBeenCalledWith("/api/exams?limit=100");
});

test("option value is the slug, not the display label", async () => {
  api.get.mockResolvedValue({ items: EXAM_ITEMS });
  render(<ExamSelect />);

  await screen.findByText("UPSC CSE");

  // <option value="upsc-cse">UPSC CSE</option>
  const upscOption = screen.getByText("UPSC CSE").closest("option");
  expect(upscOption.value).toBe("upsc-cse");

  const sscOption = screen.getByText("SSC CGL").closest("option");
  expect(sscOption.value).toBe("ssc-cgl");
});

test("selecting an exam writes the slug into the form value", async () => {
  api.get.mockResolvedValue({ items: EXAM_ITEMS });
  render(<ExamSelect />);

  await screen.findByText("UPSC CSE");

  fireEvent.change(screen.getByTestId("exam-select"), {
    target: { value: "ssc-cgl" },
  });

  // The select's current value is the slug — not the label "SSC CGL".
  expect(screen.getByTestId("exam-select").value).toBe("ssc-cgl");
});

test("falls back to empty options when api.get rejects", async () => {
  api.get.mockRejectedValue(new Error("network error"));
  render(<ExamSelect />);

  // Only the fallback "Not provided" option — no exam rows.
  await waitFor(() => expect(api.get).toHaveBeenCalled());
  expect(screen.queryByText("UPSC CSE")).toBeNull();
  expect(screen.getByText("Not provided")).toBeTruthy();
});

describe("GATE-1 readiness label", () => {
  function primeReadiness(study) {
    api.get.mockImplementation((path) =>
      path === "/api/study/exams"
        ? study instanceof Error
          ? Promise.reject(study)
          : Promise.resolve(study)
        : Promise.resolve({ items: EXAM_ITEMS }),
    );
  }

  test("a not-ready exam is labelled 'Syllabus coming soon' and stays selectable", async () => {
    primeReadiness({
      items: [
        { slug: "upsc-cse", planner_ready: true },
        { slug: "ssc-cgl", planner_ready: false },
      ],
    });
    render(<ExamSelect />);
    const soon = await screen.findByText("SSC CGL · Syllabus coming soon");
    expect(soon.closest("option").value).toBe("ssc-cgl");
    expect(soon.closest("option").disabled).toBe(false);
    // A ready exam carries no label.
    expect(screen.getByText("UPSC CSE").closest("option").value).toBe("upsc-cse");
    fireEvent.change(screen.getByTestId("exam-select"), { target: { value: "ssc-cgl" } });
    expect(screen.getByTestId("exam-select").value).toBe("ssc-cgl");
  });

  test.each([
    ["the readiness read fails", new Error("down")],
    ["the coverage read behind it failed", {
      coverage_read_failed: true,
      items: [{ slug: "ssc-cgl", planner_ready: false }],
    }],
  ])("no exam is labelled when %s", async (_name, study) => {
    primeReadiness(study);
    render(<ExamSelect />);
    expect(await screen.findByText("SSC CGL")).toBeTruthy();
    await waitFor(() => expect(api.get).toHaveBeenCalledWith("/api/study/exams"));
    expect(screen.queryByText(/Syllabus coming soon/)).toBeNull();
  });
});
