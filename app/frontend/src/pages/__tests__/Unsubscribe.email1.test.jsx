// EMAIL-1: the public /unsubscribe page a notification email links to.
import React from "react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { render, screen } from "@testing-library/react";

jest.mock("../../lib/api", () => ({ api: { post: jest.fn() } }));

const { api } = require("../../lib/api");
const Unsubscribe = require("../Unsubscribe").default;

function renderAt(path) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/unsubscribe" element={<Unsubscribe />} />
      </Routes>
    </MemoryRouter>,
  );
}

afterEach(() => jest.clearAllMocks());

test("a valid link turns emails off and offers to turn them back on", async () => {
  api.post.mockResolvedValue("");
  renderAt("/unsubscribe?t=abc.def");
  expect(await screen.findByTestId("unsubscribe-done")).toHaveTextContent(
    "You won't get emails from Career Copilot any more",
  );
  expect(api.post).toHaveBeenCalledTimes(1);
  expect(api.post).toHaveBeenCalledWith("/api/notifications/unsubscribe?t=abc.def");
  expect(screen.getByTestId("unsubscribe-resubscribe")).toHaveAttribute("href", "/app/notifications/preferences");
  expect(screen.getByTestId("unsubscribe-resubscribe")).toHaveTextContent("Turn emails back on");
});

test("an invalid or expired link says so and changes nothing", async () => {
  api.post.mockRejectedValue(Object.assign(new Error("bad"), { status: 400 }));
  renderAt("/unsubscribe?t=tampered");
  expect(await screen.findByTestId("unsubscribe-invalid")).toHaveTextContent("This unsubscribe link isn't valid");
  expect(screen.queryByTestId("unsubscribe-done")).toBeNull();
});

test("a link with no token is invalid without calling the API", () => {
  renderAt("/unsubscribe");
  expect(screen.getByTestId("unsubscribe-invalid")).toBeInTheDocument();
  expect(api.post).not.toHaveBeenCalled();
});

test("a server error asks to try again rather than claiming success", async () => {
  api.post.mockRejectedValue(Object.assign(new Error("down"), { status: 503 }));
  renderAt("/unsubscribe?t=abc.def");
  expect(await screen.findByTestId("unsubscribe-error")).toBeInTheDocument();
  expect(screen.queryByTestId("unsubscribe-done")).toBeNull();
});

test("the token is URL-encoded in the API call", async () => {
  api.post.mockResolvedValue("");
  renderAt("/unsubscribe?t=a%2Bb.c");
  await screen.findByTestId("unsubscribe-done");
  expect(api.post).toHaveBeenCalledWith("/api/notifications/unsubscribe?t=a%2Bb.c");
});
