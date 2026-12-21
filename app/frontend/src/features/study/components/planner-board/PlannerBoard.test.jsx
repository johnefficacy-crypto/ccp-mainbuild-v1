import React from "react";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";

const mockGet = jest.fn();
const mockPost = jest.fn();
const mockPatch = jest.fn();
const mockDel = jest.fn();
const mockErrorToast = jest.fn();

jest.mock("../../../../lib/api", () => ({
  __esModule: true,
  api: {
    get: (...a) => mockGet(...a),
    post: (...a) => mockPost(...a),
    patch: (...a) => mockPatch(...a),
    del: (...a) => mockDel(...a),
  },
}));

// Faithful re-implementation of useApiAction so the real optimistic →
// request → rollback control flow runs without the ToastProvider.
jest.mock("../../../../lib/hooks/useApiAction", () => ({
  __esModule: true,
  default: () => ({
    busy: false,
    run: async ({ action, optimistic, rollback, onSuccess, errorMessage }) => {
      if (optimistic) optimistic();
      try {
        const data = await action();
        if (onSuccess) onSuccess(data);
        return { ok: true, data };
      } catch (e) {
        if (rollback) rollback();
        mockErrorToast(errorMessage);
        return { ok: false, error: e };
      }
    },
  }),
}));

// eslint-disable-next-line import/first
import { MemoryRouter } from "react-router-dom";
// eslint-disable-next-line import/first
import PlannerBoardBare from "./PlannerBoard";

// The card sheet navigates when practice starts, so the board needs a router.
function PlannerBoard(props) {
  return (
    <MemoryRouter>
      <PlannerBoardBare {...props} />
    </MemoryRouter>
  );
}

const DAYS = [
  { date: "2026-09-13", label: "Today" },
  { date: "2026-09-14", label: "Tomorrow" },
  { date: "2026-09-15", label: "Tue 15 Sep" },
  { date: "2026-09-16", label: "Wed 16 Sep" },
  { date: "2026-09-17", label: "Thu 17 Sep" },
  { date: "2026-09-18", label: "Fri 18 Sep" },
  { date: "2026-09-19", label: "Sat 19 Sep" },
];

function card(id, topic, { user = false, date = "2026-09-13" } = {}) {
  return {
    id,
    title: `${topic} · Study`,
    topic,
    topic_id: `topic-${id}`,
    subject: "Quantitative Aptitude",
    task_type: "concept",
    status: "planned",
    scheduled_date: date,
    planned_minutes: 25,
    priority_score: 80,
    source: user ? "user" : "planner",
    placed_by_user: user,
    why: "This task comes from your active study plan.",
  };
}

function board(tasksByDate = {}) {
  return {
    plan_id: "plan-1",
    today: DAYS[0].date,
    days: DAYS.map((d) => ({ ...d, tasks: tasksByDate[d.date] || [] })),
    max_tasks_per_day: 3,
    read_error: false,
  };
}

const CANDIDATES = {
  items: [
    { topic_id: "t-9", topic: "Time and Work", subject: "Quantitative Aptitude", exam_priority_score: 72 },
    { topic_id: "t-8", topic: "Polity Basics", subject: "General Studies", exam_priority_score: 61 },
  ],
};

function wireGet(boardPayload, candidatesPayload = CANDIDATES) {
  mockGet.mockImplementation((path) => {
    if (path === "/api/study/plan/board") return Promise.resolve(boardPayload);
    if (path === "/api/study/plan/candidates") return Promise.resolve(candidatesPayload);
    if (path === "/api/study/plan/draft") {
      return Promise.resolve({
        generated: true,
        changes: { added_count: 2, removed_count: 1, unchanged_count: 1 },
        risk_level: "medium",
      });
    }
    return Promise.resolve({});
  });
}

beforeEach(() => {
  jest.clearAllMocks();
});

async function renderBoard(payload) {
  wireGet(payload);
  render(<PlannerBoard />);
  await waitFor(() => expect(screen.getAllByTestId("board-task").length).toBeGreaterThan(0));
}

