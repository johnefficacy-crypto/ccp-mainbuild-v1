/* ELIG-UI-AUDIT L4: the eligibility page's "what to add" deep links and the
 * D16–D29 rule displays. Every line and warning comes from fixtures shaped like
 * the rules and requirements endpoints; nothing here judges a rule. */
import React from "react";
import { fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import ExamEligibilityRules, { STANDARDS_ADVISORY, ruleSection } from "../ExamEligibilityRules";

const mockGet = jest.fn();
jest.mock("../../../lib/api", () => ({ api: { get: (...a) => mockGet(...a) } }));

const SRC = { document_id: "doc1", document_title: "Notification 2026", page_start: 4, page_end: 4, quote: null, url: null };
const rule = (id, rule_type, plain_text, extra = {}) => ({
  id, rule_type, stream_id: null, clause_ref: `Para ${id}`, value_json: {}, plain_text, source: { ...SRC, page_start: 4 }, ...extra,
});

// One rule per new display, worded as the server words it (schema2.plain_text).
const NEW_RULES = [
  rule("ms", "marital_status", "Unmarried men only, until training is completed"),
  rule("ns", "nationality_set", "Open to citizens of India or subjects of Nepal or subjects of Bhutan"),
  rule("sr", "subject_requirement", "Physics and Mathematics in Class 12"),
  rule("lr", "language_requirement", "Must read, write and speak Marathi"),
  rule("dr", "domicile", "Only Maharashtra-domiciled candidates can apply (domicile certificate required)"),
  rule("dv", "domicile", "Vacancies are allotted by state of domicile: you compete for your own state's vacancies"),
  rule("ps", "pwbd_suitability", "Identified as suitable for persons with benchmark disabilities: OA, OL, LV"),
  rule("al", "application_limit", "Apply for only one of: DEPR, DSIM", { value_json: { max_streams: 2, exclusive_groups: [["depr", "dsim"]] } }),
  rule("qc", "qualification_combination", null, {
    value_text: "A degree and statistics", notes: ["The course for the degree must last at least 4 years", "Each part may come from a different qualification you hold"],
  }),
  rule("ph", "physical_standard", "Height measured at PST: 157.5 cm, chest 81 cm (+5 cm expanded) (men)"),
  rule("md", "medical_standard", "Medical standard at the medical examination: Vision (6/6 in the better eye)"),
];

const RULES = {
  exam_id: "e1", slug: "ssc-cgl", verified_only: true, has_verified_rules: true, basis: "current_notification",
  cycle: { id: "c26", cycle_name: "2026", year: 2026, status: "open" }, stream_unit: "stream", streams: [],
  baseline: [], cycle_rules: NEW_RULES, also_check: [],
};

function requirements(overrides = {}) {
  return {
    exam_id: "e1", slug: "ssc-cgl", exam_name: "SSC CGL", has_verified_rules: true, basis: "current_notification",
    stream: null, stream_unit: "stream", streams: [],
    verdict: { status: "conditional", evaluator_status: "conditional", reasons: [], missing_fields: [], explanations: [], advantages: [] },
    age: null, education: null, attempts: null, posts: null, missing_inputs: [], cases: [], inputs: { category: "general" },
    ...overrides,
  };
}

function mount(req, rules = RULES) {
  mockGet.mockImplementation((url) => {
    if (url.includes("eligibility/requirements")) return Promise.resolve(req);
    if (url.includes("eligibility-rules")) return Promise.resolve(rules);
    return Promise.resolve(null);
  });
  render(<MemoryRouter><ExamEligibilityRules examSlug="ssc-cgl" /></MemoryRouter>);
}

beforeEach(() => mockGet.mockReset());

test("missing_inputs prompts deep-link to the exact profile field", async () => {
  const fields = ["marital_status", "domicile_state", "state_category", "languages", "subjects", "pwd_type",
    "esm_service_details", "nationality_status", "date_of_birth"];
  mount(requirements({ missing_inputs: fields.map((f) => ({ field: f, prompt: `Add ${f}` })) }));
  await screen.findByTestId("elig-missing-inputs");
  for (const f of fields) {
    expect(screen.getByTestId(`elig-missing-link-${f}`)).toHaveAttribute("href", `/app/profile?field=${f}`);
  }
});

test("a field with no profile target still links to the profile", async () => {
  mount(requirements({ missing_inputs: [{ field: "something_new", prompt: "Add it" }] }));
  expect(await screen.findByTestId("elig-missing-link-something_new")).toHaveAttribute("href", "/app/profile");
});

test.each(NEW_RULES.map((r) => [r.rule_type, r]))("%s renders its plain-language line; its clause and page link sit behind Exact wording", async (_t, r) => {
  mount(requirements());
  await screen.findByTestId("elig-verdict");
  const item = screen.getByTestId(`rule-${r.id}`);
  if (r.plain_text) expect(item).toHaveTextContent(`${r.plain_text}.`);
  // ELIG-UI-3 D-D: one source line per block; every rule keeps its own page link.
  const block = item.closest("[data-testid^='elig-section-']:not([data-testid='elig-section-standards'])");
  const id = block.getAttribute("data-testid").replace("elig-section-", "");
  expect(within(block).getByTestId(`elig-source-${id}-open`)).toHaveAttribute("href", "/app/exams/ssc-cgl/notification/doc1?page=4");
  fireEvent.click(within(block).getByTestId(`elig-wording-${id}`));
  const ref = within(block).getByTestId(`rule-ref-${r.id}`);
  expect(ref).toHaveTextContent(r.clause_ref);
  expect(ref.querySelector("a").getAttribute("href")).toBe("/app/exams/ssc-cgl/notification/doc1?page=4");
});

test("rules land in Education, Other conditions or the standards block", () => {
  expect(ruleSection({ rule_type: "subject_requirement" })).toBe("education");
  expect(ruleSection({ rule_type: "qualification_combination" })).toBe("education");
  expect(ruleSection({ rule_type: "age_relaxation_policy" })).toBe("age");
  for (const t of ["marital_status", "nationality_set", "language_requirement", "domicile", "pwbd_suitability", "application_limit", "category_scheme"]) {
    expect(ruleSection({ rule_type: t })).toBe("other");
  }
  expect(ruleSection({ rule_type: "physical_standard" })).toBe("standards");
  expect(ruleSection({ rule_type: "medical_standard" })).toBe("standards");
});

test("course duration and cross-record lines show under the qualification rule", async () => {
  mount(requirements());
  await screen.findByTestId("elig-verdict");
  const notes = screen.getByTestId("rule-notes-qc");
  expect(notes).toHaveTextContent("The course for the degree must last at least 4 years.");
  expect(notes).toHaveTextContent("Each part may come from a different qualification you hold.");
  expect(within(screen.getByTestId("elig-section-education")).getByTestId("rule-qc")).toBeTruthy();
});

test("RBI-style exclusive streams read 'Apply for only one of: DEPR, DSIM'", async () => {
  mount(requirements());
  await screen.findByTestId("elig-verdict");
  expect(within(screen.getByTestId("elig-section-other")).getByTestId("rule-al")).toHaveTextContent("Apply for only one of: DEPR, DSIM.");
});

test("physical standards are advisory, with no warning unless the server sends one", async () => {
  mount(requirements());
  await screen.findByTestId("elig-verdict");
  const block = screen.getByTestId("elig-section-standards");
  expect(within(block).getByTestId("elig-standards-advisory")).toHaveTextContent(STANDARDS_ADVISORY);
  expect(within(block).getByTestId("rule-ph")).toHaveTextContent("Height measured at PST: 157.5 cm");
  expect(screen.queryByTestId("elig-physical-warning")).toBeNull();
});

test("the blocking physical warning renders when the backend returns it", async () => {
  const warning = { rule_type: "physical_standard", blocking: true, clause_ref: "Para ph",
    text: "Below the published physical standard (min_height_cm 157.5, yours 150) (Para ph)." };
  mount(requirements({ verdict: { ...requirements().verdict, warnings: [warning] } }));
  const shown = await screen.findByTestId("elig-physical-warning");
  expect(shown).toHaveTextContent(warning.text);
  expect(shown).toHaveAttribute("role", "alert");
  expect(shown.querySelector("a").getAttribute("href")).toBe("/app/exams/ssc-cgl/notification/doc1?page=4");
});

test("'You compete for <state> vacancies' comes from the server's explanation", async () => {
  mount(requirements({ verdict: { ...requirements().verdict, explanations: ["You compete for Maharashtra vacancies: 12 posts (Para dv)."] } }));
  expect(await screen.findByTestId("elig-verdict-card")).toHaveTextContent("You compete for Maharashtra vacancies: 12 posts");
});

test("no standards block without standards rules or warnings", async () => {
  mount(requirements(), { ...RULES, cycle_rules: NEW_RULES.filter((r) => !["ph", "md"].includes(r.id)) });
  await screen.findByTestId("elig-verdict");
  expect(screen.queryByTestId("elig-section-standards")).toBeNull();
});
