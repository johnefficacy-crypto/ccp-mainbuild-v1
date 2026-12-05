import React, { useEffect, useMemo, useState } from "react";
import PropTypes from "prop-types";
import { Link } from "react-router-dom";
import { InputField, SelectField } from "../../shared/ui/core";
import { meetsMinPercentage, explainResult } from "./marksMath";
import SourceLink from "./SourceLink";
import { pathTitle } from "./requirementsText";

/* Smart marks check (ELIG-UI-1 L3).
 *
 * The required percentage and the qualification paths come from the
 * requirements endpoint for this aspirant and stream; this component never
 * works one out. It only does the percentage arithmetic of marksMath.js, which
 * is pinned to the server's marks.py by a shared fixture.
 *
 *   - no category on file  → nothing is assumed: pick a case to try (C2);
 *   - CGPA                 → the university's verified formula when the profile
 *                            record carries one, else the notification's own
 *                            CGPA points, else the conversion certificate (C5);
 *   - edited required %    → "Custom check", with no eligibility claim (C7).
 */
const OWN = "own";

function recordFromProfile(rec) {
  if (!rec) return null;
  const gs = rec.grading_system
    || (rec.marks_obtained != null ? "marks" : rec.cgpa != null ? "cgpa" : rec.percentage != null ? "percentage" : null);
  if (!gs) return null;
  const str = (v) => (v == null ? "" : String(v));
  return {
    gs,
    marks_obtained: str(rec.marks_obtained), marks_max: str(rec.marks_max),
    cgpa: str(rec.cgpa), cgpa_basis: str(rec.cgpa_basis || "10"), percentage: str(rec.percentage),
  };
}

function pickRecord(education, level) {
  const list = (education || []).filter((r) => !r.awaited);
  return list.find((r) => r.level === level) || list[0] || null;
}

const BLANK = { gs: "marks", marks_obtained: "", marks_max: "", cgpa: "", cgpa_basis: "10", percentage: "" };

