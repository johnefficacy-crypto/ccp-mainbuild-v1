import React, { useEffect, useId, useState } from "react";
import PropTypes from "prop-types";
import { Link } from "react-router-dom";
import { api } from "../../lib/api";
import { Pill } from "../../shared/ui/studyos";
import ExamStreamBreakdown, { LATEST_BASIS, basisLine } from "./ExamStreamBreakdown";
import MarksCalculator from "./MarksCalculator";
import CaseTable from "./CaseTable";
import SourceLink from "./SourceLink";
import { RULE_TITLE, formatIsoDate, ruleSummary, sourceLabel } from "./ruleText";
import { profileFieldHref } from "../profile/profileDeepLink";
import {
  PENDING_STATUS_LABEL, PENDING_STATUS_SHORT, STATUS_LABEL, STATUS_SHORT, STATUS_TONE, attemptsText, pendingCycleText, categoryLabel, notificationHref, pathTitle, yearsText,
} from "./requirementsText";

/* Aspirant eligibility page (ELIG-UI-1 L4).
 *
 * Order: the personal verdict (or what to add for one), four headline facts,
 * the stream switch, then collapsible sections. Every number, date and verdict
 * comes from the requirements and rules endpoints; this file only lays them
 * out. Every "open" link goes to the in-app notification viewer. */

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

const AGE_TYPES = new Set(["age_min", "age_max", "dob_window", "age_relaxation", "age_relaxation_policy"]);
const EDUCATION_TYPES = new Set([
  "education_min_level", "min_percentage", "marks_policy", "discipline", "certification",
  "qualification_combination", "qualification_as_on", "result_awaited_policy", "subject_requirement",
]);
// D18: checked later, at the physical standard test / medical examination.
const STANDARD_TYPES = new Set(["physical_standard", "medical_standard"]);
const ATTEMPT_TYPES = new Set(["attempts_max"]);
const POST_TYPES = new Set(["reserved_posts"]);

/** Which section a verified rule belongs to. */
export function ruleSection(rule) {
  if (AGE_TYPES.has(rule.rule_type)) return "age";
  if (EDUCATION_TYPES.has(rule.rule_type)) return "education";
  if (ATTEMPT_TYPES.has(rule.rule_type)) return "attempts";
  if (POST_TYPES.has(rule.rule_type)) return "posts";
  if (STANDARD_TYPES.has(rule.rule_type)) return "standards";
  return "other";
}

const POST_COLUMNS = [["ur", "General (UR)"], ["ews", "EWS"], ["obc", "OBC"], ["sc", "SC"], ["st", "ST"], ["pwbd", "PwBD (within these)"]];

function RuleItem({ rule, slug, cycleName = null, showQuote = false }) {
  const src = sourceLabel(rule.source);
  const href = notificationHref(slug, rule.source);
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
      {(rule.notes || []).length > 0 && (
        <ul className="text-[12.5px] text-foreground/80 list-disc pl-5" data-testid={`rule-notes-${rule.id}`}>
          {rule.notes.map((n) => <li key={n}>{n}.</li>)}
        </ul>
      )}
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
      {showQuote && rule.source?.quote && (
        <blockquote className="text-[12px] text-foreground/80 border-l-2 border-border pl-2 mt-1" data-testid={`rule-quote-${rule.id}`}>
          <q>{rule.source.quote}</q>
          {href && (
            <>
              {" "}
              <Link to={href} className="link-under">See it in the notification</Link>
            </>
          )}
        </blockquote>
      )}
      {src && (
        <p className="text-[11px] text-muted-foreground mt-0.5">
          Source: {src}
          {href && (
            <>
              {" · "}
              <Link to={href} className="link-under" aria-label={`Open ${src} in the notification viewer`}>open</Link>
            </>
          )}
        </p>
      )}
    </li>
  );
}
RuleItem.propTypes = {
  rule: PropTypes.object.isRequired, slug: PropTypes.string, cycleName: PropTypes.string, showQuote: PropTypes.bool,
};

