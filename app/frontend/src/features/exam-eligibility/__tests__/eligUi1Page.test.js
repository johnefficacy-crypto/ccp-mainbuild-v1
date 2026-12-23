/* ELIG-UI-1 learner surfaces: the grouped eligibility page (L4), the smart
 * marks check (L3: prefill, custom check, the C2 case table) and the in-app
 * notification viewer (L2). Every value comes from fixtures shaped like the
 * requirements and rules endpoints; nothing here computes an eligibility rule. */
import React from "react";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import ExamEligibilityRules from "../ExamEligibilityRules";
import NotificationViewer, { clampPage } from "../../../pages/NotificationViewer";
import { matchQuote } from "../viewer/quoteMatch";

const mockGet = jest.fn();
jest.mock("../../../lib/api", () => ({ api: { get: (...a) => mockGet(...a) } }));
jest.mock("../viewer/loadPdfjs", () => ({
  __esModule: true,
  default: () => Promise.resolve({ getDocument: () => ({ promise: Promise.resolve({ numPages: 5 }), destroy: () => {} }) }),
}));
jest.mock("../viewer/PdfPageView", () => ({
  __esModule: true,
  default: ({ pageNumber }) => <div data-testid="pdf-page">rendered page {pageNumber}</div>,
}));

const SRC = { document_id: "doc1", document_title: "RBI Grade B 2026", page_start: 3, page_end: 3, quote: "a minimum of 60% marks in Graduation", url: null };

const RULES = {
  exam_id: "e1", slug: "rbi-grade-b", verified_only: true, has_verified_rules: true, basis: "current_notification",
  cycle: { id: "c26", cycle_name: "RBI Grade B 2026", year: 2026, status: "open" },
  stream_unit: "stream",
  streams: [
    { id: "s-gen", stream_key: "dr-general", name: "DR General" },
    { id: "s-depr", stream_key: "dr-depr", name: "DR DEPR" },
  ],
  baseline: [],
  cycle_rules: [
    { id: "w", rule_type: "dob_window", stream_id: null, clause_ref: "Para 4(a)", value_json: { born_on_or_after: "1996-04-02", born_on_or_before: "2005-04-01", age_as_on: "2026-04-01" }, source: { ...SRC, quote: "born not earlier than 02.04.1996" } },
    { id: "sc", rule_type: "age_relaxation", stream_id: null, clause_ref: "Para 4(b)", value_json: { kind: "category", category: "sc", years: 5, requires_reserved_posts: true }, source: SRC },
    { id: "m", rule_type: "min_percentage", stream_id: "s-gen", clause_ref: "Para 5(a)", value_num: 60, source: SRC },
    { id: "rp", rule_type: "reserved_posts", stream_id: "s-depr", value_json: {}, source: SRC },
  ],
  also_check: [{ clause_ref: "Para 9", page: 7, summary: "Candidates must be Indian citizens.", document_id: "doc1" }],
};

const PATH = {
  key: "path-1", level: "graduation", disciplines: [], certifications: [], required_pct: "60.00", unrelaxed_pct: null,
  equivalent_cgpa: null, applies_to: "General", scope: "all", result: "pass", source: { ...SRC, clause_ref: "Para 5(a)", rule_id: "m" },
};

