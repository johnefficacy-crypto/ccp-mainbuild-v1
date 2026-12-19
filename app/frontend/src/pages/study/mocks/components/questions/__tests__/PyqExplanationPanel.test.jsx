import React from "react";
import { fireEvent, render, screen } from "@testing-library/react";
import PyqExplanationPanel from "../shared/PyqExplanationPanel";
import QuestionRenderer from "../QuestionRenderer";

// Frozen snapshot options as the review payload carries them: option_index is
// the only field the backend can line a rationale up on, because the projection
// gives each projected option a fresh uuid.
const options = [
  { id: "o1", option_index: 1, display_order: 1, option_text: "Repo rate" },
  { id: "o2", option_index: 2, display_order: 2, option_text: "Reverse repo" },
  { id: "o3", option_index: 3, display_order: 3, option_text: "Bank rate" },
];

const expl = (over = {}) => ({
  id: "e1",
  short_explanation: "Repo is the policy rate.",
  explanation_text: "The RBI lends to banks at the repo rate.",
  solution_steps: ["Identify the policy rate.", "Rule out reverse repo."],
  option_rationales: [
    { option_index: 1, rationale: "Correct — this is the policy rate." },
    { option_index: 2, rationale: "This is the absorption rate." },
  ],
  formula_used: [],
  common_traps: ["Confusing repo with reverse repo."],
  ...over,
});

const mcq = (over = {}) => ({
  id: "q1",
  question_type: "mcq_single",
  question_text: "Which is the policy rate?",
  options,
  correct_option_id: "o1",
  explanation: "flat snapshot explanation",
  ...over,
});

describe("PyqExplanationPanel", () => {
  test("renders every structured section in review mode", () => {
    render(<PyqExplanationPanel mode="review" explanation={expl()} options={options} />);
    expect(screen.getByTestId("pyq-explanation-panel")).toBeInTheDocument();
    expect(screen.getByTestId("pyq-explanation-short")).toHaveTextContent("Repo is the policy rate.");
    expect(screen.getByTestId("pyq-explanation-text")).toHaveTextContent("The RBI lends to banks");
    expect(screen.getByTestId("pyq-explanation-steps").querySelectorAll("li")).toHaveLength(2);
    expect(screen.getByTestId("pyq-explanation-traps")).toHaveTextContent("Confusing repo");
  });

  test("keeps steps as a list rather than flattening them into prose", () => {
    render(<PyqExplanationPanel mode="review" explanation={expl()} options={options} />);
    const items = [...screen.getByTestId("pyq-explanation-steps").querySelectorAll("li")];
    expect(items.map((li) => li.textContent)).toEqual([
      "Identify the policy rate.",
      "Rule out reverse repo.",
    ]);
  });

  test("lines each rationale up with the option it belongs to", () => {
    render(<PyqExplanationPanel mode="review" explanation={expl()} options={options} />);
    expect(screen.getByTestId("pyq-explanation-rationale-1")).toHaveTextContent(
      "Correct — this is the policy rate.",
    );
    expect(screen.getByTestId("pyq-explanation-rationale-2")).toHaveTextContent(
      "This is the absorption rate.",
    );
    // Printed against the option's own label, not a bare index.
    expect(screen.getByTestId("pyq-explanation-rationale-1").textContent).toMatch(/^A/);
    expect(screen.getByTestId("pyq-explanation-rationale-2").textContent).toMatch(/^B/);
    // An option with no rationale gets no row.
    expect(screen.queryByTestId("pyq-explanation-rationale-3")).toBeNull();
  });

  test("renders nothing outside review mode, so it stays invisible during an attempt", () => {
    const { container } = render(
      <PyqExplanationPanel mode="attempt" explanation={expl()} options={options} />,
    );
    expect(container).toBeEmptyDOMElement();
  });

  test("renders nothing when there is no verified explanation", () => {
    const { container: a } = render(
      <PyqExplanationPanel mode="review" explanation={null} options={options} />,
    );
    expect(a).toBeEmptyDOMElement();
    // An all-empty payload is the same as none — no empty panel shell.
    const { container: b } = render(
      <PyqExplanationPanel
        mode="review"
        options={options}
        explanation={{
          id: "e2",
          short_explanation: "",
          explanation_text: null,
          solution_steps: [],
          option_rationales: [],
          formula_used: [],
          common_traps: [],
        }}
      />,
    );
    expect(b).toBeEmptyDOMElement();
  });

  test("a section with no content renders no heading", () => {
    render(
      <PyqExplanationPanel
        mode="review"
        options={options}
        explanation={expl({ solution_steps: [], common_traps: [], option_rationales: [] })}
      />,
    );
    expect(screen.queryByText("Solution steps")).toBeNull();
    expect(screen.queryByText("Why each option")).toBeNull();
    expect(screen.queryByText("Watch out for")).toBeNull();
    expect(screen.queryByText("Formula used")).toBeNull();
  });

  test("tolerates malformed lists without throwing", () => {
    // The shapes below deliberately violate propTypes — that is the point of the
    // test — so the expected warning is silenced rather than left as CI noise.
    const warn = jest.spyOn(console, "error").mockImplementation(() => {});
    render(
      <PyqExplanationPanel
        mode="review"
        options={options}
        explanation={expl({
          solution_steps: "not a list",
          common_traps: null,
          option_rationales: undefined,
        })}
      />,
    );
    expect(screen.getByTestId("pyq-explanation-panel")).toBeInTheDocument();
    expect(screen.queryByTestId("pyq-explanation-steps")).toBeNull();
    warn.mockRestore();
  });
});

