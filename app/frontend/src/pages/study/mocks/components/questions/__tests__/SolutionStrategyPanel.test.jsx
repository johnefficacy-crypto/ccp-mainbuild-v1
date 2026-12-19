import React from "react";
import { fireEvent, render, screen } from "@testing-library/react";
import SolutionStrategyPanel from "../shared/SolutionStrategyPanel";
import QuestionRenderer from "../QuestionRenderer";

const strat = (over = {}) => ({
  id: "s1", subject_family: "quant", name: "Base-100 percentage method",
  strategy_type: "shortcut", formula_latex: "x = \\frac{a}{b}",
  standard_method: "the long division way", faster_method: "scale to 100",
  key_observation: null, worked_example: "40% of 250 = 100", common_traps: "off-by-base",
  relevance: "primary", ...over,
});

const mcq = {
  id: "q1", question_type: "mcq_single", question_text: "Pick one",
  options: [{ id: "o1", option_index: "A", option_text: "One" }],
  correct_option_id: "o1", explanation: "ok",
};

describe("SolutionStrategyPanel", () => {
  test("renders in review mode with learner labels and the formula through MathRenderer", () => {
    render(<SolutionStrategyPanel mode="review" strategies={[strat()]} />);
    expect(screen.getByTestId("solution-strategy-panel")).toBeInTheDocument();
    expect(screen.getByText("Base-100 percentage method")).toBeInTheDocument();
    expect(screen.getByText("Standard method")).toBeInTheDocument();
    expect(screen.getByText("Faster method")).toBeInTheDocument();
    expect(screen.getByText("Watch out for")).toBeInTheDocument();
    expect(screen.getByTestId("solution-strategy-s1-formula")).toHaveTextContent("x =");
    // A null field renders no row.
    expect(screen.queryByTestId("solution-strategy-s1-key_observation")).toBeNull();
  });

  test("renders a Reasoning strategy's key observation (GQR-S4, same panel)", () => {
    const reasoning = strat({
      id: "r1", subject_family: "reasoning", name: "Fixed-pivot elimination",
      strategy_type: "elimination", formula_latex: null,
      key_observation: "anchor the person who never moves", faster_method: "eliminate impossible seats",
    });
    render(<SolutionStrategyPanel mode="review" strategies={[reasoning]} />);
    expect(screen.getByText("Fixed-pivot elimination")).toBeInTheDocument();
    expect(screen.getByText("Key observation")).toBeInTheDocument();
    expect(screen.getByTestId("solution-strategy-r1-key_observation"))
      .toHaveTextContent("anchor the person who never moves");
    // No formula row when formula_latex is null.
    expect(screen.queryByTestId("solution-strategy-r1-formula")).toBeNull();
  });

  test("is absent during an active attempt", () => {
    render(<SolutionStrategyPanel mode="attempt" strategies={[strat()]} />);
    expect(screen.queryByTestId("solution-strategy-panel")).toBeNull();
  });

  test("renders nothing for missing or empty strategy arrays", () => {
    const { rerender } = render(<SolutionStrategyPanel mode="review" strategies={[]} />);
    expect(screen.queryByTestId("solution-strategy-panel")).toBeNull();
    rerender(<SolutionStrategyPanel mode="review" strategies={undefined} />);
    expect(screen.queryByTestId("solution-strategy-panel")).toBeNull();
  });
});

describe("QuestionRenderer solution-strategy wiring", () => {
  test("mounts the panel once after the type renderer in review mode", () => {
    render(
      <QuestionRenderer
        mode="review"
        showCorrect
        showExplanation
        question={{ ...mcq, solution_strategies: [strat()] }}
      />,
    );
    expect(screen.getAllByTestId("solution-strategy-panel")).toHaveLength(1);
    expect(screen.getByText("Base-100 percentage method")).toBeInTheDocument();
  });

  test.each([
    ["statement_based", { ...mcq, question_type: "statement_based" }],
    [
      "numerical_answer",
      {
        id: "q-num",
        question_type: "numerical_answer",
        question_text: "Enter a number",
        numeric_answer: 10,
        correct_numeric_answer: 10,
        numeric_tolerance: 0,
        explanation: "numeric explanation",
      },
    ],
  ])("uses the shared panel for %s review questions", (_type, question) => {
    render(
      <QuestionRenderer
        mode="review"
        showCorrect
        showExplanation
        question={{ ...question, solution_strategies: [strat()] }}
      />,
    );
    expect(screen.getAllByTestId("solution-strategy-panel")).toHaveLength(1);
  });

  test("no panel during an attempt even when strategies are present", () => {
    render(
      <QuestionRenderer
        mode="attempt"
        question={{ ...mcq, solution_strategies: [strat()] }}
        value={{}}
        onChange={jest.fn()}
      />,
    );
    expect(screen.queryByTestId("solution-strategy-panel")).toBeNull();
  });
});


