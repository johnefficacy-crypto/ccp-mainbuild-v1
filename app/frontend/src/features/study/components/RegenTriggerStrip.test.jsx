import React from "react";
import { render, screen } from "@testing-library/react";
import RegenTriggerStrip from "./RegenTriggerStrip";

test("renders nothing without triggers", () => {
  const { container } = render(<RegenTriggerStrip triggers={[]} />);
  expect(container).toBeEmptyDOMElement();
});

test("shows each trigger as a plain-words sentence", () => {
  render(
    <RegenTriggerStrip
      triggers={[
        { code: "missed_days_streak", severity: "medium", label: "Missed 3 planned day(s) in a row." },
      ]}
    />,
  );
  expect(screen.getByRole("region", { name: "Why plan may change" })).toBeInTheDocument();
  expect(screen.getByText("Missed days streak:")).toBeInTheDocument();
  expect(screen.getByText("Missed 3 planned day(s) in a row.")).toBeInTheDocument();
});

test("an unknown trigger code is never shown raw", () => {
  render(
    <RegenTriggerStrip
      triggers={[{ code: "some_new_engine_code", severity: "low", label: "Your pace changed." }]}
    />,
  );
  expect(screen.getByText("Your pace changed.")).toBeInTheDocument();
  expect(screen.queryByText(/some_new_engine_code/)).toBeNull();
});