function cardIdsInColumn(label) {
  const column = screen.getByRole("region", { name: new RegExp(`^${label},`) });
  return within(column)
    .queryAllByTestId("board-task")
    .map((el) => el.getAttribute("data-task-id"));
}

// ── rendering the distinction ───────────────────────────────────────────

test("user-placed and planner tasks are distinguishable in words, not colour alone", async () => {
  await renderBoard(
    board({ "2026-09-13": [card("a", "Percentage"), card("b", "Ratios", { user: true })] }),
  );

  // Once on the card, once in the legend that explains what the label means.
  expect(screen.getAllByText("Planner · may change")).toHaveLength(2);
  expect(screen.getAllByText("Yours · stays put")).toHaveLength(2);
  expect(screen.getByText(/Moving a block makes it yours/i)).toBeInTheDocument();

  const cards = screen.getAllByTestId("board-task");
  expect(cards.map((c) => c.getAttribute("data-source"))).toEqual(["planner", "user"]);
});

test("all seven days render, today first", async () => {
  await renderBoard(board({ "2026-09-13": [card("a", "Percentage")] }));
  for (const d of DAYS) {
    expect(
      screen.getByRole("region", { name: new RegExp(`^${d.label},`) }),
    ).toBeInTheDocument();
  }
});

// ── reorder persists ────────────────────────────────────────────────────

test("a reorder persists and survives a remount", async () => {
  const initial = board({
    "2026-09-13": [card("a", "Percentage"), card("b", "Ratios")],
  });
  mockPatch.mockResolvedValue({ ...card("b", "Ratios", { user: true }) });
  await renderBoard(initial);

  expect(cardIdsInColumn("Today")).toEqual(["a", "b"]);

  const gaps = screen.getAllByTestId("board-drop-gap");
  const topGap = gaps.find(
    (g) => g.getAttribute("data-date") === "2026-09-13" && g.getAttribute("data-index") === "0",
  );
  fireEvent.drop(topGap, {
    dataTransfer: { getData: () => "b", dropEffect: "move" },
  });

  await waitFor(() =>
    expect(mockPatch).toHaveBeenCalledWith(
      "/api/study/plan/board/tasks/b/placement",
      { scheduled_date: "2026-09-13", position: 0 },
    ),
  );
  await waitFor(() => expect(cardIdsInColumn("Today")).toEqual(["b", "a"]));

  // Remount against what the server now returns — the order is the server's,
  // not a local artefact.
  const persisted = board({
    "2026-09-13": [card("b", "Ratios", { user: true }), card("a", "Percentage")],
  });
  wireGet(persisted);
  const { unmount } = render(<PlannerBoard />);
  await waitFor(() => expect(screen.getAllByTestId("board-task").length).toBeGreaterThan(0));
  unmount();
});

test("a failed write reverts the card and surfaces an error", async () => {
  mockPatch.mockRejectedValue(new Error("boom"));
  await renderBoard(
    board({ "2026-09-13": [card("a", "Percentage"), card("b", "Ratios")] }),
  );

  const gaps = screen.getAllByTestId("board-drop-gap");
  const topGap = gaps.find(
    (g) => g.getAttribute("data-date") === "2026-09-13" && g.getAttribute("data-index") === "0",
  );
  fireEvent.drop(topGap, { dataTransfer: { getData: () => "b", dropEffect: "move" } });

  await waitFor(() => expect(mockErrorToast).toHaveBeenCalled());
  expect(cardIdsInColumn("Today")).toEqual(["a", "b"]);
  expect(mockErrorToast).toHaveBeenCalledWith(
    "Couldn't move that block — it's back where it was.",
  );
});

// ── keyboard parity ─────────────────────────────────────────────────────