describe("QuestionRenderer wiring", () => {
  test("mounts the panel once for every question type, including ones that never showed the flat explanation", () => {
    for (const question_type of ["mcq_single", "statement_based", "assertion_reason", "integer"]) {
      const { unmount } = render(
        <QuestionRenderer
          mode="review"
          showCorrect
          showExplanation
          question={mcq({ question_type, pyq_explanation: expl() })}
        />,
      );
      expect(screen.getByTestId("pyq-explanation-panel")).toBeInTheDocument();
      unmount();
    }
  });

  test("a payload with no pyq_explanation field renders exactly as before", () => {
    render(
      <QuestionRenderer mode="review" showCorrect showExplanation question={mcq()} />,
    );
    expect(screen.queryByTestId("pyq-explanation-panel")).toBeNull();
    // The flat snapshot explanation still renders.
    expect(screen.getByText("flat snapshot explanation")).toBeInTheDocument();
  });

  test("the flat explanation is not suppressed when a structured one is present", () => {
    render(
      <QuestionRenderer
        mode="review"
        showCorrect
        showExplanation
        question={mcq({ pyq_explanation: expl() })}
      />,
    );
    expect(screen.getByText("flat snapshot explanation")).toBeInTheDocument();
    expect(screen.getByTestId("pyq-explanation-panel")).toBeInTheDocument();
  });

  test("nothing renders during an active attempt", () => {
    render(
      <QuestionRenderer mode="attempt" question={mcq({ pyq_explanation: expl() })} />,
    );
    expect(screen.queryByTestId("pyq-explanation-panel")).toBeNull();
  });
});

// IPL-7: `review` must stay byte-identical to main. This snapshot was recorded
// against main's panel before the `checked` mode was added.
describe("PyqExplanationPanel review mode is unchanged (IPL-7)", () => {
  test("review markup matches main", () => {
    const { container } = render(
      <PyqExplanationPanel
        mode="review"
        explanation={expl({
          solution_steps: ["Identify the policy rate.", "Rule out reverse repo.", "Pick repo."],
          formula_used: ["r = 6.5%"],
        })}
        options={options}
      />,
    );
    expect(container.innerHTML).toMatchSnapshot();
  });

  test.each(["attempt", "preview", "timed", undefined])("mode %p renders nothing", (mode) => {
    const { container } = render(
      <PyqExplanationPanel mode={mode} explanation={expl()} options={options} />,
    );
    expect(container.innerHTML).toBe("");
  });
});

