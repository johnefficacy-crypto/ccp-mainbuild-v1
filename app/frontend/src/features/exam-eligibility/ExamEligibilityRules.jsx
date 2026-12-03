import React, { useEffect, useState } from "react";
import PropTypes from "prop-types";
import { api } from "../../lib/api";
import { Pill } from "../../shared/ui/studyos";
import ExamStreamBreakdown, { LATEST_BASIS, basisLine } from "./ExamStreamBreakdown";
import MarksCalculator from "./MarksCalculator";
import { RULE_TITLE, formatIsoDate, ruleSummary, sourceLabel } from "./ruleText";

export const BEING_VERIFIED = "Eligibility for this exam is being verified against the official notification";

const BUCKETS = ["eligible", "conditional", "not_eligible", "unknown"];

/** This exam's row in the eligibility summary, with its bucket as status. */
export function findExamVerdict(summary, slug) {
  if (!summary || typeof summary !== "object") return null;
  for (const bucket of BUCKETS) {
    const row = (Array.isArray(summary[bucket]) ? summary[bucket] : []).find((x) => x && x.slug === slug);
    if (row) return { ...row, status: bucket };
  }
  return null;
}

function RuleItem({ rule, cycleName = null }) {
  const src = sourceLabel(rule.source);
  const changed = rule.changed_since_previous === true;
  // The same rule as the previous notification stated it, in the same words.
  const before = changed && rule.previous_value ? ruleSummary({ ...rule, ...rule.previous_value }) : null;
  return (
    <li className="border-t border-border pt-2 first:border-0 first:pt-0" data-testid={`rule-${rule.id}`}>
      <div className="flex items-center gap-2 flex-wrap">
        <span className="font-semibold text-sm">{RULE_TITLE[rule.rule_type] || rule.rule_type}</span>
        {rule.is_knockout === false && <Pill tone="outline">Desirable</Pill>}
        {changed && (
          <span data-testid={`rule-changed-${rule.id}`}>
            <Pill tone="amber">Changed in {cycleName || "this notification"}</Pill>
          </span>
        )}
        {rule.clause_ref && <span className="text-[11px] text-muted-foreground">{rule.clause_ref}</span>}
      </div>
      <p className="text-sm text-foreground/85">{ruleSummary(rule)}</p>
      {changed && (
        <p className="text-[11.5px] text-clay-700" data-testid={`rule-previous-${rule.id}`}>
          {before ? `Previously: ${before}` : "Not in the previous notification."}
        </p>
      )}
      {rule.cutoff_date && <p className="text-[11.5px] text-clay-700">Reckoned on {formatIsoDate(rule.cutoff_date)}.</p>}
      {rule.explainer && <p className="text-[12px] text-clay-700 mt-0.5">{rule.explainer}</p>}
      {rule.worked_example && (
        <details className="text-[12px] text-clay-700 mt-0.5">
          <summary className="cursor-pointer link-under w-fit">Worked example</summary>
          <p className="mt-1">{rule.worked_example}</p>
        </details>
      )}
      {(src || rule.source?.url) && (
        <p className="text-[11px] text-muted-foreground mt-0.5">
          Source: {src || "Official notification"}
          {rule.source?.url && (
            <>
              {" · "}
              <a href={rule.source.url} target="_blank" rel="noopener noreferrer" className="link-under">open</a>
            </>
          )}
        </p>
      )}
    </li>
  );
}
RuleItem.propTypes = { rule: PropTypes.object.isRequired, cycleName: PropTypes.string };

export default function ExamEligibilityRules({ examSlug, apiClient }) {
  const client = apiClient || api;
  const [state, setState] = useState({ loading: true, rules: null, verdict: null, error: false });

  useEffect(() => {
    let cancelled = false;
    setState({ loading: true, rules: null, verdict: null, error: false });
    Promise.all([
      client.get(`/api/exam-intelligence/exams/${examSlug}/eligibility-rules`),
      client.get("/api/exams/eligibility-summary").catch(() => null),
    ])
      .then(([rules, summary]) => {
        if (!cancelled) setState({ loading: false, rules, verdict: findExamVerdict(summary, examSlug), error: false });
      })
      .catch(() => { if (!cancelled) setState({ loading: false, rules: null, verdict: null, error: true }); });
    return () => { cancelled = true; };
  }, [client, examSlug]);

  if (state.loading) return <p className="text-sm text-muted-foreground" data-testid="eligibility-rules-loading">Loading eligibility…</p>;
  if (state.error) return <p className="text-sm text-clay-700" role="alert" data-testid="eligibility-rules-error">Eligibility rules could not be loaded right now.</p>;

  const rules = state.rules || {};
  if (!rules.has_verified_rules) {
    return <p className="text-sm text-foreground/80" data-testid="eligibility-being-verified">{BEING_VERIFIED}.</p>;
  }

  const verdict = state.verdict;
  const streamName = Object.fromEntries((rules.streams || []).map((s) => [s.id, s.name]));
  const all = [...(rules.cycle_rules || []), ...(rules.baseline || [])];
  const common = all.filter((r) => !r.stream_id);
  const byStream = all.filter((r) => r.stream_id);
  const cycleName = rules.cycle ? rules.cycle.cycle_name || String(rules.cycle.year || "") : null;
  const latest = rules.basis === LATEST_BASIS;
  const minPct = all.find((r) => r.rule_type === "min_percentage" && r.value_num != null)?.value_num;

  return (
    <div className="space-y-4" data-testid="exam-eligibility-rules">
      {verdict && (
        <div className="soft-card rounded-2xl p-5">
          <ExamStreamBreakdown
            streams={verdict.streams}
            examName={verdict.name}
            examStatus={verdict.status}
            cycle={verdict.cycle}
            cycleEvaluation={verdict.cycle_evaluation || null}
            streamUnit={verdict.stream_unit === "post" ? "post" : "stream"}
            eligibleStreamCount={Number(verdict.eligible_stream_count) || 0}
            totalStreamCount={Number(verdict.total_stream_count) || 0}
          />
        </div>
      )}
      <div className="soft-card rounded-2xl p-5 space-y-3">
        <h3 className="font-heading text-lg font-semibold">
          Published eligibility{cycleName ? ` · ${cycleName}` : ""}
        </h3>
        {latest && (
          <p className="text-[12px] text-clay-700" data-testid="rules-basis-line">{basisLine(cycleName)}</p>
        )}
        {common.length > 0 && <ul className="space-y-2" data-testid="rules-common">{common.map((r) => <RuleItem key={r.id} rule={r} cycleName={cycleName} />)}</ul>}
        {byStream.length > 0 && (
          <div className="space-y-2" data-testid="rules-by-stream">
            {[...new Set(byStream.map((r) => r.stream_id))].map((sid) => (
              <div key={sid}>
                <div className="num-mono uppercase text-[10px] tracking-[0.18em] text-clay-700 mt-2">{streamName[sid] || "Stream"}</div>
                <ul className="space-y-2">{byStream.filter((r) => r.stream_id === sid).map((r) => <RuleItem key={r.id} rule={r} cycleName={cycleName} />)}</ul>
              </div>
            ))}
          </div>
        )}
      </div>
      {rules.marks_policy && <MarksCalculator marksPolicy={rules.marks_policy} defaultRequired={minPct ?? null} />}
    </div>
  );
}

ExamEligibilityRules.propTypes = {
  examSlug: PropTypes.string.isRequired,
  apiClient: PropTypes.shape({ get: PropTypes.func.isRequired }),
};

ExamEligibilityRules.defaultProps = { apiClient: null };
