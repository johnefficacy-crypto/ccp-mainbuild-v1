/* ELIG-3 L4 — eligibility pack review screen: list, per-rule evidence, verify
 * with the mode in use, per-rule reject, single-operator banner. */
import React from "react";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import EligibilityPacks from "../../../../pages/admin/EligibilityPacks";
import EligibilityPackDetail from "../../../../pages/admin/EligibilityPackDetail";
import { ruleSummary } from "../../../exam-eligibility/ruleText";
import { SINGLE_OPERATOR_BANNER, evidenceSegments, minReasonLength, pagesLabel } from "../packText";

const mockGet = jest.fn();
const mockPost = jest.fn();
jest.mock("../../../../lib/api", () => ({
  api: { get: (...a) => mockGet(...a), post: (...a) => mockPost(...a) },
}));
// env.js throws at module load without REACT_APP_BACKEND_URL.
jest.mock("../../../../shared/config/env", () => ({
  __esModule: true,
  BACKEND_URL: "http://localhost:8000",
  ENABLE_DEMO_DATA: false,
  API_TIMEOUT_MS: 15000,
}));
const mockToast = { success: jest.fn(), error: jest.fn() };
jest.mock("../../../../shared/ui/core", () => ({
  ...jest.requireActual("../../../../shared/ui/core"),
  useToast: () => mockToast,
}));

const PAGE_1 = "A candidate must have been born\n   not earlier than 2nd April 1996 and not later than 1st April 2005.";
const PAGE_3 = "Grade ‘B’ (DR) – DSIM         4    1     4    1    0     10";

function detail(over = {}) {
  return {
    import_id: "imp-1", status: "committed", single_operator_enabled: false,
    exam: { name: "RBI Grade B" }, cycle: { cycle_name: "RBI Grade B 2026" },
    source: { title: "RBI Grade B 2026 notification" }, authoring: { authored_by: "agent" },
    report: { reviews: [] },
    rules: [
      {
        key: "dob-window", layer: "cycle", stream_key: null, scope: "all", rule_type: "dob_window",
        value_num: null, value_text: null, is_knockout: true,
        value_json: { born_on_or_after: "1996-04-02", born_on_or_before: "2005-04-01", age_as_on: "2026-04-01" },
        page_start: 1, page_end: 1, clause_ref: "3(I)",
        evidence_quote: "born not earlier than 2nd April 1996 and not later than 1st April 2005",
        explainer: "You must be born between 2 April 1996 and 1 April 2005.",
        worked_example: "Born 15 August 1998: inside the window.",
        rule_id: "r-1", reviewer_status: "draft",
      },
      {
        key: "posts-dsim", layer: "cycle", stream_key: "dsim", scope: "all", rule_type: "reserved_posts",
        value_num: null, value_text: null, is_knockout: true,
        value_json: { ur: 4, ews: 1, obc: 4, sc: 1, st: 0, pwbd: 0 },
        page_start: 3, page_end: 3, clause_ref: "4", evidence_quote: "Grade 'B' (DR) - DSIM 4 1 4 1 0 10",
        explainer: "DSIM posts.", worked_example: null, rule_id: "r-2", reviewer_status: "draft",
      },
    ],
    not_modelled: [{ clause_ref: "Note-I", page: 2, summary: "Cumulative relaxations.", reason: "No PwBD rule to combine with." }],
    pages: { 1: PAGE_1, 3: PAGE_3 },
    ...over,
  };
}

function renderDetail() {
  return render(
    <MemoryRouter initialEntries={["/admin/eligibility/packs/imp-1"]}>
      <Routes>
        <Route path="/admin/eligibility/packs/:id" element={<EligibilityPackDetail />} />
      </Routes>
    </MemoryRouter>,
  );
}

beforeEach(() => {
  mockGet.mockReset();
  mockPost.mockReset();
});

