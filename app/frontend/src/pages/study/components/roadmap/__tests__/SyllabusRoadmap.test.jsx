import React from "react";
import { MemoryRouter } from "react-router-dom";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";

const mockGet = jest.fn();
const mockPut = jest.fn();
const mockDel = jest.fn();
const mockErrorToast = jest.fn();
jest.mock("../../../../../lib/api", () => ({
  __esModule: true,
  api: {
    get: (...args) => mockGet(...args),
    put: (...args) => mockPut(...args),
    del: (...args) => mockDel(...args),
  },
}));

// Faithful re-implementation of useApiAction so the optimistic → request →
// rollback flow runs without the ToastProvider (same as PlannerBoard tests).
jest.mock("../../../../../lib/hooks/useApiAction", () => ({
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
import SyllabusRoadmap, {
  Sparkline,
  SyllabusRoadmapView,
  arrangeHref,
  joinMeta,
  macroMetaFields,
  nodeMetaFields,
  presentMetaFields,
  withSelfMark,
} from "../SyllabusRoadmap";

const EXAM = "11111111-1111-1111-1111-111111111111";

const THRESHOLDS = { weak_below: 41, mastered_at: 82, min_attempts: 3, revise_after_days: 9 };

const FIXTURE = {
  exam_id: EXAM,
  generated_at: "2026-09-22T12:00:00+00:00",
  thresholds: THRESHOLDS,
  rollup: { pct_covered: 42.9, pct_mastered: 33.3 },
  subjects: [
    {
      subject_id: "sub-1",
      name: "Reasoning",
      rollup: {
        not_started: 1, studied: 1, mastered: 1, weak_count: 1, revise_count: 1,
        pct_mastered: 33.3, pct_covered: 66.7,
      },
      macros: [
        {
          topic_id: "m-1", name: "Puzzles", state: "mastered", score: 88.4, attempts: 4,
          last_practiced: "2026-09-01T00:00:00+00:00", weak: false, revise: true,
          history: [{ at: "2026-08-01", score: 60 }, { at: "2026-09-01", score: 88.4 }],
          completed_tasks: 2, studied: true, studied_sources: ["task"], self_marked: false,
          children: [
            { topic_id: "u-1", name: "Seating", level: "microtopic", state: "studied",
              studied: true, studied_sources: ["task"], self_marked: false, completed_tasks: 1,
              is_high_yield: true, predictability_band: "high",
              children: [
                { topic_id: "c-1", name: "Circular seating", level: "concept",
                  state: "studied", studied: true, studied_sources: ["self"], self_marked: true,
                  completed_tasks: 0, is_high_yield: false, predictability_band: null,
                  children: [] },
              ] },
          ],
        },
        {
          topic_id: "m-2", name: "Syllogism", state: "studied", score: 35, attempts: 3,
          last_practiced: null, weak: true, revise: false, history: [], completed_tasks: 0,
          studied: false, studied_sources: [], self_marked: false, children: [],
        },
        {
          topic_id: "m-3", name: "Coding", state: "not_started", score: null, attempts: 0,
          last_practiced: null, weak: false, revise: false, history: [], completed_tasks: 0,
          studied: false, studied_sources: [], self_marked: false, children: [],
        },
      ],
    },
  ],
};

function renderIt(ui) {
  return render(<MemoryRouter>{ui}</MemoryRouter>);
}

function apiError(status) {
  const e = new Error(`http ${status}`);
  e.status = status;
  return e;
}

beforeEach(() => {
  mockGet.mockReset();
  mockPut.mockReset();
  mockDel.mockReset();
  mockErrorToast.mockReset();
});

test("renders state chips, badges and legend from the payload", () => {
  renderIt(<SyllabusRoadmapView data={FIXTURE} />);
  // Legend uses the response's thresholds, not constants.
  const legend = screen.getByTestId("roadmap-legend").textContent;
  expect(legend).toContain("82+");
  expect(legend).toContain("3+ attempts");
  expect(legend).toContain("below 41");
  expect(legend).toContain("more than 9 days");

  fireEvent.click(screen.getByRole("button", { name: /Reasoning/ }));
  const chips = screen.getAllByTestId("roadmap-state-chip").map((c) => c.textContent);
  expect(chips).toEqual(expect.arrayContaining(["✓Mastered", "◐Studied", "○Not started"]));
  expect(screen.getAllByTestId("roadmap-weak-badge")).toHaveLength(1);
  expect(screen.getAllByTestId("roadmap-revise-badge")).toHaveLength(1);
  expect(screen.queryByTestId("roadmap-empty")).toBeNull();

  // Expanding a macro shows its micros with the high-yield marker.
  fireEvent.click(screen.getByRole("button", { name: "Puzzles" }));
  expect(screen.getByTestId("roadmap-node-row").textContent).toContain("Seating");
  expect(screen.getByTestId("roadmap-high-yield")).toBeTruthy();
});

test("renders the tree recursively with expand/collapse at every depth", () => {
  renderIt(<SyllabusRoadmapView data={FIXTURE} />);
  fireEvent.click(screen.getByRole("button", { name: /Reasoning/ }));
  expect(screen.queryByText("Seating")).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "Puzzles" }));
  const micro = screen.getByRole("button", { name: "Seating" });
  expect(micro.getAttribute("aria-expanded")).toBe("false");
  expect(screen.queryByText("Circular seating")).toBeNull();
  fireEvent.click(micro);
  expect(micro.getAttribute("aria-expanded")).toBe("true");
  const rows = screen.getAllByTestId("roadmap-node-row");
  expect(rows.map((r) => r.getAttribute("data-level"))).toEqual(["microtopic", "concept"]);
  // The concept is self-marked: badge + pressed toggle; no score at depth.
  const concept = rows[1];
  expect(concept.textContent).toContain("Circular seating");
  expect(concept.querySelector('[data-testid="roadmap-self-marked-badge"]')).toBeTruthy();
  expect(
    concept.querySelector('[data-testid="roadmap-self-mark-toggle"]').getAttribute("aria-pressed"),
  ).toBe("true");
  expect(concept.querySelector('[data-testid="roadmap-score"]')).toBeNull();
  // Collapsing hides the deeper level again.
  fireEvent.click(micro);
  expect(screen.queryByText("Circular seating")).toBeNull();
});

