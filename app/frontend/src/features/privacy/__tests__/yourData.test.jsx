import React from "react";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";

const mockNavigate = jest.fn();
jest.mock("react-router-dom", () => ({
  ...jest.requireActual("react-router-dom"),
  useNavigate: () => mockNavigate,
}));

const mockApi = {
  downloadMyData: jest.fn(),
  deletionStatus: jest.fn(),
  requestDeletion: jest.fn(),
};
const mockSaveBlob = jest.fn();
jest.mock("../../../lib/api", () => ({ api: {}, apiDownload: jest.fn() }));
jest.mock("../privacyApi", () => ({
  ...jest.requireActual("../privacyApi"),
  privacyApi: {
    downloadMyData: (...a) => mockApi.downloadMyData(...a),
    deletionStatus: (...a) => mockApi.deletionStatus(...a),
    requestDeletion: (...a) => mockApi.requestDeletion(...a),
  },
  saveBlob: (...a) => mockSaveBlob(...a),
}));

const mockLogout = jest.fn();
jest.mock("../../../lib/authContext", () => ({
  useAuth: () => ({ logout: mockLogout }),
}));

const YourDataSection = require("../YourDataSection").default;

const FREE = { scheduled: false, grace_days: 7, active_pro: false, pro_period_end: null };

function renderSection(status = FREE) {
  mockApi.deletionStatus.mockResolvedValue(status);
  return render(
    <MemoryRouter>
      <YourDataSection />
    </MemoryRouter>,
  );
}

beforeEach(() => {
  mockNavigate.mockReset();
  mockSaveBlob.mockReset();
  mockLogout.mockReset().mockResolvedValue(undefined);
  Object.values(mockApi).forEach((fn) => fn.mockReset());
});

test("the export button downloads the ZIP", async () => {
  const blob = new Blob(["zip"]);
  mockApi.downloadMyData.mockResolvedValue({ blob, filename: "career-copilot-data-2026-12-20.zip" });
  renderSection();
  fireEvent.click(screen.getByTestId("your-data-download"));
  await waitFor(() => expect(mockSaveBlob).toHaveBeenCalledWith(blob, "career-copilot-data-2026-12-20.zip"));
  expect(mockApi.downloadMyData).toHaveBeenCalledTimes(1);
  expect(await screen.findByTestId("your-data-export-message")).toHaveTextContent("Your download has started.");
});

test("a second export within 24 hours says when the next one is allowed", async () => {
  mockApi.downloadMyData.mockRejectedValue({ status: 429, detail: { next_allowed_at: "2026-12-21T10:00:00+00:00" } });
  renderSection();
  fireEvent.click(screen.getByTestId("your-data-download"));
  const message = await screen.findByTestId("your-data-export-message");
  expect(message).toHaveTextContent("You can download your data once every 24 hours.");
  expect(message).toHaveTextContent("Next download:");
  expect(mockSaveBlob).not.toHaveBeenCalled();
});

test("a failed export says so and downloads nothing", async () => {
  mockApi.downloadMyData.mockRejectedValue({ status: 500 });
  renderSection();
  fireEvent.click(screen.getByTestId("your-data-download"));
  expect(await screen.findByTestId("your-data-export-message")).toHaveTextContent("Couldn't prepare your download");
  expect(mockSaveBlob).not.toHaveBeenCalled();
});

test("the delete modal requires the typed DELETE", async () => {
  mockApi.requestDeletion.mockResolvedValue({ scheduled: true });
  renderSection();
  expect(screen.queryByTestId("delete-account-dialog")).toBeNull();
  fireEvent.click(screen.getByTestId("your-data-delete"));

  const dialog = screen.getByRole("dialog");
  expect(dialog).toHaveAttribute("aria-modal", "true");
  const input = screen.getByTestId("delete-account-input");
  const submit = screen.getByTestId("delete-account-submit");
  expect(input).toHaveFocus();
  expect(submit).toBeDisabled();

  for (const wrong of ["delete", "DELET", "DELETE NOW", "yes"]) {
    fireEvent.change(input, { target: { value: wrong } });
    expect(submit).toBeDisabled();
    fireEvent.keyDown(input, { key: "Enter" });
  }
  expect(mockApi.requestDeletion).not.toHaveBeenCalled();

  fireEvent.change(input, { target: { value: "DELETE" } });
  expect(submit).toBeEnabled();
  fireEvent.click(submit);
  await waitFor(() => expect(mockApi.requestDeletion).toHaveBeenCalledWith("DELETE"));
  await waitFor(() => expect(mockLogout).toHaveBeenCalled());
  expect(mockNavigate).toHaveBeenCalledWith("/login?account=deletion-scheduled", { replace: true });
});

test("Escape and “Keep my account” close the modal without deleting", () => {
  renderSection();
  fireEvent.click(screen.getByTestId("your-data-delete"));
  fireEvent.keyDown(window, { key: "Escape" });
  expect(screen.queryByTestId("delete-account-dialog")).toBeNull();
  fireEvent.click(screen.getByTestId("your-data-delete"));
  fireEvent.click(screen.getByTestId("delete-account-cancel"));
  expect(screen.queryByTestId("delete-account-dialog")).toBeNull();
  expect(mockApi.requestDeletion).not.toHaveBeenCalled();
});

test("the Pro warning shows only for active Pro", async () => {
  const { unmount } = renderSection(FREE);
  await waitFor(() => expect(mockApi.deletionStatus).toHaveBeenCalled());
  fireEvent.click(screen.getByTestId("your-data-delete"));
  expect(screen.queryByTestId("delete-account-pro-warning")).toBeNull();
  unmount();

  renderSection({ ...FREE, active_pro: true, pro_period_end: "2027-01-30T00:00:00+00:00" });
  fireEvent.click(screen.getByTestId("your-data-delete"));
  const warning = await screen.findByTestId("delete-account-pro-warning");
  expect(warning).toHaveTextContent("does not refund the remaining days");
  expect(warning).toHaveTextContent("30 January 2027");
  expect(warning.querySelector("a")).toHaveAttribute("href", "/refund-policy");
});

test("a failed delete request keeps the learner signed in and says nothing changed", async () => {
  mockApi.requestDeletion.mockRejectedValue({ status: 503 });
  renderSection();
  fireEvent.click(screen.getByTestId("your-data-delete"));
  fireEvent.change(screen.getByTestId("delete-account-input"), { target: { value: "DELETE" } });
  fireEvent.click(screen.getByTestId("delete-account-submit"));
  expect(await screen.findByTestId("delete-account-error")).toHaveTextContent("Nothing has changed.");
  expect(mockLogout).not.toHaveBeenCalled();
  expect(mockNavigate).not.toHaveBeenCalled();
});