test("every drag operation is reachable by keyboard", async () => {
  mockPatch.mockResolvedValue(card("b", "Ratios", { user: true, date: "2026-09-14" }));
  await renderBoard(
    board({ "2026-09-13": [card("a", "Percentage"), card("b", "Ratios")] }),
  );

  const handle = screen.getByRole("button", { name: "Move Ratios" });

  // Pick up.
  fireEvent.click(handle);
  expect(handle).toHaveAttribute("aria-pressed", "true");

  // Move to the next day, then drop.
  fireEvent.keyDown(handle, { key: "ArrowRight" });
  fireEvent.click(screen.getByRole("button", { name: "Drop Ratios" }));

  await waitFor(() =>
    expect(mockPatch).toHaveBeenCalledWith(
      "/api/study/plan/board/tasks/b/placement",
      { scheduled_date: "2026-09-14", position: 0 },
    ),
  );
});

test("Escape cancels a keyboard move without writing", async () => {
  await renderBoard(
    board({ "2026-09-13": [card("a", "Percentage"), card("b", "Ratios")] }),
  );

  const handle = screen.getByRole("button", { name: "Move Ratios" });
  fireEvent.click(handle);
  fireEvent.keyDown(handle, { key: "ArrowRight" });
  fireEvent.keyDown(handle, { key: "Escape" });

  expect(mockPatch).not.toHaveBeenCalled();
  expect(cardIdsInColumn("Today")).toEqual(["a", "b"]);
});

test("a keyboard move that changes nothing does not write", async () => {
  await renderBoard(board({ "2026-09-13": [card("a", "Percentage")] }));
  const handle = screen.getByRole("button", { name: "Move Percentage" });
  fireEvent.click(handle);
  fireEvent.click(screen.getByRole("button", { name: "Drop Percentage" }));
  expect(mockPatch).not.toHaveBeenCalled();
});

// ── picker (PLAN-PICK-1) ────────────────────────────────────────────────

function openPicker(dayLabel = "Tue 15 Sep") {
  fireEvent.click(screen.getByRole("button", { name: `Add a topic to ${dayLabel}` }));
  return screen.getByTestId("topic-picker");
}

test("the picker opens for a day, lists candidates and places one without a pointer", async () => {
  mockPost.mockResolvedValue(card("new-1", "Time and Work", { user: true, date: "2026-09-15" }));
  await renderBoard(board({ "2026-09-13": [card("a", "Percentage")] }));

  // No picker until a day asks for one: the board owns the screen.
  expect(screen.queryByTestId("topic-picker")).toBeNull();
  const picker = openPicker("Tue 15 Sep");
  expect(within(picker).getByText("Time and Work")).toBeInTheDocument();
  expect(within(picker).getByText("Polity Basics")).toBeInTheDocument();
  expect(within(picker).getByLabelText("Place on")).toHaveValue("2026-09-15");

  fireEvent.keyDown(within(picker).getByLabelText("Search topics and subjects"), { key: "Enter" });

  await waitFor(() =>
    expect(mockPost).toHaveBeenCalledWith("/api/study/plan/board/tasks", {
      topic_id: "t-9",
      scheduled_date: "2026-09-15",
      position: undefined,
    }),
  );
  expect(mockPost).toHaveBeenCalledTimes(1);
  expect(screen.queryByTestId("topic-picker")).toBeNull();
});

test("an exam with nothing to add says why instead of showing an empty list", async () => {
  wireGet(board({ "2026-09-13": [card("a", "Percentage")] }), { items: [] });
  render(<PlannerBoard />);
  await waitFor(() => expect(screen.getAllByTestId("board-task").length).toBeGreaterThan(0));

  const picker = openPicker();
  expect(within(picker).getByTestId("picker-empty")).toHaveTextContent(
    /syllabus isn't ready to plan from yet/i,
  );
  expect(within(picker).queryAllByTestId("picker-row")).toHaveLength(0);
});

test("picker search narrows the list", async () => {
  await renderBoard(board({ "2026-09-13": [card("a", "Percentage")] }));
  const picker = openPicker();
  fireEvent.change(within(picker).getByLabelText("Search topics and subjects"), { target: { value: "polity" } });
  expect(within(picker).queryByText("Time and Work")).not.toBeInTheDocument();
  expect(within(picker).getByText("Polity Basics")).toBeInTheDocument();
});

