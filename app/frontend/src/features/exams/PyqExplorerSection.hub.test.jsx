import React from "react";
import { render, screen, fireEvent, waitFor, within } from "@testing-library/react";
import ToastProvider from "../../shared/ui/ToastProvider";

const mockNavigate = jest.fn();
jest.mock("react-router-dom", () => ({ useNavigate: () => mockNavigate }));
jest.mock("../../lib/api", () => ({
  api: { get: jest.fn(), post: jest.fn() },
  getApiErrorMessage: (e) => (e && e.detail && e.detail.detail) || (e && e.message) || "",
}));
const { api } = require("../../lib/api");
const PyqExplorerSection = require("./PyqExplorerSection").default;

const DISCLOSURE =
  "These questions are reconstructed from candidates' recollections. Wording and answer keys may differ from the actual paper.";

// Shape of GET /pyq-summary after EI-REDESIGN-1. Subjects arrive sorted by
// question count; topics by count within the exam.
const makeSummary = (overrides = {}) => ({
  exam_id: "e1",
  verified_only: true,
  totals: { papers: 8, questions: 12 },
  years_available: [2020, 2021, 2022, 2023],
  recall_basis: "memory_based",
  by_year: [
    { year: 2023, questions: 4, papers: 2 },
    { year: 2022, questions: 3, papers: 2 },
    { year: 2021, questions: 3, papers: 2 },
    { year: 2020, questions: 2, papers: 2 },
  ],
  by_phase: [
    { phase_key: "1:", phase_name: "Phase I", questions: 7 },
    { phase_key: "2:st-gen", phase_name: "Phase II", questions: 5 },
  ],
  by_subject: [
    { subject_id: "s-fin", subject_name: "Finance", questions: 7 },
    { subject_id: "s-eco", subject_name: "Economics", questions: 5 },
  ],
  by_topic: [
    {
      topic_id: "t-markets",
      topic_name: "Financial Markets",
      subject_id: "s-fin",
      questions: 5,
      share_of_subject_pct: 71.4,
      years: [2020, 2021, 2022, 2023],
      practice_enabled: true,
      practice_mode: "topic_rollup",
      microtopics: [
        { topic_id: "t-primary", topic_name: "Primary Markets", questions: 3, years: [2020, 2021, 2023], practice_enabled: true, practice_mode: "topic" },
        { topic_id: "t-secondary", topic_name: "Secondary Markets", questions: 2, years: [2022], practice_enabled: false, practice_mode: "topic" },
      ],
    },
    {
      topic_id: "t-inflation",
      topic_name: "Inflation",
      subject_id: "s-eco",
      questions: 5,
      share_of_subject_pct: 100,
      years: [2021, 2023],
      practice_enabled: true,
      practice_mode: "topic",
      microtopics: [],
    },
    {
      topic_id: "t-ratios",
      topic_name: "Ratio Analysis",
      subject_id: "s-fin",
      questions: 2,
      share_of_subject_pct: 28.6,
      years: [2022, 2023],
      practice_enabled: false,
      practice_mode: "topic",
      microtopics: [],
    },
  ],
  ...overrides,
});

const LIST = {
  exam_id: "e1",
  total: 1,
  items: [
    {
      id: "q1",
      paper_id: "p1",
      paper_year: 2023,
      phase_name: "Phase I",
      subject_id: "s-fin",
      subject_name: "Finance",
      difficulty: null,
      question_number: 1,
      question_text: "Q1",
      options: [],
      topics: [{ id: "t-primary", name: "Primary Markets" }],
    },
  ],
};

let summary;

const renderExplorer = () =>
  render(
    <ToastProvider>
      <PyqExplorerSection examSlug="sebi-grade-a" examName="SEBI Grade A" />
    </ToastProvider>
  );

const pyqsCalls = () => api.get.mock.calls.map((c) => c[0]).filter((u) => u.includes("/pyqs"));
const lastPyqsParams = () => new URLSearchParams(pyqsCalls().slice(-1)[0].split("?")[1]);

beforeEach(() => {
  summary = makeSummary();
  api.get.mockReset();
  api.post.mockReset();
  mockNavigate.mockReset();
  api.get.mockImplementation((url) => {
    if (url.includes("/pyq-summary")) return Promise.resolve(summary);
    if (url.includes("/pyqs")) return Promise.resolve(LIST);
    return Promise.resolve({});
  });
});

