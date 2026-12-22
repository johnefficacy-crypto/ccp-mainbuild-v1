import React from "react";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";

const mockGet = jest.fn();
const mockPost = jest.fn();
const mockNavigate = jest.fn();

jest.mock("../../../../lib/api", () => ({
  __esModule: true,
  api: { get: (...a) => mockGet(...a), post: (...a) => mockPost(...a) },
}));

jest.mock("../../../../lib/hooks/useApiAction", () => ({
  __esModule: true,
  default: () => ({
    busy: false,
    run: async ({ action }) => {
      try {
        return { ok: true, data: await action() };
      } catch (e) {
        return { ok: false, error: e };
      }
    },
  }),
}));

jest.mock("react-router-dom", () => ({
  ...jest.requireActual("react-router-dom"),
  useNavigate: () => mockNavigate,
}));

// eslint-disable-next-line import/first
import TopicCardSheet, {
  MY_NOTES_NONE,
  PRACTICE_NAME,
  READ_NOTES_NONE,
} from "./TopicCardSheet";
// eslint-disable-next-line import/first
import { PRACTICE_NONE_REASON } from "./topicPractice";

const DAYS = [
  { date: "2026-09-13", label: "Today" },
  { date: "2026-09-14", label: "Tomorrow" },
  { date: "2026-09-15", label: "Tue 15 Sep" },
];

const TASK = {
  id: "task-1",
  topic_id: "t1",
  topic: "Percentage",
  subject: "Quantitative Aptitude",
  scheduled_date: "2026-09-13",
};

const AUTHORED = [
  {
    card_id: "card-1",
    card_code: "QA-PCT",
    title: "Percentage in one page",
    one_line: "Everything is a fraction of 100.",
    sections: [
      { key: "base", title: "Change of base", blocks: [{ type: "paragraph", text: "Authored paragraph about base change." }] },
    ],
  },
];

function topicPage(overrides = {}) {
  return {
    topic: { id: "t1", name: "Percentage", subject: { id: "s1", name: "Quantitative Aptitude" } },
    state: {
      kind: "macro", state: "studied", weak: true, revise: false, score: 41.6, attempts: 3,
      last_practiced: "2026-09-01T10:00:00+00:00",
    },
    notes: AUTHORED,
    practice: { kind: "pyq_topic", launch: { mode: "topic", target_id: "t1", exam_id: "e1", limit: 200 } },
    ...overrides,
  };
}

const SUBJECTS_INTERACTIVE = {
  items: [
    {
      subject_id: "s1",
      practice: {
        available: true,
        modes: [{ type: "interactive_practice", route_type: "server_launch", launch_mode: "interactive_practice" }],
      },
    },
  ],
};

function wire({ page = topicPage(), notes = [], subjects = SUBJECTS_INTERACTIVE } = {}) {
  mockGet.mockImplementation((path) => {
    if (path === "/api/study/topics/t1/note") {
      return page instanceof Error ? Promise.reject(page) : Promise.resolve(page);
    }
    if (path.startsWith("/api/notes")) return Promise.resolve({ notes });
    if (path === "/api/study/subjects") return Promise.resolve(subjects);
    return Promise.resolve({});
  });
}

function renderSheet(props = {}) {
  const handlers = { onMove: jest.fn(), onRemove: jest.fn(), onClose: jest.fn() };
  render(
    <MemoryRouter>
      <TopicCardSheet task={TASK} days={DAYS} {...handlers} {...props} />
    </MemoryRouter>,
  );
  return handlers;
}

async function ready() {
  await waitFor(() => expect(screen.getByTestId("sheet-state")).toBeInTheDocument());
  await waitFor(() => expect(mockGet).toHaveBeenCalledWith("/api/study/subjects"));
  await screen.findByTestId("sheet-my-notes");
}

beforeEach(() => {
  jest.clearAllMocks();
});