/* One collapsible section: a real button toggles it (Enter/Space for free),
 * aria-expanded and aria-controls describe it, and the heading stays a heading. */
function Section({ id, title, defaultOpen = false, rules = [], slug, cycleName, children }) {
  const [open, setOpen] = useState(defaultOpen);
  const [quotes, setQuotes] = useState(false);
  const bodyId = `${useId()}-${id}`;
  const hasQuotes = rules.some((r) => r.source?.quote);
  return (
    <section className="soft-card rounded-2xl" data-testid={`elig-section-${id}`} aria-labelledby={`${bodyId}-h`}>
      <h4 className="font-heading text-base font-semibold" id={`${bodyId}-h`}>
        <button
          type="button"
          className="w-full flex items-center justify-between gap-3 px-5 py-4 text-left"
          aria-expanded={open}
          aria-controls={bodyId}
          onClick={() => setOpen((x) => !x)}
          data-testid={`elig-toggle-${id}`}
        >
          <span>{title}</span>
          <span aria-hidden="true" className="text-muted-foreground">{open ? "−" : "+"}</span>
        </button>
      </h4>
      <div id={bodyId} hidden={!open} className="px-5 pb-5 space-y-3">
        {children}
        {rules.length > 0 && (
          <div className="space-y-2">
            {hasQuotes && (
              <button
                type="button"
                className="link-under text-[12px]"
                aria-pressed={quotes}
                onClick={() => setQuotes((x) => !x)}
                data-testid={`elig-quotes-${id}`}
              >
                {quotes ? "Hide quotes" : "Show quotes from the notification"}
              </button>
            )}
            <ul className="space-y-2" data-testid={`elig-rules-${id}`}>
              {rules.map((r) => <RuleItem key={r.id} rule={r} slug={slug} cycleName={cycleName} showQuote={quotes} />)}
            </ul>
          </div>
        )}
      </div>
    </section>
  );
}
Section.propTypes = {
  id: PropTypes.string.isRequired, title: PropTypes.string.isRequired, defaultOpen: PropTypes.bool,
  rules: PropTypes.array, slug: PropTypes.string, cycleName: PropTypes.string, children: PropTypes.node,
};

function SectionState({ loading, error, empty, testid }) {
  if (loading) return <p className="text-sm text-muted-foreground" data-testid={`${testid}-loading`}>Loading…</p>;
  if (error) return <p className="text-sm text-clay-700" role="alert" data-testid={`${testid}-error`}>Your personal check could not be loaded right now. The published rules are below.</p>;
  if (empty) return <p className="text-sm text-muted-foreground" data-testid={`${testid}-empty`}>{empty}</p>;
  return null;
}
SectionState.propTypes = { loading: PropTypes.bool, error: PropTypes.bool, empty: PropTypes.string, testid: PropTypes.string.isRequired };

function PendingCycleBanner({ pending, governingName }) {
  return (
    <div role="status" className="rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm space-y-1" data-testid="elig-pending-cycle">
      <p data-testid="elig-pending-cycle-text">{pendingCycleText(pending, governingName)}</p>
      {pending.source_url && (
        <a href={pending.source_url} target="_blank" rel="noopener noreferrer" className="link-under font-medium" data-testid="elig-pending-cycle-link">
          Open the new notification
        </a>
      )}
    </div>
  );
}
PendingCycleBanner.propTypes = { pending: PropTypes.object.isRequired, governingName: PropTypes.string };