function requirements(overrides = {}) {
  return {
    exam_id: "e1", slug: "rbi-grade-b", exam_name: "RBI Grade B", has_verified_rules: true, basis: "current_notification",
    stream: { stream_key: "dr-general", name: "DR General", selected_by: "default" }, stream_unit: "stream",
    streams: [{ stream_key: "dr-general", name: "DR General", status: "eligible" }, { stream_key: "dr-depr", name: "DR DEPR", status: "not_eligible" }],
    verdict: { status: "eligible", evaluator_status: "eligible", reasons: [], missing_fields: [], explanations: [], advantages: [] },
    age: {
      window: { born_on_or_after: "1996-04-02", born_on_or_before: "2005-04-01", age_as_on: "2026-04-01", upper_age: 30, source: { ...SRC, clause_ref: "Para 4(a)" } },
      born_on_or_before: "2005-04-01", born_on_or_after: "1996-04-02", relaxation_years: 0, ceilings: [],
      applied: [], not_applied: [], to_check: [], if_posts_reserved: null, status: "eligible", reasons: [],
    },
    education: { paths: [PATH], any_path_passes: true, complex: false, explainer: null, not_applied: [], marks_policy: { value: { rounding: "truncate" }, source: null }, qualification_as_on: null, result_awaited: null },
    attempts: { known: true, unlimited: false, limit: 6, applies_to: "General", source: { ...SRC, clause_ref: "Para 6" }, not_applied: [] },
    posts: { reserved: { ur: 40, ews: 9, obc: 24, sc: 14, st: 7, pwbd: 4 }, total: 94, your_category: { category: "general", label: "General", count: 40 }, pwbd_count: null, source: SRC },
    missing_inputs: [],
    cases: [
      { category: "general", label: "General", pwbd: false, age: { born_on_or_after: "1996-04-02" }, education: { paths: [PATH], not_applied: [] }, attempts: { known: true, limit: 6 } },
      { category: "general", label: "General · PwBD", pwbd: true, age: { born_on_or_after: "1986-04-02" }, education: { paths: [{ ...PATH, required_pct: "55.00" }], not_applied: [] }, attempts: { known: true, unlimited: true } },
      { category: "sc", label: "SC", pwbd: false, age: { born_on_or_after: "1991-04-02" }, education: { paths: [{ ...PATH, required_pct: "55.00" }], not_applied: [] }, attempts: { known: true, unlimited: true } },
      { category: "sc", label: "SC · PwBD", pwbd: true, age: { born_on_or_after: "1981-04-02" }, education: { paths: [{ ...PATH, required_pct: "55.00" }], not_applied: [] }, attempts: { known: true, unlimited: true } },
    ],
    inputs: {
      category: "general", pwbd: false, date_of_birth: "1999-01-01",
      education: [{ level: "graduation", degree: "B.Com", grading_system: "marks", marks_obtained: 1300, marks_max: 2000, university_name: "Delhi University", awaited: false }],
    },
    ...overrides,
  };
}

function mount(req) {
  mockGet.mockImplementation((url) => {
    if (url.includes("eligibility/requirements")) return Promise.resolve(typeof req === "function" ? req(url) : req);
    if (url.includes("eligibility-rules")) return Promise.resolve(RULES);
    return Promise.resolve(null);
  });
  render(<MemoryRouter><ExamEligibilityRules examSlug="rbi-grade-b" /></MemoryRouter>);
}