test("every node gets a toggle; macros keep their state chips and flags", () => {
  renderIt(<SyllabusRoadmapView data={FIXTURE} />);
  fireEvent.click(screen.getByRole("button", { name: /Reasoning/ }));
  // 3 macros, each with a toggle.
  expect(screen.getAllByTestId("roadmap-self-mark-toggle")).toHaveLength(3);
  expect(screen.getAllByTestId("roadmap-weak-badge")).toHaveLength(1);
});

test("labels Covered and Mastered for the exam and each subject", () => {
  renderIt(<SyllabusRoadmapView data={FIXTURE} />);
  expect(screen.getByTestId("roadmap-exam-percentages").textContent).toBe(
    "Covered 43% · Mastered 33%",
  );
  expect(screen.getByTestId("roadmap-subject-percentages").textContent).toBe(
    "Covered 67% · Mastered 33%",
  );
});

test("NOTES-3: every macro and micro row links to its topic page", () => {
  renderIt(<SyllabusRoadmapView data={FIXTURE} />);
  fireEvent.click(screen.getByRole("button", { name: /Reasoning/ }));
  fireEvent.click(screen.getByRole("button", { name: "Puzzles" }));
  const study = screen.getAllByTestId("roadmap-study-link");
  const schedule = screen.getAllByTestId("roadmap-schedule-link");
  expect(study).toHaveLength(schedule.length);
  expect(study.map((l) => l.getAttribute("href"))).toEqual(
    expect.arrayContaining(["/app/study/topics/m-1", "/app/study/topics/u-1"]),
  );
});

