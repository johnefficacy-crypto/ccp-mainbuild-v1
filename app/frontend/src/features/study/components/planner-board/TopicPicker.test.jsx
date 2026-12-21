import React from "react";
import { fireEvent, render, screen, within } from "@testing-library/react";

// The roadmap module the labels come from reads the API client at import.
jest.mock("../../../../lib/api", () => ({ __esModule: true, api: {} }));
jest.mock("../../../../lib/hooks/useApiAction", () => ({
  __esModule: true,
  default: () => ({ busy: false, run: async () => ({ ok: true }) }),
}));

/* eslint-disable import/first */
import { Legend } from "../../../../pages/study/components/roadmap/SyllabusRoadmap";
import TopicPicker, { EMPTY_NO_COVERAGE, EMPTY_NO_MATCH } from "./TopicPicker";
import { withLabels } from "./pickerModel";
/* eslint-enable import/first */

const DAYS = [
  { date: "2026-09-13", label: "Today" },
  { date: "2026-09-14", label: "Tomorrow" },
  { date: "2026-09-15", label: "Tue 15 Sep" },
];

const CANDIDATES = [
  { topic_id: "a", topic: "Percentage", subject: "Quantitative Aptitude", subject_id: "s1", parent_topic_id: "m1", parent_topic: "Arithmetic", comparable_priority: 90, is_high_yield: true, estimated_minutes: 40 },
  { topic_id: "b", topic: "Ratio", subject: "Quantitative Aptitude", subject_id: "s1", parent_topic_id: "m1", parent_topic: "Arithmetic", comparable_priority: 40, estimated_minutes: 40 },
  { topic_id: "c", topic: "Polity Basics", subject: "General Studies", subject_id: "s2", comparable_priority: 80, estimated_minutes: 40 },
  { topic_id: "d", topic: "Modern History", subject: "General Studies", subject_id: "s2", comparable_priority: 60, estimated_minutes: 40, scheduled_date: "2026-09-14" },
];

// The backend's roadmap_thresholds values, as the roadmap endpoint returns
// them. The picker never names them itself — see the legend test below.
const THRESHOLDS = { weak_below: 50, mastered_at: 75, min_attempts: 2, revise_after_days: 14 };

const ROADMAP = {
  thresholds: THRESHOLDS,
  subjects: [
    {
      macros: [
        { topic_id: "c", state: "studied", weak: true, revise: false, score: 42, attempts: 3, children: [] },
        { topic_id: "d", state: "mastered", weak: false, revise: true, score: 88, attempts: 5, children: [] },
        { topic_id: "m1", state: "studied", children: [{ topic_id: "a", state: "studied", children: [] }] },
      ],
    },
  ],
};

function setup(overrides = {}) {
  const onPlace = jest.fn();
  const onClose = jest.fn();
  const utils = render(
    <TopicPicker
      items={withLabels(CANDIDATES, ROADMAP)}
      days={DAYS}
      initialDay="2026-09-15"
      thresholds={THRESHOLDS}
      onPlace={onPlace}
      onClose={onClose}
      {...overrides}
    />,
  );
  return { onPlace, onClose, ...utils };
}

const rowIds = () => screen.getAllByTestId("picker-row").map((r) => r.getAttribute("data-topic-id"));
const row = (id) => screen.getAllByTestId("picker-row").find((r) => r.getAttribute("data-topic-id") === id);
const search = () => screen.getByLabelText("Search topics and subjects");

test("rows render state, badges, high-yield and minutes from the fixture", () => {
  setup();
  const weak = row("c");
  expect(within(weak).getByTestId("roadmap-state-chip")).toHaveTextContent("Studied");
  expect(within(weak).getByTestId("picker-weak-badge")).toHaveTextContent("Weak");
  expect(within(weak).queryByTestId("picker-revise-badge")).toBeNull();
  expect(within(weak).getByTestId("picker-minutes")).toHaveTextContent("40 min");

  expect(within(row("d")).getByTestId("picker-revise-badge")).toHaveTextContent("Revise");
  expect(within(row("a")).getByTestId("picker-high-yield")).toHaveTextContent("High-yield");
  expect(within(row("b")).queryByTestId("picker-high-yield")).toBeNull();
});