describe("eligibility page (L4)", () => {
  beforeEach(() => mockGet.mockReset());

  test("complete profile: verdict first, then one block per question in order", async () => {
    mount(requirements());
    expect(await screen.findByTestId("elig-verdict")).toHaveTextContent("You are eligible");
    expect(screen.queryByTestId("elig-headline-facts")).toBeNull();
    const order = screen.getAllByTestId(/^elig-section-/).map((n) => n.getAttribute("data-testid"));
    expect(order).toEqual(["elig-section-age", "elig-section-education", "elig-section-attempts", "elig-section-posts", "elig-section-also-check"]);
    expect(screen.getByTestId("elig-section-age")).toHaveTextContent("Born between 2 Apr 1996 and 1 Apr 2005");
    expect(screen.getByTestId("attempts-personal")).toHaveTextContent("6 attempts for General candidates");
    const posts = screen.getByTestId("posts-table");
    expect(within(posts).getByTestId("posts-row-ur")).toHaveAttribute("data-you", "true");
    expect(within(posts).getByTestId("posts-row-ur")).toHaveTextContent("General (UR) · you40");
    expect(within(posts).getByTestId("posts-row-total")).toHaveTextContent("94");
    expect(screen.getByTestId("elig-section-also-check")).toHaveTextContent("Candidates must be Indian citizens.");
  });

  test("Exact wording toggles with aria-expanded and each quote links to the viewer", async () => {
    mount(requirements());
    const age = await screen.findByTestId("elig-section-age");
    expect(within(age).getByTestId("rule-sc")).toHaveTextContent("SC: +5 years, only where posts are reserved");
    expect(within(age).getByTestId("elig-source-age-ref")).toHaveTextContent("Para 4, p. 3");
    expect(within(age).getByTestId("elig-source-age-open")).toHaveAttribute("href", "/app/exams/rbi-grade-b/notification/doc1?page=3");
    const toggle = within(age).getByTestId("elig-wording-age");
    expect(toggle.tagName).toBe("BUTTON");
    expect(toggle).toHaveAttribute("aria-expanded", "false");
    expect(within(age).queryByTestId("rule-quote-w")).toBeNull();
    fireEvent.click(toggle);
    expect(toggle).toHaveAttribute("aria-expanded", "true");
    const quote = within(age).getByTestId("rule-quote-w");
    expect(quote).toHaveTextContent("born not earlier than 02.04.1996");
    const href = within(quote).getByRole("link").getAttribute("href");
    expect(href).toMatch(/^\/app\/exams\/rbi-grade-b\/notification\/doc1\?page=3&q=/);
    // Every "open" link goes to the in-app viewer, never the raw PDF.
    screen.getAllByRole("link", { name: /Open notice|See it in the notification/ }).forEach((a) => {
      expect(a.getAttribute("href")).toMatch(/^\/app\/exams\/rbi-grade-b\/notification\//);
    });
  });

  test("stream switch refetches the requirements for that stream", async () => {
    mount((url) => (url.includes("stream=dr-depr")
      ? requirements({ stream: { stream_key: "dr-depr", name: "DR DEPR", selected_by: "request" }, verdict: { status: "not_eligible", evaluator_status: "not_eligible", reasons: ["Needs a PG degree in Economics."], explanations: [] } })
      : requirements()));
    fireEvent.change(await screen.findByTestId("elig-stream-select"), { target: { value: "dr-depr" } });
    await waitFor(() => expect(screen.getByTestId("elig-verdict")).toHaveTextContent("Not eligible"));
    expect(mockGet).toHaveBeenCalledWith("/api/exam-intelligence/exams/rbi-grade-b/eligibility/requirements?stream=dr-depr");
    expect(screen.getByTestId("elig-verdict-reasons")).toHaveTextContent("Needs a PG degree in Economics.");
  });

  test("requirements failure keeps the published rules and says so", async () => {
    mockGet.mockImplementation((url) => (url.includes("eligibility/requirements") ? Promise.reject(new Error("x")) : Promise.resolve(url.includes("eligibility-rules") ? RULES : null)));
    render(<MemoryRouter><ExamEligibilityRules examSlug="rbi-grade-b" /></MemoryRouter>);
    expect(await screen.findByTestId("age-section-error")).toBeInTheDocument();
    expect(screen.getByTestId("elig-section-age")).toHaveTextContent("Born between");
    expect(screen.queryByTestId("elig-verdict-card")).toBeNull();
  });
});

describe("smart marks check (L3)", () => {
  beforeEach(() => mockGet.mockReset());

  test("prefills the aspirant's own marks and labels an edited requirement as a custom check", async () => {
    mount(requirements());
    expect(await screen.findByTestId("marks-prefilled")).toHaveTextContent("B.Com, Delhi University");
    expect(screen.getByLabelText("Marks obtained")).toHaveValue("1300");
    expect(screen.getByLabelText("Required %")).toHaveValue("60");
    expect(screen.getByTestId("marks-calculator-result")).toHaveTextContent("Your 65.00%");
    expect(screen.queryByTestId("marks-custom-label")).toBeNull();
    fireEvent.change(screen.getByLabelText("Required %"), { target: { value: "70" } });
    expect(screen.getByTestId("marks-custom-label")).toHaveTextContent("this result does not say whether you are eligible");
    fireEvent.click(screen.getByRole("button", { name: "Use the notification's 60%" }));
    expect(screen.queryByTestId("marks-custom-label")).toBeNull();
  });

  test("no category, evaluator eligible: eligible with a relaxations note, no highlighted row, and no assumed case", async () => {
    mount(requirements({
      verdict: { status: "eligible", evaluator_status: "eligible", reasons: [], explanations: [] },
      missing_inputs: [{ field: "category", prompt: "Add your category to see your limit." }],
      inputs: { ...requirements().inputs, category: null },
    }));
    expect(await screen.findByTestId("elig-verdict")).toHaveTextContent("You are eligible");
    expect(screen.getByTestId("elig-category-note")).toHaveTextContent("Your category may add relaxations — add it to see them.");
    expect(screen.queryByTestId("elig-missing-category")).toBeNull();
    expect(screen.queryAllByTestId("elig-you")).toHaveLength(0);
    expect(screen.getByTestId("elig-add-category-age")).toHaveTextContent("Add your category to see your row");
    expect(screen.getByTestId("marks-add-category")).toBeInTheDocument();
    expect(screen.queryByTestId("marks-paths")).toBeNull();
    fireEvent.change(screen.getByTestId("marks-case-select"), { target: { value: "sc:none" } });
    expect(screen.getByTestId("marks-try-label")).toHaveTextContent("Trying another case (SC)");
    expect(screen.getByLabelText("Required %")).toHaveValue("55");
  });
});

describe("posts table under a state category scheme (ELIG-FIX-5)", () => {
  beforeEach(() => mockGet.mockReset());
  const ROWS = [["general", "General", 87], ["sc", "SC", 15], ["st", "ST", 32], ["sebc", "SEBC", 57], ["ews", "EWS", 21]];
  const statePosts = (mine, addField = null) => ({
    reserved: { general: 87, sc: 15, st: 32, sebc: 57, ews: 21, pwbd: 8 }, total: 212, pwbd_count: null, source: SRC,
    rows: ROWS.map(([key, label, count]) => ({ key, label, count, yours: key === mine })),
    your_category: mine ? { category: mine, label: mine, count: 57 } : null, add_field: addField,
  });

  test("shows the published categories and marks the aspirant's own row", async () => {
    mount(requirements({ posts: statePosts("sebc") }));
    const posts = await screen.findByTestId("posts-table");
    expect(within(posts).getByTestId("posts-general")).toHaveTextContent("87");
    expect(within(posts).getByTestId("posts-row-sebc")).toHaveTextContent("SEBC · you57");
    expect(within(posts).getByTestId("posts-row-total")).toHaveTextContent("212");
    expect(within(posts).queryByTestId("posts-row-obc")).toBeNull();
    expect(screen.queryByTestId("elig-add-category-posts")).toBeNull();
  });

  test.each([
    ["domicile_state", "Add your state of domicile to see your row"],
    ["state_category", "Add your state reservation category to see your row"],
  ])("asks for %s when that is what is missing", async (field, text) => {
    mount(requirements({ posts: statePosts(null, field) }));
    const line = await screen.findByTestId("elig-add-category-posts");
    expect(line).toHaveTextContent(text);
    expect(within(line).getByRole("link")).toHaveAttribute("href", expect.stringContaining(`field=${field}`));
  });
});

describe("verdict wording", () => {
  beforeEach(() => mockGet.mockReset());

  test("a conditional verdict keeps the conditional wording and lists what to add", async () => {
    mount(requirements({
      verdict: { status: "conditional", evaluator_status: "conditional", reasons: [], explanations: [] },
      missing_inputs: [{ field: "category", prompt: "Add your category to see your limit." }, { field: "university_conversion_certificate", prompt: "Get your university's CGPA conversion certificate." }],
      inputs: { ...requirements().inputs, category: null },
    }));
    expect(await screen.findByTestId("elig-verdict")).toHaveTextContent("Eligible if one thing checks out");
    expect(screen.queryByTestId("elig-category-note")).toBeNull();
    expect(screen.getByTestId("elig-missing-category")).toHaveTextContent("Add your category to see your limit.");
    expect(screen.getByTestId("elig-missing-university_conversion_certificate")).toBeInTheDocument();
  });
});

describe("qualification not checked (ELIG-FIX-2)", () => {
  beforeEach(() => mockGet.mockReset());

  test("a stream with no qualification rule reads as can't tell yet, with the reason", async () => {
    const reason = "This post's qualification isn't checked by Career Copilot yet — see the notification.";
    mount(requirements({
      stream: { stream_key: "dr-depr", name: "DR DEPR", selected_by: "request" },
      verdict: { status: "unknown", evaluator_status: "unknown", reasons: [reason], explanations: [] },
      education: { ...requirements().education, paths: [], qualification_checked: false },
    }));
    expect(await screen.findByTestId("elig-verdict")).toHaveTextContent("Can't tell yet");
    expect(screen.getByTestId("elig-verdict-reasons")).toHaveTextContent(reason);
    expect(screen.getByTestId("education-not-checked")).toHaveTextContent(reason);
  });
});

describe("notification viewer (L2)", () => {
  beforeEach(() => mockGet.mockReset());

  function open(path) {
    render(
      <MemoryRouter initialEntries={[path]}>
        <Routes><Route path="/app/exams/:slug/notification/:documentId" element={<NotificationViewer />} /></Routes>
      </MemoryRouter>,
    );
  }

  test("opens at the requested page with title, page count, quote and the original link", async () => {
    mockGet.mockResolvedValue({ document_id: "doc1", title: "RBI Grade B 2026 notification", page_count: 5, url: "https://signed.example/x", expires_in: 600, original_url: "https://rbi.org.in/n.pdf" });
    open("/app/exams/rbi-grade-b/notification/doc1?page=3&q=a%20minimum%20of%2060%25");
    expect(await screen.findByTestId("viewer-page-label")).toHaveTextContent("Page 3 of 5");
    expect(mockGet).toHaveBeenCalledWith("/api/exam-intelligence/eligibility-documents/doc1/url");
    expect(screen.getByTestId("pdf-page")).toHaveTextContent("rendered page 3");
    expect(screen.getByRole("heading", { name: "RBI Grade B 2026 notification" })).toBeInTheDocument();
    expect(screen.getByTestId("viewer-open-original")).toHaveAttribute("href", "https://rbi.org.in/n.pdf");
    expect(screen.getByTestId("viewer-quote")).toHaveTextContent("a minimum of 60%");
    fireEvent.click(screen.getByRole("button", { name: "Next page" }));
    expect(screen.getByTestId("viewer-page-label")).toHaveTextContent("Page 4 of 5");
  });

  test("a document not linked to a verified rule shows the missing state", async () => {
    mockGet.mockRejectedValue(Object.assign(new Error("nf"), { status: 404 }));
    open("/app/exams/rbi-grade-b/notification/doc9?page=2");
    expect(await screen.findByTestId("viewer-missing")).toBeInTheDocument();
  });

  test("clampPage and matchQuote", () => {
    expect(clampPage("9", 5)).toBe(5);
    expect(clampPage("0", 5)).toBe(1);
    expect(clampPage("x", null)).toBe(1);
    const items = [{ str: "Ex -servicemen (including" }, { str: " Emergency Commissioned" }, { str: "Officers)" }];
    expect(matchQuote(items, "Ex-servicemen (including Emergency")).toEqual([0, 1]);
    expect(matchQuote(items, "not here")).toEqual([]);
  });
});
