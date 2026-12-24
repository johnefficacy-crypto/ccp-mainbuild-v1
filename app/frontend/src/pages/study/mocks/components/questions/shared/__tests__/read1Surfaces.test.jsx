/**
 * READ-1 — six live fixture rows across the three subjects, rendered through
 * the shared question path (QuestionRenderer → QuestionStimuli → QuestionStem
 * → OptionList), the path the mock review and attempt types use.
 */
import React from "react";
import fs from "fs";
import path from "path";
import { render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import QuestionRenderer from "../../QuestionRenderer";
import StimulusPanel from "../../../../../../../features/study/practice/StimulusPanel";

jest.mock("../../../../../../../lib/api", () => ({ api: { get: jest.fn(), post: jest.fn() } }));

const FIXTURE = JSON.parse(
  fs.readFileSync(path.join(__dirname, "../__fixtures__/read1_live_samples.json"), "utf8").replace(/^\uFEFF/, "")
);
const row = (prefix) => {
  const r = FIXTURE.find((x) => x.id.startsWith(prefix));
  if (!r) throw new Error(`fixture row ${prefix} missing`);
  return r;
};

const OPTIONS = ["one", "two", "three", "four"].map((t, i) => ({ id: `o${i}`, option_index: "ABCD"[i], option_text: `Option ${t}` }));

function renderRow(r) {
  return render(
    <MemoryRouter>
      <QuestionRenderer
        mode="attempt"
        value={{}}
        onChange={() => {}}
        question={{
          question_text: r.question_text,
          question_type: r.question_type === "mcq" ? "mcq" : "mcq",
          stimuli: (r.stimuli || []).map((s, i) => ({ ...s, id: `s${i}` })),
          options: OPTIONS,
        }}
      />
    </MemoryRouter>
  );
}

const stemOf = () => screen.getByTestId("question-stem");

test("Reasoning puzzle: lead-in labelled, conditions one per line, question last", () => {
  const r = row("f1c7e39a"); // Floor puzzle
  renderRow(r);
  const stem = stemOf();
  expect(within(stem).getByText("Directions (154-159):").tagName).toBe("STRONG");
  const items = stem.querySelectorAll("ul > li");
  expect(items.length).toBeGreaterThanOrEqual(10);
  expect(items[2].textContent).toBe("D lives on an odd-numbered floor below floor number six.");
  const paras = stem.querySelectorAll("p");
  expect(paras[paras.length - 1].textContent).toMatch(/On which floor does the one who likes Kiwi live\?$/);
});

test("Reasoning statement–conclusion: bold labels and two real lists", () => {
  renderRow(row("7195c298"));
  const stem = stemOf();
  expect(within(stem).getByText("Statements:").tagName).toBe("STRONG");
  expect(within(stem).getByText("Conclusions:").tagName).toBe("STRONG");
  const lists = stem.querySelectorAll("ol");
  expect(lists).toHaveLength(2);
  expect(lists[1].querySelectorAll("li")).toHaveLength(3);
  expect(lists[1].querySelector("li").textContent.startsWith("I) Several previous expeditions")).toBe(true);
  // Structured stems hide the list's own numbers: the printed "I)" is the marker.
  expect(stem.querySelector(".qtext").className).toContain("qtext--structured");
});

test("Quant DI caselet: paragraphs of at most three sentences, question on its own line", () => {
  renderRow(row("f3eb9deb"));
  const paras = [...stemOf().querySelectorAll("p")].map((p) => p.textContent);
  expect(paras[0]).toBe("Direction (124-127): Study the following information carefully and answer the questions given below.");
  expect(paras[paras.length - 1]).toMatch(/^The total number of bags sold by Stores A and B together is what percentage less/);
  expect(paras.length).toBe(4);
});

test("English RC: passage in its own panel with a kicker, then a 'Question' kicker and a rule", () => {
  renderRow(row("1848f249"));
  const stim = screen.getByTestId("question-stimulus-0");
  expect(stim.className).toContain("qstim");
  expect(within(stim).getByText("Passage")).toBeTruthy();
  expect(stim.querySelector(".qtext--stimulus")).not.toBeNull();
  const stem = stemOf();
  expect(stem.className).toContain("qstem--after-stimulus");
  expect(within(stem).getByText("Question")).toBeTruthy();
  // Reading order: stimulus, then question, then options.
  const order = [stim, stem, screen.getByText("Option one")];
  for (let i = 1; i < order.length; i += 1) {
    // eslint-disable-next-line no-bitwise
    expect(order[i - 1].compareDocumentPosition(order[i]) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  }
});

test("English parajumble: parts become a real ordered list with their printed letters", () => {
  renderRow(row("9530603f"));
  const items = [...stemOf().querySelectorAll("ol > li")].map((li) => li.textContent);
  expect(items).toEqual([
    "A. It contains high levels of Vitamin A and D.",
    "B. Cod liver oil is thus used to treat arthritis.",
    "C. This supplement is made from the liver of cod fish.",
    "D. Cod liver oil is a nutritional supplement.",
  ]);
});

test("long Quant word problem: setup paragraph, question on its own line", () => {
  renderRow(row("bdfc9c1b"));
  const paras = [...stemOf().querySelectorAll("p")].map((p) => p.textContent);
  expect(paras).toHaveLength(2);
  expect(paras[1]).toBe("By how many km should he reduce his travel if he wants to maintain his expenditure at the previous level?");
});

test("options use the shared option style", () => {
  renderRow(row("bdfc9c1b"));
  expect(screen.getByText("Option one").closest(".qtext-option")).not.toBeNull();
});

test("practice StimulusPanel keeps its own caption and the shared stimulus style", () => {
  const r = row("1848f249");
  render(
    <MemoryRouter>
      <StimulusPanel stimuli={r.stimuli.map((s, i) => ({ ...s, id: `s${i}` }))} caption="Passage" />
    </MemoryRouter>
  );
  const panel = screen.getByTestId("ps-stimulus");
  expect(within(panel).getAllByText("Passage").length).toBeGreaterThanOrEqual(1);
  expect(panel.querySelector(".qtext--stimulus")).not.toBeNull();
});

test("a stem with author line breaks renders as written", () => {
  const r = FIXTURE.find((x) => x.question_text.includes("\n") && !x.stimuli?.length);
  renderRow(r);
  expect(stemOf().querySelector(".qtext").className).not.toContain("qtext--structured");
});
