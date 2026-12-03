import React, { useState } from "react";
import PropTypes from "prop-types";
import { InputField } from "../../shared/ui/core";
import { meetsMinPercentage, explainResult } from "./marksMath";

/* Marks calculator (ELIG-1). Same arithmetic as the server (marks.py), pinned
 * by the shared fixture. Rendered only when the current verified cycle has a
 * marks_policy. It does not decide eligibility; it shows the number the
 * engine will use. */
export default function MarksCalculator({ marksPolicy, defaultRequired }) {
  const [gs, setGs] = useState("marks");
  const [f, setF] = useState({ marks_obtained: "", marks_max: "", cgpa: "", cgpa_basis: "10", percentage: "", required: defaultRequired != null ? String(defaultRequired) : "" });
  const set = (k) => (e) => setF((x) => ({ ...x, [k]: e.target.value }));

  const record = gs === "marks"
    ? { grading_system: "marks", marks_obtained: f.marks_obtained || null, marks_max: f.marks_max || null }
    : gs === "cgpa"
      ? { grading_system: "cgpa", cgpa: f.cgpa || null, cgpa_basis: f.cgpa_basis || "10" }
      : { grading_system: "percentage", percentage: f.percentage || null };
  const filled = gs === "marks" ? f.marks_obtained && f.marks_max : gs === "cgpa" ? f.cgpa : f.percentage;
  let res = null;
  if (filled && f.required) {
    try {
      res = meetsMinPercentage(record, f.required, marksPolicy, null);
    } catch {
      res = null;
    }
  }

  return (
    <div className="soft-card rounded-2xl p-5 space-y-3" data-testid="marks-calculator">
      <h3 className="font-heading text-lg font-semibold">Check your percentage</h3>
      <fieldset>
        <legend className="text-sm mb-1">Your result is in</legend>
        <div className="flex flex-wrap gap-4">
          {[["marks", "Marks"], ["cgpa", "CGPA"], ["percentage", "Percentage"]].map(([v, l]) => (
            <label key={v} className="inline-flex items-center gap-2 text-sm">
              <input type="radio" name="calc-grading" value={v} checked={gs === v} onChange={() => setGs(v)} />
              {l}
            </label>
          ))}
        </div>
      </fieldset>
      <div className="grid md:grid-cols-3 gap-3">
        {gs === "marks" && (
          <>
            <InputField label="Marks obtained" inputMode="decimal" value={f.marks_obtained} onChange={set("marks_obtained")} />
            <InputField label="Maximum marks" inputMode="decimal" value={f.marks_max} onChange={set("marks_max")} />
          </>
        )}
        {gs === "cgpa" && (
          <>
            <InputField label="CGPA" inputMode="decimal" value={f.cgpa} onChange={set("cgpa")} />
            <InputField label="Out of" inputMode="decimal" value={f.cgpa_basis} onChange={set("cgpa_basis")} />
          </>
        )}
        {gs === "percentage" && (
          <InputField label="Percentage on marksheet" inputMode="decimal" value={f.percentage} onChange={set("percentage")} />
        )}
        <InputField label="Required %" inputMode="decimal" value={f.required} onChange={set("required")} />
      </div>
      <div aria-live="polite" data-testid="marks-calculator-result" className="text-sm">
        {res ? (
          <p className={res.result === "pass" ? "text-sage-700" : res.result === "fail" ? "text-clay-700" : "text-dusk-700"}>
            {explainResult(res, f.required)}
          </p>
        ) : (
          <p className="text-muted-foreground">Enter your marks and the required percentage.</p>
        )}
      </div>
    </div>
  );
}

MarksCalculator.propTypes = {
  marksPolicy: PropTypes.object.isRequired,
  defaultRequired: PropTypes.oneOfType([PropTypes.number, PropTypes.string]),
};

MarksCalculator.defaultProps = { defaultRequired: null };
