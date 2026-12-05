/* ELIG-2 L5 learner surfaces: latest-notification wording ("Likely …"), the
 * basis line, eligible-until / eligible-from dates and changed-rule tags. */
import React from "react";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import ExamStreamBreakdown, { basisLine, eligibleCountLabel, verdictLabel } from "../ExamStreamBreakdown";
import ExamEligibilityRules, { BEING_VERIFIED } from "../ExamEligibilityRules";

const mockGet = jest.fn();
jest.mock("../../../lib/api", () => ({ api: { get: (...a) => mockGet(...a) } }));

const BASIS_CYCLE = { id: "c26", cycle_name: "RBI Grade B 2026", year: 2026, notification_date: "2026-04-29" };
const LINE = "Based on the RBI Grade B 2026 notification (latest). The next notification may change posts, reservation or criteria.";

function stream(key, status, extra = {}) {
  return {
    stream_id: key, stream_key: key, name: key.toUpperCase(), status, reasons: [], missing_fields: [],
    explanations: [], advantages: [], basis: "latest_notification", basis_cycle: BASIS_CYCLE, ...extra,
  };
}

function band(basis, streams) {
  return {
    status: "eligible",
    cycles: [{
      cycle_id: "c26", cycle_name: "RBI Grade B 2026", cycle_status: basis === "latest_notification" ? "completed" : "open",
      basis, notification_date: "2026-04-29", status: "eligible", streams,
    }],
  };
}

describe("latest-notification wording", () => {
  test("labels", () => {
    expect(verdictLabel("eligible", "latest_notification")).toBe("Likely eligible");
    expect(verdictLabel("not_eligible", "latest_notification")).toBe("Likely not eligible");
    expect(verdictLabel("conditional", "latest_notification")).toBe("Needs a check");
    expect(verdictLabel("unknown", "latest_notification")).toBe("Can't tell yet");
    expect(verdictLabel("eligible", "current_notification")).toBe("Eligible");
    expect(verdictLabel("conditional", null)).toBe("Conditional");
    expect(basisLine("RBI Grade B 2026")).toBe(LINE);
    expect(eligibleCountLabel(2, 3, "stream", "latest_notification")).toBe("Likely eligible for 2 of 3 streams");
    expect(eligibleCountLabel(2, 3, "stream", "current_notification")).toBe("Eligible for 2 of 3 streams");
  });

  test("a fallback cycle reads as likelihoods with one basis line", () => {
    render(
      <ExamStreamBreakdown
        eligibleStreamCount={1}
        totalStreamCount={4}
        cycle={band("latest_notification", [
          stream("general", "eligible", { eligible_until: "2029-03-14" }),
          stream("dsim", "conditional", { reasons: ["Depends on the next notification's reserved posts. In RBI Grade B 2026, DSIM had 0 ST posts."] }),
          stream("depr", "not_eligible", { reasons: ["Age: you must be born on or before 01 Apr 2005."], eligible_from: "2027-01-10" }),
          stream("it", "unknown"),
        ])}
      />,
    );
    expect(screen.getByTestId("eligible-count-label")).toHaveTextContent("Likely eligible for 1 of 4 streams");
    expect(screen.getAllByTestId("basis-line")).toHaveLength(1);
    expect(screen.getByTestId("basis-line")).toHaveTextContent(LINE);
    const entry = screen.getByTestId("cycle-entry-c26");
    expect(entry).toHaveTextContent("Likely eligible");
    expect(screen.getByTestId("stream-group-conditional")).toHaveTextContent("Needs a check");
    expect(screen.getByTestId("stream-group-not_eligible")).toHaveTextContent("Likely not eligible");
    expect(screen.getByTestId("stream-group-unknown")).toHaveTextContent("Can't tell yet");
    expect(screen.getByText("Streams · latest notification")).toBeInTheDocument();
    expect(screen.getByText(/DSIM had 0 ST posts/)).toBeInTheDocument();
    expect(screen.getByTestId("why-general-eligible-until")).toHaveTextContent(
      "Within the age limit for age cut-off dates up to 14 Mar 2029.",
    );
    expect(screen.getByTestId("why-depr-eligible-from")).toHaveTextContent(
      "Minimum age is met for age cut-off dates from 10 Jan 2027.",
    );
    expect(entry).not.toHaveTextContent(/^Eligible$/);
  });

  test("a current notification keeps its wording and shows no basis line", () => {
    render(
      <ExamStreamBreakdown
        eligibleStreamCount={1}
        totalStreamCount={1}
        cycle={band("current_notification", [
          stream("general", "eligible", { basis: "current_notification", eligible_until: "2029-03-14" }),
        ])}
      />,
    );
    expect(screen.getByTestId("eligible-count-label")).toHaveTextContent("Eligible for 1 of 1 stream");
    expect(screen.queryByTestId("basis-line")).toBeNull();
    expect(screen.getByText("Streams · current cycle")).toBeInTheDocument();
    expect(screen.queryByText(/Likely/)).toBeNull();
    expect(screen.getByTestId("why-general-eligible-until")).toHaveTextContent("14 Mar 2029");
  });

  test("stream-less exam under the fallback", () => {
    render(
      <ExamStreamBreakdown
        streams={[]}
        cycleEvaluation={{
          status: "eligible", reasons: [], missing_fields: [], explanations: [], advantages: [],
          basis: "latest_notification", basis_cycle: BASIS_CYCLE, eligible_until: "2032-03-14", eligible_from: null,
        }}
      />,
    );
    const el = screen.getByTestId("cycle-evaluation");
    expect(el).toHaveTextContent("Latest notification");
    expect(el).toHaveTextContent("Likely eligible");
    expect(screen.getByTestId("basis-line")).toHaveTextContent(LINE);
    expect(screen.getByTestId("cycle-evaluation-why-eligible-until")).toHaveTextContent("14 Mar 2032");
  });
});

