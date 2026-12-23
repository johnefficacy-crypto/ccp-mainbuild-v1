import React, { useEffect, useState } from "react";
import PropTypes from "prop-types";
import { Link } from "react-router-dom";
import { api } from "../../lib/api";
import { Pill } from "../../shared/ui/studyos";
import ExamStreamBreakdown, { LATEST_BASIS, basisLine } from "./ExamStreamBreakdown";
import MarksCalculator from "./MarksCalculator";
import EligibilityBlock, { AddCategoryLine, BlockRows, BlockTable, SourceLine, TableRow } from "./EligibilityBlock";
import SourceLink from "./SourceLink";
import { appliedRuleIds } from "./blocks";
import { formatIsoDate } from "./ruleText";
import { profileFieldHref } from "../profile/profileDeepLink";
import {
  PENDING_STATUS_LABEL, PENDING_STATUS_SHORT, STATUS_LABEL, STATUS_SHORT, attemptsText, notificationHref, pendingCycleText, yearsText,
} from "./requirementsText";

/* Aspirant eligibility page (ELIG-UI-1 L4, ELIG-UI-3).
 *
 * One block per question, in this order (D-A): verdict → Age → Education &
 * marks → Attempts → Posts → Other conditions → Also check yourself. Each block
 * is a compact table (or one sentence), with one source line whose toggles
 * hold the verbatim quotes, explainers and worked examples. Every number, date
 * and verdict comes from the requirements and rules endpoints; this file only
 * lays them out. Every "open" link goes to the in-app notification viewer. */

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

const POST_ROWS = [["ur", "General (UR)", "general"], ["ews", "EWS", "ews"], ["obc", "OBC", "obc"], ["sc", "SC", "sc"], ["st", "ST", "st"]];

function SectionState({ loading, error, testid }) {
  if (loading) return <p className="text-foreground" data-testid={`${testid}-loading`}>Loading…</p>;
  if (error) return <p role="alert" data-testid={`${testid}-error`}>Your personal check could not be loaded right now. The published rules are below.</p>;
  return null;
}
SectionState.propTypes = { loading: PropTypes.bool, error: PropTypes.bool, testid: PropTypes.string.isRequired };

