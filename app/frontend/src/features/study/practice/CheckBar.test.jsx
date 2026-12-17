import React from "react";
import { fireEvent, render, screen } from "@testing-library/react";

import CheckBar from "./CheckBar";

const question = {
  question_id: "q1",
  options: [
    { id: "o1", option_text: "First", display_order: 1, source_label: "(a)" },
    { id: "o2", option_text: "Second", display_order: 2, source_label: "(b)" },
  ],
};

const result = {
  is_correct: false,
  correct_option_id: "o1",
  question_snapshot: { options: question.options },
  pyq_explanation: {
    id: "e1",
    solution_steps: ["Read the stem.", "Eliminate (b).", "Pick (a)."],
    option_rationales: [],
    formula_used: [],
    common_traps: [],
  },
  solution_strategies: [
    {
      id: "s1",
      name: "Eliminate first",
      standard_method: "Work it through.",
      faster_method: "Rule out (b).",
    },
  ],
  stimulus_solution_strategies: [
    { pyq_stimulus_id: "pst-1", strategies: [{ id: "s9", name: "Grid", key_observation: "Fix the anchor." }] },
  ],
};

test("after a check, the panels render in checked mode: steps one at a time, methods as tabs", () => {
  render(
    <CheckBar question={question} presentationMode="practise" answered check={{ status: "done", result }} onCheck={jest.fn()} />,
  );
  // Step reveal only exists in `checked` mode.
  expect(screen.getByTestId("pyq-step-counter")).toHaveTextContent("Step 1 of 3");
  expect(screen.queryByTestId("pyq-step-2")).toBeNull();
  fireEvent.click(screen.getByTestId("pyq-step-next"));
  expect(screen.getByTestId("pyq-step-2")).toHaveTextContent("Eliminate (b).");
  // Method tabs only exist in `checked` mode.
  expect(screen.getByRole("tab", { name: "Standard method" })).toHaveAttribute("aria-selected", "true");
  // The set strategy (one method field) renders plainly, still in `checked` mode.
  const set = screen.getByTestId("ps-set-strategies-q1");
  expect(set).toHaveTextContent("Fix the anchor.");
  expect(set.querySelector('[role="tablist"]')).toBeNull();
});

test("TRAP-1: a trap-drill check shows 'Why this trap' under the verdict; other checks show none", () => {
  const trap = {
    ...result,
    trap_insights: [{ option_id: "o2", pattern_type: "common_trap", note: "Commonly-chosen wrong answer." }],
  };
  const { unmount } = render(
    <CheckBar question={question} presentationMode="practise" answered check={{ status: "done", result: trap }} onCheck={jest.fn()} />,
  );
  const block = screen.getByTestId("ps-trap-insights-q1");
  expect(block).toHaveTextContent("Why this trap");
  expect(block).toHaveTextContent("Option (b)");
  expect(block).toHaveTextContent("Commonly-chosen wrong answer.");
  unmount();
  render(<CheckBar question={question} presentationMode="practise" answered check={{ status: "done", result }} onCheck={jest.fn()} />);
  expect(screen.queryByTestId("ps-trap-insights-q1")).toBeNull();
});