test("a topic with no mastery reads Not started, never a blank", () => {
  setup();
  const chip = within(row("b")).getByTestId("roadmap-state-chip");
  expect(chip).toHaveTextContent("Not started");
  // Text plus icon — never colour alone.
  expect(chip.querySelector('[aria-hidden="true"]')).toHaveTextContent("○");
});

test("state is not invented when the roadmap could not be read", () => {
  setup({ items: withLabels(CANDIDATES, null) });
  expect(screen.queryAllByTestId("roadmap-state-chip")).toHaveLength(0);
  expect(screen.getByTestId("picker-filter-not_started")).toBeDisabled();
});

test("results group subject, then macro topic", () => {
  setup();
  const subjects = screen.getAllByTestId("picker-subject");
  expect(subjects.map((s) => within(s).getByRole("heading").textContent)).toEqual([
    "Quantitative Aptitude",
    "General Studies",
  ]);
  expect(within(subjects[0]).getByText("Arithmetic")).toBeInTheDocument();
});

test("default order is the priority the fixture supplies", () => {
  setup();
  // Quant leads (its best row is 90); within each subject, by priority.
  expect(rowIds()).toEqual(["a", "b", "c", "d"]);
  expect(row("a")).toHaveAttribute("data-focused", "true");
});

test("search re-ranks by match, then restores the default order", () => {
  setup();
  fireEvent.change(search(), { target: { value: "general" } });
  // Subject-name matches only; ordered by the same priority.
  expect(rowIds()).toEqual(["c", "d"]);
  // A topic-name match outranks higher-priority rows that match only by
  // subject ("Gene-ra-l Studies"): match first, then priority.
  fireEvent.change(search(), { target: { value: "ra" } });
  expect(rowIds()).toEqual(["b", "c", "d"]);
  fireEvent.change(search(), { target: { value: "" } });
  expect(rowIds()).toEqual(["a", "b", "c", "d"]);
});

test("each filter chip narrows to its own rows and shows its count", () => {
  setup();
  const cases = [
    ["weak", ["c"], "1"],
    ["revise", ["d"], "1"],
    ["high_yield", ["a"], "1"],
    ["not_started", ["b"], "1"],
    ["this_subject", ["a", "b"], "2"],
  ];
  cases.forEach(([key, ids, count]) => {
    const chip = screen.getByTestId(`picker-filter-${key}`);
    expect(chip).toHaveTextContent(count);
    fireEvent.click(chip);
    expect(chip).toHaveAttribute("aria-pressed", "true");
    expect(rowIds()).toEqual(ids);
    fireEvent.click(chip);
    expect(rowIds()).toEqual(["a", "b", "c", "d"]);
  });
});

test("chips combine", () => {
  setup();
  fireEvent.click(screen.getByTestId("picker-filter-this_subject"));
  fireEvent.click(screen.getByTestId("picker-filter-not_started"));
  expect(rowIds()).toEqual(["b"]);
  expect(screen.getByTestId("picker-subject-lock")).toHaveTextContent("Quantitative Aptitude");

  fireEvent.click(screen.getByTestId("picker-filter-high_yield"));
  expect(screen.queryAllByTestId("picker-row")).toHaveLength(0);
  expect(screen.getByTestId("picker-empty")).toHaveTextContent(EMPTY_NO_MATCH);
});

test("a chip whose count is zero is disabled, not hidden", () => {
  setup({ items: withLabels(CANDIDATES.filter((c) => c.topic_id !== "c"), ROADMAP) });
  const weak = screen.getByTestId("picker-filter-weak");
  expect(weak).toBeInTheDocument();
  expect(weak).toBeDisabled();
  expect(weak).toHaveTextContent("0");
  expect(screen.getByTestId("picker-filter-revise")).toBeEnabled();
});