test("Schedule links open Arrange filtered to that topic", () => {
  renderIt(<SyllabusRoadmapView data={FIXTURE} />);
  fireEvent.click(screen.getByRole("button", { name: /Reasoning/ }));
  fireEvent.click(screen.getByRole("button", { name: "Puzzles" }));
  const hrefs = screen.getAllByTestId("roadmap-schedule-link").map((l) => l.getAttribute("href"));
  expect(hrefs).toEqual(
    expect.arrayContaining([
      "/app/study/plan?tab=arrange&topic_id=m-1",
      "/app/study/plan?tab=arrange&topic_id=u-1",
    ]),
  );
  expect(arrangeHref("a b")).toBe("/app/study/plan?tab=arrange&topic_id=a%20b");
});

test("withSelfMark flips one node without touching its neighbours", () => {
  const next = withSelfMark(FIXTURE, "m-3", true);
  const [, , m3] = next.subjects[0].macros;
  expect(m3).toMatchObject({ self_marked: true, studied: true, studied_sources: ["self"], state: "studied" });
  expect(next.subjects[0].macros[0]).toEqual(FIXTURE.subjects[0].macros[0]);
  const off = withSelfMark(FIXTURE, "c-1", false);
  const concept = off.subjects[0].macros[0].children[0].children[0];
  expect(concept).toMatchObject({ self_marked: false, studied: false, state: "not_started" });
});

function loadWith(sequence) {
  let roadmapCalls = 0;
  mockGet.mockImplementation((path) => {
    if (path === "/api/study/target-exam") return Promise.resolve({ selected_exam: { id: EXAM } });
    const body = sequence[Math.min(roadmapCalls, sequence.length - 1)];
    roadmapCalls += 1;
    return Promise.resolve(body);
  });
  return () => roadmapCalls;
}

test("toggle self-marks via PUT, then refetches the roadmap", async () => {
  const marked = withSelfMark(FIXTURE, "m-3", true);
  const calls = loadWith([FIXTURE, marked]);
  mockPut.mockResolvedValue({ topic_id: "m-3", self_marked: true });
  renderIt(<SyllabusRoadmap />);
  await waitFor(() => expect(screen.getByTestId("roadmap-legend")).toBeTruthy());
  fireEvent.click(screen.getByRole("button", { name: /Reasoning/ }));
  fireEvent.click(screen.getByRole("button", { name: "Mark Coding as studied" }));
  await waitFor(() => expect(calls()).toBe(2));
  expect(mockPut).toHaveBeenCalledWith("/api/study/roadmap/topics/m-3/self-mark", {});
  expect(mockDel).not.toHaveBeenCalled();
  expect(screen.getByRole("button", { name: "Unmark Coding as studied" }).getAttribute("aria-pressed")).toBe("true");
});

test("toggle on a self-marked node unmarks via DELETE", async () => {
  loadWith([FIXTURE, withSelfMark(FIXTURE, "c-1", false)]);
  mockDel.mockResolvedValue({ topic_id: "c-1", self_marked: false });
  renderIt(<SyllabusRoadmap />);
  await waitFor(() => expect(screen.getByTestId("roadmap-legend")).toBeTruthy());
  fireEvent.click(screen.getByRole("button", { name: /Reasoning/ }));
  fireEvent.click(screen.getByRole("button", { name: "Puzzles" }));
  fireEvent.click(screen.getByRole("button", { name: "Seating" }));
  fireEvent.click(screen.getByRole("button", { name: "Unmark Circular seating as studied" }));
  await waitFor(() =>
    expect(mockDel).toHaveBeenCalledWith("/api/study/roadmap/topics/c-1/self-mark"),
  );
  await waitFor(() =>
    expect(screen.getByRole("button", { name: "Mark Circular seating as studied" })).toBeTruthy(),
  );
});