function VerdictCard({ req, pending = false }) {
  const v = req.verdict;
  if (!v) return null;
  const labels = pending ? PENDING_STATUS_LABEL : STATUS_LABEL;
  // An eligible verdict stands without a category: the category can only add
  // relaxations, so it is offered as a note, not as a condition.
  const categoryNote = v.status === "eligible" && (req.missing_inputs || []).some((m) => m.field === "category");
  const missing = (req.missing_inputs || []).filter((m) => !(categoryNote && m.field === "category"));
  return (
    <div className="soft-card rounded-2xl p-5 space-y-2" data-testid="elig-verdict-card">
      <div className="flex items-center gap-2 flex-wrap">
        <h3 className="font-heading text-lg font-semibold" data-testid="elig-verdict">{labels[v.status] || v.status}</h3>
        {req.stream?.name && <Pill tone={STATUS_TONE[v.status] || "outline"}>{req.stream.name}</Pill>}
      </div>
      {(v.reasons || []).length > 0 && (
        <ul className="text-sm text-foreground/85 list-disc pl-5" data-testid="elig-verdict-reasons">
          {v.reasons.map((r) => <li key={r}>{r}</li>)}
        </ul>
      )}
      {(v.explanations || []).length > 0 && (
        <ul className="text-[12.5px] text-clay-700 space-y-0.5">
          {v.explanations.map((e) => <li key={e}>{e}</li>)}
        </ul>
      )}
      {categoryNote && (
        <p className="text-sm text-foreground/85" data-testid="elig-category-note">
          <Link to={profileFieldHref("category")} className="link-under">Your category may add relaxations — add it to see them.</Link>
        </p>
      )}
      {missing.length > 0 && (
        <div data-testid="elig-missing-inputs">
          <p className="text-sm font-medium">{v.status === "eligible" ? "To be sure" : "To get your answer"}</p>
          <ul className="text-sm list-disc pl-5">
            {missing.map((m) => (
              <li key={m.field} data-testid={`elig-missing-${m.field}`}>
                {m.field === "university_conversion_certificate" ? m.prompt : <Link to={profileFieldHref(m.field)} className="link-under" data-testid={`elig-missing-link-${m.field}`}>{m.prompt}</Link>}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
VerdictCard.propTypes = { req: PropTypes.object.isRequired, pending: PropTypes.bool };

function ageFact(req) {
  const age = req?.age;
  if (!age) return null;
  const lower = age.born_on_or_after || age.window?.born_on_or_after;
  const upper = age.born_on_or_before || age.window?.born_on_or_before;
  if (!lower && !upper) return null;
  const text = lower && upper ? `${formatIsoDate(lower)} – ${formatIsoDate(upper)}` : lower ? `On or after ${formatIsoDate(lower)}` : `On or before ${formatIsoDate(upper)}`;
  const note = age.relaxation_years ? `includes ${yearsText(age.relaxation_years)} relaxation` : req.inputs?.category ? null : "before any relaxation";
  return { text, note, source: age.window?.source };
}

export const QUALIFICATION_NOT_CHECKED = "This post's qualification isn't checked by Career Copilot yet — see the notification.";

function educationFact(req) {
  const paths = req?.education?.paths || [];
  if (req?.education?.qualification_checked === false) return { text: "Not checked yet", note: "See the notification", source: null };
  if (!paths.length) return null;
  const first = paths[0];
  const text = `${pathTitle(first)}${first.required_pct ? `, ${Number(first.required_pct)}%` : ""}`;
  return { text, note: paths.length > 1 ? `or ${paths.length - 1} other path${paths.length === 2 ? "" : "s"}` : null, source: first.source };
}

function postsFact(req) {
  const posts = req?.posts;
  if (!posts) return null;
  const mine = posts.your_category;
  return {
    text: `${posts.total} post${posts.total === 1 ? "" : "s"}`,
    note: mine ? `${mine.count ?? 0} for ${mine.label}` : null,
    source: posts.source,
  };
}

function HeadlineFacts({ req, slug }) {
  const facts = [
    ["age", "Age window", ageFact(req)],
    ["education", "Education", educationFact(req)],
    ["attempts", "Attempts", req?.attempts ? { text: attemptsText(req.attempts), note: req.attempts.applies_to ? `for ${req.attempts.applies_to}` : null, source: req.attempts.source } : null],
    ["posts", "Posts", postsFact(req)],
  ];
  return (
    <dl className="grid grid-cols-2 md:grid-cols-4 gap-3" data-testid="elig-headline-facts">
      {facts.map(([key, label, fact]) => (
        <div key={key} className="soft-card rounded-xl p-3" data-testid={`elig-fact-${key}`}>
          <dt className="num-mono uppercase text-[10px] tracking-[0.18em] text-clay-700">{label}</dt>
          <dd className="text-sm font-medium mt-1">{fact ? fact.text : "Not stated"}</dd>
          {fact?.note && <dd className="text-[11.5px] text-muted-foreground">{fact.note}</dd>}
          {fact?.source && <dd><SourceLink slug={slug} source={fact.source} /></dd>}
        </div>
      ))}
    </dl>
  );
}
HeadlineFacts.propTypes = { req: PropTypes.object, slug: PropTypes.string };

function relaxationWho(rule) {
  const v = rule.value_json || {};
  if (v.kind === "category") return categoryLabel(v.category);
  if (rule.scope === "pwd" || v.kind === "pwd" || v.kind === "pwbd") return v.label || "PwBD";
  return v.label || (v.kind ? String(v.kind).replace(/_/g, " ") : "—");
}

function AgeTable({ rules, slug }) {
  const relax = rules.filter((r) => r.rule_type === "age_relaxation");
  if (!relax.length) return <p className="text-sm text-muted-foreground" data-testid="age-table-empty">No age relaxation is published for this.</p>;
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm" data-testid="age-table">
        <caption className="sr-only">Age relaxation by category</caption>
        <thead>
          <tr className="text-left text-[11px] uppercase tracking-wide text-muted-foreground">
            <th scope="col" className="py-1 pr-3 font-medium">Category</th>
            <th scope="col" className="py-1 pr-3 font-medium">Extra years</th>
            <th scope="col" className="py-1 pr-3 font-medium">Condition</th>
          </tr>
        </thead>
        <tbody>
          {relax.map((r) => {
            const v = r.value_json || {};
            const cond = [v.requires_reserved_posts ? "Only where posts are reserved for this category" : null, v.max_years ? `At most ${v.max_years} in total` : null].filter(Boolean).join(". ");
            return (
              <tr key={r.id} className="border-t border-border align-top" data-testid={`age-row-${r.id}`}>
                <th scope="row" className="py-1 pr-3 font-medium text-left">{relaxationWho(r)}</th>
                <td className="py-1 pr-3">{v.years != null ? yearsText(v.years) : "—"}</td>
                <td className="py-1 pr-3">
                  {cond || "None stated"}
                  <span className="block"><SourceLink slug={slug} source={r.source ? { ...r.source, clause_ref: r.clause_ref } : null} /></span>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
AgeTable.propTypes = { rules: PropTypes.array.isRequired, slug: PropTypes.string };

function AgePersonal({ age, slug, basedOn = null }) {
  if (!age) return null;
  const rows = [
    ...(age.applied || []).map((x) => ({ ...x, tag: "applied" })),
    ...(age.not_applied || []).map((x) => ({ ...x, tag: "not_applied" })),
    ...(age.to_check || []).map((x) => ({ ...x, tag: "to_check" })),
  ];
  return (
    <div className="space-y-1" data-testid="age-personal">
      {age.born_on_or_after && (
        <p className="text-sm">
          Your limit: born on or after <strong>{formatIsoDate(age.born_on_or_after)}</strong>
          {age.relaxation_years ? ` (${yearsText(age.relaxation_years)} relaxation applied)` : ""}.
          {basedOn && <span className="text-clay-700" data-testid="age-based-on"> Based on the {basedOn} notification.</span>}
        </p>
      )}
      {rows.map((x) => (
        <p key={`${x.tag}-${x.label}`} className={`text-[12.5px] ${x.tag === "applied" ? "text-sage-700" : x.tag === "not_applied" ? "text-clay-700" : "text-dusk-700"}`} data-testid={`age-${x.tag}`}>
          {x.tag === "applied" ? `${x.label}: +${yearsText(x.years)}.` : x.reason || `${x.label}: check whether this applies to you.`}{" "}
          <SourceLink slug={slug} source={x.source} />
        </p>
      ))}
      {age.if_posts_reserved?.born_on_or_after && (
        <p className="text-[12.5px] text-dusk-700" data-testid="age-if-reserved">
          If posts are reserved for your category: born on or after {formatIsoDate(age.if_posts_reserved.born_on_or_after)}.
        </p>
      )}
    </div>
  );
}
AgePersonal.propTypes = { age: PropTypes.object, slug: PropTypes.string, basedOn: PropTypes.string };

export const STANDARDS_ADVISORY = "Checked later, at the physical standard test or the medical examination. It does not change whether you can apply.";

/* D18: physical / medical standards. Advisory; the "below the standard"
 * warning is shown only when the server sends it (never computed here). */
function StandardsBlock({ warnings, rules, slug }) {
  return (
    <div className="space-y-2" data-testid="elig-standards">
      <p className="text-[12.5px] text-clay-700" data-testid="elig-standards-advisory">{STANDARDS_ADVISORY}</p>
      {warnings.map((w) => {
        const rule = rules.find((r) => r.rule_type === w.rule_type && (!w.clause_ref || r.clause_ref === w.clause_ref));
        return (
          <p key={w.text} role="alert" className="text-sm rounded-xl border border-amber-300 bg-amber-50 px-3 py-2" data-testid="elig-physical-warning">
            {w.text}{" "}
            {rule && <SourceLink slug={slug} source={rule.source ? { ...rule.source, clause_ref: rule.clause_ref } : null} />}
          </p>
        );
      })}
      <p className="text-[12px] text-muted-foreground">
        <Link to={profileFieldHref("physical")} className="link-under">Add or update your measurements</Link>
      </p>
    </div>
  );
}
StandardsBlock.propTypes = { warnings: PropTypes.array.isRequired, rules: PropTypes.array.isRequired, slug: PropTypes.string };

function PostsTable({ posts, slug }) {
  if (!posts) return <p className="text-sm text-muted-foreground" data-testid="posts-empty">The notification gives no category split for this.</p>;
  return (
    <div className="overflow-x-auto space-y-1">
      <table className="w-full text-sm" data-testid="posts-table">
        <caption className="sr-only">Posts by category</caption>
        <thead>
          <tr className="text-left text-[11px] uppercase tracking-wide text-muted-foreground">
            {POST_COLUMNS.map(([k, l]) => <th key={k} scope="col" className="py-1 pr-3 font-medium">{l}</th>)}
            <th scope="col" className="py-1 pr-3 font-medium">Total</th>
          </tr>
        </thead>
        <tbody>
          <tr className="border-t border-border">
            {POST_COLUMNS.map(([k]) => <td key={k} className="py-1 pr-3" data-testid={`posts-${k}`}>{posts.reserved?.[k] ?? "—"}</td>)}
            <td className="py-1 pr-3 font-medium">{posts.total}</td>
          </tr>
        </tbody>
      </table>
      <SourceLink slug={slug} source={posts.source} />
    </div>
  );
}
PostsTable.propTypes = { posts: PropTypes.object, slug: PropTypes.string };

export default function ExamEligibilityRules({ examSlug, apiClient }) {
  const client = apiClient || api;
  const [state, setState] = useState({ loading: true, rules: null, verdict: null, error: false });
  const [streamKey, setStreamKey] = useState(null);
  const [req, setReq] = useState({ loading: true, data: null, error: false });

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

  useEffect(() => {
    let cancelled = false;
    setReq((x) => ({ ...x, loading: true, error: false }));
    const qs = streamKey ? `?stream=${encodeURIComponent(streamKey)}` : "";
    Promise.resolve()
      .then(() => client.get(`/api/exam-intelligence/exams/${examSlug}/eligibility/requirements${qs}`))
      .then((data) => { if (!cancelled) setReq({ loading: false, data: data && data.verdict !== undefined ? data : null, error: !data }); })
      .catch(() => { if (!cancelled) setReq({ loading: false, data: null, error: true }); });
    return () => { cancelled = true; };
  }, [client, examSlug, streamKey]);

  if (state.loading) return <p className="text-sm text-muted-foreground" data-testid="eligibility-rules-loading">Loading eligibility…</p>;
  if (state.error) return <p className="text-sm text-clay-700" role="alert" data-testid="eligibility-rules-error">Eligibility rules could not be loaded right now.</p>;

  const rules = state.rules || {};
  if (!rules.has_verified_rules) {
    return <p className="text-sm text-foreground/80" data-testid="eligibility-being-verified">{BEING_VERIFIED}.</p>;
  }

  const r = req.data;
  const verdict = state.verdict;
  const cycleName = rules.cycle ? rules.cycle.cycle_name || String(rules.cycle.year || "") : null;
  const latest = rules.basis === LATEST_BASIS;
  const streams = rules.streams || [];
  const current = r?.stream ? streams.find((s) => s.stream_key === r.stream.stream_key) : null;
  const all = [...(rules.cycle_rules || []), ...(rules.baseline || [])];
  // Rules for the stream on screen: the common ones plus that stream's own.
  const shown = all.filter((x) => !x.stream_id || !current || x.stream_id === current.id);
  const bySection = (key) => shown.filter((x) => ruleSection(x) === key);
  const other = bySection("other");
  const standards = bySection("standards");
  const standardWarnings = ((r?.verdict?.warnings) || []).filter((w) => STANDARD_TYPES.has(w.rule_type));
  const noCategory = Boolean(r) && !r.inputs?.category;
  const pending = req.loading;
  const failed = !req.loading && !r;
  const multi = (r?.streams || []).length > 1;
  const alsoCheck = rules.also_check || [];
  // ELIG-UI-2: a newer notification is out and its rules are not checked yet.
  const pendingCycle = rules.pending_cycle || r?.pending_cycle || null;
  const shortLabels = pendingCycle ? PENDING_STATUS_SHORT : STATUS_SHORT;

  return (
    <div className="space-y-4" data-testid="exam-eligibility-rules">
      {pendingCycle && <PendingCycleBanner pending={pendingCycle} governingName={cycleName} />}
      {latest && !pendingCycle && <p className="text-[12px] text-clay-700" data-testid="rules-basis-line">{basisLine(cycleName)}</p>}

      {pending && <SectionState loading testid="elig-verdict" />}
      {r && r.verdict && <VerdictCard req={r} pending={Boolean(pendingCycle)} />}
      {failed && verdict && (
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

      {r && r.verdict && <HeadlineFacts req={r} slug={examSlug} />}

      {multi && (
        <div className="flex flex-wrap items-center gap-2" data-testid="elig-stream-switch">
          <label htmlFor={`stream-${examSlug}`} className="text-sm font-medium">{r.stream_unit === "post" ? "Post" : "Stream"}</label>
          <select
            id={`stream-${examSlug}`}
            className="rounded-lg border border-border bg-background px-2 py-1 text-sm"
            value={r.stream?.stream_key || ""}
            onChange={(e) => setStreamKey(e.target.value)}
            data-testid="elig-stream-select"
          >
            {r.streams.map((s) => (
              <option key={s.stream_key} value={s.stream_key}>{s.name}{shortLabels[s.status] ? ` — ${shortLabels[s.status]}` : ""}</option>
            ))}
          </select>
        </div>
      )}

      <Section id="age" title="Age limit and relaxations" defaultOpen rules={bySection("age")} slug={examSlug} cycleName={cycleName}>
        <SectionState loading={pending} error={failed} testid="age-section" />
        {r?.age && <AgePersonal age={r.age} slug={examSlug} basedOn={pendingCycle ? cycleName : null} />}
        {noCategory && r?.cases?.length > 0 && (
          <CaseTable cases={r.cases} columns={["age"]} caption="Your category is not on your profile, so here is the limit for every case." />
        )}
        <AgeTable rules={bySection("age")} slug={examSlug} />
      </Section>

      <Section id="education" title="Education and marks" defaultOpen rules={bySection("education")} slug={examSlug} cycleName={cycleName}>
        <SectionState loading={pending} error={failed} testid="education-section" empty={r && !r.education ? "No education requirement is published for this." : undefined} />
        {r?.education?.qualification_checked === false && (
          <p className="text-sm text-clay-700" data-testid="education-not-checked">{QUALIFICATION_NOT_CHECKED}</p>
        )}
        {r?.education?.explainer && <p className="text-[12.5px] text-clay-700" data-testid="education-explainer">{r.education.explainer}</p>}
        {r?.education?.qualification_as_on?.date && (
          <p className="text-[12.5px]">
            You must hold the qualification on {formatIsoDate(r.education.qualification_as_on.date)}.{" "}
            <SourceLink slug={examSlug} source={r.education.qualification_as_on.source} />
          </p>
        )}
        {r?.education?.result_awaited && (
          <p className="text-[12.5px]" data-testid="education-result-awaited">
            {r.education.result_awaited.allowed
              ? `Final-year candidates may apply${r.education.result_awaited.proof ? `: ${r.education.result_awaited.proof}` : "."}`
              : "Final-year candidates may not apply: the result must be declared by the cut-off."}{" "}
            <SourceLink slug={examSlug} source={r.education.result_awaited.source} />
          </p>
        )}
        {r?.education && (
          <MarksCalculator slug={examSlug} education={r.education} cases={r.cases} inputs={r.inputs} streamName={r.stream?.name || null} />
        )}
      </Section>

      <Section id="attempts" title="Attempts" rules={bySection("attempts")} slug={examSlug} cycleName={cycleName}>
        <SectionState loading={pending} error={failed} testid="attempts-section" empty={r && !r.attempts ? "The notification sets no limit on attempts." : undefined} />
        {r?.attempts && (
          <p className="text-sm" data-testid="attempts-personal">
            {attemptsText(r.attempts)}{r.attempts.applies_to ? ` for ${r.attempts.applies_to} candidates` : ""}.{" "}
            <SourceLink slug={examSlug} source={r.attempts.source} />
          </p>
        )}
        {(r?.attempts?.not_applied || []).map((n) => <p key={n.group} className="text-[12.5px] text-clay-700">{n.reason}</p>)}
        {noCategory && r?.attempts && !r.attempts.known && (
          <CaseTable cases={r.cases} columns={["attempts"]} caption="Your category is not on your profile, so here is the limit for every case." />
        )}
      </Section>

      <Section id="posts" title="Posts by category" rules={bySection("posts")} slug={examSlug} cycleName={cycleName}>
        <SectionState loading={pending} error={failed} testid="posts-section" />
        {!pending && <PostsTable posts={r?.posts || null} slug={examSlug} />}
      </Section>

      {(standards.length > 0 || standardWarnings.length > 0) && (
        <Section id="standards" title="Physical and medical standards" defaultOpen={standardWarnings.length > 0} rules={standards} slug={examSlug} cycleName={cycleName}>
          <StandardsBlock warnings={standardWarnings} rules={standards} slug={examSlug} />
        </Section>
      )}

      {other.length > 0 && (
        <Section id="other" title="Other conditions" rules={other} slug={examSlug} cycleName={cycleName} />
      )}

      <Section id="also-check" title="Also check yourself">
        {alsoCheck.length === 0 ? (
          <p className="text-sm text-muted-foreground" data-testid="also-check-empty">Nothing else to check beyond the sections above.</p>
        ) : (
          <ul className="space-y-2" data-testid="also-check-list">
            {alsoCheck.map((a) => (
              <li key={`${a.clause_ref}-${a.summary}`} className="text-sm">
                {a.summary}{" "}
                <SourceLink slug={examSlug} source={{ clause_ref: a.clause_ref, page_start: a.page, document_id: a.document_id }} />
              </li>
            ))}
          </ul>
        )}
      </Section>
    </div>
  );
}

ExamEligibilityRules.propTypes = {
  examSlug: PropTypes.string.isRequired,
  apiClient: PropTypes.shape({ get: PropTypes.func.isRequired }),
};

ExamEligibilityRules.defaultProps = { apiClient: null };