test("default view is tiles, year/phase bars and subject tabs — not a raw question feed", async () => {
  renderExplorer();
  expect(await screen.findByTestId("pyq-summary-charts")).toBeTruthy();
  expect(screen.getByTestId("summary-tile-pyqs")).toHaveTextContent("12");
  expect(screen.getByTestId("summary-tile-years")).toHaveTextContent("4");
  expect(screen.getByTestId("summary-tile-years")).toHaveTextContent("2020–2023");
  expect(screen.getByTestId("summary-tile-subjects")).toHaveTextContent("2");
  expect(screen.getByTestId("summary-by-year")).toBeTruthy();
  expect(screen.getByTestId("summary-by-phase")).toBeTruthy();
  expect(screen.queryByTestId("summary-by-subject")).toBeNull();
  expect(screen.queryByTestId("summary-by-difficulty")).toBeNull();
  expect(screen.queryByTestId("pyq-paper-cards")).toBeNull();
  expect(screen.getByTestId("pyq-subject-topics")).toBeTruthy();
  expect(screen.queryByTestId("pyq-question-card")).toBeNull();
});

test("learner surface never shows internal or placeholder labels", async () => {
  // Hostile payload: fields an older backend sent, plus rows the UI must drop.
  summary = makeSummary({
    totals: { papers: 8, questions: 12, projected_practice_ready: 9, practiceable_papers: 3 },
    by_year: [...makeSummary().by_year, { year: null, questions: 1, papers: 1 }],
    by_subject: [...makeSummary().by_subject, { subject_id: null, subject_name: "Untagged", questions: 2 }],
    by_difficulty: [{ difficulty: "unknown", questions: 12 }],
    papers: [{ paper_id: "p1", year: 2023, practice_ready_count: 2, practice_enabled: true }],
  });
  const { container } = renderExplorer();
  await screen.findByTestId("pyq-subject-topics");
  fireEvent.click(screen.getAllByTestId("pyq-topic-expand")[0]);
  fireEvent.click(screen.getByTestId("pyq-browse-toggle"));
  await screen.findByTestId("pyq-question-card");

  const text = container.textContent;
  ["Untagged", "Practice-ready", "Unknown", "Date n/a", "(provisional)", "HIGH-YIELD"].forEach((banned) => {
    expect(text.toLowerCase()).not.toContain(banned.toLowerCase());
  });
  expect(text).not.toContain("null");
});

test("subject tabs are ordered by question count and label name + count", async () => {
  renderExplorer();
  const tabs = await screen.findAllByTestId("pyq-subject-tab");
  expect(tabs.map((t) => t.textContent.replace(/\s+/g, " ").trim())).toEqual(["Finance 7", "Economics 5"]);
  expect(tabs[0]).toHaveAttribute("aria-selected", "true");

  // Only the active subject's topics are listed.
  const names = () => screen.getAllByTestId("pyq-topic-row").map((r) => r.getAttribute("data-topic-id"));
  expect(names()).toEqual(["t-markets", "t-ratios"]);
  fireEvent.click(tabs[1]);
  expect(names()).toEqual(["t-inflation"]);
});

test("topic row shows count, share of subject and a years strip", async () => {
  renderExplorer();
  await screen.findByTestId("pyq-subject-topics");
  const row = within(screen.getAllByTestId("pyq-topic-row")[1]); // Ratio Analysis
  expect(row.getByText("Ratio Analysis")).toBeTruthy();
  expect(row.getByText("2 PYQs · 28.6% of subject")).toBeTruthy();
  const strip = row.getByTestId("pyq-years-strip");
  expect(strip).toHaveAttribute("aria-label", "Appeared in 2022, 2023");
  const marks = [...strip.querySelectorAll("[data-year]")];
  expect(marks.map((m) => m.getAttribute("data-year"))).toEqual(["2020", "2021", "2022", "2023"]);
  expect(marks.map((m) => m.getAttribute("data-filled"))).toEqual(["false", "false", "true", "true"]);
});

test("'Every year' badge only when the topic appears in every available year (and there are >= 2)", async () => {
  renderExplorer();
  await screen.findByTestId("pyq-subject-topics");
  const [markets, ratios] = screen.getAllByTestId("pyq-topic-row");
  expect(within(markets).getByTestId("pyq-every-year")).toHaveTextContent("Every year");
  expect(within(ratios).queryByTestId("pyq-every-year")).toBeNull();
});

