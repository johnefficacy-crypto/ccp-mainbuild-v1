import React from "react";
import { fireEvent, render, screen, within } from "@testing-library/react";

import BoardPanel from "./BoardPanel";
import { generations } from "./FamilyTreeBoard";
import { codeTokens, plotMoves, resolveTool, sampleCases, syllogismCases } from "./boardKinds";

const SEAT = {
  kind: "board_seating",
  layout: "circle",
  seat_count: 4,
  entities: ["A", "B", "C", "D"],
  clues: ["A sits opposite C."],
  facing: false,
  facing_values: [],
};
const GRID = {
  kind: "board_grid",
  rows: ["Asha", "Bina"],
  attributes: [{ name: "City", values: ["Delhi", "Pune"], one_to_one: true }],
  clues: ["Asha lives in Pune."],
};
const SYL = {
  kind: "syllogism",
  statements: [
    { q: "all", a: "A", b: "B" },
    { q: "some", a: "B", b: "C" },
  ],
  conclusions: [{ q: "some", a: "A", b: "C" }],
  verdict_values: ["follows", "does_not_follow", "possible"],
};
const CHAIN = {
  kind: "inequality_chain",
  statements: [
    { a: "A", op: ">", b: "B" },
    { a: "B", op: ">=", b: "C" },
  ],
  conclusions: [{ a: "A", op: ">", b: "C" }],
};
const FAM = { kind: "family_tree", persons: ["P", "Q", "R"], statements: ["P is R's father."] };
const DIR = {
  kind: "direction_plot",
  start_facing: "N",
  moves: [
    { turn: "none", distance: 3 },
    { turn: "right", distance: 4 },
  ],
};
const CODE = { kind: "code_map", unit: "word", pairs: [{ plain: "sky is blue", code: "ta na pa" }] };

describe("resolveTool (fail closed → plain MCQ)", () => {
  test.each([SEAT, GRID, SYL, CHAIN, FAM, DIR, CODE])("%s resolves", (tool) => {
    expect(resolveTool({ interaction: tool })).toBe(tool);
  });
  test.each([
    null,
    { kind: "board_cube" },
    { ...SEAT, layout: "hexagon" },
    { ...SEAT, seat_count: 20 },
    { ...GRID, rows: ["Solo"] },
    { ...SYL, statements: [{ q: "most", a: "A", b: "B" }] },
    { ...CHAIN, statements: [{ a: "A", op: "≠", b: "B" }] },
    { ...FAM, persons: [] },
    { ...DIR, start_facing: null },
    { ...CODE, unit: "sound" },
    { kind: "token_select", tokens: ["a", "b"] },
  ])("invalid %#", (tool) => {
    expect(resolveTool({ interaction: tool })).toBeNull();
  });
});

describe("client-side logic", () => {
  test("syllogism cases from the public statements", () => {
    const cases = syllogismCases(SYL.statements);
    expect(cases.terms).toEqual(["A", "B", "C"]);
    const st = Object.fromEntries(cases.regions.map((g) => [g.region, g.state]));
    expect(st[1]).toBe("empty"); // A only: All A are B
    expect(st[5]).toBe("empty"); // A and C, not B
    expect(st[3] === "occupied" || st[7] === "occupied" || st[3] === "either").toBe(true);
    expect(cases.worlds.length).toBeGreaterThan(1);
    expect(sampleCases(cases.worlds).length).toBeLessThanOrEqual(4);
  });
  test("direction plot", () => {
    const pts = plotMoves("N", DIR.moves);
    expect(pts[pts.length - 1]).toMatchObject({ x: 4, y: 3, heading: "E" });
  });
  test("code tokens and generations", () => {
    expect(codeTokens("word", CODE.pairs)).toEqual(["sky", "is", "blue"]);
    expect(codeTokens("letter", [{ plain: "CAT", code: "DBU" }])).toEqual(["c", "a", "t"]);
    expect(generations(["P", "Q", "R"], [{ a: "P", kind: "parent", b: "R" }, { a: "P", kind: "spouse", b: "Q" }])).toEqual([
      ["P", "Q"],
      ["R"],
    ]);
  });
});

