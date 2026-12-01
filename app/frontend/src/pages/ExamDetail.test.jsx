import React from "react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { render, screen, within } from "@testing-library/react";
import ExamDetail from "./ExamDetail";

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

function renderExamDetail(slug = "upsc-cse") {
  const { api } = require("../lib/api");
  // Provide a matched recruitment so the full detail view renders (not the no-cycle branch).
  api.get.mockImplementation((url) => {
    if (url.includes("/api/exams/")) return Promise.resolve({ exam: { id: "e1", name: "UPSC CSE", slug } });
    if (url === "/api/recruitments") return Promise.resolve({ items: [{ id: "r1", exam_id: "e1", apply_window: { close: "2026-12-01" } }] });
    if (url.includes("/api/recruitments/r1")) return Promise.resolve({ id: "r1", name: "UPSC CSE 2026", organization: "UPSC", eligibility_preview: { verdict: "pending", fail_reasons: [] }, posts: [] });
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

test("parent link copy is 'All exams', not 'All recruitments'", async () => {
  renderExamDetail();
  const link = await screen.findByText("All exams");
  expect(link).toBeTruthy();
  expect(screen.queryByText("All recruitments")).toBeNull();
});

test("renders an Accountability Partner CTA linking to /app/accountability with the exam", async () => {
  renderExamDetail();
  const cta = await screen.findByTestId("accountability-cta");
  expect(cta.getAttribute("href")).toContain("/app/accountability?exam=upsc-cse");
});

function renderExamDetailNoCycle(slug = "upsc-cse") {
  const { api } = require("../lib/api");
  // Exam resolves, but no recruitment maps to it — the exam-only render path.
  api.get.mockImplementation((url) => {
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

test("renders PYQ Explorer (exam intelligence) even when no recruitment cycle exists", async () => {
  renderExamDetailNoCycle();
  // Exam-level intelligence stays visible.
  expect(await screen.findByTestId("pyq-explorer")).toBeTruthy();
  // A single no-active-cycle banner replaces the repeated recruitment panels.
  expect(screen.getByTestId("no-cycle-banner")).toBeTruthy();
  // Recruitment-only sections are hidden entirely (not shown as empty panels).
  expect(screen.queryByTestId("eligibility-panel")).toBeNull();
  // Recruitment-only actions are hidden.
  expect(screen.queryByTestId("detail-save-btn")).toBeNull();
  expect(screen.queryByTestId("detail-track-btn")).toBeNull();
  expect(screen.queryByTestId("detail-official-link")).toBeNull();
});


// ── EI-BUG-2: posts are read with the backend's key names ───────────────────
// GET /api/recruitments/:id (canonical.py get_recruitment) returns each post as
// exactly { name, vacancies, payScale }. The page used to read post_name /
// pay_level, so both rendered blank.
function renderExamDetailWithPosts(posts, slug = "upsc-cse") {
  const { api } = require("../lib/api");
  api.get.mockImplementation((url) => {
    if (url.includes("/api/exams/")) return Promise.resolve({ exam: { id: "e1", name: "UPSC CSE", slug } });
    if (url === "/api/recruitments") return Promise.resolve({ items: [{ id: "r1", exam_id: "e1", apply_window: { close: "2026-12-01" } }] });
    if (url.includes("/api/recruitments/r1")) return Promise.resolve({ id: "r1", name: "UPSC CSE 2026", organization: "UPSC", eligibility_preview: { verdict: "pending", fail_reasons: [] }, posts });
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

test("post name and pay level render from the backend's { name, vacancies, payScale } shape", async () => {
  renderExamDetailWithPosts([
    { name: "Assistant Section Officer", vacancies: 120, payScale: "7" },
    { name: "Inspector of Income Tax", vacancies: 40, payScale: "Level 7 (44900-142400)" },
  ]);

  const list = within(await screen.findByTestId("posts-list"));
  const items = list.getAllByRole("listitem");
  expect(items).toHaveLength(2);
  expect(items[0]).toHaveTextContent("Assistant Section Officer");
  expect(items[0]).toHaveTextContent("Pay level 7");
  expect(items[1]).toHaveTextContent("Inspector of Income Tax");
  expect(items[1]).toHaveTextContent("Pay level Level 7 (44900-142400)");

  // The per-post requirements list reads the same payload.
  const reqs = screen.getAllByTestId("post-requirements-item");
  expect(reqs).toHaveLength(2);
  expect(reqs[0]).toHaveTextContent("Assistant Section Officer");
  expect(reqs[0]).toHaveTextContent("Group — · Pay level 7");
});

test("a post with no pay level shows its name and omits the pay-level text", async () => {
  renderExamDetailWithPosts([{ name: "Multi Tasking Staff", vacancies: 900, payScale: null }]);

  const list = within(await screen.findByTestId("posts-list"));
  const item = list.getByRole("listitem");
  expect(item).toHaveTextContent("Multi Tasking Staff");
  expect(item).not.toHaveTextContent(/Pay level/);

  // Requirements list keeps its existing "Group —" placeholder, with no pay level appended.
  const req = screen.getByTestId("post-requirements-item");
  expect(req).toHaveTextContent("Multi Tasking Staff");
  expect(req).toHaveTextContent("Group —");
  expect(req).not.toHaveTextContent(/Pay level/);
});
