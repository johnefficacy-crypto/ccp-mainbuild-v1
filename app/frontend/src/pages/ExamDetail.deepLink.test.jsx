// PYQ-NAV-1 (N2): a `#<section>` deep link lands on its section after the
// page's async content has rendered, and focus moves to the section heading.
import React from "react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import ExamDetail from "./ExamDetail";
import { ANCHOR_NAV_OFFSET } from "../features/exams/ExamDetailAnchorNav";

global.IntersectionObserver = class {
  observe() {}
  unobserve() {}
  disconnect() {}
};

jest.mock("../lib/api", () => ({
  api: { get: jest.fn(), post: jest.fn(() => Promise.resolve()) },
}));

// The section's layout position: it moves down once the deferred content
// (the recruitment detail) renders above it.
let layoutTop = 400;
let releaseRecruitments;
let reducedMotion = false;

beforeEach(() => {
  layoutTop = 400;
  reducedMotion = false;
  window.scrollTo = jest.fn();
  window.matchMedia = jest.fn(() => ({ matches: reducedMotion }));
  jest.spyOn(Element.prototype, "getBoundingClientRect").mockImplementation(function rect() {
    const top = this.id === "pyq-explorer" ? layoutTop : 0;
    return { top, bottom: top, left: 0, right: 0, width: 0, height: 0, x: 0, y: top };
  });
  const { api } = require("../lib/api");
  api.get.mockReset();
  api.get.mockImplementation((url) => {
    if (url === "/api/exams/sebi-grade-a") {
      return Promise.resolve({ exam: { id: "e1", name: "SEBI Grade A", slug: "sebi-grade-a" } });
    }
    if (url === "/api/recruitments") {
      // Deferred: arrives only when the test releases it.
      return new Promise((resolve) => {
        releaseRecruitments = () => resolve({ items: [] });
      });
    }
    return Promise.resolve({});
  });
});
afterEach(() => jest.restoreAllMocks());

function renderAt(url) {
  return render(
    <MemoryRouter initialEntries={[url]}>
      <Routes>
        <Route path="/app/exam-intelligence/exams/:slug" element={<ExamDetail />} />
      </Routes>
    </MemoryRouter>,
  );
}

const lastScroll = () => window.scrollTo.mock.calls.slice(-1)[0]?.[0];

test("#pyq-explorer scrolls to the section and focuses its heading after a deferred render", async () => {
  renderAt("/app/exam-intelligence/exams/sebi-grade-a#pyq-explorer");
  await screen.findByTestId("section-pyq-explorer");
  expect(document.getElementById("pyq-explorer-heading").getAttribute("tabindex")).toBe("-1");

  // Content is still arriving: focus has not moved yet.
  expect(document.activeElement.id).not.toBe("pyq-explorer-heading");

  // The deferred content lands and pushes the section down.
  layoutTop = 1200;
  await act(async () => {
    releaseRecruitments();
  });

  await waitFor(() => expect(document.activeElement.id).toBe("pyq-explorer-heading"), { timeout: 3000 });
  expect(lastScroll()).toEqual({ top: 1200 + window.scrollY - ANCHOR_NAV_OFFSET, behavior: "smooth" });
});

test("honours prefers-reduced-motion", async () => {
  reducedMotion = true;
  renderAt("/app/exam-intelligence/exams/sebi-grade-a#pyq-explorer");
  await screen.findByTestId("section-pyq-explorer");
  await act(async () => releaseRecruitments());
  await waitFor(() => expect(document.activeElement.id).toBe("pyq-explorer-heading"), { timeout: 3000 });
  expect(lastScroll().behavior).toBe("auto");
});

test("works for any section id, not just the PYQ Explorer", async () => {
  renderAt("/app/exam-intelligence/exams/sebi-grade-a#groups");
  await screen.findByTestId("section-groups");
  await act(async () => releaseRecruitments());
  await waitFor(() => expect(document.activeElement.id).toBe("groups-heading"), { timeout: 3000 });
});

test("an unknown hash does nothing", async () => {
  renderAt("/app/exam-intelligence/exams/sebi-grade-a#not-a-section");
  await screen.findByTestId("section-pyq-explorer");
  await act(async () => releaseRecruitments());
  await new Promise((r) => setTimeout(r, 600));
  expect(document.activeElement).toBe(document.body);
});

test("a reader who starts scrolling first is never yanked back", async () => {
  renderAt("/app/exam-intelligence/exams/sebi-grade-a#pyq-explorer");
  await screen.findByTestId("section-pyq-explorer");
  const before = window.scrollTo.mock.calls.length;
  fireEvent.wheel(window);
  await act(async () => releaseRecruitments());
  await new Promise((r) => setTimeout(r, 600));
  expect(document.activeElement.id).not.toBe("pyq-explorer-heading");
  expect(window.scrollTo.mock.calls.length).toBe(before);
});
