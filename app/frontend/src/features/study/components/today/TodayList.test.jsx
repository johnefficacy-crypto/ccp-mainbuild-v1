import React from "react";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";

const mockGet = jest.fn();
jest.mock("../../../../lib/api", () => ({
  __esModule: true,
  api: { get: (...a) => mockGet(...a) },
}));

/* eslint-disable import/first */
import TodayList from "./TodayList";
import TodayTaskRow, { taskTypeLabel } from "./TodayTaskRow";
import { TODAY_VIEW_KEY } from "./sittings";
/* eslint-enable import/first */

const WHY = "This task comes from your active study plan and focuses on Puzzles.";

const task = (id, subject, topic, extra = {}) => ({
  id,
  title: `${topic} · Concept learning`,
  time: "Today",
  status: "planned",
  done: false,
  subject,
  topic,
  task_type: "concept_learning",
  planned_minutes: 25,
  why_this_task_summary: WHY,
  ...extra,
});

const EIGHT = [
  task("a", "Reasoning", "Puzzles"),
  task("b", "Quantitative Aptitude", "Percentage", { task_type: "retrieval_practice" }),
  task("c", "Reasoning", "Seating Arrangement"),
  task("d", "English", "Reading Comprehension", { task_type: "revision" }),
  task("e", "Financial Awareness", "Banking Terms"),
  task("f", "Quantitative Aptitude", "Simple Interest"),
  task("g", "Reasoning", "Syllogism"),
  task("h", "English", "Cloze Test"),
];

const rowOrder = () =>
  screen.getAllByTestId(/^task-row-/).map((el) => el.getAttribute("data-testid").replace("task-row-", ""));

function renderList(tasks = EIGHT, handlers = {}) {
  const onToggle = handlers.onToggle || jest.fn();
  const onSetStatus = handlers.onSetStatus || jest.fn();
  const utils = render(<TodayList tasks={tasks} onToggle={onToggle} onSetStatus={onSetStatus} />);
  return { ...utils, onToggle, onSetStatus };
}

beforeEach(() => {
  mockGet.mockReset();
  mockGet.mockResolvedValue({ safe_user_copy: WHY, reasoning_trace: [], evidence: [] });
  window.localStorage.clear();
});

afterEach(() => jest.restoreAllMocks());