export default function MarksCalculator({ slug, education, cases, inputs, streamName }) {
  const hasOwn = Boolean(inputs && inputs.category);
  const [caseKey, setCaseKey] = useState(hasOwn ? OWN : "");
  useEffect(() => { setCaseKey(hasOwn ? OWN : ""); }, [hasOwn, streamName]);

  const tryCase = caseKey && caseKey !== OWN ? (cases || []).find((c) => `${c.category}:${c.pwbd}` === caseKey) : null;
  const paths = useMemo(() => {
    const src = caseKey === OWN ? education?.paths : tryCase?.education?.paths;
    return (src || []).filter((p) => p.required_pct);
  }, [caseKey, education, tryCase]);

  const [pathKey, setPathKey] = useState(null);
  const path = paths.find((p) => p.key === pathKey) || paths[0] || null;
  const profileRecord = path ? pickRecord(inputs?.education, path.level) : null;

  const [fields, setFields] = useState(BLANK);
  const [required, setRequired] = useState("");
  const [prefilled, setPrefilled] = useState(false);
  // Refill from the profile and the notification whenever the path changes.
  const refillKey = `${caseKey}|${path ? path.key : ""}|${path ? path.required_pct : ""}`;
  useEffect(() => {
    const own = recordFromProfile(profileRecord);
    setFields(own || BLANK);
    setPrefilled(Boolean(own));
    setRequired(path ? String(Number(path.required_pct)) : "");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [refillKey]);

  const set = (k) => (e) => { setFields((x) => ({ ...x, [k]: e.target.value })); };
  const marksPolicy = education?.marks_policy?.value || null;
  const official = path ? String(Number(path.required_pct)) : "";
  const custom = Boolean(path) && required.trim() !== "" && Number(required) !== Number(official);
  // The university's verified formula travels with the profile record only.
  const formula = prefilled && fields.gs === "cgpa" && profileRecord?.cgpa_formula ? profileRecord.cgpa_formula : null;

  const record = fields.gs === "marks"
    ? { grading_system: "marks", marks_obtained: fields.marks_obtained || null, marks_max: fields.marks_max || null }
    : fields.gs === "cgpa"
      ? { grading_system: "cgpa", cgpa: fields.cgpa || null, cgpa_basis: fields.cgpa_basis || "10" }
      : { grading_system: "percentage", percentage: fields.percentage || null };
  const filled = fields.gs === "marks" ? fields.marks_obtained && fields.marks_max : fields.gs === "cgpa" ? fields.cgpa : fields.percentage;
  let res = null;
  if (path && filled && required) {
    try {
      res = meetsMinPercentage(record, required, marksPolicy, formula);
    } catch {
      res = null;
    }
  }

  const noMarksNeeded = caseKey && paths.length === 0;
  const tone = !res ? "text-muted-foreground" : res.result === "pass" ? "text-sage-700" : res.result === "fail" ? "text-clay-700" : "text-dusk-700";

  return (
    <div className="rounded-xl border border-border p-4 space-y-3" data-testid="marks-calculator">
      <h4 className="font-heading text-base font-semibold">Check your percentage</h4>

      {!hasOwn && (
        <p className="text-sm text-clay-700" data-testid="marks-add-category">
          <Link to="/app/profile" className="link-under">Add your category to see your limit.</Link>{" "}
          Until then, pick a case below to try it.
        </p>
      )}

      <SelectField
        label={hasOwn ? "Checking for" : "Try a case"}
        value={caseKey}
        onChange={(e) => { setCaseKey(e.target.value); setPathKey(null); }}
        data-testid="marks-case-select"
      >
        {hasOwn ? <option value={OWN}>Your profile{streamName ? ` · ${streamName}` : ""}</option> : <option value="">Choose a category</option>}
        {(cases || []).map((c) => (
          <option key={`${c.category}:${c.pwbd}`} value={`${c.category}:${c.pwbd}`}>Try another case: {c.label}</option>
        ))}
      </SelectField>
      {tryCase && (
        <p className="text-[12px] text-dusk-700" data-testid="marks-try-label">
          Trying another case ({tryCase.label}). This is not your profile and says nothing about your eligibility.
        </p>
      )}

      {noMarksNeeded && <p className="text-sm text-foreground/80" data-testid="marks-none">No minimum percentage applies here.</p>}

      {paths.length > 0 && (
        <fieldset data-testid="marks-paths">
          <legend className="text-sm mb-1">{paths.length > 1 ? "Any one of these is enough" : "What the notification asks"}</legend>
          <ul className="space-y-1">
            {paths.map((p) => (
              <li key={p.key} className="text-sm" data-testid={`marks-path-${p.key}`}>
                <label className="inline-flex items-start gap-2">
                  {paths.length > 1 && (
                    <input type="radio" name="marks-path" className="mt-1" checked={path && path.key === p.key} onChange={() => setPathKey(p.key)} />
                  )}
                  <span>
                    <span className="font-medium">{pathTitle(p)}: {Number(p.required_pct)}%</span>
                    {p.unrelaxed_pct && <span className="text-clay-700"> (lowered from {Number(p.unrelaxed_pct)}%{p.applies_to ? ` for ${p.applies_to} candidates` : ""})</span>}
                    {p.equivalent_cgpa && <span className="text-muted-foreground"> · CGPA {p.equivalent_cgpa} on a 10-point scale counts as {Number(p.required_pct)}%</span>}
                    <span className="block"><SourceLink slug={slug} source={p.source} /></span>
                  </span>
                </label>
              </li>
            ))}
          </ul>
          {((caseKey === OWN ? education?.not_applied : tryCase?.education?.not_applied) || []).map((n) => (
            <p key={n.reason} className="text-[12px] text-clay-700 mt-1" data-testid="marks-not-applied">{n.reason}</p>
          ))}
        </fieldset>
      )}

      {path && (
        <>
          {prefilled && profileRecord && (
            <p className="text-[12px] text-muted-foreground" data-testid="marks-prefilled">
              From your profile: {[profileRecord.degree, profileRecord.university_name].filter(Boolean).join(", ") || pathTitle(path)}.{" "}
              <Link to="/app/profile" className="link-under">Edit</Link>
            </p>
          )}
          <fieldset>
            <legend className="text-sm mb-1">Your result is in</legend>
            <div className="flex flex-wrap gap-4">
              {[["marks", "Marks"], ["cgpa", "CGPA"], ["percentage", "Percentage"]].map(([v, l]) => (
                <label key={v} className="inline-flex items-center gap-2 text-sm">
                  <input type="radio" name="calc-grading" value={v} checked={fields.gs === v} onChange={() => setFields((x) => ({ ...x, gs: v }))} />
                  {l}
                </label>
              ))}
            </div>
          </fieldset>
          <div className="grid md:grid-cols-3 gap-3">
            {fields.gs === "marks" && (
              <>
                <InputField label="Marks obtained" inputMode="decimal" value={fields.marks_obtained} onChange={set("marks_obtained")} />
                <InputField label="Maximum marks" inputMode="decimal" value={fields.marks_max} onChange={set("marks_max")} />
              </>
            )}
            {fields.gs === "cgpa" && (
              <>
                <InputField label="CGPA" inputMode="decimal" value={fields.cgpa} onChange={set("cgpa")} />
                <InputField label="Out of" inputMode="decimal" value={fields.cgpa_basis} onChange={set("cgpa_basis")} />
              </>
            )}
            {fields.gs === "percentage" && (
              <InputField label="Percentage on marksheet" inputMode="decimal" value={fields.percentage} onChange={set("percentage")} />
            )}
            <InputField
              label="Required %"
              inputMode="decimal"
              value={required}
              onChange={(e) => setRequired(e.target.value)}
              helper={custom ? undefined : "From the notification."}
            />
          </div>
          {fields.gs === "cgpa" && (
            <p className="text-[12px] text-muted-foreground" data-testid="marks-cgpa-basis">
              {formula
                ? "Converted with your university's verified formula."
                : path.equivalent_cgpa
                  ? "No verified formula for your university is on file, so the notification's own CGPA points are used. Nothing between the points is estimated."
                  : "No verified formula for your university is on file and the notification gives no CGPA equivalent for this percentage."}
            </p>
          )}
          {custom && (
            <p className="text-[12px] text-dusk-700" data-testid="marks-custom-label">
              <strong>Custom check.</strong> You changed the required percentage, so this result does not say whether you are eligible.{" "}
              <button type="button" className="link-under" onClick={() => setRequired(official)}>Use the notification's {official}%</button>
            </p>
          )}
          <div aria-live="polite" data-testid="marks-calculator-result" className="text-sm">
            {res ? (
              <p className={tone}>
                {explainResult(res, required)}
                {res.needs === "university_conversion_certificate" && " Get your university's conversion certificate."}
              </p>
            ) : (
              <p className="text-muted-foreground">Enter your marks to check them against {required || "the required"}%.</p>
            )}
          </div>
        </>
      )}
    </div>
  );
}

MarksCalculator.propTypes = {
  slug: PropTypes.string,
  education: PropTypes.shape({
    paths: PropTypes.array, not_applied: PropTypes.array, marks_policy: PropTypes.object,
  }),
  cases: PropTypes.array,
  inputs: PropTypes.shape({ category: PropTypes.string, education: PropTypes.array }),
  streamName: PropTypes.string,
};
