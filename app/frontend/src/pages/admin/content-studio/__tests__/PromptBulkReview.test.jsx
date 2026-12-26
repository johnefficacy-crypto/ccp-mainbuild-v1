import React from "react";
import { render, screen, fireEvent, waitFor, within } from "@testing-library/react";
import { api } from "../../../../lib/api";

jest.mock("../../../../lib/api", () => ({
  api: { get: jest.fn(), post: jest.fn(), patch: jest.fn() },
  getApiErrorMessage: (e) => e?.message || "error",
}));

let mockCollection;
let mockCollectionArgs;
jest.mock("../../../../lib/hooks/useApiCollection", () => ({
  __esModule: true,
  default: (...args) => { mockCollectionArgs = args; return mockCollection; },
}));
jest.mock("../../../../lib/hooks/useApiAction", () => ({
  __esModule: true,
  default: () => ({
    busy: false,
    run: async ({ action, onSuccess }) => {
      try {
        const data = await action();
        if (onSuccess) onSuccess(data);
        return { ok: true, data };
      } catch (error) {
        return { ok: false, error };
      }
    },
  }),
}));

// eslint-disable-next-line import/first
import PromptReviewQueue, { wordLimits } from "../PromptReviewQueue";

const id = (n) => `00000000-0000-4000-8000-${String(n).padStart(12, "0")}`;
const row = (n, extra = {}) => ({
  id: id(n),
  prompt_text: `Write one sentence using the word number ${n}.`,
  exercise_type: "sentence_construction",
  difficulty_level: 2,
  reviewer_status: "pending",
  updated_at: `2026-12-0${n}T00:00:00Z`,
  required_words: ["although", "despite"],
  min_words: 8,
  max_words: 25,
  required_sentence_count: 1,
  subject_name: "English Language",
  ...extra,
});
const PERMS = { canReview: true, canActivate: true };

beforeEach(() => {
  api.get.mockReset();
  api.post.mockReset();
  api.get.mockResolvedValue([]); // subject options
  mockCollection = { items: [row(1), row(2), row(3)], status: "live", total: 3, refresh: jest.fn() };
});

test("filters by exercise type, subject and difficulty and start again at page 1", () => {
  render(<PromptReviewQueue perms={PERMS} />);
  expect(mockCollectionArgs[2].params).toEqual({ reviewer_status: "pending", limit: 50, offset: 0 });
  fireEvent.change(screen.getByTestId("review-filter-exercise-type"), { target: { value: "sentence_construction" } });
  fireEvent.change(screen.getByTestId("review-filter-difficulty"), { target: { value: "3" } });
  expect(mockCollectionArgs[2].params).toEqual({
    reviewer_status: "pending", exercise_type: "sentence_construction", difficulty_level: 3, limit: 50, offset: 0,
  });
  expect(screen.getByTestId("review-filter-subject")).toBeInTheDocument();
});

test("each row previews the full text, required words and word limits", () => {
  render(<PromptReviewQueue perms={PERMS} />);
  expect(screen.getByTestId(`review-row-text-${id(1)}`)).toHaveTextContent("Write one sentence using the word number 1.");
  expect(screen.getByTestId(`review-row-constraints-${id(1)}`)).toHaveTextContent("Use: although, despite · 1 sentence · 8–25 words");
  expect(wordLimits({ min_words: 5 })).toBe("at least 5 words");
  expect(wordLimits({ max_words: 9 })).toBe("up to 9 words");
  expect(wordLimits({})).toBeNull();
});

test("select this page, then clear", () => {
  render(<PromptReviewQueue perms={PERMS} />);
  expect(screen.getByTestId("bulk-count")).toHaveTextContent("0 selected");
  expect(screen.getByTestId("bulk-action-verify")).toBeDisabled();
  fireEvent.click(screen.getByTestId("bulk-select-page"));
  expect(screen.getByTestId("bulk-count")).toHaveTextContent("3 selected");
  fireEvent.click(screen.getByTestId(`bulk-select-${id(2)}`));
  expect(screen.getByTestId("bulk-count")).toHaveTextContent("2 selected");
  fireEvent.click(screen.getByTestId("bulk-clear"));
  expect(screen.getByTestId("bulk-count")).toHaveTextContent("0 selected");
});

test("select all filtered loads up to 200 with the current filters and says when more remain", async () => {
  mockCollection = { ...mockCollection, total: 250 };
  const many = Array.from({ length: 200 }, (_, i) => row(i + 1));
  api.get.mockImplementation((url) => Promise.resolve(
    url.includes("/writing-prompts?") ? { items: many, total: 250 } : [],
  ));
  render(<PromptReviewQueue perms={PERMS} />);
  fireEvent.change(screen.getByTestId("review-filter-exercise-type"), { target: { value: "sentence_construction" } });
  const btn = screen.getByTestId("bulk-select-all-filtered");
  expect(btn).toHaveTextContent("Select all 200 of 250 filtered");
  fireEvent.click(btn);
  await waitFor(() => expect(screen.getByTestId("bulk-count")).toHaveTextContent("200 selected"));
  const listUrl = api.get.mock.calls.map((c) => c[0]).find((u) => u.includes("/writing-prompts?"));
  expect(listUrl).toContain("exercise_type=sentence_construction");
  expect(listUrl).toContain("reviewer_status=pending");
  expect(listUrl).toContain("limit=200");
  expect(screen.getByTestId("bulk-select-note")).toHaveTextContent("Selected the first 200 of 250");
});