test("no 'Every year' badge when only one year is available", async () => {
  summary = makeSummary({
    years_available: [2023],
    by_topic: makeSummary().by_topic.map((t) => ({ ...t, years: [2023], microtopics: [] })),
  });
  renderExplorer();
  await screen.findByTestId("pyq-subject-topics");
  expect(screen.queryByTestId("pyq-every-year")).toBeNull();
});

test("Practice is hidden when practice_enabled is false", async () => {
  renderExplorer();
  await screen.findByTestId("pyq-subject-topics");
  const [markets, ratios] = screen.getAllByTestId("pyq-topic-row");
  expect(within(markets).getByTestId("pyq-topic-practice-btn")).toBeTruthy();
  expect(within(ratios).queryByTestId("pyq-topic-practice-btn")).toBeNull();

  fireEvent.click(within(markets).getByTestId("pyq-topic-expand"));
  const [primary, secondary] = screen.getAllByTestId("pyq-microtopic-row");
  expect(within(primary).getByTestId("pyq-topic-practice-btn")).toBeTruthy();
  expect(within(secondary).queryByTestId("pyq-topic-practice-btn")).toBeNull();
});

test("parent row Practice posts mode topic_rollup with limit 200", async () => {
  api.post.mockResolvedValue({ outcome: "ready", attempt_id: "att-1" });
  renderExplorer();
  await screen.findByTestId("pyq-subject-topics");
  const [markets] = screen.getAllByTestId("pyq-topic-row");
  fireEvent.click(within(markets).getByTestId("pyq-topic-practice-btn"));

  await waitFor(() =>
    expect(api.post).toHaveBeenCalledWith("/api/study/mocks/practice/start", {
      mode: "topic_rollup",
      target_id: "t-markets",
      exam_id: "e1",
      limit: 200,
    })
  );
  await waitFor(() => expect(mockNavigate).toHaveBeenCalledWith("/app/study/mocks/attempts/att-1"));
});

test("microtopic row Practice posts mode topic", async () => {
  api.post.mockResolvedValue({ outcome: "ready", attempt_id: "att-2" });
  renderExplorer();
  await screen.findByTestId("pyq-subject-topics");
  fireEvent.click(screen.getAllByTestId("pyq-topic-expand")[0]);
  const [primary] = screen.getAllByTestId("pyq-microtopic-row");
  fireEvent.click(within(primary).getByTestId("pyq-topic-practice-btn"));

  await waitFor(() =>
    expect(api.post).toHaveBeenCalledWith("/api/study/mocks/practice/start", {
      mode: "topic",
      target_id: "t-primary",
      exam_id: "e1",
      limit: 200,
    })
  );
});

test("a parent topic with no microtopics posts mode topic", async () => {
  api.post.mockResolvedValue({ outcome: "ready", attempt_id: "att-3" });
  renderExplorer();
  fireEvent.click((await screen.findAllByTestId("pyq-subject-tab"))[1]); // Economics
  fireEvent.click(within(screen.getByTestId("pyq-topic-row")).getByTestId("pyq-topic-practice-btn"));
  await waitFor(() =>
    expect(api.post).toHaveBeenCalledWith(
      "/api/study/mocks/practice/start",
      expect.objectContaining({ mode: "topic", target_id: "t-inflation" })
    )
  );
});

