/**
 * SetupPanel — "Verify (single-operator)" on a reviewed cycle (CYC-SINGLE-1).
 *
 *   - hidden when the backend reports the flag off (or the config read fails)
 *   - shown only on `reviewed` cycles when the flag is on
 *   - reason must reach the server's minimum before Verify enables
 *   - submit POSTs status=verified, mode=single_operator, the trimmed reason
 */
import React from "react";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";

jest.mock("../../../../../lib/api", () => ({
  __esModule: true,
  api: { get: jest.fn(), post: jest.fn(), patch: jest.fn() },
}));

jest.mock("../../ExamWorkspaceContext", () => ({
  __esModule: true,
  useExamWorkspace: jest.fn(),
}));

jest.mock("../../../../../lib/hooks/useApiAction", () => ({
  __esModule: true,
  default: () => {
    const run = jest.fn(async ({ action, onSuccess }) => {
      const result = await action();
      if (onSuccess) onSuccess(result);
      return { ok: true, data: result };
    });
    return { run, busy: false };
  },
}));

const { api } = require("../../../../../lib/api");
const { useExamWorkspace } = require("../../ExamWorkspaceContext");
const SetupPanel = require("../SetupPanel").default;

const REFETCH = jest.fn();
const CYCLES = [
  { id: "cyc-R", status: "expected", cycle_name: "NDA (I) 2027", year: 2027,
    reviewer_status: "reviewed", source_url: "https://upsc.gov.in/nda-i-2027.pdf" },
  { id: "cyc-V", status: "active", cycle_name: "NDA (II) 2026", year: 2026,
    reviewer_status: "verified", source_url: "https://upsc.gov.in/nda-ii-2026.pdf" },
  { id: "cyc-D", status: "expected", cycle_name: "CDS (I) 2027", year: 2027,
    reviewer_status: "draft", source_url: "https://upsc.gov.in/cds.pdf" },
];
const CONFIG_URL = "/api/admin/exam-intelligence-cms/exam-cycles/review-config";

function setup(config) {
  api.get.mockImplementation((url) => {
    if (url === CONFIG_URL) {
      return config instanceof Error ? Promise.reject(config) : Promise.resolve(config);
    }
    return Promise.resolve({});
  });
  useExamWorkspace.mockReturnValue({
    exam: { id: "exam-1", name: "UPSC NDA", slug: "upsc-nda" },
    cycles: CYCLES, phases: [], refetch: REFETCH, refetchReadiness: jest.fn(),
  });
  return render(<SetupPanel />);
}

beforeEach(() => {
  api.get.mockReset();
  api.post.mockReset();
  api.post.mockResolvedValue({ ok: true });
  REFETCH.mockReset();
});

test("action hidden when the flag is off", async () => {
  setup({ single_operator_enabled: false, single_operator_min_reason: 20 });
  await waitFor(() => expect(api.get).toHaveBeenCalledWith(CONFIG_URL));
  expect(screen.queryByText("Verify (single-operator)")).toBeNull();
});

test("action hidden when the config read fails", async () => {
  setup(new Error("403"));
  await waitFor(() => expect(api.get).toHaveBeenCalledWith(CONFIG_URL));
  expect(screen.queryByText("Verify (single-operator)")).toBeNull();
});

test("action shown only on the reviewed cycle when the flag is on", async () => {
  setup({ single_operator_enabled: true, single_operator_min_reason: 20 });
  expect(await screen.findByTestId("so-verify-cycle-cyc-R")).toBeInTheDocument();
  expect(screen.queryByTestId("so-verify-cycle-cyc-V")).toBeNull();
  expect(screen.queryByTestId("so-verify-cycle-cyc-D")).toBeNull();
});

test("reason must reach the minimum before Verify enables", async () => {
  setup({ single_operator_enabled: true, single_operator_min_reason: 20 });
  fireEvent.click(await screen.findByTestId("so-verify-cycle-cyc-R"));
  expect(screen.getByTestId("so-verify-form-cyc-R")).toHaveTextContent("https://upsc.gov.in/nda-i-2027.pdf");
  const submit = screen.getByTestId("so-verify-submit-cyc-R");
  expect(submit).toBeDisabled();

  fireEvent.change(screen.getByTestId("so-verify-reason-cyc-R"), { target: { value: "dates checked" } });
  expect(submit).toBeDisabled();
  expect(screen.getByTestId("so-verify-reason-error-cyc-R")).toHaveTextContent("7 more characters needed.");

  // whitespace does not count toward the minimum
  fireEvent.change(screen.getByTestId("so-verify-reason-cyc-R"),
    { target: { value: "dates checked        " } });
  expect(submit).toBeDisabled();

  fireEvent.change(screen.getByTestId("so-verify-reason-cyc-R"),
    { target: { value: "dates match UPSC notice 01/2027" } });
  expect(submit).not.toBeDisabled();
  expect(screen.queryByTestId("so-verify-reason-error-cyc-R")).toBeNull();
  expect(api.post).not.toHaveBeenCalled();
});

test("submit posts a single-operator verify and refetches", async () => {
  setup({ single_operator_enabled: true, single_operator_min_reason: 20 });
  fireEvent.click(await screen.findByTestId("so-verify-cycle-cyc-R"));
  fireEvent.change(screen.getByTestId("so-verify-reason-cyc-R"),
    { target: { value: "  dates match UPSC notice 01/2027  " } });
  fireEvent.click(screen.getByTestId("so-verify-submit-cyc-R"));
  await waitFor(() => expect(api.post).toHaveBeenCalledTimes(1));
  expect(api.post).toHaveBeenCalledWith(
    "/api/admin/exam-intelligence-cms/exam-cycles/cyc-R/review",
    { status: "verified", reason: "dates match UPSC notice 01/2027", mode: "single_operator" },
  );
  await waitFor(() => expect(REFETCH).toHaveBeenCalled());
  expect(screen.queryByTestId("so-verify-form-cyc-R")).toBeNull();
});

test("server minimum overrides the default", async () => {
  setup({ single_operator_enabled: true, single_operator_min_reason: 30 });
  fireEvent.click(await screen.findByTestId("so-verify-cycle-cyc-R"));
  expect(screen.getByText("Reason (at least 30 characters)")).toBeInTheDocument();
  fireEvent.change(screen.getByTestId("so-verify-reason-cyc-R"),
    { target: { value: "dates match UPSC notice 01/27" } }); // 29
  expect(screen.getByTestId("so-verify-submit-cyc-R")).toBeDisabled();
});