describe("packText", () => {
  test("marks the quote across whitespace, case, dashes and quote marks", () => {
    const parts = evidenceSegments(PAGE_3, "grade 'b' (dr) - dsim 4 1 4 1 0 10");
    expect(parts.filter((p) => p.hit)).toHaveLength(1);
    expect(parts.find((p) => p.hit).text).toBe(PAGE_3);
    expect(evidenceSegments(PAGE_1, "born not earlier than 2nd April 1996").find((p) => p.hit).text)
      .toBe("born\n   not earlier than 2nd April 1996");
  });

  test("marks nothing when the quote is not on the page", () => {
    expect(evidenceSegments(PAGE_1, "six attempts only")).toEqual([{ text: PAGE_1, hit: false }]);
    expect(evidenceSegments("", "anything at all")).toEqual([{ text: "", hit: false }]);
    expect(evidenceSegments("a (b) [c]", "(b) [c]").find((p) => p.hit).text).toBe("(b) [c]");
  });

  test("labels", () => {
    expect(pagesLabel(3, 3)).toBe("p. 3");
    expect(pagesLabel(3, 4)).toBe("pp. 3–4");
    expect(minReasonLength("single_operator")).toBe(20);
    expect(minReasonLength("two_person")).toBe(8);
  });
});

describe("attempts_max text", () => {
  test("unlimited reads as no limit; a number reads as a cap", () => {
    expect(ruleSummary({ rule_type: "attempts_max", value_num: null, value_text: "Unlimited" }))
      .toBe("No limit on the number of attempts.");
    expect(ruleSummary({ rule_type: "attempts_max", value_num: 6, value_text: null })).toBe("At most 6 attempts.");
  });
});

describe("pack list", () => {
  test("lists imports with their status and links to the review page", async () => {
    mockGet.mockResolvedValue({ items: [
      { import_id: "imp-1", status: "ready", exam_name: "RBI Grade B", cycle_name: "RBI Grade B 2026", rule_count: 10 },
      { import_id: "imp-0", status: "failed", exam_name: "SEBI Grade A", cycle_name: "SEBI 2025", rule_count: 7 },
    ] });
    render(<MemoryRouter><EligibilityPacks /></MemoryRouter>);
    const row = await screen.findByTestId("pack-row-imp-1");
    expect(mockGet).toHaveBeenCalledWith("/api/admin/exam-eligibility/packs");
    expect(row).toHaveAttribute("href", "/admin/eligibility/packs/imp-1");
    expect(within(row).getByText("Ready to commit")).toBeInTheDocument();
    expect(within(screen.getByTestId("pack-row-imp-0")).getByText("Failed")).toBeInTheDocument();
  });

  test("empty state", async () => {
    mockGet.mockResolvedValue({ items: [] });
    render(<MemoryRouter><EligibilityPacks /></MemoryRouter>);
    expect(await screen.findByText("No packs yet")).toBeInTheDocument();
  });
});