describe("seating board", () => {
  test("pick a name, place it; a filled seat lifts it; Delete empties", () => {
    const onBoardCheck = jest.fn();
    render(<BoardPanel tool={SEAT} qid="q1" presentationMode="practise" setOpen onBoardCheck={onBoardCheck} />);
    fireEvent.click(screen.getByTestId("bd-entity-A"));
    expect(screen.getByTestId("bd-entity-A")).toHaveAttribute("aria-pressed", "true");
    fireEvent.click(screen.getByTestId("bd-seat-1"));
    expect(screen.getByTestId("bd-seat-1")).toHaveAccessibleName("Seat 1: A");
    expect(screen.queryByTestId("bd-entity-A")).toBeNull();
    // lift A from seat 1 to seat 3
    fireEvent.click(screen.getByTestId("bd-seat-1"));
    fireEvent.click(screen.getByTestId("bd-seat-3"));
    expect(screen.getByTestId("bd-seat-3")).toHaveAccessibleName("Seat 3: A");
    expect(screen.getByTestId("bd-seat-1")).toHaveAccessibleName("Seat 1: empty");
    fireEvent.keyDown(screen.getByTestId("bd-seat-3"), { key: "Delete" });
    expect(screen.getByTestId("bd-seat-3")).toHaveAccessibleName("Seat 3: empty");
    expect(screen.getByTestId("bd-entity-A")).toBeInTheDocument();
  });

  test("Check my board sends the board; the warning shows in practise only", () => {
    const onBoardCheck = jest.fn();
    const { rerender } = render(
      <BoardPanel tool={SEAT} qid="q1" presentationMode="practise" setOpen onBoardCheck={onBoardCheck} />,
    );
    expect(screen.getByTestId("bd-warning-q1")).toBeInTheDocument();
    fireEvent.click(screen.getByTestId("bd-entity-B"));
    fireEvent.click(screen.getByTestId("bd-seat-2"));
    fireEvent.click(screen.getByTestId("bd-check-q1"));
    expect(onBoardCheck).toHaveBeenCalledWith("q1", { seats: { 2: "B" } });
    rerender(
      <BoardPanel
        tool={SEAT}
        qid="q1"
        presentationMode="practise"
        setOpen
        onBoardCheck={onBoardCheck}
        boardCheck={{ status: "idle", result: false, done: true }}
      />,
    );
    expect(screen.getByTestId("bd-result-q1")).toHaveTextContent("Not yet");
    expect(screen.queryByTestId("bd-warning-q1")).toBeNull();
    rerender(<BoardPanel tool={SEAT} qid="q1" presentationMode="learn" setOpen onBoardCheck={onBoardCheck} />);
    expect(screen.queryByTestId("bd-warning-q1")).toBeNull();
  });

  test("the reveal shows the seats and hides the check", () => {
    render(
      <BoardPanel
        tool={SEAT}
        qid="q1"
        presentationMode="practise"
        onBoardCheck={jest.fn()}
        revealed={{ ...SEAT, solution: { seats: { A: 1, B: 2, C: 3, D: 4 } } }}
      />,
    );
    expect(screen.getByTestId("bd-truth-3")).toHaveTextContent("C");
    expect(screen.queryByTestId("bd-check-q1")).toBeNull();
  });
});

describe("grid board", () => {
  test("cells cycle blank → ✓ → ✗ → blank, arrows move focus, check sends marks", () => {
    const onBoardCheck = jest.fn();
    render(<BoardPanel tool={GRID} qid="q2" presentationMode="learn" setOpen onBoardCheck={onBoardCheck} />);
    const cell = screen.getByTestId("bd-cell-Asha-City-Pune");
    fireEvent.click(cell);
    expect(cell).toHaveAccessibleName("Asha, City Pune: yes");
    fireEvent.click(cell);
    expect(cell).toHaveAccessibleName("Asha, City Pune: no");
    fireEvent.click(cell);
    expect(cell).toHaveAccessibleName("Asha, City Pune: blank");
    fireEvent.click(cell);
    cell.focus();
    fireEvent.keyDown(cell, { key: "ArrowDown" });
    expect(screen.getByTestId("bd-cell-Bina-City-Pune")).toHaveFocus();
    fireEvent.keyDown(screen.getByTestId("bd-cell-Bina-City-Pune"), { key: "ArrowLeft" });
    expect(screen.getByTestId("bd-cell-Bina-City-Delhi")).toHaveFocus();
    fireEvent.click(screen.getByTestId("bd-check-q2"));
    expect(onBoardCheck).toHaveBeenCalledWith("q2", { Asha: { City: { Pune: "yes" } } });
  });
});