describe("ExamEligibilityRules (ELIG-2)", () => {
  const RULES = {
    exam_id: "e1", slug: "rbi-grade-b", verified_only: true, has_verified_rules: true,
    basis: "latest_notification", basis_cycle: BASIS_CYCLE,
    previous_cycle: { id: "c25", cycle_name: "RBI Grade B 2025", year: 2025, notification_date: "2025-09-10" },
    cycle: { id: "c26", cycle_name: "RBI Grade B 2026", year: 2026, status: "completed", source_url: null },
    stream_unit: "stream", streams: [], baseline: [], marks_policy: null, removed_since_previous: [],
    cycle_rules: [
      {
        id: "w", rule_type: "dob_window", stream_id: null, is_knockout: true, source: null,
        value_json: { born_on_or_after: "1996-04-02", born_on_or_before: "2005-04-01", age_as_on: "2026-04-01" },
        changed_since_previous: true,
        previous_value: { value_num: null, value_text: null, value_json: { born_on_or_after: "1995-09-02", born_on_or_before: "2004-09-01", age_as_on: "2025-09-01" } },
      },
      {
        id: "sc", rule_type: "age_relaxation", stream_id: null, is_knockout: true, source: null,
        value_json: { kind: "category", category: "sc", years: 5, requires_reserved_posts: true },
        changed_since_previous: true, previous_value: null,
      },
      {
        id: "st", rule_type: "age_relaxation", stream_id: null, is_knockout: true, source: null,
        value_json: { kind: "category", category: "st", years: 5, requires_reserved_posts: true },
        changed_since_previous: false,
      },
    ],
  };

  beforeEach(() => mockGet.mockReset());

  test("changed rules carry a tag and the previous value; unchanged ones do not", async () => {
    mockGet.mockImplementation((url) => Promise.resolve(url.includes("eligibility-rules") ? RULES : null));
    render(<MemoryRouter><ExamEligibilityRules examSlug="rbi-grade-b" /></MemoryRouter>);
    await waitFor(() => expect(screen.getByTestId("exam-eligibility-rules")).toBeInTheDocument());
    expect(screen.getByTestId("rules-basis-line")).toHaveTextContent(LINE);
    expect(screen.getByTestId("rule-changed-w")).toHaveTextContent("Changed in RBI Grade B 2026");
    expect(screen.getByTestId("rule-previous-w")).toHaveTextContent(
      "Previously: Born between 2 Sep 1995 and 1 Sep 2004 (both inclusive); age counted as on 1 Sep 2025.",
    );
    expect(screen.getByTestId("rule-previous-sc")).toHaveTextContent("Not in the previous notification.");
    expect(screen.queryByTestId("rule-changed-st")).toBeNull();
    expect(screen.queryByTestId("rule-previous-st")).toBeNull();
  });

  test("no previous cycle (null flags) shows no tag; current basis shows no basis line", async () => {
    const rules = {
      ...RULES, basis: "current_notification", previous_cycle: null,
      cycle_rules: RULES.cycle_rules.map((r) => ({ ...r, changed_since_previous: null, previous_value: undefined })),
    };
    mockGet.mockImplementation((url) => Promise.resolve(url.includes("eligibility-rules") ? rules : null));
    render(<MemoryRouter><ExamEligibilityRules examSlug="rbi-grade-b" /></MemoryRouter>);
    await waitFor(() => expect(screen.getByTestId("exam-eligibility-rules")).toBeInTheDocument());
    expect(screen.queryByTestId("rules-basis-line")).toBeNull();
    expect(screen.queryByText(/Changed in/)).toBeNull();
  });

  test("no governing cycle at all is still the being-verified state", async () => {
    mockGet.mockImplementation((url) => Promise.resolve(
      url.includes("eligibility-rules") ? { has_verified_rules: false, basis: null, basis_cycle: null, cycle: null } : null,
    ));
    render(<MemoryRouter><ExamEligibilityRules examSlug="rbi-grade-b" /></MemoryRouter>);
    await waitFor(() => expect(screen.getByTestId("eligibility-being-verified")).toHaveTextContent(BEING_VERIFIED));
  });
});