describe("pack review", () => {
  test("shows each rule with its value, explainer and the cited page with the quote highlighted", async () => {
    mockGet.mockResolvedValue(detail());
    renderDetail();
    const rule = await screen.findByTestId("pack-rule-dob-window");
    expect(mockGet).toHaveBeenCalledWith("/api/admin/exam-eligibility/packs/imp-1");
    expect(within(rule).getByText("This cycle")).toBeInTheDocument();
    expect(within(rule).getByText("All streams")).toBeInTheDocument();
    expect(within(rule).getByText("Scope: all")).toBeInTheDocument();
    expect(within(rule).getByTestId("pack-rule-value")).toHaveTextContent(
      "Born between 2 Apr 1996 and 1 Apr 2005 (both inclusive); age counted as on 1 Apr 2026.");
    expect(within(rule).getByText("Born 15 August 1998: inside the window.")).toBeInTheDocument();
    expect(within(within(rule).getByTestId("pack-page-1")).getByTestId("evidence-hit"))
      .toHaveTextContent("not earlier than 2nd April 1996 and not later than 1st April 2005");
    expect(within(screen.getByTestId("pack-rule-posts-dsim")).getByText("dsim")).toBeInTheDocument();
    const left = screen.getByTestId("pack-not-modelled");
    expect(within(left).getByText("Clause Note-I, p. 2")).toBeInTheDocument();
    expect(within(left).getByText("Why it is left out: No PwBD rule to combine with.")).toBeInTheDocument();
    expect(screen.queryByTestId("pack-single-operator-banner")).not.toBeInTheDocument();
  });

  test("two-person mode: the button names the mode and posts it", async () => {
    mockGet.mockResolvedValue(detail());
    mockPost.mockResolvedValue({ review: { ok: true, steps: [] } });
    renderDetail();
    const button = await screen.findByTestId("pack-verify");
    expect(button).toHaveTextContent("Verify pack (two-person review)");
    expect(button).toBeDisabled();
    fireEvent.change(screen.getByLabelText(/What did you check/), { target: { value: "Checked all" } });
    fireEvent.click(button);
    await waitFor(() => expect(mockPost).toHaveBeenCalledWith(
      "/api/admin/exam-eligibility/packs/imp-1/review",
      { status: "verified", reason: "Checked all", mode: "two_person" }));
    await waitFor(() => expect(mockGet).toHaveBeenCalledTimes(2));
  });

  test("single-operator mode: banner, mode on the button, twenty-character reason", async () => {
    mockGet.mockResolvedValue(detail({ single_operator_enabled: true }));
    mockPost.mockResolvedValue({ review: { ok: true, steps: [] } });
    renderDetail();
    expect(await screen.findByTestId("pack-single-operator-banner")).toHaveTextContent(SINGLE_OPERATOR_BANNER);
    expect(SINGLE_OPERATOR_BANNER).toBe(
      "Verified by one operator; evidence quotes machine-checked on the cited pages.");
    const button = screen.getByTestId("pack-verify");
    expect(button).toHaveTextContent("Verify pack (single operator review)");
    fireEvent.change(screen.getByLabelText(/What did you check/), { target: { value: "Checked all" } });
    expect(button).toBeDisabled();
    fireEvent.change(screen.getByLabelText(/What did you check/),
      { target: { value: "Checked every rule against its page." } });
    fireEvent.click(button);
    await waitFor(() => expect(mockPost).toHaveBeenCalledWith(
      "/api/admin/exam-eligibility/packs/imp-1/review",
      { status: "verified", reason: "Checked every rule against its page.", mode: "single_operator" }));
  });

  test("a stopped verification names the step and says earlier steps stay verified", async () => {
    mockGet.mockResolvedValue(detail({ report: { reviews: [{
      ok: false, mode: "two_person",
      steps: [{ step: "syllabus_document", ok: true }, { step: "cycle", ok: false, error: "reviewer_is_creator" }],
    }] } }));
    renderDetail();
    expect(await screen.findByTestId("pack-review-stopped")).toHaveTextContent(
      "cycle: reviewer_is_creator Earlier steps stay verified.");
  });

  test("reject asks for a reason and posts it for that rule", async () => {
    mockGet.mockResolvedValue(detail());
    mockPost.mockResolvedValue({ ok: true });
    renderDetail();
    fireEvent.click(await screen.findByTestId("pack-rule-reject-posts-dsim"));
    const rule = screen.getByTestId("pack-rule-posts-dsim");
    const submit = within(rule).getByRole("button", { name: "Reject rule" });
    expect(submit).toBeDisabled();
    fireEvent.change(within(rule).getByLabelText(/Why is this rule wrong/), { target: { value: "ST count is wrong." } });
    fireEvent.click(submit);
    await waitFor(() => expect(mockPost).toHaveBeenCalledWith(
      "/api/admin/exam-eligibility/packs/imp-1/rules/r-2/reject", { reason: "ST count is wrong." }));
  });

  test("an import that is not committed has no verify or reject, and lists failed quotes", async () => {
    mockGet.mockResolvedValue(detail({
      status: "failed",
      rules: detail().rules.map((r) => ({ ...r, rule_id: null, reviewer_status: null })),
      report: { evidence: { ok: false, failures: [{ key: "posts-dsim", page_start: 3, page_end: 3, reason: "quote_not_found" }] } },
    }));
    renderDetail();
    expect(await screen.findByTestId("pack-evidence-failures")).toHaveTextContent("posts-dsim — page 3");
    expect(screen.getByTestId("pack-status")).toHaveTextContent("Failed");
    expect(screen.queryByTestId("pack-verify-form")).not.toBeInTheDocument();
    expect(screen.queryByTestId("pack-rule-reject-posts-dsim")).not.toBeInTheDocument();
  });
});
