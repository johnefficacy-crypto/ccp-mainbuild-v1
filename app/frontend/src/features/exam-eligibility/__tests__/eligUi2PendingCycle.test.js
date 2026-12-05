/* ELIG-UI-2: a newer notification is out and its rules are not checked yet.
 * Banner (B3), "Likely" verdict wording (B4) and no change without one (B5).
 * Every value comes from fixtures shaped like the endpoints. */
import React from "react";
import { render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import ExamEligibilityRules from "../ExamEligibilityRules";

const mockGet = jest.fn();
jest.mock("../../../lib/api", () => ({ api: { get: (...a) => mockGet(...a) } }));

const PENDING = { cycle_name: "RBI Grade B 2027", notification_date: "2027-05-02", source_url: "https://opportunities.rbi.org.in/2027.pdf" };
const SRC = { document_id: "doc1", document_title: "RBI Grade B 2026", page_start: 3, page_end: 3, quote: null, url: null };

function rules(extra = {}) {
  return {
    exam_id: "e1", slug: "rbi-grade-b", verified_only: true, has_verified_rules: true, basis: "current_notification",
    cycle: { id: "c26", cycle_name: "RBI Grade B 2026", year: 2026, status: "open" },
    stream_unit: "stream",
    streams: [{ id: "s-gen", stream_key: "dr-general", name: "DR General" }, { id: "s-depr", stream_key: "dr-depr", name: "DR DEPR" }],
    baseline: [],
    cycle_rules: [{ id: "w", rule_type: "dob_window", stream_id: null, value_json: { born_on_or_after: "1996-04-02", born_on_or_before: "2005-04-01", age_as_on: "2026-04-01" }, source: SRC }],
    also_check: [], pending_cycle: null, ...extra,
  };
}

function requirements(status, extra = {}) {
  return {
    exam_id: "e1", slug: "rbi-grade-b", exam_name: "RBI Grade B", has_verified_rules: true, basis: "current_notification",
    stream: { stream_key: "dr-general", name: "DR General", selected_by: "default" }, stream_unit: "stream",
    streams: [{ stream_key: "dr-general", name: "DR General", status }, { stream_key: "dr-depr", name: "DR DEPR", status: "not_eligible" }],
    verdict: { status, evaluator_status: status, reasons: [], missing_fields: [], explanations: [], advantages: [] },
    age: { window: { born_on_or_after: "1996-04-02", born_on_or_before: "2005-04-01", age_as_on: "2026-04-01", source: SRC },
      born_on_or_after: "1996-04-02", born_on_or_before: "2005-04-01", relaxation_years: 0, applied: [], not_applied: [], to_check: [] },
    education: null, attempts: null, posts: null, missing_inputs: [], cases: [],
    inputs: { category: "general", pwbd: false, date_of_birth: "1999-01-01", education: [] },
    pending_cycle: null, ...extra,
  };
}

function mount(rulesBody, reqBody) {
  mockGet.mockImplementation((url) => {
    if (url.includes("eligibility/requirements")) return Promise.resolve(reqBody);
    if (url.includes("eligibility-rules")) return Promise.resolve(rulesBody);
    return Promise.resolve(null);
  });
  render(<MemoryRouter><ExamEligibilityRules examSlug="rbi-grade-b" /></MemoryRouter>);
}

beforeEach(() => mockGet.mockReset());

test("banner names both notifications, the date, and links to the new one", async () => {
  mount(rules({ pending_cycle: PENDING }), requirements("eligible", { pending_cycle: PENDING }));
  const banner = await screen.findByTestId("elig-pending-cycle");
  expect(screen.getByTestId("elig-pending-cycle-text").textContent).toBe(
    "RBI Grade B 2027 notification is out (2 May 2027). We're checking it — until then, this answer is based on the RBI Grade B 2026 notification.",
  );
  const link = within(banner).getByTestId("elig-pending-cycle-link");
  expect(link).toHaveTextContent("Open the new notification");
  expect(link.getAttribute("href")).toBe(PENDING.source_url);
  expect(link.getAttribute("target")).toBe("_blank");
  expect(link.getAttribute("rel")).toContain("noopener");
  // The banner sits above the verdict.
  const verdict = await screen.findByTestId("elig-verdict-card");
  expect(banner.compareDocumentPosition(verdict) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
});

test("verdict reads Likely eligible, and dates keep the governing notification label", async () => {
  mount(rules({ pending_cycle: PENDING }), requirements("eligible", { pending_cycle: PENDING }));
  expect(await screen.findByTestId("elig-verdict")).toHaveTextContent(/^Likely eligible$/);
  expect(screen.getByTestId("age-based-on")).toHaveTextContent("Based on the RBI Grade B 2026 notification.");
  const options = Array.from(screen.getByTestId("elig-stream-select").options).map((o) => o.textContent);
  expect(options).toEqual(["DR General — Likely eligible", "DR DEPR — Likely not eligible"]);
});

test("not eligible reads Likely not eligible", async () => {
  mount(rules({ pending_cycle: PENDING }), requirements("not_eligible", { pending_cycle: PENDING }));
  expect(await screen.findByTestId("elig-verdict")).toHaveTextContent(/^Likely not eligible$/);
});

test("banner without an official URL has no link", async () => {
  const p = { ...PENDING, source_url: null };
  mount(rules({ pending_cycle: p }), requirements("eligible", { pending_cycle: p }));
  await screen.findByTestId("elig-pending-cycle");
  expect(screen.queryByTestId("elig-pending-cycle-link")).toBeNull();
});

test("nothing changes without a pending cycle", async () => {
  mount(rules(), requirements("eligible"));
  expect(await screen.findByTestId("elig-verdict")).toHaveTextContent(/^You are eligible$/);
  expect(screen.queryByTestId("elig-pending-cycle")).toBeNull();
  expect(screen.queryByTestId("age-based-on")).toBeNull();
  const options = Array.from(screen.getByTestId("elig-stream-select").options).map((o) => o.textContent);
  expect(options).toEqual(["DR General — Eligible", "DR DEPR — Not eligible"]);
});
