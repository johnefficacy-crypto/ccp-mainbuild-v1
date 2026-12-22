// OBS-1: a route crash is reported and the existing fallback still shows.
import React from "react";
import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";

import RouteErrorBoundary from "./RouteErrorBoundary";
import { captureException } from "../lib/observability";

jest.mock("../lib/observability", () => ({ captureException: jest.fn() }));

function Boom() {
  throw new Error("route exploded");
}

test("reports the crash to Sentry and shows the existing fallback", () => {
  const spy = jest.spyOn(console, "error").mockImplementation(() => {});
  render(
    <MemoryRouter initialEntries={["/x"]}>
      <Routes>
        <Route element={<RouteErrorBoundary />}>
          <Route path="/x" element={<Boom />} />
        </Route>
      </Routes>
    </MemoryRouter>
  );
  expect(screen.getByText("Something went wrong on this page")).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Back to dashboard" })).toHaveAttribute("href", "/app");
  expect(captureException).toHaveBeenCalledTimes(1);
  const [error, context] = captureException.mock.calls[0];
  expect(error.message).toBe("route exploded");
  expect(typeof context.contexts.react.componentStack).toBe("string");
  spy.mockRestore();
});
