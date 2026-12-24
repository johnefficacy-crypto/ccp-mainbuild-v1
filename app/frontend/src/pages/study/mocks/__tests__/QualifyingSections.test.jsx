import React from "react";
import { render, screen } from "@testing-library/react";

import QualifyingSections from "../QualifyingSections";

test("renders nothing without qualifying sections", () => {
  const { container } = render(<QualifyingSections sections={[]} />);
  expect(container).toBeEmptyDOMElement();
  render(<QualifyingSections />);
  expect(screen.queryByTestId("result-qualifying")).toBeNull();
});

test("shows each qualifying section's own score, apart from the total", () => {
  render(
    <QualifyingSections
      sections={[
        { section_index: 2, section_label: "Computer Knowledge", correct: 12, wrong: 4, unattempted: 4, marks: 32, max_marks: 60 },
        { section_index: 3, section_label: "Language", correct: 1, wrong: 1, unattempted: 0, marks: 0.75, max_marks: 2 },
      ]}
    />,
  );
  expect(screen.getByTestId("result-qualifying")).toHaveTextContent("These marks are not part of your total.");
  expect(screen.getByTestId("result-qualifying-2")).toHaveTextContent(
    "Computer Knowledge32 / 60 marks · 12 correct · 4 wrong · 4 unattempted",
  );
  expect(screen.getByTestId("result-qualifying-3")).toHaveTextContent("0.75 / 2 marks");
});
