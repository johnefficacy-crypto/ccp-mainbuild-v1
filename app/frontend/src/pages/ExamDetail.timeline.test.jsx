import React from "react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { render, screen, within } from "@testing-library/react";
import ExamDetail from "./ExamDetail";
import { UPSC_CSE_2026 } from "../features/study/components/exam-timeline/__fixtures__/timelineFixtures";

global.IntersectionObserver = class {
  observe() {}
  unobserve() {}
  disconnect() {}
};

jest.mock("../lib/api", () => ({
  api: { get: jest.fn(), post: jest.fn(() => Promise.resolve()) },
}));

function renderWith({ timeline, recruitments = [] }) {
  const { api } = require("../lib/api");
  api.get.mockImplementation((url) => {
    if (url === "/api/exams/upsc-cse/timeline") {
      return timeline instanceof Error ? Promise.reject(timeline) : Promise.resolve(timeline);
    }
    if (url.includes("/api/exams/")) return Promise.resolve({ exam: { id: "e1", name: "UPSC CSE", slug: "upsc-cse" } });
    if (url === "/api/recruitments") return Promise.resolve({ items: recruitments });
    return Promise.resolve({});
  });
  return render(
    <MemoryRouter initialEntries={["/app/exam-intelligence/exams/upsc-cse"]}>
      <Routes>
        <Route path="/app/exam-intelligence/exams/:slug" element={<ExamDetail />} />
      </Routes>
    </MemoryRouter>,
  );
}

test("'The cycle at a glance' shows the exam's current verified cycle without the study-plan footer", async () => {
  renderWith({ timeline: UPSC_CSE_2026 });
  const tl = await screen.findByTestId("exam-detail-timeline");
  expect(screen.getByText("The cycle at a glance")).toBeInTheDocument();
  expect(within(tl).getAllByTestId("xt-segment")).toHaveLength(3);
  expect(within(tl).getByTestId("xt-study-mode").textContent).toBe("");
  expect(within(tl).getByRole("link", { name: /official notice/i })).toBeInTheDocument();
});

test("a failed timeline read only hides the panel", async () => {
  renderWith({ timeline: new Error("boom") });
  await screen.findByText("All exams");
  expect(screen.queryByTestId("exam-detail-timeline")).not.toBeInTheDocument();
});