test("a failed toggle rolls back and says so", async () => {
  const calls = loadWith([FIXTURE]);
  mockPut.mockRejectedValue(apiError(503));
  renderIt(<SyllabusRoadmap />);
  await waitFor(() => expect(screen.getByTestId("roadmap-legend")).toBeTruthy());
  fireEvent.click(screen.getByRole("button", { name: /Reasoning/ }));
  fireEvent.click(screen.getByRole("button", { name: "Mark Coding as studied" }));
  await waitFor(() => expect(mockErrorToast).toHaveBeenCalled());
  expect(screen.getByRole("button", { name: "Mark Coding as studied" }).getAttribute("aria-pressed")).toBe("false");
  expect(calls()).toBe(1);
});

test("empty roadmap shows the practice line and all not_started", () => {
  const empty = {
    ...FIXTURE,
    subjects: [{ ...FIXTURE.subjects[0], macros: [FIXTURE.subjects[0].macros[2]] }],
  };
  renderIt(<SyllabusRoadmapView data={empty} />);
  expect(screen.getByTestId("roadmap-empty").textContent).toMatch(/fill this in/);
});

test("sparkline absent when history is empty", () => {
  const { container } = render(<Sparkline points={[]} />);
  expect(container.firstChild).toBeNull();
  render(<Sparkline points={[{ score: 50 }, { score: 70 }]} />);
  expect(screen.getByTestId("roadmap-sparkline")).toBeTruthy();
});

test("loads the primary exam's roadmap", async () => {
  mockGet.mockImplementation((path) =>
    path === "/api/study/target-exam"
      ? Promise.resolve({ selected_exam: { id: EXAM } })
      : Promise.resolve(FIXTURE),
  );
  renderIt(<SyllabusRoadmap />);
  expect(screen.getByRole("status").textContent).toMatch(/Loading/);
  await waitFor(() => expect(screen.getByTestId("roadmap-legend")).toBeTruthy());
  expect(mockGet).toHaveBeenCalledWith(`/api/study/progress/roadmap?exam_id=${EXAM}`);
});

test("503 shows an error with a working retry", async () => {
  let calls = 0;
  mockGet.mockImplementation((path) => {
    if (path === "/api/study/target-exam") return Promise.resolve({ selected_exam: { id: EXAM } });
    calls += 1;
    return calls === 1 ? Promise.reject(apiError(503)) : Promise.resolve(FIXTURE);
  });
  renderIt(<SyllabusRoadmap />);
  await waitFor(() => expect(screen.getByTestId("roadmap-error")).toBeTruthy());
  fireEvent.click(screen.getByTestId("roadmap-retry"));
  await waitFor(() => expect(screen.getByTestId("roadmap-legend")).toBeTruthy());
  expect(calls).toBe(2);
});

test("409 shows the exam-not-ready message, not an error", async () => {
  mockGet.mockImplementation((path) =>
    path === "/api/study/target-exam"
      ? Promise.resolve({ selected_exam: { id: EXAM } })
      : Promise.reject(apiError(409)),
  );
  renderIt(<SyllabusRoadmap />);
  await waitFor(() => expect(screen.getByTestId("roadmap-not-ready")).toBeTruthy());
  // GATE-1: the shared screen, not a one-line dead end.
  await waitFor(() => expect(screen.getByTestId("exam-not-ready")).toBeTruthy());
  expect(screen.queryByTestId("roadmap-error")).toBeNull();
  expect(screen.queryByTestId("roadmap-retry")).toBeNull();
});

test("no primary exam points to the Plan page", async () => {
  mockGet.mockResolvedValue({ selected_exam: null });
  renderIt(<SyllabusRoadmap />);
  await waitFor(() => expect(screen.getByTestId("roadmap-no-exam")).toBeTruthy());
  expect(mockGet).toHaveBeenCalledTimes(1);
});