test("the header shows topic, subject, state, score, attempts and last practised", async () => {
  wire();
  renderSheet();
  await ready();

  expect(screen.getByRole("dialog", { name: "Percentage" })).toBeInTheDocument();
  expect(screen.getByTestId("sheet-subject")).toHaveTextContent("Quantitative Aptitude");
  expect(within(screen.getByTestId("sheet-state")).getByTestId("roadmap-state-chip")).toHaveTextContent("Studied");
  expect(screen.getByTestId("sheet-weak-badge")).toBeInTheDocument();
  expect(screen.getByTestId("sheet-score")).toHaveTextContent("Score 42");
  expect(screen.getByTestId("sheet-attempts")).toHaveTextContent("3 attempts");
  expect(screen.getByTestId("sheet-last-practised")).toHaveTextContent(/Last practised .*2026/);
});

test("score, attempts and last practised are omitted where they do not exist", async () => {
  wire({ page: topicPage({ state: { kind: "micro", state: "not_started" } }) });
  renderSheet();
  await ready();

  expect(within(screen.getByTestId("sheet-state")).getByTestId("roadmap-state-chip")).toHaveTextContent("Not started");
  expect(screen.queryByTestId("sheet-score")).toBeNull();
  expect(screen.queryByTestId("sheet-attempts")).toBeNull();
  expect(screen.queryByTestId("sheet-last-practised")).toBeNull();
});

test("every action is present", async () => {
  wire();
  renderSheet();
  await ready();

  expect(screen.getByRole("button", { name: "Read notes" })).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "My notes" })).toBeInTheDocument();
  expect(screen.getByRole("button", { name: PRACTICE_NAME })).toBeInTheDocument();
  expect(screen.getByLabelText("Move to another day")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Move" })).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Remove from plan" })).toBeInTheDocument();
});

test("Read notes and My notes open different content, inside the sheet", async () => {
  wire({
    notes: [
      { id: "n1", topic_id: "t1", title: "My shortcut", body: "x% of y is y% of x." },
      { id: "n2", topic_id: "other", title: "Unrelated", body: "Not this topic." },
    ],
  });
  renderSheet();
  await ready();
  await waitFor(() => expect(screen.getByTestId("sheet-my-notes")).toBeEnabled());

  fireEvent.click(screen.getByTestId("sheet-read-notes"));
  expect(screen.getByTestId("sheet-authored-notes")).toHaveTextContent("Authored paragraph about base change.");
  expect(screen.queryByTestId("sheet-personal-notes")).toBeNull();

  fireEvent.click(screen.getByTestId("sheet-my-notes"));
  const mine = screen.getByTestId("sheet-personal-notes");
  expect(mine).toHaveTextContent("x% of y is y% of x.");
  expect(mine).not.toHaveTextContent("Not this topic.");
  expect(screen.queryByTestId("sheet-authored-notes")).toBeNull();

  // Neither navigated: the week is still underneath.
  expect(mockNavigate).not.toHaveBeenCalled();
  expect(screen.getByTestId("topic-sheet")).toBeInTheDocument();
});

test("notes that do not exist are disabled with a reason in text, never hidden", async () => {
  wire({ page: topicPage({ notes: [] }), notes: [] });
  renderSheet();
  await ready();
  await waitFor(() =>
    expect(screen.getByTestId("sheet-my-notes-reason")).toHaveTextContent(MY_NOTES_NONE),
  );

  const read = screen.getByTestId("sheet-read-notes");
  expect(read).toBeDisabled();
  expect(screen.getByTestId("sheet-read-notes-reason")).toHaveTextContent(READ_NOTES_NONE);
  expect(read).toHaveAttribute("aria-describedby", "sheet-read-notes-reason");
  expect(read).not.toHaveAttribute("title");

  expect(screen.getByTestId("sheet-my-notes")).toBeDisabled();
});