function PendingCycleBanner({ pending, governingName }) {
  return (
    <div role="status" className="elig-notice rounded-xl px-4 py-3 space-y-1" data-testid="elig-pending-cycle">
      <p data-testid="elig-pending-cycle-text">{pendingCycleText(pending, governingName)}</p>
      {pending.source_url && (
        <a href={pending.source_url} target="_blank" rel="noopener noreferrer" className="elig-link font-medium" data-testid="elig-pending-cycle-link">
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
    <section className="soft-card rounded-2xl px-5 py-4 space-y-2" data-testid="elig-verdict-card" aria-labelledby="elig-verdict">
      <div className="flex items-center gap-2 flex-wrap">
        <h3 className="font-heading text-[20px] font-semibold" id="elig-verdict" data-testid="elig-verdict">{labels[v.status] || v.status}</h3>
        {req.stream?.name && <Pill tone="outline">{req.stream.name}</Pill>}
      </div>
      {(v.reasons || []).length > 0 && (
        <ul className="list-disc pl-5" data-testid="elig-verdict-reasons">
          {v.reasons.map((r) => <li key={r}>{r}</li>)}
        </ul>
      )}
      {(v.explanations || []).length > 0 && (
        <ul className="elig-secondary space-y-0.5">
          {v.explanations.map((e) => <li key={e}>{e}</li>)}
        </ul>
      )}
      {categoryNote && (
        <p data-testid="elig-category-note">
          <Link to={profileFieldHref("category")} className="elig-link">Your category may add relaxations — add it to see them.</Link>
        </p>
      )}
      {missing.length > 0 && (
        <div data-testid="elig-missing-inputs">
          <p className="font-medium">{v.status === "eligible" ? "To be sure" : "To get your answer"}</p>
          <ul className="list-disc pl-5">
            {missing.map((m) => (
              <li key={m.field} data-testid={`elig-missing-${m.field}`}>
                {m.field === "university_conversion_certificate" ? m.prompt : <Link to={profileFieldHref(m.field)} className="elig-link" data-testid={`elig-missing-link-${m.field}`}>{m.prompt}</Link>}
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
VerdictCard.propTypes = { req: PropTypes.object.isRequired, pending: PropTypes.bool };

export const QUALIFICATION_NOT_CHECKED = "This post's qualification isn't checked by Career Copilot yet — see the notification.";

/** The aspirant's own age line, and the relaxations they still need to check. */
function AgePersonal({ age, basedOn = null }) {
  if (!age) return null;
  const rows = [
    ...(age.not_applied || []).map((x) => ({ ...x, tag: "not_applied" })),
    ...(age.to_check || []).map((x) => ({ ...x, tag: "to_check" })),
  ];
  return (
    <div className="space-y-1" data-testid="age-personal">
      {age.born_on_or_after && (
        <p>
          Your limit: born on or after <strong>{formatIsoDate(age.born_on_or_after)}</strong>
          {age.relaxation_years ? ` (${yearsText(age.relaxation_years)} relaxation applied)` : ""}.
          {basedOn && <span data-testid="age-based-on"> Based on the {basedOn} notification.</span>}
        </p>
      )}
      {rows.map((x) => (
        <p key={`${x.tag}-${x.label}`} className="elig-secondary" data-testid={`age-${x.tag}`}>
          {x.reason || `${x.label}: check whether this applies to you.`}
        </p>
      ))}
      {age.if_posts_reserved?.born_on_or_after && (
        <p className="elig-secondary" data-testid="age-if-reserved">
          If posts are reserved for your category: born on or after {formatIsoDate(age.if_posts_reserved.born_on_or_after)}.
        </p>
      )}
    </div>
  );
}
AgePersonal.propTypes = { age: PropTypes.object, basedOn: PropTypes.string };

export const STANDARDS_ADVISORY = "Checked later, at the physical standard test or the medical examination. It does not change whether you can apply.";

/* D18: physical / medical standards. Advisory; the "below the standard"
 * warning is shown only when the server sends it (never computed here). */
function StandardsPart({ warnings, rules, slug, cycleName }) {
  return (
    <div className="space-y-2" data-testid="elig-section-standards">
      <p className="font-medium">Physical and medical standards</p>
      <div className="space-y-2" data-testid="elig-standards">
        <p className="elig-secondary" data-testid="elig-standards-advisory">{STANDARDS_ADVISORY}</p>
        {warnings.map((w) => {
          const rule = rules.find((r) => r.rule_type === w.rule_type && (!w.clause_ref || r.clause_ref === w.clause_ref));
          return (
            <p key={w.text} role="alert" className="elig-notice rounded-xl px-3 py-2" data-testid="elig-physical-warning">
              {w.text}{" "}
              {rule && <SourceLink slug={slug} source={rule.source ? { ...rule.source, clause_ref: rule.clause_ref } : null} />}
            </p>
          );
        })}
        <BlockRows id="standards" title="Physical and medical standards" rules={rules} cycleName={cycleName} />
        <p className="elig-secondary">
          <Link to={profileFieldHref("physical")} className="elig-link">Add or update your measurements</Link>
        </p>
      </div>
    </div>
  );
}
StandardsPart.propTypes = { warnings: PropTypes.array.isRequired, rules: PropTypes.array.isRequired, slug: PropTypes.string, cycleName: PropTypes.string };

/** The API's own rows (a state scheme has its own categories); an older
 * response without ``rows`` is read as the five central categories. */
function postRows(posts, hasCategory) {
  if (Array.isArray(posts.rows)) return posts.rows;
  const mine = hasCategory ? posts.your_category?.category : null;
  return POST_ROWS.map(([key, label, cat]) => ({ key, label, count: posts.reserved?.[key], yours: mine === cat }));
}

function PostsTable({ posts, hasCategory }) {
  return (
    <BlockTable caption="Posts by category" columns={["Category", "Posts"]} testid="posts-table">
      {postRows(posts, hasCategory).map(({ key, label, count, yours }) => (
        <TableRow key={key} head={label} you={yours} testid={`posts-row-${key}`}>
          <span data-testid={`posts-${key}`}>{count ?? "—"}</span>
        </TableRow>
      ))}
      {posts.reserved?.pwbd != null && (
        <TableRow head="PwBD (within these)" testid="posts-row-pwbd">
          <span data-testid="posts-pwbd">{posts.reserved.pwbd}</span>
        </TableRow>
      )}
      <TableRow head="Total" testid="posts-row-total"><span className="font-medium">{posts.total}</span></TableRow>
    </BlockTable>
  );
}
PostsTable.propTypes = { posts: PropTypes.object.isRequired, hasCategory: PropTypes.bool };

/** D-E: the marks check only when the cycle has a marks requirement for the stream. */
export function hasMarksRequirement(req) {
  const withPct = (paths) => (paths || []).some((p) => p && p.required_pct);
  return withPct(req?.education?.paths) || (req?.cases || []).some((c) => withPct(c?.education?.paths));
}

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

  if (state.loading) return <p className="elig-scope text-foreground" data-testid="eligibility-rules-loading">Loading eligibility…</p>;
  if (state.error) return <p className="elig-scope" role="alert" data-testid="eligibility-rules-error">Eligibility rules could not be loaded right now.</p>;

  const rules = state.rules || {};
  if (!rules.has_verified_rules) {
    return <p className="elig-scope" data-testid="eligibility-being-verified">{BEING_VERIFIED}.</p>;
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
  const pending = req.loading;
  const failed = !req.loading && !r;
  const multi = (r?.streams || []).length > 1;
  const alsoCheck = rules.also_check || [];
  // ELIG-UI-2: a newer notification is out and its rules are not checked yet.
  const pendingCycle = rules.pending_cycle || r?.pending_cycle || null;
  const shortLabels = pendingCycle ? PENDING_STATUS_SHORT : STATUS_SHORT;

  const noCategory = Boolean(r) && !r.inputs?.category;
  const hasCategory = Boolean(r?.inputs?.category);
  const applied = r ? appliedRuleIds(r) : null;
  const marks = r?.education && hasMarksRequirement(r);
  const posts = r?.posts || null;
  // The field that would mark the aspirant's posts row; not always "category"
  // (a state category scheme reads domicile and state category).
  const postsField = Array.isArray(posts?.rows) ? posts.add_field : (noCategory ? "category" : null);

  return (
    <div className="elig-scope space-y-4" data-testid="exam-eligibility-rules">
      {pendingCycle && <PendingCycleBanner pending={pendingCycle} governingName={cycleName} />}
      {latest && !pendingCycle && <p className="elig-secondary" data-testid="rules-basis-line">{basisLine(cycleName)}</p>}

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

      {multi && (
        <div className="flex flex-wrap items-center gap-2" data-testid="elig-stream-switch">
          <label htmlFor={`stream-${examSlug}`} className="font-medium">{r.stream_unit === "post" ? "Post" : "Stream"}</label>
          <select
            id={`stream-${examSlug}`}
            className="rounded-lg border border-border bg-background px-2 py-1"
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

      <EligibilityBlock id="age" title="Age" slug={examSlug} rules={bySection("age")} cycleName={cycleName} applied={applied} hasCategory={!noCategory}>
        <SectionState loading={pending} error={failed} testid="age-section" />
        {r?.age && <AgePersonal age={r.age} basedOn={pendingCycle ? cycleName : null} />}
      </EligibilityBlock>

      <EligibilityBlock
        id="education"
        title="Education and marks"
        slug={examSlug}
        rules={bySection("education")}
        cycleName={cycleName}
        applied={applied}
        hasCategory={!noCategory}
        emptyText={r && !r.education ? "No education requirement is published for this." : null}
        after={marks ? <MarksCalculator slug={examSlug} education={r.education} cases={r.cases} inputs={r.inputs} streamName={r.stream?.name || null} /> : null}
      >
        <SectionState loading={pending} error={failed} testid="education-section" />
        {r?.education?.qualification_checked === false && (
          <p data-testid="education-not-checked">{QUALIFICATION_NOT_CHECKED}</p>
        )}
        {r?.education?.explainer && <p className="elig-secondary" data-testid="education-explainer">{r.education.explainer}</p>}
      </EligibilityBlock>

      <EligibilityBlock
        id="attempts"
        title="Attempts"
        slug={examSlug}
        rules={bySection("attempts")}
        cycleName={cycleName}
        applied={applied}
        hasCategory={!noCategory}
        emptyText={r && !r.attempts ? "The notification sets no limit on attempts." : null}
      >
        <SectionState loading={pending} error={failed} testid="attempts-section" />
        {r?.attempts && bySection("attempts").length === 0 && (
          <p data-testid="attempts-personal">
            {attemptsText(r.attempts)}{r.attempts.applies_to ? ` for ${r.attempts.applies_to} candidates` : ""}.
          </p>
        )}
        {(r?.attempts?.not_applied || []).map((n) => <p key={n.group} className="elig-secondary">{n.reason}</p>)}
      </EligibilityBlock>

      <section className="soft-card rounded-2xl px-5 py-4 space-y-3" data-testid="elig-section-posts" aria-labelledby="elig-h-posts">
        <h4 className="font-heading text-[18px] font-semibold" id="elig-h-posts">Posts</h4>
        <SectionState loading={pending} error={failed} testid="posts-section" />
        {!pending && !posts && <p data-testid="posts-empty">The notification gives no category split for this.</p>}
        {posts && <PostsTable posts={posts} hasCategory={hasCategory} />}
        {posts && postsField && <AddCategoryLine id="posts" field={postsField} />}
        <SourceLine id="posts" slug={examSlug} rules={bySection("posts")} sources={posts?.source ? [{ source: posts.source }] : []} />
      </section>

      {(other.length > 0 || standards.length > 0 || standardWarnings.length > 0) && (
        <EligibilityBlock id="other" title="Other conditions" slug={examSlug} rules={[...other, ...standards]} rowRules={other} cycleName={cycleName}>
          {(standards.length > 0 || standardWarnings.length > 0) && <StandardsPart warnings={standardWarnings} rules={standards} slug={examSlug} cycleName={cycleName} />}
        </EligibilityBlock>
      )}

      <section className="soft-card rounded-2xl px-5 py-4 space-y-3" data-testid="elig-section-also-check" aria-labelledby="elig-h-also-check">
        <h4 className="font-heading text-[18px] font-semibold" id="elig-h-also-check">Also check yourself</h4>
        {alsoCheck.length === 0 ? (
          <p data-testid="also-check-empty">Nothing else to check beyond the sections above.</p>
        ) : (
          <ul className="list-disc pl-5 space-y-1" data-testid="also-check-list">
            {alsoCheck.map((a) => <li key={`${a.clause_ref}-${a.summary}`}>{a.summary}</li>)}
          </ul>
        )}
        <SourceLine
          id="also-check"
          slug={examSlug}
          rules={[]}
          sources={alsoCheck.map((a) => ({ clause_ref: a.clause_ref, source: { clause_ref: a.clause_ref, page_start: a.page, document_id: a.document_id } }))}
          extraWording={alsoCheck.length ? <AlsoCheckRefs items={alsoCheck} slug={examSlug} /> : null}
        />
      </section>
    </div>
  );
}

/** Where each "also check" item sits in the notice (kept behind Exact wording). */
function AlsoCheckRefs({ items, slug }) {
  return (
    <ul className="space-y-1" data-testid="also-check-refs">
      {items.map((a) => {
        const href = a.document_id ? notificationHref(slug, { document_id: a.document_id, page_start: a.page }) : null;
        const ref = [a.clause_ref, a.page ? `p. ${a.page}` : null].filter(Boolean).join(" · ");
        return (
          <li key={`${a.clause_ref}-${a.summary}`}>
            {a.summary}: {href ? <Link to={href} className="elig-link">{ref || "Open the notification"}</Link> : ref}
          </li>
        );
      })}
    </ul>
  );
}
AlsoCheckRefs.propTypes = { items: PropTypes.array.isRequired, slug: PropTypes.string };

ExamEligibilityRules.propTypes = {
  examSlug: PropTypes.string.isRequired,
  apiClient: PropTypes.shape({ get: PropTypes.func.isRequired }),
};

ExamEligibilityRules.defaultProps = { apiClient: null };
