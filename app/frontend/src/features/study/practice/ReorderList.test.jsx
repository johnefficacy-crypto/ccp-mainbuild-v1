import React, { useState } from "react";
import { fireEvent, render, screen } from "@testing-library/react";

import ReorderList from "./ReorderList";

function Harness({ initial = ["A", "B", "C", "D"], disabled = false }) {
  const [order, setOrder] = useState(initial);
  return (
    <>
      <ReorderList
        order={order}
        onChange={setOrder}
        disabled={disabled}
        itemName={(id) => `Part ${id}`}
        renderItem={(id) => <span>{`Text ${id}`}</span>}
      />
      <output data-testid="order">{order.join(" ")}</output>
    </>
  );
}

const row = (pos) => screen.getByTestId(`ps-reorder-row-${pos}`);
const live = () => screen.getByTestId("ps-reorder-live");
const order = () => screen.getByTestId("order").textContent;

test("mouse drag moves an item and announces it", () => {
  render(<Harness />);
  const dt = { setData: jest.fn(), effectAllowed: "" };
  fireEvent.dragStart(row(3), { dataTransfer: dt });
  fireEvent.dragOver(row(0), { dataTransfer: dt });
  fireEvent.drop(row(0), { dataTransfer: dt });
  expect(order()).toBe("D A B C");
  expect(live()).toHaveTextContent("Moved Part D to position 1 of 4.");
});

test("tap one row then another swaps them", () => {
  render(<Harness />);
  fireEvent.click(row(0));
  expect(row(0)).toHaveAttribute("aria-pressed", "true");
  expect(live()).toHaveTextContent("Part A selected.");
  fireEvent.click(row(2));
  expect(order()).toBe("C B A D");
  expect(live()).toHaveTextContent("Swapped Part A and Part C.");
});

test("keyboard: Space grabs, arrows move, Space drops; each step is announced", () => {
  render(<Harness />);
  row(0).focus();
  fireEvent.keyDown(row(0), { key: " " });
  expect(live()).toHaveTextContent("Part A picked up, position 1 of 4.");
  fireEvent.keyDown(row(0), { key: "ArrowDown" });
  expect(order()).toBe("B A C D");
  expect(live()).toHaveTextContent("Part A, position 2 of 4.");
  // Focus follows the moved row.
  expect(document.activeElement).toBe(row(1));
  fireEvent.keyDown(row(1), { key: "ArrowDown" });
  expect(order()).toBe("B C A D");
  fireEvent.keyDown(row(2), { key: " " });
  expect(live()).toHaveTextContent("Part A dropped at position 3 of 4.");
  // Dropped: arrows move focus only.
  fireEvent.keyDown(row(2), { key: "ArrowUp" });
  expect(order()).toBe("B C A D");
  expect(document.activeElement).toBe(row(1));
});

test("Escape puts a grabbed item back where it started", () => {
  render(<Harness />);
  fireEvent.keyDown(row(1), { key: "Enter" });
  fireEvent.keyDown(row(1), { key: "ArrowUp" });
  expect(order()).toBe("B A C D");
  fireEvent.keyDown(row(0), { key: "Escape" });
  expect(order()).toBe("A B C D");
  expect(live()).toHaveTextContent("Move cancelled.");
});

test("a disabled list does not reorder by any input", () => {
  render(<Harness disabled />);
  fireEvent.click(row(0));
  fireEvent.click(row(1));
  fireEvent.keyDown(row(0), { key: " " });
  fireEvent.keyDown(row(0), { key: "ArrowDown" });
  const dt = { setData: jest.fn(), effectAllowed: "" };
  fireEvent.dragStart(row(3), { dataTransfer: dt });
  fireEvent.drop(row(0), { dataTransfer: dt });
  expect(order()).toBe("A B C D");
  expect(row(0)).toHaveAttribute("aria-disabled", "true");
  expect(row(0)).toHaveAttribute("tabindex", "-1");
});