describe("PyqExplanationPanel checked mode: step reveal (IPL-7)", () => {
  const five = expl({ solution_steps: ["S1.", "S2.", "S3.", "S4.", "S5."] });
  const renderChecked = (e = five) =>
    render(<PyqExplanationPanel mode="checked" explanation={e} options={options} />);

  test("shows step 1 only, with the counter", () => {
    renderChecked();
    expect(screen.getByTestId("pyq-step-1")).toHaveTextContent("S1.");
    expect(screen.queryByTestId("pyq-step-2")).toBeNull();
    expect(screen.getByTestId("pyq-step-counter")).toHaveTextContent("Step 1 of 5");
    // Nothing is announced on mount.
    expect(screen.getByTestId("pyq-step-announce")).toHaveTextContent("");
    expect(screen.getByTestId("pyq-step-announce")).toHaveAttribute("aria-live", "polite");
  });

  test("Next step reveals step 2, moves focus to it and announces it", () => {
    renderChecked();
    fireEvent.click(screen.getByRole("button", { name: "Next step" }));
    expect(screen.getByTestId("pyq-step-2")).toHaveTextContent("S2.");
    expect(screen.queryByTestId("pyq-step-3")).toBeNull();
    expect(screen.getByTestId("pyq-step-counter")).toHaveTextContent("Step 2 of 5");
    expect(screen.getByTestId("pyq-step-2")).toHaveFocus();
    expect(screen.getByTestId("pyq-step-announce")).toHaveTextContent("Step 2 of 5");
  });

  test("Show all reveals every step, focuses the first new one and hides the controls", () => {
    renderChecked();
    fireEvent.click(screen.getByRole("button", { name: "Next step" }));
    fireEvent.click(screen.getByRole("button", { name: "Show all" }));
    expect(screen.getByTestId("pyq-explanation-steps").querySelectorAll("li")).toHaveLength(5);
    expect(screen.getByTestId("pyq-step-counter")).toHaveTextContent("Step 5 of 5");
    expect(screen.getByTestId("pyq-step-3")).toHaveFocus();
    expect(screen.getByTestId("pyq-step-announce")).toHaveTextContent("All 5 steps shown");
    expect(screen.queryByRole("button", { name: "Next step" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Show all" })).toBeNull();
  });

  test("rationales, formula and traps render below the steps as in review", () => {
    renderChecked(expl({ formula_used: ["r = 6.5%"] }));
    const panel = screen.getByTestId("pyq-explanation-panel");
    const order = ["pyq-step-reveal", "pyq-explanation-rationales", "pyq-explanation-formulas", "pyq-explanation-traps"]
      .map((id) => panel.querySelector(`[data-testid="${id}"]`));
    order.forEach((el) => expect(el).not.toBeNull());
    for (let i = 1; i < order.length; i += 1) {
      // eslint-disable-next-line no-bitwise
      expect(order[i - 1].compareDocumentPosition(order[i]) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    }
  });

  test("a single step has no reveal controls", () => {
    renderChecked(expl({ solution_steps: ["Only."] }));
    expect(screen.getByTestId("pyq-step-counter")).toHaveTextContent("Step 1 of 1");
    expect(screen.queryByRole("button", { name: "Next step" })).toBeNull();
  });

  test("review mode still shows every step at once with no controls", () => {
    render(<PyqExplanationPanel mode="review" explanation={five} options={options} />);
    expect(screen.getByTestId("pyq-explanation-steps").querySelectorAll("li")).toHaveLength(5);
    expect(screen.queryByTestId("pyq-step-reveal")).toBeNull();
  });
});
