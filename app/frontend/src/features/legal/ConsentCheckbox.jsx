import React from "react";
import PropTypes from "prop-types";
import { LEGAL_PATHS } from "./version";

// The one required consent tick shown before an account is created or a guest
// account is made permanent. Both documents open in a new tab so the form
// state is not lost.
export default function ConsentCheckbox({ checked, onChange, id = "legal-consent", testId = "legal-consent", compact = false }) {
  return (
    <div className={`flex items-start gap-2.5 ${compact ? "text-xs" : "text-[13px]"} text-foreground/80`}>
      <input
        id={id}
        type="checkbox"
        required
        checked={checked}
        onChange={(e) => onChange(e.target.checked)}
        data-testid={testId}
        className="mt-0.5 h-4 w-4 shrink-0 accent-clay-500"
      />
      <label htmlFor={id} className="leading-snug">
        I agree to the{" "}
        <a href={LEGAL_PATHS.terms} target="_blank" rel="noopener noreferrer" className="link-under font-medium">
          Terms
        </a>{" "}
        and{" "}
        <a href={LEGAL_PATHS.privacy} target="_blank" rel="noopener noreferrer" className="link-under font-medium">
          Privacy Policy
        </a>
        , and I am 18 or older or have my parent’s or guardian’s consent.
      </label>
    </div>
  );
}

ConsentCheckbox.propTypes = {
  checked: PropTypes.bool.isRequired,
  onChange: PropTypes.func.isRequired,
  id: PropTypes.string,
  testId: PropTypes.string,
  compact: PropTypes.bool,
};