test("an empty topic pool shows an inline message and does not navigate", async () => {
  const err = new Error();
  err.status = 409;
  api.post.mockRejectedValue(err);
  renderExplorer();
  await screen.findByTestId("pyq-subject-topics");
  fireEvent.click(within(screen.getAllByTestId("pyq-topic-row")[0]).getByTestId("pyq-topic-practice-btn"));
  const banner = await screen.findByTestId("pyq-practice-error");
  expect(banner.textContent).toMatch(/topic isn't available for practice yet/i);
  expect(mockNavigate).not.toHaveBeenCalled();
});

test("memory-based corpus shows the recall disclosure line", async () => {
  renderExplorer();
  expect(await screen.findByTestId("pyq-recall-disclosure")).toHaveTextContent(DISCLOSURE);
});

test("mixed corpus shows the disclosure; official corpus does not", async () => {
  summary = makeSummary({ recall_basis: "mixed" });
  const first = renderExplorer();
  expect(await screen.findByTestId("pyq-recall-disclosure")).toBeTruthy();
  first.unmount();

  summary = makeSummary({ recall_basis: "official" });
  renderExplorer();
  await screen.findByTestId("pyq-subject-topics");
  expect(screen.queryByTestId("pyq-recall-disclosure")).toBeNull();
});

test("charts and tabs never state how much of the corpus they cover", async () => {
  // by_phase and by_subject deliberately sum to less than the 12-question total.
  summary = makeSummary({
    by_phase: [{ phase_key: "1:", phase_name: "Phase I", questions: 7 }],
    by_subject: [{ subject_id: "s-fin", subject_name: "Finance", questions: 7 }],
  });
  const { container } = renderExplorer();
  await screen.findByTestId("pyq-subject-topics");
  expect(container.textContent).not.toMatch(/Based on|\bof 12\b/i);
  expect(container.querySelector('[data-testid$="-basis"]')).toBeNull();
});

test("phase bars use the group key, so repeated phase names cannot collide", async () => {
  const spy = jest.spyOn(console, "error").mockImplementation(() => {});
  summary = makeSummary({
    by_phase: [
      { phase_key: "2:st-gen", phase_name: "Phase II — General", questions: 4 },
      { phase_key: "2:st-legal", phase_name: "Phase II — Legal", questions: 1 },
    ],
  });
  renderExplorer();
  await screen.findByTestId("summary-by-phase");
  expect(spy.mock.calls.some((c) => String(c[0]).includes("same key"))).toBe(false);
  spy.mockRestore();
});

test("browse is opt-in: initial render hits /pyq-summary but never /pyqs until Browse opens", async () => {
  renderExplorer();
  await screen.findByTestId("pyq-summary-charts");
  const urls = () => api.get.mock.calls.map((c) => c[0]);
  expect(urls().some((u) => u.includes("/pyq-summary"))).toBe(true);
  expect(pyqsCalls()).toHaveLength(0);

  fireEvent.click(screen.getByTestId("pyq-browse-toggle"));
  await screen.findByTestId("pyq-browse");
  // One list read — topic options come from the summary, not from paging /pyqs.
  await waitFor(() => expect(pyqsCalls()).toHaveLength(1));
});

test("browse is scoped to the active subject tab, with Year and Phase chips and no difficulty filter", async () => {
  renderExplorer();
  await screen.findByTestId("pyq-subject-topics");
  fireEvent.click(screen.getByTestId("pyq-browse-toggle"));
  await screen.findByTestId("pyq-browse");
  await waitFor(() => expect(lastPyqsParams().get("subject_id")).toBe("s-fin"));

  const browse = within(screen.getByTestId("pyq-browse"));
  expect(browse.queryByText("Difficulty")).toBeNull();
  expect(browse.queryByText("Subject")).toBeNull();
  expect(browse.queryByText("Source / Trust")).toBeNull();
  expect(
    within(screen.getByTestId("pyq-year-chips")).getAllByRole("button").map((b) => b.textContent)
  ).toEqual(["2020", "2021", "2022", "2023"]);

  fireEvent.click(within(screen.getByTestId("pyq-phase-chips")).getByText("Phase II"));
  await waitFor(() => expect(lastPyqsParams().get("phase_key")).toBe("2:st-gen"));
  fireEvent.click(within(screen.getByTestId("pyq-year-chips")).getByText("2022"));
  await waitFor(() => expect(lastPyqsParams().get("year")).toBe("2022"));

  // Topic options are the active subject's topics, straight from the summary.
  const topicSelect = browse.getByLabelText("Topic");
  expect([...topicSelect.options].map((o) => o.textContent)).toEqual([
    "Any topic",
    "Financial Markets",
    "— Primary Markets",
    "— Secondary Markets",
    "Ratio Analysis",
  ]);
  fireEvent.change(topicSelect, { target: { value: "t-primary" } });
  await waitFor(() => expect(lastPyqsParams().get("topic_id")).toBe("t-primary"));

  // Switching subject re-scopes Browse and drops the topic filter.
  fireEvent.click(screen.getAllByTestId("pyq-subject-tab")[1]);
  await waitFor(() => expect(lastPyqsParams().get("subject_id")).toBe("s-eco"));
  expect(lastPyqsParams().get("topic_id")).toBeNull();
});