describe("row", () => {
  test("renders subject, topic, type and minutes", () => {
    renderList([EIGHT[1]]);
    expect(screen.getByTestId("task-topic-b")).toHaveTextContent(/^Percentage$/);
    expect(screen.getByTestId("task-subject-b")).toHaveTextContent("Quantitative Aptitude");
    expect(screen.getByTestId("task-type-b")).toHaveTextContent("Retrieval practice");
    expect(screen.getByTestId("task-minutes-b")).toHaveTextContent("25 min");
  });

  test("null minutes omits the minutes; nothing says 0", () => {
    renderList([task("z", "English", "Idioms", { planned_minutes: null, duration: null })]);
    expect(screen.queryByTestId("task-minutes-z")).toBeNull();
    const meta = screen.getByTestId("task-meta-z");
    expect(meta).toHaveTextContent("English");
    expect(meta).toHaveTextContent("Concept learning");
    expect(meta.textContent).not.toMatch(/\d/);
    expect(meta.textContent).not.toMatch(/min/);
  });

  test("no microtopic renders no microtopic line; a microtopic sits beneath the topic", () => {
    const { unmount } = renderList([EIGHT[0]]);
    expect(screen.queryByTestId("task-microtopic-a")).toBeNull();
    unmount();
    renderList([task("m", "Reasoning", "Puzzles", { microtopic: "Floor-based puzzles" })]);
    const topic = screen.getByTestId("task-topic-m");
    const micro = screen.getByTestId("task-microtopic-m");
    expect(micro).toHaveTextContent("Floor-based puzzles");
    expect(topic.compareDocumentPosition(micro) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  test("a bare row (no subject, type, minutes) renders the title and no meta line", () => {
    renderList([{ id: "x", title: "Loose block", status: "planned" }]);
    expect(screen.getByTestId("task-topic-x")).toHaveTextContent("Loose block");
    expect(screen.queryByTestId("task-meta-x")).toBeNull();
    expect(screen.queryByTestId("task-reasoning-toggle-x")).toBeNull();
  });

  test("the repeated 'Today' label is not printed on rows", () => {
    renderList(EIGHT.slice(0, 2));
    expect(within(screen.getByTestId("task-row-a")).queryByText("Today")).toBeNull();
  });

  test("an unknown task type is shown in words, not as a code", () => {
    expect(taskTypeLabel("mock_review")).toBe("Mock review");
    expect(taskTypeLabel(null)).toBe("");
  });
});

describe("why this task", () => {
  test("is closed by default: the sentence is not on the page", () => {
    renderList();
    expect(screen.queryByText(WHY)).toBeNull();
    const toggles = screen.getAllByRole("button", { name: "Why this task" });
    expect(toggles).toHaveLength(8);
    toggles.forEach((b) => expect(b).toHaveAttribute("aria-expanded", "false"));
    expect(mockGet).not.toHaveBeenCalled();
  });

  test("opens on activation with the payload text unchanged, and closes again", async () => {
    renderList();
    const toggle = screen.getByTestId("task-reasoning-toggle-a");
    fireEvent.click(toggle);
    expect(toggle).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByTestId("task-reasoning-summary-a").textContent).toBe(WHY);
    expect(screen.getAllByText(WHY)).toHaveLength(1);
    await waitFor(() => expect(mockGet).toHaveBeenCalledWith("/api/study/task-reasoning/a"));
    await waitFor(() => expect(screen.queryByText("Loading reasoning…")).toBeNull());
    expect(screen.getAllByText(WHY)).toHaveLength(1);
    fireEvent.click(toggle);
    expect(screen.queryByText(WHY)).toBeNull();
  });

  test("the disclosure keeps a 44px target", () => {
    renderList([EIGHT[0]]);
    expect(screen.getByTestId("task-reasoning-toggle-a").className).toMatch(/min-h-\[44px\]/);
  });
});

describe("sittings", () => {
  test("eight blocks: at most three labelled sittings, order preserved, headings sum to the day", () => {
    renderList();
    const groups = screen.getAllByTestId(/^today-group-sitting-/).filter((el) => el.tagName === "SECTION");
    expect(groups.length).toBeGreaterThan(1);
    expect(groups.length).toBeLessThanOrEqual(3);
    expect(rowOrder()).toEqual(["a", "b", "c", "d", "e", "f", "g", "h"]);
    const headings = screen.getAllByRole("heading", { level: 3 });
    expect(headings[0]).toHaveTextContent("First sitting");
    const blocks = headings.map((h) => Number(/(\d+) blocks?/.exec(h.textContent)[1]));
    expect(blocks.reduce((a, b) => a + b, 0)).toBe(8);
    const mins = headings.map((h) => {
      const m = /(?:(\d+)h)? ?(?:(\d+)m)?$/.exec(h.textContent.trim());
      return Number(m[1] || 0) * 60 + Number(m[2] || 0);
    });
    expect(mins.reduce((a, b) => a + b, 0)).toBe(200);
  });

  test("all minutes null: split by count, headings carry no minutes", () => {
    renderList(EIGHT.map((t) => ({ ...t, planned_minutes: null })));
    const headings = screen.getAllByRole("heading", { level: 3 });
    expect(headings.map((h) => h.textContent)).toEqual([
      "First sitting3 blocks", "Second sitting3 blocks", "Third sitting2 blocks",
    ]);
    expect(rowOrder()).toEqual(["a", "b", "c", "d", "e", "f", "g", "h"]);
  });

  test("a single sitting gets no heading", () => {
    renderList(EIGHT.slice(0, 2));
    expect(screen.queryByRole("heading", { level: 3 })).toBeNull();
  });
});

describe("view toggle", () => {
  test("is a real button, off by default, labelled by what it does", () => {
    renderList();
    const toggle = screen.getByTestId("today-view-toggle");
    expect(toggle.tagName).toBe("BUTTON");
    expect(toggle).toHaveAttribute("aria-pressed", "false");
    expect(toggle).toHaveTextContent("Group by subject");
    expect(screen.getByTestId("today-list")).toHaveAttribute("data-view", "sequence");
  });

  test("switches views, aria-pressed follows, grouped order matches first appearance", () => {
    renderList();
    const toggle = screen.getByTestId("today-view-toggle");
    fireEvent.click(toggle);
    expect(toggle).toHaveAttribute("aria-pressed", "true");
    expect(toggle).toHaveTextContent("Show as sequence");
    expect(screen.getAllByRole("heading", { level: 3 }).map((h) => h.textContent)).toEqual([
      "Reasoning3 blocks1h 15m",
      "Quantitative Aptitude2 blocks50m",
      "English2 blocks50m",
      "Financial Awareness1 block25m",
    ]);
    expect(rowOrder()).toEqual(["a", "c", "g", "b", "f", "d", "h", "e"]);
    expect(rowOrder()[0]).toBe("a");
    // Subject is the group heading here, so rows do not repeat it.
    expect(screen.queryByTestId("task-subject-a")).toBeNull();
    expect(window.localStorage.getItem(TODAY_VIEW_KEY)).toBe("subject");

    fireEvent.click(toggle);
    expect(toggle).toHaveAttribute("aria-pressed", "false");
    expect(rowOrder()).toEqual(["a", "b", "c", "d", "e", "f", "g", "h"]);
    expect(window.localStorage.getItem(TODAY_VIEW_KEY)).toBe("sequence");
  });

  test("the stored preference is read on mount", () => {
    window.localStorage.setItem(TODAY_VIEW_KEY, "subject");
    renderList();
    expect(screen.getByTestId("today-view-toggle")).toHaveAttribute("aria-pressed", "true");
    expect(rowOrder()[1]).toBe("c");
  });

  test("a throwing localStorage does not break the page or the toggle", () => {
    jest.spyOn(Storage.prototype, "getItem").mockImplementation(() => { throw new Error("denied"); });
    jest.spyOn(Storage.prototype, "setItem").mockImplementation(() => { throw new Error("denied"); });
    renderList();
    expect(rowOrder()).toHaveLength(8);
    const toggle = screen.getByTestId("today-view-toggle");
    fireEvent.click(toggle);
    expect(toggle).toHaveAttribute("aria-pressed", "true");
    expect(rowOrder()[1]).toBe("c");
  });

  test("one block offers no toggle; no blocks render nothing", () => {
    const { unmount } = renderList([EIGHT[0]]);
    expect(screen.queryByTestId("today-view-toggle")).toBeNull();
    unmount();
    const { container } = renderList([]);
    expect(container).toBeEmptyDOMElement();
  });
});

describe("status controls (regression guard)", () => {
  test("each control hands the task and the same status it did before", () => {
    const { onToggle, onSetStatus } = renderList();
    const row = within(screen.getByTestId("task-row-c"));
    fireEvent.click(row.getByRole("button", { name: "In progress" }));
    fireEvent.click(row.getByRole("button", { name: "Skip" }));
    fireEvent.click(row.getByRole("button", { name: "Mark missed" }));
    expect(onSetStatus.mock.calls).toEqual([
      [EIGHT[2], "in_progress"], [EIGHT[2], "skipped"], [EIGHT[2], "missed"],
    ]);
    fireEvent.click(row.getByRole("button", { name: "Mark task complete" }));
    expect(onToggle).toHaveBeenCalledWith(EIGHT[2]);
  });

  test("the current status is pressed, disabled and named in the pill", () => {
    render(
      <TodayTaskRow
        task={{ ...EIGHT[0], status: "in_progress" }}
        onToggle={jest.fn()}
        onSetStatus={jest.fn()}
      />,
    );
    const btn = screen.getByRole("button", { name: "In progress" });
    expect(btn).toHaveAttribute("aria-pressed", "true");
    expect(btn).toBeDisabled();
    expect(screen.getByText("in progress")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Skip" })).toHaveAttribute("aria-pressed", "false");
  });

  test("a completed task offers 'Mark task incomplete' and strikes the topic", () => {
    render(
      <TodayTaskRow
        task={{ ...EIGHT[0], status: "completed", done: true }}
        onToggle={jest.fn()}
        onSetStatus={jest.fn()}
      />,
    );
    expect(screen.getByRole("button", { name: "Mark task incomplete" })).toBeInTheDocument();
    expect(screen.getByTestId("task-topic-a").className).toMatch(/line-through/);
  });
});