test("supports a distinct set-level heading and test id", () => {
  render(
    <SolutionStrategyPanel
      mode="review"
      strategies={[{ id: "set-1", name: "Grid first", subject_family: "reasoning" }]}
      title="Set-solving approach"
      ariaLabel="Stimulus solution strategies"
      testId="stimulus-solution-strategy-panel"
    />,
  );
  const panel = screen.getByTestId("stimulus-solution-strategy-panel");
  expect(panel).toHaveAttribute("aria-label", "Stimulus solution strategies");
  expect(panel).toHaveTextContent("Set-solving approach");
});

// IPL-7: `review` must stay byte-identical to main. This snapshot was recorded
// against main's panel before the `checked` mode was added.
describe("SolutionStrategyPanel review mode is unchanged (IPL-7)", () => {
  test("review markup matches main", () => {
    const { container } = render(
      <SolutionStrategyPanel
        mode="review"
        strategies={[strat({ formula_latex: null }), strat({ id: "s2", key_observation: "only one field", standard_method: null, faster_method: null, worked_example: null, formula_latex: null })]}
      />,
    );
    expect(container.innerHTML).toMatchSnapshot();
  });

  test.each(["attempt", "preview", "timed", undefined])("mode %p renders nothing", (mode) => {
    const { container } = render(<SolutionStrategyPanel mode={mode} strategies={[strat()]} />);
    expect(container.innerHTML).toBe("");
  });
});

describe("SolutionStrategyPanel checked mode: method tabs (IPL-7)", () => {
  const four = strat({ key_observation: "spot the base" }); // standard, faster, key, worked

  test("two or more method fields render as tabs, Standard method selected", () => {
    render(<SolutionStrategyPanel mode="checked" strategies={[four]} />);
    const tabs = screen.getAllByRole("tab");
    expect(tabs.map((t) => t.textContent)).toEqual([
      "Standard method", "Faster method", "Key observation", "Worked example",
    ]);
    expect(tabs[0]).toHaveAttribute("aria-selected", "true");
    expect(tabs[0]).toHaveAttribute("tabindex", "0");
    expect(tabs[1]).toHaveAttribute("tabindex", "-1");
    expect(screen.getByRole("tabpanel")).toHaveTextContent("the long division way");
    expect(screen.getByRole("tabpanel")).toHaveAttribute("aria-labelledby", tabs[0].id);
    // Traps are not a method: they stay a plain row.
    expect(screen.getByTestId("solution-strategy-s1-common_traps")).toHaveTextContent("off-by-base");
  });

  test("arrow keys move and select, wrapping; Home and End jump", () => {
    render(<SolutionStrategyPanel mode="checked" strategies={[four]} />);
    const tabs = () => screen.getAllByRole("tab");
    tabs()[0].focus();
    fireEvent.keyDown(tabs()[0], { key: "ArrowRight" });
    expect(tabs()[1]).toHaveAttribute("aria-selected", "true");
    expect(tabs()[1]).toHaveFocus();
    expect(screen.getByRole("tabpanel")).toHaveTextContent("scale to 100");
    fireEvent.keyDown(tabs()[1], { key: "ArrowLeft" });
    fireEvent.keyDown(tabs()[0], { key: "ArrowLeft" });
    expect(tabs()[3]).toHaveAttribute("aria-selected", "true");
    expect(tabs()[3]).toHaveFocus();
    fireEvent.keyDown(tabs()[3], { key: "ArrowRight" });
    expect(tabs()[0]).toHaveFocus();
    fireEvent.keyDown(tabs()[0], { key: "End" });
    expect(tabs()[3]).toHaveFocus();
    fireEvent.keyDown(tabs()[3], { key: "Home" });
    expect(tabs()[0]).toHaveAttribute("aria-selected", "true");
  });

  test("defaults to the first present method when there is no Standard method", () => {
    render(<SolutionStrategyPanel mode="checked" strategies={[strat({ standard_method: null })]} />);
    expect(screen.getByRole("tab", { name: "Faster method" })).toHaveAttribute("aria-selected", "true");
  });

  test("a single method field renders plainly, without tabs", () => {
    const one = strat({ standard_method: null, faster_method: null, worked_example: null, key_observation: "only this" });
    render(<SolutionStrategyPanel mode="checked" strategies={[one]} />);
    expect(screen.queryByRole("tablist")).toBeNull();
    expect(screen.getByText("Key observation")).toBeInTheDocument();
    expect(screen.getByTestId("solution-strategy-s1-key_observation")).toHaveTextContent("only this");
  });

  test("review mode never renders tabs", () => {
    render(<SolutionStrategyPanel mode="review" strategies={[four]} />);
    expect(screen.queryByRole("tablist")).toBeNull();
  });
});