test("Practice opens the interactive engine where the subject has it", async () => {
  wire();
  mockPost.mockResolvedValue({ kind: "pyq_practice", route: "/app/study/mocks/attempts/att-1", attempt_id: "att-1" });
  renderSheet();
  await ready();
  await waitFor(() => expect(screen.getByTestId("sheet-practice")).toBeEnabled());

  fireEvent.click(screen.getByTestId("sheet-practice"));
  await waitFor(() => expect(mockNavigate).toHaveBeenCalledWith("/app/study/mocks/attempts/att-1"));
  expect(mockPost).toHaveBeenCalledTimes(1);
  expect(mockPost).toHaveBeenCalledWith("/api/study/subjects/s1/practice/start", {
    mode: "interactive_practice",
    topic_id: "t1",
  });
});

test("Practice falls back to PYQ practice where the subject has no interactive engine", async () => {
  wire({ subjects: { items: [{ subject_id: "s1", practice: { available: false, modes: [] } }] } });
  mockPost.mockResolvedValue({ attempt_id: "att-2" });
  renderSheet();
  await ready();

  fireEvent.click(screen.getByTestId("sheet-practice"));
  await waitFor(() => expect(mockNavigate).toHaveBeenCalledWith("/app/study/mocks/attempts/att-2"));
  expect(mockPost).toHaveBeenCalledWith("/api/study/mocks/practice/start", {
    mode: "topic", target_id: "t1", exam_id: "e1", limit: 200,
  });
});

test("Practice is disabled with a reason where nothing exists", async () => {
  wire({ page: topicPage({ practice: { kind: "none", reason: "not_practicable" } }) });
  renderSheet();
  await ready();

  const practice = screen.getByTestId("sheet-practice");
  expect(practice).toBeDisabled();
  expect(screen.getByTestId("sheet-practice-reason")).toHaveTextContent(PRACTICE_NONE_REASON);
  fireEvent.click(practice);
  expect(mockPost).not.toHaveBeenCalled();
});

test("a failed practice start says so and stays on the week", async () => {
  wire();
  mockPost.mockRejectedValue(new Error("boom"));
  renderSheet();
  await ready();
  await waitFor(() => expect(screen.getByTestId("sheet-practice")).toBeEnabled());

  fireEvent.click(screen.getByTestId("sheet-practice"));
  expect(await screen.findByTestId("sheet-practice-error")).toHaveTextContent(/Couldn't start practice/);
  expect(mockNavigate).not.toHaveBeenCalled();
});

test("Move offers the other days and Remove hands the task back", async () => {
  wire();
  const { onMove, onRemove } = renderSheet();
  await ready();

  const select = screen.getByLabelText("Move to another day");
  expect(within(select).queryByRole("option", { name: "Today" })).toBeNull();
  fireEvent.change(select, { target: { value: "2026-09-15" } });
  fireEvent.click(screen.getByRole("button", { name: "Move" }));
  expect(onMove).toHaveBeenCalledWith(TASK, "2026-09-15");

  fireEvent.click(screen.getByRole("button", { name: "Remove from plan" }));
  expect(onRemove).toHaveBeenCalledWith(TASK);
});

test("Escape closes the sheet", async () => {
  wire();
  const { onClose } = renderSheet();
  await ready();
  fireEvent.keyDown(screen.getByTestId("topic-sheet"), { key: "Escape" });
  expect(onClose).toHaveBeenCalledTimes(1);
});

test("a topic whose details cannot be read keeps Move and Remove, and explains the rest", async () => {
  wire({ page: Object.assign(new Error("nope"), { status: 503 }) });
  renderSheet();
  await screen.findByTestId("sheet-topic-error");

  expect(screen.getByTestId("sheet-read-notes")).toBeDisabled();
  expect(screen.getByTestId("sheet-read-notes-reason")).toBeInTheDocument();
  expect(screen.getByTestId("sheet-practice")).toBeDisabled();
  expect(screen.getByTestId("sheet-practice-reason")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Move" })).toBeEnabled();
  expect(screen.getByRole("button", { name: "Remove from plan" })).toBeEnabled();
});