test("confirm dialog shows the count; verify + activate sends ids, tokens and reason; summary lists failures", async () => {
  api.post.mockResolvedValue({
    ok: true, action: "verify_activate", requested: 3, succeeded: 1, failed: 2,
    results: [
      { id: id(1), ok: true, reviewer_status: "verified", is_active: true },
      { id: id(2), ok: false, reviewer_status: "verified", is_active: false, error: "not_activated", blockers: ["no_active_applicability_target"] },
      { id: id(3), ok: false, status_code: 409, error: "Concurrent modification: changed since read. Re-fetch and retry." },
    ],
  });
  render(<PromptReviewQueue perms={PERMS} />);
  fireEvent.click(screen.getByTestId("bulk-select-page"));
  fireEvent.click(screen.getByTestId("bulk-action-verify_activate"));
  const dialog = screen.getByTestId("bulk-dialog");
  expect(within(dialog).getByRole("heading")).toHaveTextContent("Verify + activate 3 prompts?");
  expect(within(dialog).getByTestId("bulk-confirm")).toHaveTextContent("Verify + activate 3");
  fireEvent.click(within(dialog).getByTestId("bulk-confirm"));

  await waitFor(() => expect(screen.getByTestId("bulk-result-summary")).toHaveTextContent("1 of 3 done · 2 not done."));
  const [url, body] = api.post.mock.calls[0];
  expect(url).toBe("/api/admin/content-studio/writing-prompts/bulk-review");
  expect(body.action).toBe("verify_activate");
  expect(body.ids).toEqual([id(1), id(2), id(3)]);
  expect(body.expected_updated_at).toEqual({
    [id(1)]: "2026-12-01T00:00:00Z", [id(2)]: "2026-12-02T00:00:00Z", [id(3)]: "2026-12-03T00:00:00Z",
  });
  expect(body.reason.length).toBeGreaterThanOrEqual(8);
  expect(screen.getByTestId(`bulk-failure-${id(2)}`)).toHaveTextContent("verified, not activated: No active exam applicability target");
  expect(screen.getByTestId(`bulk-failure-${id(3)}`)).toHaveTextContent("Concurrent modification");
  expect(mockCollection.refresh).toHaveBeenCalled();
  fireEvent.click(screen.getByTestId("bulk-done"));
  // Only the two rows that did not go through stay selected.
  expect(screen.getByTestId("bulk-count")).toHaveTextContent("2 selected");
});

test("reject needs a reason before anything is sent", async () => {
  api.post.mockResolvedValue({ requested: 1, succeeded: 1, failed: 0, results: [{ id: id(1), ok: true }] });
  render(<PromptReviewQueue perms={PERMS} />);
  fireEvent.click(screen.getByTestId(`bulk-select-${id(1)}`));
  fireEvent.click(screen.getByTestId("bulk-action-reject"));
  expect(screen.getByTestId("bulk-reason")).toHaveValue("");
  fireEvent.click(screen.getByTestId("bulk-confirm"));
  expect(await screen.findByRole("alert")).toHaveTextContent("Reason must be 8–500 characters.");
  expect(api.post).not.toHaveBeenCalled();
  fireEvent.change(screen.getByTestId("bulk-reason"), { target: { value: "Two answers fit; ambiguous." } });
  fireEvent.click(screen.getByTestId("bulk-confirm"));
  await waitFor(() => expect(api.post).toHaveBeenCalledTimes(1));
  expect(api.post.mock.calls[0][1]).toMatchObject({ action: "reject", ids: [id(1)], reason: "Two answers fit; ambiguous." });
  expect(await screen.findByTestId("bulk-result-summary")).toHaveTextContent("1 of 1 done.");
});

test("a failed call shows the error and keeps the dialog open", async () => {
  api.post.mockRejectedValue(new Error("Missing permission: content_studio.activate"));
  render(<PromptReviewQueue perms={PERMS} />);
  fireEvent.click(screen.getByTestId(`bulk-select-${id(1)}`));
  fireEvent.click(screen.getByTestId("bulk-action-verify"));
  fireEvent.click(screen.getByTestId("bulk-confirm"));
  expect(await screen.findByRole("alert")).toHaveTextContent("Missing permission");
  expect(screen.getByTestId("bulk-dialog")).toBeInTheDocument();
});

test("without activate permission only Verify only and Reject are offered; read-only users get no bulk bar", () => {
  const { unmount } = render(<PromptReviewQueue perms={{ canReview: true, canActivate: false }} />);
  expect(screen.queryByTestId("bulk-action-verify_activate")).toBeNull();
  expect(screen.getByTestId("bulk-action-verify")).toBeInTheDocument();
  expect(screen.getByTestId("bulk-action-reject")).toBeInTheDocument();
  unmount();
  render(<PromptReviewQueue perms={{ canReview: false }} />);
  expect(screen.queryByTestId("bulk-bar")).toBeNull();
  expect(screen.queryByTestId("bulk-select-page")).toBeNull();
});

test("rejected prompts cannot be selected", () => {
  mockCollection = { ...mockCollection, items: [row(1), row(2, { reviewer_status: "rejected" })] };
  render(<PromptReviewQueue perms={PERMS} />);
  expect(screen.getByTestId(`bulk-select-${id(1)}`)).toBeInTheDocument();
  expect(screen.queryByTestId(`bulk-select-${id(2)}`)).toBeNull();
  fireEvent.click(screen.getByTestId("bulk-select-page"));
  expect(screen.getByTestId("bulk-count")).toHaveTextContent("1 selected");
});