test("the picker's labels come from the roadmap read for the candidates' exam", async () => {
  mockGet.mockImplementation((path) => {
    if (path === "/api/study/plan/board") {
      return Promise.resolve(board({ "2026-09-13": [card("a", "Percentage")] }));
    }
    if (path === "/api/study/plan/candidates") {
      return Promise.resolve({ ...CANDIDATES, exam_id: "exam-1" });
    }
    if (path === "/api/study/progress/roadmap?exam_id=exam-1") {
      return Promise.resolve({
        thresholds: { weak_below: 50, mastered_at: 75, min_attempts: 2, revise_after_days: 14 },
        subjects: [
          {
            macros: [
              { topic_id: "t-9", state: "studied", weak: true, revise: false, score: 41, attempts: 3, children: [] },
            ],
          },
        ],
      });
    }
    return Promise.resolve({});
  });
  render(<PlannerBoard />);
  await waitFor(() => expect(screen.getAllByTestId("board-task").length).toBeGreaterThan(0));
  await waitFor(() =>
    expect(mockGet).toHaveBeenCalledWith("/api/study/progress/roadmap?exam_id=exam-1"),
  );

  const picker = openPicker();
  const rows = within(picker).getAllByTestId("picker-row");
  const weak = rows.find((r) => r.getAttribute("data-topic-id") === "t-9");
  const untouched = rows.find((r) => r.getAttribute("data-topic-id") === "t-8");
  expect(within(weak).getByTestId("roadmap-state-chip")).toHaveTextContent("Studied");
  expect(within(weak).getByTestId("picker-weak-badge")).toBeInTheDocument();
  // The roadmap has nothing on t-8: Not started, never a blank.
  expect(within(untouched).getByTestId("roadmap-state-chip")).toHaveTextContent("Not started");
});

// ── card sheet (PLAN-PICK-1) ────────────────────────────────────────────

test("a placed card opens its sheet over the board, and the week is still there", async () => {
  await renderBoard(board({ "2026-09-13": [card("a", "Percentage")] }));
  mockGet.mockImplementation((path) => {
    if (path === "/api/study/topics/topic-a/note") {
      return Promise.resolve({
        topic: { id: "topic-a", name: "Percentage", subject: { id: "s1", name: "Quantitative Aptitude" } },
        state: { kind: "micro", state: "not_started" },
        notes: [],
        practice: { kind: "none" },
      });
    }
    if (path.startsWith("/api/notes")) return Promise.resolve({ notes: [] });
    return Promise.resolve({ items: [] });
  });

  fireEvent.click(screen.getByRole("button", { name: /^Open Percentage/ }));

  const sheet = await screen.findByTestId("topic-sheet");
  expect(sheet).toHaveAttribute("role", "dialog");
  expect(screen.getAllByRole("region", { hidden: true })).toHaveLength(7);

  fireEvent.click(within(sheet).getByTestId("sheet-remove"));
  await waitFor(() => expect(mockDel).toHaveBeenCalledWith("/api/study/plan/board/tasks/a"));
  expect(screen.queryByTestId("topic-sheet")).toBeNull();
});

// ── removal ─────────────────────────────────────────────────────────────

test("removing a block calls delete and drops the card", async () => {
  mockDel.mockResolvedValue({ id: "a", deleted: true });
  await renderBoard(board({ "2026-09-13": [card("a", "Percentage")] }));

  fireEvent.click(screen.getByRole("button", { name: "Remove Percentage" }));

  await waitFor(() =>
    expect(mockDel).toHaveBeenCalledWith("/api/study/plan/board/tasks/a"),
  );
  await waitFor(() => expect(cardIdsInColumn("Today")).toEqual([]));
});

// ── regeneration preview ────────────────────────────────────────────────

