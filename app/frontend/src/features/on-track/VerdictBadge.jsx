import React from "react";
import PropTypes from "prop-types";
import { verdictStyle } from "./verdictStyle";

export default function VerdictBadge({ status, testId }) {
  const s = verdictStyle(status);
  return (
    <span
      data-testid={testId}
      data-status={status}
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${s.badge}`}
    >
      <span aria-hidden="true" className={`inline-flex h-4 w-4 items-center justify-center rounded-full text-[10px] text-white ${s.dot}`}>
        {s.symbol}
      </span>
      {s.label}
    </span>
  );
}

VerdictBadge.propTypes = {
  status: PropTypes.string.isRequired,
  testId: PropTypes.string,
};
