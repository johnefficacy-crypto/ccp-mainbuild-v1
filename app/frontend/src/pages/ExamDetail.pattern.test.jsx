import React from "react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { render, screen, within } from "@testing-library/react";
import ExamDetail from "./ExamDetail";

// EI-UI-1: compact exam-pattern summary row on the exam page.

// ExamDetailAnchorNav uses IntersectionObserver which jsdom does not provide.
global.IntersectionObserver = class {
  observe() {}
  unobserve() {}
  disconnect() {}
};

jest.mock("../lib/api", () => ({
  api: {
    get: jest.fn(),
    post: jest.fn(() => Promise.resolve()),
  },
}));

function renderExamDetailWithPattern(pattern, slug = "upsc-cse") {
  const { api } = require("../lib/api");
  api.get.mockImplementation((url) => {
    if (url.includes("/api/exam-intelligence/exams/")) {
      return Promise.resolve({ available: false, pattern });
    }
    if (url.includes("/api/exams/")) return Promise.resolve({ exam: { id: "e1", name: "UPSC CSE", slug } });
    if (url === "/api/recruitments") return Promise.resolve({ items: [] });
    return Promise.resolve({});
  });
  return render(
    <MemoryRouter initialEntries={[`/app/eligibility/exams/${slug}`]}>
      <Routes>
        <Route path="/app/eligibility/exams/:slug" element={<ExamDetail />} />
      </Routes>
    </MemoryRouter>,
  );
}

test("summary row shows one chip per phase and links to the full pattern", async () => {
  renderExamDetailWithPattern({
    source: "cycle",
    cycle_name: "CSE 2026",
    phases: [
      { phase_slug: "prelims", phase_name: "Prelims", phase_order: 1, total_questions: 100, duration_mins: 120, sections: [] },
      { phase_slug: "mains", phase_name: "Mains", phase_order: 2, total_marks: 1750, sections: [] },
      { phase_slug: "interview", phase_name: "Interview", phase_order: 3, sections: [{ name: "Personality Test", marks: 275 }] },
    ],
  });

  const row = within(await screen.findByTestId("exam-pattern-summary"));
  expect(row.getAllByTestId("exam-pattern-chip").map((c) => c.textContent)).toEqual([
    "Prelims · 100 Q · 120 min",
    "Mains · 1750 marks",
    "Interview",
  ]);

  // The link opens the full table in the Exam Intelligence section.
  const link = row.getByRole("link", { name: "Full pattern" });
  expect(link).toHaveAttribute("href", "#exam-pattern");
  expect(document.getElementById("exam-pattern")).toBe(screen.getByTestId("exam-pattern-card"));
});

test("summary row is hidden when the payload has no pattern", async () => {
  renderExamDetailWithPattern(null);
  await screen.findByText("All exams");
  await screen.findByText("Verified intelligence not available yet");
  expect(screen.queryByTestId("exam-pattern-summary")).toBeNull();
});