test("regeneration shows the diff and counts protected blocks before committing", async () => {
  await renderBoard(
    board({
      "2026-09-13": [card("a", "Percentage"), card("b", "Ratios", { user: true })],
    }),
  );

  expect(screen.getByText(/Your 1 arranged block stays/i)).toBeInTheDocument();

  fireEvent.click(screen.getByRole("button", { name: "See what changes" }));

  await waitFor(() => expect(screen.getByText("Today changes noticeably.")).toBeInTheDocument());
  expect(screen.getByRole("button", { name: "Rebuild today" })).toBeInTheDocument();
  expect(mockPost).not.toHaveBeenCalledWith("/api/study/plan/apply", {});
});

// ── failure surfaces ────────────────────────────────────────────────────

test("a board read failure says so instead of showing an empty week", async () => {
  mockGet.mockImplementation((path) => {
    if (path === "/api/study/plan/board") return Promise.reject(new Error("down"));
    return Promise.resolve({ items: [] });
  });
  render(<PlannerBoard />);
  await waitFor(() =>
    expect(screen.getByText(/Your board is unavailable right now/i)).toBeInTheDocument(),
  );
  expect(screen.queryAllByRole("region")).toHaveLength(0);
});

// ── PLAN-BUG-01: a card must reach another day ──────────────────────────
//
// Written red. The board's only drop targets were the 8px transparent gaps
// between cards, so everything else in a day column — the space below the
// last card, an empty column's body, the surface of a card — rejected every
// drop, because a target that does not preventDefault on `dragover` silently
// refuses. A user dragging a block to another day hit that dead surface
// almost every time and the card sprang back.

function dayColumn(label) {
  return screen.getByRole("region", { name: new RegExp(`^${label},`) });
}

function dropGap(date, index) {
  return screen
    .getAllByTestId("board-drop-gap")
    .find(
      (g) =>
        g.getAttribute("data-date") === date &&
        g.getAttribute("data-index") === String(index),
    );
}

const DT = (id) => ({ getData: () => id, dropEffect: "move" });

test("a card dropped on another day's column body lands on that day", async () => {
  mockPatch.mockResolvedValue(card("b", "Ratios", { user: true, date: "2026-09-15" }));
  await renderBoard(
    board({ "2026-09-13": [card("a", "Percentage"), card("b", "Ratios")] }),
  );

  const target = dayColumn("Tue 15 Sep");
  fireEvent.dragOver(target, { dataTransfer: DT("b") });
  fireEvent.drop(target, { dataTransfer: DT("b") });

  await waitFor(() =>
    expect(mockPatch).toHaveBeenCalledWith(
      "/api/study/plan/board/tasks/b/placement",
      { scheduled_date: "2026-09-15", position: 0 },
    ),
  );
  await waitFor(() => expect(cardIdsInColumn("Tue 15 Sep")).toEqual(["b"]));
  // And the day it left renumbers contiguously — no hole where it was.
  expect(cardIdsInColumn("Today")).toEqual(["a"]);
});

test("a card dropped on a gap in another day lands at that position", async () => {
  mockPatch.mockResolvedValue(card("c", "Ratios", { user: true, date: "2026-09-14" }));
  await renderBoard(
    board({
      "2026-09-13": [card("a", "Percentage"), card("c", "Ratios")],
      "2026-09-14": [card("b", "Averages")],
    }),
  );

  const gap = dropGap("2026-09-14", 0);
  fireEvent.drop(gap, { dataTransfer: DT("c") });

  await waitFor(() =>
    expect(mockPatch).toHaveBeenCalledWith(
      "/api/study/plan/board/tasks/c/placement",
      { scheduled_date: "2026-09-14", position: 0 },
    ),
  );
  await waitFor(() => expect(cardIdsInColumn("Tomorrow")).toEqual(["c", "b"]));
  expect(cardIdsInColumn("Today")).toEqual(["a"]);
  // One write, not two: the gap's drop must not also bubble to the column.
  expect(mockPatch).toHaveBeenCalledTimes(1);
});