// ─── SYL-GROUP-1: paper headings, subject sub-headings ───────────────────

const macroOf = (id, name, extra = {}) => ({
  topic_id: id, name, state: "not_started", score: null, attempts: 0, last_practiced: null,
  weak: false, revise: false, history: [], completed_tasks: 0, studied: false,
  studied_sources: [], self_marked: false, children: [], ...extra,
});

const ROLL = { not_started: 1, studied: 0, mastered: 0, weak_count: 0, revise_count: 0,
  pct_mastered: 0, pct_covered: 0 };

const GROUPED = {
  ...FIXTURE,
  subjects: [
    {
      group_key: "section:prelims · general studies paper ii / csat",
      group_type: "section",
      group_label: "Prelims · General Studies Paper II / CSAT",
      name: "Prelims · General Studies Paper II / CSAT",
      subject_id: null,
      rollup: { ...ROLL, not_started: 2, pct_covered: 50 },
      macros: [macroOf("q-1", "Number system"), macroOf("r-1", "Blood relations")],
      subject_groups: [
        { subject_id: "s-q", name: "Quantitative Aptitude", rollup: { ...ROLL, pct_covered: 100 },
          macros: [macroOf("q-1", "Number system")] },
        { subject_id: "s-r", name: "Reasoning", rollup: ROLL,
          macros: [macroOf("r-1", "Blood relations")] },
      ],
    },
    {
      group_key: "section:mains · general studies i",
      group_type: "section",
      group_label: "Mains · General Studies I",
      name: "Mains · General Studies I",
      subject_id: "s-h",
      rollup: ROLL,
      macros: [macroOf("h-1", "Modern India")],
    },
  ],
};

test("a multi-subject paper shows subject sub-headings with their own percentages", () => {
  renderIt(<SyllabusRoadmapView data={GROUPED} />);
  const blocks = screen.getAllByTestId("roadmap-subject");
  expect(blocks.map((b) => b.querySelector("button").textContent)).toEqual([
    expect.stringContaining("Prelims · General Studies Paper II / CSAT"),
    expect.stringContaining("Mains · General Studies I"),
  ]);
  fireEvent.click(screen.getByRole("button", { name: /CSAT/ }));
  const subs = screen.getAllByTestId("roadmap-subject-group");
  expect(subs.map((s) => s.querySelector("h4 span").textContent)).toEqual([
    "Quantitative Aptitude",
    "Reasoning",
  ]);
  expect(subs[0].textContent).toContain("Number system");
  expect(
    subs[0].querySelector('[data-testid="roadmap-subject-group-percentages"]').textContent,
  ).toBe("Covered 100% · Mastered 0%");
});

test("a single-subject paper lists topics directly, no sub-heading", () => {
  renderIt(<SyllabusRoadmapView data={GROUPED} />);
  fireEvent.click(screen.getByRole("button", { name: /Mains · General Studies I/ }));
  expect(screen.getByText("Modern India")).toBeTruthy();
  expect(screen.queryAllByTestId("roadmap-subject-group")).toHaveLength(0);
});

test("withSelfMark patches the node inside subject groups too", () => {
  const next = withSelfMark(GROUPED, "r-1", true);
  const paper = next.subjects[0];
  expect(paper.macros[1]).toMatchObject({ self_marked: true, studied_sources: ["self"] });
  expect(paper.subject_groups[1].macros[0]).toMatchObject({ self_marked: true, state: "studied" });
  expect(paper.subject_groups[0].macros[0]).toEqual(GROUPED.subjects[0].subject_groups[0].macros[0]);
  expect(next.subjects[1]).not.toHaveProperty("subject_groups");
});

// ─── SYL-UX-1: row metadata separators + column alignment ────────────────

const STRAY = /(^\s*·)|(·\s*$)|(·\s*·)|,\s*$/;

