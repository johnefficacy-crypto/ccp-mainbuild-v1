import React from "react";
import { MemoryRouter } from "react-router-dom";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";

const mockGet = jest.fn();
const mockPatch = jest.fn();
jest.mock("../../../lib/api", () => ({
  __esModule: true,
  api: { get: (...a) => mockGet(...a), patch: (...a) => mockPatch(...a) },
}));
jest.mock("../components/reports", () => ({
  __esModule: true,
  ErrorTypeDonut: ({ data }) => <div data-testid="donut">{data.map((d) => d.label).join(",")}</div>,
}));

// eslint-disable-next-line import/first
import Mistakes, { EMPTY_COPY, EMPTY_FILTERED_COPY, LOAD_ERROR_COPY } from "../Mistakes";

const TOPIC = "77777777-0000-0000-0000-000000000001";
const ROWS = [
  { id: "m1", question_text: "Stem from a mock?", my_answer: "Other", correct_answer: "Right", source_kind: "mock",
    status: "open", root_cause: "unknown", topic_id: TOPIC, seen_count: 2 },
  { id: "m2", question_text: "Stem from practice?", my_answer: "B", correct_answer: "A", source_kind: "practice",
    status: "open", root_cause: "unknown", topic_id: null, seen_count: 1 },
  { id: "m3", question_text: "Typed by hand", source_kind: "manual", status: "mastered", root_cause: "concept",
    topic_id: null, seen_count: 1 },
];

let book;
let patterns;
function serve() {
  mockGet.mockImplementation((url) => {
    if (url.startsWith("/api/study/reports/mistakes")) return Promise.resolve(patterns);
    const qs = new URLSearchParams(url.split("?")[1] || "");
    const rows = book.filter(
      (m) => (!qs.get("source_kind") || m.source_kind === qs.get("source_kind"))
        && (!qs.get("status") || m.status === qs.get("status")),
    );
    return Promise.resolve({ mistakes: rows });
  });
}

function renderPage() {
  return render(
    <MemoryRouter>
      <Mistakes />
    </MemoryRouter>,
  );
}

beforeEach(() => {
  mockGet.mockReset();
  mockPatch.mockReset();
  book = ROWS;
  patterns = { items: [] };
  serve();
});

test("lists mistake-book rows from every source", async () => {
  renderPage();
  const rows = await screen.findAllByTestId("mistake-row");
  expect(mockGet).toHaveBeenCalledWith("/api/mistakes");
  expect(rows.map((r) => r.dataset.source)).toEqual(["mock", "practice", "manual"]);
  expect(within(rows[0]).getByText("Stem from a mock?")).toBeInTheDocument();
  expect(within(rows[0]).getByText("Other")).toBeInTheDocument();
  expect(within(rows[0]).getByText("Right")).toBeInTheDocument();
  expect(within(rows[0]).getByText("Missed 2 times")).toBeInTheDocument();
  expect(within(rows[2]).getByTestId("mistake-source").textContent).toBe("Added by me");
});

test("the practice link targets the topic route, only when the mistake has a topic", async () => {
  renderPage();
  const rows = await screen.findAllByTestId("mistake-row");
  const link = within(rows[0]).getByTestId("mistake-practice-link");
  expect(link.textContent).toBe("Practice this topic");
  expect(link.getAttribute("href")).toBe(`/app/study/topics/${TOPIC}`);
  expect(within(rows[1]).queryByTestId("mistake-practice-link")).toBeNull();
});

test("source and status filters query the mistake book", async () => {
  renderPage();
  await screen.findAllByTestId("mistake-row");

  fireEvent.click(screen.getByTestId("mistake-filter-source-practice"));
  await waitFor(() => expect(mockGet).toHaveBeenCalledWith("/api/mistakes?source_kind=practice"));
  await waitFor(() => expect(screen.getAllByTestId("mistake-row")).toHaveLength(1));
  expect(screen.getByText("Stem from practice?")).toBeInTheDocument();
  expect(screen.getByTestId("mistake-filter-source-practice").getAttribute("aria-pressed")).toBe("true");

  fireEvent.click(screen.getByTestId("mistake-filter-status-mastered"));
  await waitFor(() =>
    expect(mockGet).toHaveBeenCalledWith("/api/mistakes?source_kind=practice&status=mastered"));
  expect((await screen.findByTestId("mistakes-empty")).textContent).toBe(EMPTY_FILTERED_COPY);

  fireEvent.click(screen.getByTestId("mistake-filter-source-all"));
  await waitFor(() => expect(mockGet).toHaveBeenCalledWith("/api/mistakes?status=mastered"));
  await waitFor(() => expect(screen.getAllByTestId("mistake-row")).toHaveLength(1));
  expect(screen.getByText("Typed by hand")).toBeInTheDocument();
});

test("an empty mistake book shows the automatic-capture empty state", async () => {
  book = [];
  renderPage();
  expect((await screen.findByTestId("mistakes-empty")).textContent).toBe(EMPTY_COPY);
  expect(EMPTY_COPY).toBe("No mistakes yet — they'll appear here automatically after your next mock");
  expect(screen.queryByTestId("mistake-patterns")).toBeNull();
});

test("a failed load shows an error with retry", async () => {
  mockGet.mockImplementation((url) =>
    (url.startsWith("/api/mistakes") ? Promise.reject(new Error("down")) : Promise.resolve({ items: [] })));
  renderPage();
  expect((await screen.findByTestId("mistakes-error")).textContent).toContain(LOAD_ERROR_COPY);
  serve();
  fireEvent.click(screen.getByText("Retry"));
  expect(await screen.findAllByTestId("mistake-row")).toHaveLength(3);
});

test("the learner changes the root cause and marks a mistake mastered", async () => {
  mockPatch.mockImplementation((url, body) => Promise.resolve({ ...ROWS[0], ...body }));
  renderPage();
  const [row] = await screen.findAllByTestId("mistake-row");

  fireEvent.change(within(row).getByTestId("mistake-root-cause"), { target: { value: "silly" } });
  await waitFor(() => expect(mockPatch).toHaveBeenCalledWith("/api/mistakes/m1", { root_cause: "silly" }));
  await waitFor(() => expect(within(row).getByTestId("mistake-root-cause").value).toBe("silly"));

  fireEvent.click(within(row).getByTestId("mistake-toggle-mastered"));
  await waitFor(() => expect(mockPatch).toHaveBeenCalledWith("/api/mistakes/m1", { status: "mastered" }));
  await waitFor(() => expect(within(row).getByTestId("mistake-status").textContent).toBe("Mastered"));
});

test("mock analytics show as a secondary Patterns section when there is data", async () => {
  patterns = { items: [{ error_type: "conceptual", count: 4 }, { error_type: "careless", count: 0 }] };
  renderPage();
  const section = await screen.findByTestId("mistake-patterns");
  expect(within(section).getByTestId("donut").textContent).toBe("conceptual");
  expect(mockGet).toHaveBeenCalledWith("/api/study/reports/mistakes?days=90");
});

test("shows no internal ids or platform state", async () => {
  const { container } = renderPage();
  await screen.findAllByTestId("mistake-row");
  expect(container.textContent).not.toMatch(/m1|77777777|verified|untagged/i);
});