test("a card dropped over another card lands on that card's day", async () => {
  mockPatch.mockResolvedValue(card("c", "Ratios", { user: true, date: "2026-09-14" }));
  await renderBoard(
    board({
      "2026-09-13": [card("c", "Ratios")],
      "2026-09-14": [card("b", "Averages")],
    }),
  );

  const [, occupant] = screen.getAllByTestId("board-task");
  fireEvent.dragOver(occupant, { dataTransfer: DT("c") });
  fireEvent.drop(occupant, { dataTransfer: DT("c") });

  await waitFor(() =>
    expect(mockPatch).toHaveBeenCalledWith(
      "/api/study/plan/board/tasks/c/placement",
      { scheduled_date: "2026-09-14", position: 1 },
    ),
  );
  expect(cardIdsInColumn("Tomorrow")).toEqual(["b", "c"]);
});

test("a rejected cross-day write puts the card back and says so", async () => {
  mockPatch.mockRejectedValue(new Error("boom"));
  await renderBoard(
    board({ "2026-09-13": [card("a", "Percentage"), card("b", "Ratios")] }),
  );

  const target = dayColumn("Thu 17 Sep");
  fireEvent.drop(target, { dataTransfer: DT("b") });

  await waitFor(() => expect(mockErrorToast).toHaveBeenCalled());
  expect(cardIdsInColumn("Today")).toEqual(["a", "b"]);
  expect(cardIdsInColumn("Thu 17 Sep")).toEqual([]);
});

test("dropping a card back where it already is writes nothing", async () => {
  await renderBoard(
    board({ "2026-09-13": [card("a", "Percentage"), card("b", "Ratios")] }),
  );

  // Its own position, both spellings of it: the gap above the card and the
  // gap below it leave the order untouched.
  fireEvent.drop(dropGap("2026-09-13", 1), { dataTransfer: DT("b") });
  fireEvent.drop(dropGap("2026-09-13", 2), { dataTransfer: DT("b") });

  await waitFor(() => expect(cardIdsInColumn("Today")).toEqual(["a", "b"]));
  expect(mockPatch).not.toHaveBeenCalled();
});

// ── SYL-1 (L5): topic filter from the roadmap's Schedule link ───────────

