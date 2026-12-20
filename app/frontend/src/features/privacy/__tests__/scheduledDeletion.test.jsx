import React from "react";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";

const mockApi = { cancelDeletion: jest.fn(), keepDeletion: jest.fn() };
jest.mock("../../../lib/api", () => ({ api: {}, apiDownload: jest.fn() }));
jest.mock("../privacyApi", () => ({
  ...jest.requireActual("../privacyApi"),
  privacyApi: {
    cancelDeletion: (...a) => mockApi.cancelDeletion(...a),
    keepDeletion: (...a) => mockApi.keepDeletion(...a),
  },
}));

const mockAuth = {};
jest.mock("../../../lib/authContext", () => ({
  useAuth: () => mockAuth,
}));

const { ProtectedRoute, GuestOnly } = require("../../../lib/ProtectedRoute");

function setAuth(overrides) {
  Object.keys(mockAuth).forEach((k) => delete mockAuth[k]);
  Object.assign(mockAuth, {
    isChecking: false,
    isAuthed: false,
    hasBackendSession: false,
    isDeletionScheduled: true,
    user: { id: "u-1", deletion_scheduled_for: "2026-12-27T10:00:00+00:00" },
    refreshUser: jest.fn().mockResolvedValue({ id: "u-1" }),
    logout: jest.fn().mockResolvedValue(undefined),
    ...overrides,
  });
}

function renderProtected() {
  return render(
    <MemoryRouter initialEntries={["/app"]}>
      <ProtectedRoute requireBackend>
        <div data-testid="app-content">app</div>
      </ProtectedRoute>
    </MemoryRouter>,
  );
}

beforeEach(() => {
  mockApi.cancelDeletion.mockReset().mockResolvedValue({ scheduled: false });
  mockApi.keepDeletion.mockReset().mockResolvedValue({ ok: true });
  setAuth();
});

test("signing in during the grace period shows the date and offers Cancel", async () => {
  renderProtected();
  expect(screen.queryByTestId("app-content")).toBeNull();
  expect(await screen.findByRole("heading")).toHaveTextContent("Your account is scheduled for deletion on 27 December 2026");
  expect(screen.getByTestId("scheduled-deletion-cancel")).toHaveTextContent("Cancel deletion");
});

test("the login page shows the same screen instead of the form", async () => {
  render(
    <MemoryRouter initialEntries={["/login"]}>
      <GuestOnly>
        <div data-testid="login-form">login</div>
      </GuestOnly>
    </MemoryRouter>,
  );
  expect(screen.queryByTestId("login-form")).toBeNull();
  expect(await screen.findByTestId("scheduled-deletion-screen")).toBeInTheDocument();
});

test("Cancel deletion restores the account", async () => {
  renderProtected();
  fireEvent.click(await screen.findByTestId("scheduled-deletion-cancel"));
  await waitFor(() => expect(mockApi.cancelDeletion).toHaveBeenCalledTimes(1));
  await waitFor(() => expect(mockAuth.refreshUser).toHaveBeenCalledTimes(1));
  expect(mockAuth.logout).not.toHaveBeenCalled();
});

test("a cancel that fails says so and leaves the buttons usable", async () => {
  mockApi.cancelDeletion.mockRejectedValue({ status: 503 });
  renderProtected();
  fireEvent.click(await screen.findByTestId("scheduled-deletion-cancel"));
  expect(await screen.findByTestId("scheduled-deletion-error")).toHaveTextContent("Couldn't cancel the deletion");
  expect(screen.getByTestId("scheduled-deletion-cancel")).toBeEnabled();
  expect(mockAuth.refreshUser).not.toHaveBeenCalled();
});

test("keeping the deletion signs out without cancelling", async () => {
  renderProtected();
  fireEvent.click(await screen.findByTestId("scheduled-deletion-keep"));
  await waitFor(() => expect(mockAuth.logout).toHaveBeenCalledTimes(1));
  expect(mockApi.keepDeletion).toHaveBeenCalledTimes(1);
  expect(mockApi.cancelDeletion).not.toHaveBeenCalled();
});

test("an ordinary signed-in learner never sees the screen", () => {
  setAuth({ isDeletionScheduled: false, isAuthed: true, hasBackendSession: true, user: { id: "u-1", role: "user" } });
  renderProtected();
  expect(screen.getByTestId("app-content")).toBeInTheDocument();
  expect(screen.queryByTestId("scheduled-deletion-screen")).toBeNull();
});