test("arrow keys move the highlight and Enter places it on the focused day, once", () => {
  const { onPlace } = setup();
  expect(search()).toHaveFocus();
  fireEvent.keyDown(search(), { key: "ArrowDown" });
  fireEvent.keyDown(search(), { key: "ArrowDown" });
  expect(row("c")).toHaveAttribute("data-focused", "true");
  expect(search()).toHaveAttribute("aria-activedescendant", "picker-row-c");
  fireEvent.keyDown(search(), { key: "ArrowUp" });
  expect(row("b")).toHaveAttribute("data-focused", "true");

  fireEvent.keyDown(search(), { key: "Enter" });
  expect(onPlace).toHaveBeenCalledTimes(1);
  expect(onPlace.mock.calls[0][0].topic_id).toBe("b");
  expect(onPlace.mock.calls[0][1]).toBe("2026-09-15");
});

test("the day can be changed before placing", () => {
  const { onPlace } = setup();
  fireEvent.change(screen.getByLabelText("Place on"), { target: { value: "2026-09-14" } });
  fireEvent.keyDown(search(), { key: "Enter" });
  expect(onPlace.mock.calls[0][1]).toBe("2026-09-14");
});

test("a topic already on the board says which day and cannot be placed again", () => {
  const { onPlace } = setup();
  expect(within(row("d")).getByTestId("picker-scheduled")).toHaveTextContent("On your board — Tomorrow");
  expect(within(row("d")).queryByRole("button")).toBeNull();
  fireEvent.keyDown(search(), { key: "ArrowUp" }); // wraps to the last row, d
  expect(row("d")).toHaveAttribute("data-focused", "true");
  fireEvent.keyDown(search(), { key: "Enter" });
  expect(onPlace).not.toHaveBeenCalled();
});

test("Escape closes, and focus returns to the element that opened it", () => {
  function Harness() {
    const [open, setOpen] = React.useState(false);
    return (
      <>
        <button type="button" onClick={() => setOpen(true)}>
          opener
        </button>
        {open && (
          <TopicPicker
            items={withLabels(CANDIDATES, ROADMAP)}
            days={DAYS}
            initialDay="2026-09-13"
            onPlace={() => {}}
            onClose={() => setOpen(false)}
          />
        )}
      </>
    );
  }
  render(<Harness />);
  const opener = screen.getByRole("button", { name: "opener" });
  opener.focus();
  fireEvent.click(opener);
  expect(screen.getByLabelText("Search topics and subjects")).toHaveFocus();

  fireEvent.keyDown(screen.getByLabelText("Search topics and subjects"), { key: "Escape" });
  expect(screen.queryByTestId("topic-picker")).toBeNull();
  expect(opener).toHaveFocus();
});

test("an exam with nothing to add says why", () => {
  setup({ items: [] });
  expect(screen.getByTestId("picker-empty")).toHaveTextContent(EMPTY_NO_COVERAGE);
});

test("the legend's thresholds are the roadmap module's, not the picker's", () => {
  setup();
  const inPicker = within(screen.getByTestId("topic-picker")).getByTestId("roadmap-legend").textContent;

  // Rendered by the roadmap's own Legend from the same payload: the picker
  // adds no number of its own.
  const { container } = render(<Legend thresholds={THRESHOLDS} />);
  expect(inPicker).toBe(container.textContent);
  expect(inPicker).toContain("below 50");

  // And different thresholds change the picker's copy — nothing is hard-coded.
  const other = { weak_below: 41, mastered_at: 83, min_attempts: 3, revise_after_days: 9 };
  const again = render(
    <TopicPicker items={[]} days={DAYS} thresholds={other} onPlace={() => {}} onClose={() => {}} />,
  );
  const legend = within(again.container).getByTestId("roadmap-legend").textContent;
  expect(legend).toContain("below 41");
  expect(legend).toContain("score 83+");
  expect(legend).toContain("3+ attempts");
  expect(legend).toContain("more than 9 days");
  expect(legend).not.toMatch(/\b(50|75|14)\b/);
});