test("joinMeta keeps only present fields: no leading, trailing or doubled separator", () => {
  const f = (key, content) => ({ key, content });
  expect(joinMeta([f("a", "A"), f("b", "B"), f("c", "C")])).toBe("A · B · C");
  expect(joinMeta([f("a", null), f("b", "B"), f("c", "C")])).toBe("B · C");
  expect(joinMeta([f("a", "A"), f("b", ""), f("c", "C")])).toBe("A · C");
  expect(joinMeta([f("a", "A"), f("b", "B"), f("c", undefined)])).toBe("A · B");
  expect(joinMeta([f("a", false), f("b", null), f("c", "")])).toBe("");
  expect(presentMetaFields([null, f("a", 0)])).toHaveLength(1);
});

test("a macro row with every field shows them in the current order", () => {
  const macro = macroOf("q-1", "Number system", { score: 62.4, attempts: 1 });
  expect(joinMeta(macroMetaFields(macro))).toBe("Score 62 · 1 attempt");
  renderIt(<SyllabusRoadmapView data={{ ...GROUPED, subjects: [{ ...GROUPED.subjects[1], macros: [macro] }] }} />);
  fireEvent.click(screen.getByRole("button", { name: /Mains/ }));
  const meta = screen.getByTestId("roadmap-row-meta");
  expect(meta.textContent).toBe("Score 62 · 1 attempt");
  expect(meta.querySelector('[data-testid="roadmap-score"]').textContent).toBe("Score 62");
});

test.each([
  ["score", { score: null, attempts: 1 }, "1 attempt"],
  ["attempts", { score: 70, attempts: null }, "Score 70"],
  ["both", { score: null, attempts: undefined }, null],
])("a macro row missing %s shows no stray separator", (_label, extra, expected) => {
  const macro = macroOf("q-1", "Number system", extra);
  expect(joinMeta(macroMetaFields(macro))).toBe(expected || "");
  renderIt(<SyllabusRoadmapView data={{ ...GROUPED, subjects: [{ ...GROUPED.subjects[1], macros: [macro] }] }} />);
  fireEvent.click(screen.getByRole("button", { name: /Mains/ }));
  const meta = screen.queryByTestId("roadmap-row-meta");
  if (expected === null) {
    expect(meta).toBeNull();
  } else {
    expect(meta.textContent).toBe(expected);
    expect(meta.textContent).not.toMatch(STRAY);
  }
});

test("node rows use the same helper", () => {
  expect(joinMeta(nodeMetaFields({ completed_tasks: 1 }))).toBe("1 task done");
  expect(joinMeta(nodeMetaFields({}))).toBe("0 tasks done");
});

test("every row in a group shares one column grid; depth indents the name cell only", () => {
  renderIt(<SyllabusRoadmapView data={FIXTURE} />);
  fireEvent.click(screen.getByRole("button", { name: /Reasoning/ }));
  fireEvent.click(screen.getByRole("button", { name: "Puzzles" }));
  fireEvent.click(screen.getByRole("button", { name: "Seating" }));
  const grids = [
    ...screen.getAllByTestId("roadmap-macro-row"),
    ...screen.getAllByTestId("roadmap-node-row"),
  ].map((row) => row.firstElementChild);
  const template = grids[0].className;
  grids.forEach((g) => expect(g.className).toBe(template));
  // Nested lists add no padding, so columns are not shifted.
  document.querySelectorAll('ul[aria-label$="subtopics"]').forEach((ul) => {
    expect(ul.className).not.toMatch(/\bpl-/);
  });
  const nodes = screen.getAllByTestId("roadmap-node-row");
  const nameCell = (row) => row.firstElementChild.children[1];
  expect(nameCell(nodes[0]).style.paddingLeft).toBe("1rem");
  expect(nameCell(nodes[1]).style.paddingLeft).toBe("2rem");
  expect(nameCell(screen.getAllByTestId("roadmap-macro-row")[0]).style.paddingLeft).toBe("");
});