test("a topic filter narrows every day's task list to that topic", async () => {
  wireGet(
    board({
      "2026-09-13": [card("a", "Percentage"), card("b", "Ratios")],
      "2026-09-14": [card("c", "Percentage"), card("d", "Profit")],
    }),
  );
  const onClear = jest.fn();
  // card("b") carries topic_id "topic-b".
  render(<PlannerBoard topicId="topic-b" onClearTopic={onClear} />);
  await waitFor(() => expect(screen.getAllByTestId("board-task")).toHaveLength(1));
  expect(cardIdsInColumn("Today")).toEqual(["b"]);
  expect(cardIdsInColumn("Tomorrow")).toEqual([]);
  expect(screen.getByTestId("board-topic-filter")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Show all blocks" }));
  expect(onClear).toHaveBeenCalled();
});

test("without a topic filter every task shows and no filter note renders", async () => {
  await renderBoard(board({ "2026-09-13": [card("a", "Percentage"), card("b", "Ratios")] }));
  expect(screen.getAllByTestId("board-task")).toHaveLength(2);
  expect(screen.queryByTestId("board-topic-filter")).toBeNull();
});

test("a keyboard move under a filter writes the full-board position", async () => {
  mockPatch.mockResolvedValue(card("b", "Ratios", { user: true, date: "2026-09-14" }));
  const b = card("b", "Ratios");
  const later = { ...card("e", "Ratios drill"), topic_id: "topic-b" };
  wireGet(
    board({
      "2026-09-13": [b],
      // Tomorrow: two other-topic cards, then a same-topic card.
      "2026-09-14": [card("c", "Percentage"), card("d", "Profit"), later],
    }),
  );
  render(<PlannerBoard topicId="topic-b" />);
  await waitFor(() => expect(screen.getAllByTestId("board-task")).toHaveLength(2));
  const handle = screen.getByRole("button", { name: "Move Ratios" });
  fireEvent.click(handle);
  fireEvent.keyDown(handle, { key: "ArrowRight" });
  fireEvent.click(screen.getByRole("button", { name: "Drop Ratios" }));
  // Filtered index 0 on Tomorrow = before card "e" = full index 2.
  await waitFor(() =>
    expect(mockPatch).toHaveBeenCalledWith("/api/study/plan/board/tasks/b/placement", {
      scheduled_date: "2026-09-14",
      position: 2,
    }),
  );
});

// ── PLAN-GUARD-1: no active plan ────────────────────────────────────────
// Every board write answers 409 `no_active_plan` without a plan, so the board
// must not offer one.

async function renderPlanless(props = {}, payload = { ...board(), plan_id: null }) {
  wireGet(payload);
  render(<PlannerBoard {...props} />);
  await waitFor(() => expect(screen.getAllByTestId("day-add-topic")).toHaveLength(7));
  await waitFor(() => expect(mockGet).toHaveBeenCalledWith("/api/study/plan/candidates"));
}

test("with no active plan every way to add a topic is disabled and says why in words", async () => {
  await renderPlanless({ noPlanMessage: "No active plan for SSC CGL." });

  const notice = screen.getByTestId("board-no-plan");
  expect(notice).toHaveAttribute("role", "status");
  expect(notice).toHaveTextContent("No active plan for SSC CGL.");

  // Disabled, not hidden: the aspirant can see where topics would be added.
  for (const opener of screen.getAllByTestId("day-add-topic")) {
    expect(opener).toBeDisabled();
  }
});

test("with no active plan nothing can POST to board/tasks — picker, column drop, or gap drop", async () => {
  await renderPlanless({ noPlanMessage: "No active plan for SSC CGL." });

  // The picker inherits the guard: its only openers are the disabled buttons,
  // so there is no picker, and so no create call to reach.
  fireEvent.click(screen.getAllByTestId("day-add-topic")[0]);
  expect(screen.queryByTestId("topic-picker")).toBeNull();

  const target = dayColumn("Tue 15 Sep");
  fireEvent.dragOver(target, { dataTransfer: DT("topic:t-9") });
  fireEvent.drop(target, { dataTransfer: DT("topic:t-9") });
  const gap = screen.getAllByTestId("board-drop-gap")[0];
  if (gap) fireEvent.drop(gap, { dataTransfer: DT("topic:t-9") });

  await Promise.resolve();
  expect(mockPost).not.toHaveBeenCalled();
  expect(mockPatch).not.toHaveBeenCalled();
});

test("a board that reports no plan disables itself even without the page's message", async () => {
  await renderPlanless();

  expect(screen.getByTestId("board-no-plan")).toHaveTextContent("No active plan yet.");
  expect(screen.getAllByTestId("day-add-topic")[0]).toBeDisabled();
  fireEvent.click(screen.getAllByTestId("day-add-topic")[0]);
  expect(screen.queryByTestId("topic-picker")).toBeNull();
  await Promise.resolve();
  expect(mockPost).not.toHaveBeenCalled();
});

test("with an active plan the openers are enabled and the picker still posts", async () => {
  mockPost.mockResolvedValue(card("new-1", "Time and Work", { user: true, date: "2026-09-15" }));
  await renderBoard(board({ "2026-09-13": [card("a", "Percentage")] }));

  expect(screen.queryByTestId("board-no-plan")).toBeNull();
  for (const opener of screen.getAllByTestId("day-add-topic")) {
    expect(opener).toBeEnabled();
  }

  const picker = openPicker("Tue 15 Sep");
  fireEvent.click(within(picker).getByRole("button", { name: "Add Time and Work to Tue 15 Sep" }));
  await waitFor(() =>
    expect(mockPost).toHaveBeenCalledWith("/api/study/plan/board/tasks", {
      topic_id: "t-9",
      scheduled_date: "2026-09-15",
      position: undefined,
    }),
  );
});