describe("item tools", () => {
  test("syllogism: mark conclusions, see verdicts after a check", () => {
    const { rerender } = render(<BoardPanel tool={SYL} qid="q3" presentationMode="practise" />);
    expect(screen.getByText("All A are B.")).toBeInTheDocument();
    fireEvent.click(screen.getByTestId("bd-case-1"));
    expect(screen.getByRole("img", { name: "One possible case" })).toBeInTheDocument();
    const group = screen.getByRole("radiogroup", { name: /Conclusion 1/ });
    fireEvent.click(within(group).getByLabelText("Follows"));
    expect(within(group).getByLabelText("Follows")).toBeChecked();
    expect(screen.queryByTestId("bd-syl-verdict-0")).toBeNull();
    expect(screen.queryByTestId("bd-check-q3")).toBeNull(); // no board check for syllogisms
    rerender(<BoardPanel tool={SYL} qid="q3" presentationMode="practise" revealed={{ ...SYL, verdicts: ["possible"] }} />);
    expect(screen.getByTestId("bd-syl-verdict-0")).toHaveTextContent("Possible");
  });

  test("chain: build with buttons, undo, reveal", () => {
    const { rerender } = render(<BoardPanel tool={CHAIN} qid="q4" />);
    fireEvent.click(screen.getByRole("button", { name: "A" }));
    fireEvent.click(screen.getByRole("button", { name: "sign >" }));
    fireEvent.click(screen.getByRole("button", { name: "B" }));
    expect(screen.getByTestId("bd-chain-line")).toHaveTextContent("A > B");
    fireEvent.click(screen.getByRole("button", { name: "Undo" }));
    expect(screen.getByTestId("bd-chain-line")).toHaveTextContent("A >");
    rerender(<BoardPanel tool={CHAIN} qid="q4" revealed={{ ...CHAIN, verdicts: ["follows"], chain: ["A", ">", "B", ">=", "C"] }} />);
    expect(screen.getByTestId("bd-chain-reveal")).toHaveTextContent("A > B ≥ C");
    expect(screen.getByTestId("bd-chain-verdict-0")).toHaveTextContent("Follows");
  });

  test("family: add a link with the pickers, reveal the tree", () => {
    const { rerender } = render(<BoardPanel tool={FAM} qid="q5" />);
    fireEvent.change(screen.getByLabelText("First person"), { target: { value: "P" } });
    fireEvent.change(screen.getByLabelText("Second person"), { target: { value: "R" } });
    fireEvent.click(screen.getByTestId("bd-family-add"));
    expect(screen.getByTestId("bd-family-mine")).toHaveTextContent("P is a parent of R");
    rerender(
      <BoardPanel tool={FAM} qid="q5" revealed={{ ...FAM, tree: { parents: [{ parent: "P", child: "R" }], spouses: [], genders: { P: "M" } } }} />,
    );
    expect(screen.getByTestId("bd-family-reveal")).toHaveTextContent("P (male)");
  });

  test("direction: step through the moves, reveal the answer", () => {
    const { rerender } = render(<BoardPanel tool={DIR} qid="q6" />);
    fireEvent.click(screen.getByTestId("bd-step"));
    fireEvent.click(screen.getByTestId("bd-step"));
    expect(screen.getByTestId("bd-step-count")).toHaveTextContent("Move 2 of 2");
    expect(screen.getByTestId("bd-step")).toBeDisabled();
    rerender(<BoardPanel tool={DIR} qid="q6" revealed={{ ...DIR, answer: { x: 4, y: 3, distance: 5, direction: "NE" } }} />);
    expect(screen.getByTestId("bd-direction-reveal")).toHaveTextContent("5 from the start, North-East");
  });

  test("code map: type the inferred codes, reveal the map", () => {
    const { rerender } = render(<BoardPanel tool={CODE} qid="q7" />);
    fireEvent.change(screen.getByLabelText("Code for sky"), { target: { value: "ta" } });
    expect(screen.getByLabelText("Code for sky")).toHaveValue("ta");
    rerender(<BoardPanel tool={CODE} qid="q7" revealed={{ ...CODE, map: { sky: "ta", is: "na", blue: "pa" } }} />);
    expect(screen.getByTestId("bd-code-reveal-blue")).toHaveTextContent("pa");
  });

  test("locked tools are disabled", () => {
    render(<BoardPanel tool={CHAIN} qid="q4" disabled />);
    expect(screen.getByRole("button", { name: "A" })).toBeDisabled();
  });
});
