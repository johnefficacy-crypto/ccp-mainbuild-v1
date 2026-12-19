import React from "react";
import { render, screen, within } from "@testing-library/react";

import WhyTheseTopics, { planTopics } from "../WhyTheseTopics";

const PLAN = [
  {
    section_id: "s-quant",
    eligible: true,
    topics: [
      { topic_id: "t-pct", topic_name: "Percentages", reason: "weak", count: 3 },
      { topic_id: "t-ratio", topic_name: "Ratio", reason: "due_for_revision", count: 2 },
    ],
  },
  {
    section_id: "s-eng",
    eligible: true,
    topics: [
      { topic_id: "t-idioms", topic_name: "Idioms", reason: "not_yet_tested", count: 1 },
      { topic_id: "t-new", topic_name: null, reason: "new", count: 1 },
    ],
  },
  { section_id: "s-ga", eligible: false, reason: "section_not_adaptable", topics: [] },
];

test("renders one row per topic with its reason chip", () => {
  render(<WhyTheseTopics plan={PLAN} />);
  const box = screen.getByTestId("why-these-topics");
  expect(within(box).getByText("Why these topics")).toBeInTheDocument();
  const rows = within(box).getAllByTestId("why-topic");
  expect(rows).toHaveLength(4);
  expect(rows[0]).toHaveTextContent("Percentages · 3 questions");
  expect(within(rows[0]).getByTestId("why-chip-weak")).toHaveTextContent("weak");
  expect(within(rows[1]).getByTestId("why-chip-due_for_revision")).toHaveTextContent("due for revision");
  expect(within(rows[2]).getByTestId("why-chip-not_yet_tested")).toHaveTextContent("not yet tested");
  expect(rows[3]).toHaveTextContent("Topic · 1 question");
  expect(within(rows[3]).getByTestId("why-chip-new")).toHaveTextContent("new");
});

test("renders nothing without adapted topics", () => {
  const { container } = render(<WhyTheseTopics plan={[{ section_id: "s", eligible: false, topics: [] }]} />);
  expect(container).toBeEmptyDOMElement();
  expect(planTopics(null)).toEqual([]);
});

test("shows no internal counts or section state", () => {
  render(<WhyTheseTopics plan={PLAN} />);
  const text = screen.getByTestId("why-these-topics").textContent;
  expect(text).not.toMatch(/section_not_adaptable|eligible|shortfall|exploration/);
});
