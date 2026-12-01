import React from "react";
import { render, screen } from "@testing-library/react";
import QuestionSourceLabel, { questionSourceLabel } from "./QuestionSourceLabel";

test.each([
  [{ source_kind: "pyq", pyq_year: 2023, pyq_source_type: "memory_based" }, "PYQ · 2023 · memory-based recall"],
  [{ source_kind: "pyq", pyq_year: 2023, pyq_source_type: "official" }, "PYQ · 2023"],
  // Snapshots frozen before pyq_source_type existed.
  [{ source_kind: "pyq", pyq_year: 2021 }, "PYQ · 2021"],
  [{ source_kind: "pyq", pyq_year: 2021, pyq_source_type: null }, "PYQ · 2021"],
  [{ source_kind: "pyq", pyq_year: null, pyq_source_type: "memory_based" }, "PYQ · memory-based recall"],
  [{ source_kind: "authored", pyq_year: null }, "Practice question"],
])("label for %j is %s", (question, expected) => {
  expect(questionSourceLabel(question)).toBe(expected);
});

test.each([[null], [undefined], [{}], [{ source_kind: null, pyq_year: 2023 }], [{ source_kind: "current_affairs" }]])(
  "no label for %j",
  (question) => {
    expect(questionSourceLabel(question)).toBeNull();
    const { container } = render(<QuestionSourceLabel question={question} />);
    expect(container).toBeEmptyDOMElement();
  }
);

test("renders the label element", () => {
  render(<QuestionSourceLabel question={{ source_kind: "pyq", pyq_year: 2022, pyq_source_type: "memory_based" }} />);
  expect(screen.getByTestId("question-source-label")).toHaveTextContent("PYQ · 2022 · memory-based recall");
});
