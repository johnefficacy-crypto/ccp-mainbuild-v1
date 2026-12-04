import React, { useState } from "react";
import PropTypes from "prop-types";
import { StatusBadge } from "../../../shared/ui/core";
import { RULE_TITLE, ruleSummary } from "../../exam-eligibility/ruleText";
import { evidenceSegments, pagesLabel } from "./packText";

function PageText({ number, text, quote }) {
  const segments = evidenceSegments(text, quote);
  return (
    <div data-testid={`pack-page-${number}`}>
      <div className="text-[11px] uppercase tracking-wide text-muted-foreground font-semibold">
        Page {number} — server extraction
      </div>
      <pre className="mt-1 max-h-64 overflow-auto whitespace-pre-wrap rounded-lg border border-border bg-muted/40 p-3 text-xs leading-relaxed">
        {segments.map((s, i) =>
          s.hit ? (
            <mark key={i} className="rounded bg-amber-200 px-0.5 text-foreground" data-testid="evidence-hit">
              {s.text}
            </mark>
          ) : (
            <React.Fragment key={i}>{s.text}</React.Fragment>
          ),
        )}
      </pre>
    </div>
  );
}

PageText.propTypes = {
  number: PropTypes.number.isRequired,
  text: PropTypes.string,
  quote: PropTypes.string,
};

export default function PackRuleCard({ rule, pages, busy, onReject }) {
  const [rejecting, setRejecting] = useState(false);
  const [reason, setReason] = useState("");
  const numbers = [];
  for (let n = rule.page_start; n <= rule.page_end; n += 1) numbers.push(n);
  const canReject = Boolean(rule.rule_id) && ["draft", "verified"].includes(rule.reviewer_status);
  const trimmed = reason.trim();

  function submit(e) {
    e.preventDefault();
    if (trimmed.length < 8) return;
    onReject(rule.rule_id, trimmed).then((res) => {
      if (res?.ok) {
        setRejecting(false);
        setReason("");
      }
    });
  }

  return (
    <li className="rounded-xl border border-border bg-card p-4 space-y-3" data-testid={`pack-rule-${rule.key}`}>
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <div className="font-semibold">{RULE_TITLE[rule.rule_type] || rule.rule_type}</div>
          <div className="mt-1 flex flex-wrap gap-1.5 text-xs">
            <span className="pill pill-dusk">{rule.layer === "cycle" ? "This cycle" : "Baseline"}</span>
            <span className="pill pill-dusk">{rule.stream_key || "All streams"}</span>
            <span className="pill pill-dusk">Scope: {rule.scope}</span>
            <span className="pill pill-dusk">{rule.rule_type}</span>
            {rule.is_knockout ? <span className="pill pill-clay">Knockout</span> : null}
          </div>
        </div>
        {rule.reviewer_status ? <StatusBadge status={rule.reviewer_status} /> : null}
      </div>

      <p className="text-sm" data-testid="pack-rule-value">{ruleSummary(rule)}</p>
      <dl className="grid gap-2 text-sm md:grid-cols-2">
        <div>
          <dt className="text-xs text-muted-foreground">Explainer</dt>
          <dd>{rule.explainer}</dd>
        </div>
        {rule.worked_example ? (
          <div>
            <dt className="text-xs text-muted-foreground">Worked example</dt>
            <dd>{rule.worked_example}</dd>
          </div>
        ) : null}
      </dl>

      <div className="text-sm">
        <span className="text-xs text-muted-foreground">
          Evidence — clause {rule.clause_ref}, {pagesLabel(rule.page_start, rule.page_end)}
        </span>
        <blockquote className="mt-1 border-l-2 border-border pl-3 italic">“{rule.evidence_quote}”</blockquote>
      </div>

      {numbers.map((n) =>
        pages[String(n)] !== undefined ? (
          <PageText key={n} number={n} text={pages[String(n)]} quote={rule.evidence_quote} />
        ) : (
          <p key={n} className="text-xs text-muted-foreground">Page {n} has not been extracted yet.</p>
        ),
      )}

      {canReject && !rejecting ? (
        <button type="button" className="btn btn-ghost" onClick={() => setRejecting(true)}
          data-testid={`pack-rule-reject-${rule.key}`}>
          Reject
        </button>
      ) : null}
      {rejecting ? (
        <form onSubmit={submit} className="space-y-2">
          <label className="block text-xs text-muted-foreground" htmlFor={`reject-${rule.key}`}>
            Why is this rule wrong? (at least 8 characters)
          </label>
          <textarea id={`reject-${rule.key}`} className="input w-full" rows={2} value={reason}
            onChange={(e) => setReason(e.target.value)} />
          <div className="flex gap-2">
            <button type="submit" className="btn btn-destructive" disabled={busy || trimmed.length < 8}>
              Reject rule
            </button>
            <button type="button" className="btn btn-ghost" onClick={() => setRejecting(false)}>
              Cancel
            </button>
          </div>
        </form>
      ) : null}
    </li>
  );
}

PackRuleCard.propTypes = {
  rule: PropTypes.shape({
    key: PropTypes.string.isRequired,
    layer: PropTypes.string.isRequired,
    stream_key: PropTypes.string,
    scope: PropTypes.string.isRequired,
    rule_type: PropTypes.string.isRequired,
    is_knockout: PropTypes.bool,
    page_start: PropTypes.number.isRequired,
    page_end: PropTypes.number.isRequired,
    evidence_quote: PropTypes.string.isRequired,
    clause_ref: PropTypes.string,
    explainer: PropTypes.string,
    worked_example: PropTypes.string,
    rule_id: PropTypes.string,
    reviewer_status: PropTypes.string,
  }).isRequired,
  pages: PropTypes.objectOf(PropTypes.string).isRequired,
  busy: PropTypes.bool,
  onReject: PropTypes.func.isRequired,
};
