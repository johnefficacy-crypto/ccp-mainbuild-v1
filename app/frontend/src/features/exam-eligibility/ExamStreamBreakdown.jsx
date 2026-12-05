import React from "react";
import PropTypes from "prop-types";
import { Eyebrow, Pill } from "../../shared/ui/studyos";
import { humanFieldList } from "./eligibilityFields";

/* ExamStreamBreakdown — the per-exam streams[] view for the Regulatory Exam
 * Compass (contract §8.1), rendered inside the existing Eligibility area.
 *
 * Provenance without a backend flag (checkpost PR #975). PR #973 makes a stream
 * with no stream-specific rule MIRROR the exam-wide common verdict. So a stream
 * whose verdict DIVERGES from the exam-wide verdict must have its own rules —
 * that is derivable from the payload that exists today (status + the exam-wide
 * status), no `has_stream_specific_rules` field required. When that field is
 * present it is used authoritatively; otherwise divergence decides.
 *   • Divergent stream → a real stream-specific verdict.
 *   • Same-as-exam stream → "matches the exam-wide baseline" (may be inherited);
 *     never asserted as an independent stream verdict.
 *
 * Other trust rules:
 *   • Unknown streams stay visible in a "Not evaluated" group (never hidden).
 *   • The current-cycle band makes no claim about cycle state — the payload has
 *     no cycle data, so it neither asserts an open cycle nor that baseline
 *     applies until one opens.
 *   • Streamless exams get an explicit no-stream-identity state (not a silent
 *     null), so the surface never just disappears.
 */

const STATUS_TONE = { eligible: "sage", conditional: "amber", not_eligible: "rose", unknown: "outline" };
const STATUS_LABEL = {
  eligible: "Eligible",
  conditional: "Conditional",
  not_eligible: "Not eligible",
  unknown: "Not evaluated",
};
const GROUPS = [
  { status: "eligible", label: "Eligible" },
  { status: "conditional", label: "Conditional" },
  { status: "not_eligible", label: "Not eligible" },
  { status: "unknown", label: "Not evaluated" },
];

// ELIG-2: when no current notification is verified, verdicts are measured on
// the latest completed one. They are then worded as likelihoods, never as
// confirmed eligibility for a notification that does not exist yet.
export const LATEST_BASIS = "latest_notification";
const LIKELY_LABEL = {
  eligible: "Likely eligible",
  conditional: "Needs a check",
  not_eligible: "Likely not eligible",
  unknown: "Can't tell yet",
};

export function verdictLabel(status, basis) {
  const table = basis === LATEST_BASIS ? LIKELY_LABEL : STATUS_LABEL;
  return table[status] || table.unknown;
}

export function basisLine(cycleName) {
  return `Based on the ${cycleName || "last"} notification (latest). The next notification may change posts, reservation or criteria.`;
}

const MONTHS = [
  "Jan", "Feb", "Mar", "Apr", "May", "Jun",
  "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
];

// Format an ISO date ("YYYY-MM-DD") or ISO timestamp into a readable "12 Mar
// 2026". Parsed lexically (not via Date) so it is timezone-stable across
// environments and never shifts a date-only value by a day.
function formatDate(iso) {
  if (!iso) return null;
  const m = String(iso).match(/^(\d{4})-(\d{2})-(\d{2})/);
  if (!m) return String(iso);
  const [, year, month, day] = m;
  const mi = parseInt(month, 10) - 1;
  const name = MONTHS[mi] || month;
  return `${parseInt(day, 10)} ${name} ${year}`;
}

function streamLabel(stream) {
  return stream.name || stream.stream_key || "Stream";
}

function streamKey(stream) {
  return stream.stream_id || stream.stream_key || streamLabel(stream);
}

// A stream is stream-specific if the backend says so, else if its verdict
// diverges from the exam-wide verdict (an inherited stream would match it).
export function isStreamSpecific(stream, examStatus) {
  if (typeof stream.has_stream_specific_rules === "boolean") {
    return stream.has_stream_specific_rules;
  }
  return examStatus != null && stream.status !== examStatus;
}

export function specificStreams(exam, examStatus) {
  const streams = Array.isArray(exam?.streams) ? exam.streams : [];
  return streams.filter((s) => isStreamSpecific(s, examStatus));
}

// Finding 1: a stream-specific eligible/conditional verdict that the exam-wide
// bucket would otherwise hide. Split by status so the caller can label honestly
// (an eligible stream and a conditional stream are NOT the same claim).
export function streamOpportunity(exam, examStatus) {
  const specific = specificStreams(exam, examStatus);
  return {
    eligible: specific.filter((s) => s.status === "eligible"),
    conditional: specific.filter((s) => s.status === "conditional"),
  };
}

export function hasStreamLevelOpportunity(exam, examStatus) {
  const { eligible, conditional } = streamOpportunity(exam, examStatus);
  return eligible.length > 0 || conditional.length > 0;
}

// `context` distinguishes the baseline band from the cycle band: an `unknown`
// baseline stream genuinely lacks verified rules, but an `unknown` CYCLE stream
// usually has verified rules whose cut-off couldn't be resolved — so it must not
// claim "verified rules missing". A backend-supplied reason always wins.
function streamNote(stream, status, context) {
  const missing = Array.isArray(stream.missing_fields) ? stream.missing_fields : [];
  const reason = Array.isArray(stream.reasons) && stream.reasons.length ? stream.reasons[0] : null;
  if (status === "conditional" && missing.length) return `add ${humanFieldList(missing)}`;
  if (status === "not_eligible" && reason) return reason;
  if (status === "unknown") {
    if (reason) return reason;
    return context === "cycle" ? "Unable to evaluate for this cycle" : "verified rules missing";
  }
  return null;
}


const STATUS_HEADLINE = {
  eligible: "You meet the published eligibility",
  conditional: "Eligible if the missing details check out",
  not_eligible: "Not eligible under the published rules",
  unknown: "Not evaluated yet",
};

// Explanations (why the verdict is what it is), advantages (relaxations or
// credit that helped) and a "Why?" disclosure with the engine's reasons.
// Strings come from the deterministic engine; nothing is generated here.
export function VerdictDetail({ item, testId }) {
  const explanations = Array.isArray(item?.explanations) ? item.explanations.filter(Boolean) : [];
  const advantages = Array.isArray(item?.advantages) ? item.advantages.filter(Boolean) : [];
  const reasons = Array.isArray(item?.reasons) ? item.reasons.filter(Boolean) : [];
  const until = formatDate(item?.eligible_until);
  const from = formatDate(item?.eligible_from);
  if (!explanations.length && !advantages.length && !reasons.length && !until && !from) return null;
  return (
    <div className="basis-full pl-1 space-y-1" data-testid={testId}>
      {from && (
        <p className="text-[13px] text-foreground" data-testid={`${testId}-eligible-from`}>
          Minimum age is met for age cut-off dates from {from}.
        </p>
      )}
      {until && (
        <p className="text-[13px] text-foreground" data-testid={`${testId}-eligible-until`}>
          Within the age limit for age cut-off dates up to {until}.
        </p>
      )}
      {advantages.length > 0 && (
        <ul className="text-[13px] text-foreground space-y-0.5" data-testid={`${testId}-advantages`}>
          {advantages.map((a) => <li key={a}>+ {a}</li>)}
        </ul>
      )}
      {(explanations.length > 0 || reasons.length > 0) && (
        <details className="text-[13px] text-foreground">
          <summary className="cursor-pointer link-under w-fit">Why?</summary>
          <ul className="mt-1 space-y-0.5 list-disc pl-4">
            {[...reasons, ...explanations.filter((e) => !reasons.includes(e))].map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}

VerdictDetail.propTypes = {
  item: PropTypes.shape({
    explanations: PropTypes.arrayOf(PropTypes.string),
    advantages: PropTypes.arrayOf(PropTypes.string),
    reasons: PropTypes.arrayOf(PropTypes.string),
    eligible_until: PropTypes.string,
    eligible_from: PropTypes.string,
  }),
  testId: PropTypes.string.isRequired,
};

VerdictDetail.defaultProps = { item: null };

/** "Eligible for N of M posts" when stream_unit is 'post', else "N of M streams". */
export function eligibleCountLabel(eligibleCount, totalCount, streamUnit, basis) {
  const total = Number(totalCount) || 0;
  if (total <= 0) return null;
  const noun = streamUnit === "post" ? (total === 1 ? "post" : "posts") : (total === 1 ? "stream" : "streams");
  const lead = basis === LATEST_BASIS ? "Likely eligible" : "Eligible";
  return `${lead} for ${Number(eligibleCount) || 0} of ${total} ${noun}`;
}

// Stream-less exam (UPSC CSE, NABARD): the cycle's exam-level verdict. Never
// rendered as a pseudo-stream.
function CycleEvaluation({ evaluation }) {
  const status = evaluation.status || "unknown";
  const latest = evaluation.basis === LATEST_BASIS;
  return (
    <section
      data-testid="cycle-evaluation"
      aria-label={latest ? "Latest notification eligibility" : "Current notification eligibility"}
      className="space-y-1.5"
    >
      <div className="flex items-center gap-2">
        <Eyebrow>{latest ? "Latest notification" : "Current notification"}</Eyebrow>
        <Pill tone={STATUS_TONE[status] || "outline"}>{verdictLabel(status, evaluation.basis)}</Pill>
      </div>
      {latest ? (
        <p className="text-[13px] text-foreground" data-testid="basis-line">
          {basisLine(evaluation.basis_cycle?.cycle_name)}
        </p>
      ) : (
        <p className="text-[13px] text-foreground">{STATUS_HEADLINE[status] || STATUS_HEADLINE.unknown}.</p>
      )}
      {status === "conditional" && Array.isArray(evaluation.missing_fields) && evaluation.missing_fields.length > 0 && (
        <p className="text-[13px] text-foreground">Add {humanFieldList(evaluation.missing_fields)}.</p>
      )}
      <VerdictDetail item={evaluation} testId="cycle-evaluation-why" />
    </section>
  );
}

CycleEvaluation.propTypes = {
  evaluation: PropTypes.shape({
    status: PropTypes.oneOf(["eligible", "conditional", "not_eligible", "unknown"]),
    reasons: PropTypes.arrayOf(PropTypes.string),
    missing_fields: PropTypes.arrayOf(PropTypes.string),
    explanations: PropTypes.arrayOf(PropTypes.string),
    advantages: PropTypes.arrayOf(PropTypes.string),
    basis: PropTypes.string,
    basis_cycle: PropTypes.shape({ cycle_name: PropTypes.string }),
    eligible_until: PropTypes.string,
    eligible_from: PropTypes.string,
  }).isRequired,
};

function StreamGroup({ label, status, streams, context }) {
  if (!streams.length) return null;
  const tone = STATUS_TONE[status] || "outline";
  return (
    <div data-testid={`stream-group-${status}`} className="space-y-1.5">
      <div className="num-mono uppercase text-[13px] tracking-[0.18em] text-foreground">{label}</div>
      <ul className="space-y-1">
        {streams.map((s) => {
          const note = streamNote(s, status, context);
          return (
            <li
              key={streamKey(s)}
              data-testid={`stream-${status}-${streamKey(s)}`}
              className="flex items-center gap-2 flex-wrap"
            >
              <Pill tone={tone}>{streamLabel(s)}</Pill>
              {note && <span className="text-[13px] text-foreground">{note}</span>}
              <VerdictDetail item={s} testId={`why-${streamKey(s)}`} />
            </li>
          );
        })}
      </ul>
    </div>
  );
}

StreamGroup.propTypes = {
  label: PropTypes.string.isRequired,
  status: PropTypes.oneOf(["eligible", "conditional", "not_eligible", "unknown"]).isRequired,
  streams: PropTypes.arrayOf(PropTypes.object).isRequired,
  // "cycle" adjusts the unknown copy for the current-cycle band; omit for baseline.
  context: PropTypes.oneOf(["cycle"]),
};

StreamGroup.defaultProps = { context: undefined };

// A single verified current-cycle entry. Reads ONLY from the cycle payload —
// never from the baseline streams/examStatus — and groups THIS cycle's streams
// independently via the shared GROUPS/StreamGroup pipeline.
function CycleEntry({ cycle }) {
  const streams = Array.isArray(cycle.streams) ? cycle.streams : [];
  const title = cycle.cycle_name || "Cycle";
  const notified = formatDate(cycle.notification_date);
  const cutoff = formatDate(cycle.cutoff_date);
  const verified = formatDate(cycle.verified_at);
  const tone = STATUS_TONE[cycle.status] || "outline";
  const latest = cycle.basis === LATEST_BASIS;
  const statusLabel = verdictLabel(cycle.status, cycle.basis);

  return (
    <div
      data-testid={`cycle-entry-${cycle.cycle_id}`}
      className="rounded-lg border border-[#E7DECB] bg-white/55 px-3 py-2.5 space-y-1.5"
    >
      <div className="flex items-center gap-2 flex-wrap">
        <span className="font-semibold text-[13px] text-foreground">
          {title}
          {cycle.year ? ` ${cycle.year}` : ""}
        </span>
        <Pill tone={tone}>{statusLabel}</Pill>
      </div>
      {latest && (
        <p className="text-[13px] text-foreground" data-testid="basis-line">{basisLine(title)}</p>
      )}

      <div className="text-[13px] text-foreground flex flex-wrap gap-x-3 gap-y-0.5">
        {notified || cutoff ? (
          <>
            {notified && <span data-testid="cycle-notified">Notified {notified}</span>}
            {cutoff && <span data-testid="cycle-cutoff">Cut-off {cutoff}</span>}
          </>
        ) : (
          <span data-testid="cycle-dates-missing">Cycle dates aren't published yet.</span>
        )}
      </div>

      {/* Rule-level provenance (from exam_cycle_stream_eligibility): attests the
          displayed eligibility verdicts, distinct from the cycle notification
          metadata above. Shown only when all displayed streams agree. */}
      <div className="text-[13px] text-foreground flex flex-wrap gap-x-3 gap-y-0.5">
        {cycle.source_url && (
          <a
            href={cycle.source_url}
            target="_blank"
            rel="noopener noreferrer"
            className="link-under text-foreground font-semibold"
            data-testid="cycle-source-link"
          >
            Official source
          </a>
        )}
        {verified && <span data-testid="cycle-verified">Rules verified {verified}</span>}
      </div>

      {streams.length ? (
        <div className="mt-1.5 space-y-2.5" data-testid="cycle-stream-verdicts">
          {GROUPS.map((g) => (
            <StreamGroup
              key={g.status}
              label={latest ? verdictLabel(g.status, cycle.basis) : g.label}
              status={g.status}
              streams={streams.filter((s) => s.status === g.status)}
              context="cycle"
            />
          ))}
        </div>
      ) : (
        <p className="text-[13px] text-foreground" data-testid="cycle-no-streams">
          No stream verdicts recorded for this cycle.
        </p>
      )}
    </div>
  );
}

CycleEntry.propTypes = {
  cycle: PropTypes.object.isRequired,
};

// Band 2 — the real current-cycle eligibility band. Renders strictly from the
// `cycle` prop. An absent or empty cycle payload yields an explicit empty state;
// it NEVER substitutes the baseline streams for current-cycle eligibility.
function CycleBand({ cycle }) {
  const cycles = Array.isArray(cycle?.cycles) ? cycle.cycles : [];
  const latest = cycles.length > 0 && cycles.every((c) => c.basis === LATEST_BASIS);
  return (
    <section
      data-testid="provenance-band-cycle"
      aria-label={latest ? "Latest-notification stream eligibility" : "Current-cycle stream eligibility"}
    >
      <div className="flex items-center gap-2">
        <Eyebrow>{latest ? "Streams · latest notification" : "Streams · current cycle"}</Eyebrow>
        <Pill tone="dusk">Per cycle</Pill>
      </div>
      {cycles.length ? (
        <div className="mt-2 space-y-2.5" data-testid="cycle-entries">
          {cycles.map((c) => (
            <CycleEntry key={c.cycle_id} cycle={c} />
          ))}
        </div>
      ) : (
        <p className="text-[13px] text-foreground mt-1" data-testid="cycle-band-empty">
          No verified cycle eligibility available.
        </p>
      )}
    </section>
  );
}

CycleBand.propTypes = {
  cycle: PropTypes.object,
};

export default function ExamStreamBreakdown({
  streams, examName, examStatus, cycle, cycleEvaluation, streamUnit, eligibleStreamCount, totalStreamCount,
}) {
  const list = Array.isArray(streams) ? streams : [];
  const cycleEntries = Array.isArray(cycle?.cycles) ? cycle.cycles : [];
  const countLabel = eligibleCountLabel(
    eligibleStreamCount, totalStreamCount, streamUnit, cycleEntries[0]?.basis,
  );

  // Stream-less exam with a verified current notification: one exam-level
  // verdict, no stream bands.
  if (cycleEvaluation && list.length === 0) {
    return (
      <div data-testid="exam-stream-breakdown" className="mt-3 pt-3 border-t border-[#E7DECB] space-y-3">
        <CycleEvaluation evaluation={cycleEvaluation} />
      </div>
    );
  }

  // Finding 5 — explicit no-stream-identity state instead of a silent null, so
  // the expanded detail never just vanishes for a streamless exam. Only taken
  // when there is NEITHER a baseline stream NOR any cycle data; a cycle band is
  // never hidden merely because baseline streams are absent (requirement 6).
  if (list.length === 0 && cycleEntries.length === 0) {
    return (
      <div
        data-testid="no-stream-identity"
        className="mt-3 pt-3 border-t border-[#E7DECB] text-[13px] text-foreground"
      >
        This exam has no separate streams — the exam-wide verdict above applies.
      </div>
    );
  }

  const specific = list.filter((s) => isStreamSpecific(s, examStatus));
  const matchesBaseline = list.filter((s) => !isStreamSpecific(s, examStatus));

  return (
    <div
      data-testid="exam-stream-breakdown"
      className="mt-3 pt-3 border-t border-[#E7DECB] space-y-3"
    >
      {countLabel && (
        <p className="text-[13px] font-semibold text-foreground" data-testid="eligible-count-label">{countLabel}</p>
      )}
      {/* Band 1 — Baseline provenance */}
      {list.length > 0 ? (
        <section data-testid="provenance-band-baseline" aria-label="Baseline stream eligibility">
          <div className="flex items-center gap-2">
            <Eyebrow>Streams · baseline</Eyebrow>
            <Pill tone="outline">Baseline</Pill>
          </div>
          <p className="text-[13px] text-foreground mt-1">
            Verdicts below are from each stream's own rules
            {examName ? ` for ${examName}` : ""}. Not confirmed against any cycle.
          </p>

          {specific.length ? (
            <div className="mt-2 space-y-2.5" data-testid="stream-specific-verdicts">
              {GROUPS.map((g) => (
                <StreamGroup
                  key={g.status}
                  label={g.label}
                  status={g.status}
                  streams={specific.filter((s) => s.status === g.status)}
                />
              ))}
            </div>
          ) : (
            <p className="text-[13px] text-foreground mt-2" data-testid="stream-no-specific">
              No stream diverges from the exam-wide verdict yet.
            </p>
          )}

          {matchesBaseline.length > 0 && (
            <div className="mt-2.5" data-testid="stream-inherited">
              <div className="num-mono uppercase text-[13px] tracking-[0.18em] text-foreground">
                Matches the exam-wide baseline
              </div>
              <p className="text-[13px] text-foreground mt-1">
                Same as the exam-level verdict (no divergent stream rule):{" "}
                {matchesBaseline.map(streamLabel).join(", ")}.
              </p>
            </div>
          )}
        </section>
      ) : (
        <section data-testid="provenance-band-baseline" aria-label="Baseline stream eligibility">
          <div className="flex items-center gap-2">
            <Eyebrow>Streams · baseline</Eyebrow>
            <Pill tone="outline">Baseline</Pill>
          </div>
          <p className="text-[13px] text-foreground mt-1" data-testid="baseline-no-streams">
            This exam has no separate streams — the exam-wide verdict above applies.
          </p>
        </section>
      )}

      {/* Band 2 — Real current-cycle provenance (reads only from `cycle`) */}
      <CycleBand cycle={cycle} />
    </div>
  );
}

ExamStreamBreakdown.propTypes = {
  streams: PropTypes.arrayOf(
    PropTypes.shape({
      stream_id: PropTypes.string,
      stream_key: PropTypes.string,
      name: PropTypes.string,
      status: PropTypes.oneOf(["eligible", "conditional", "not_eligible", "unknown"]),
      reasons: PropTypes.arrayOf(PropTypes.string),
      missing_fields: PropTypes.arrayOf(PropTypes.string),
      explanations: PropTypes.arrayOf(PropTypes.string),
      advantages: PropTypes.arrayOf(PropTypes.string),
      has_stream_specific_rules: PropTypes.bool,
    }),
  ),
  examName: PropTypes.string,
  // The exam-wide verdict, used to detect stream divergence when the backend
  // omits `has_stream_specific_rules`.
  examStatus: PropTypes.oneOf(["eligible", "conditional", "not_eligible", "unknown"]),
  // ELIG-1: a stream-less exam's exam-level cycle verdict (null when the exam
  // has streams or no verified current cycle).
  cycleEvaluation: PropTypes.shape({
    status: PropTypes.oneOf(["eligible", "conditional", "not_eligible", "unknown"]),
    reasons: PropTypes.arrayOf(PropTypes.string),
    missing_fields: PropTypes.arrayOf(PropTypes.string),
    explanations: PropTypes.arrayOf(PropTypes.string),
    advantages: PropTypes.arrayOf(PropTypes.string),
  }),
  streamUnit: PropTypes.oneOf(["post", "stream"]),
  eligibleStreamCount: PropTypes.number,
  totalStreamCount: PropTypes.number,
  // Additive current-cycle eligibility payload (frozen backend contract). Read
  // ONLY by Band 2; never substituted for baseline `streams`.
  cycle: PropTypes.shape({
    status: PropTypes.oneOf(["eligible", "conditional", "not_eligible", "unknown"]),
    cycles: PropTypes.arrayOf(
      PropTypes.shape({
        cycle_id: PropTypes.string,
        cycle_name: PropTypes.string,
        year: PropTypes.number,
        // Operational lifecycle state (expected/open/active); cycle metadata,
        // distinct from the verdict `status` below.
        cycle_status: PropTypes.string,
        // ELIG-2: 'current_notification' | 'latest_notification'.
        basis: PropTypes.string,
        notification_date: PropTypes.string,
        // cutoff/source/verified are lifted to cycle level only when every
        // displayed stream agrees (else null); per-stream values always carried.
        cutoff_date: PropTypes.string,
        source_url: PropTypes.string,
        verified_at: PropTypes.string,
        status: PropTypes.oneOf(["eligible", "conditional", "not_eligible", "unknown"]),
        streams: PropTypes.arrayOf(
          PropTypes.shape({
            stream_id: PropTypes.string,
            stream_key: PropTypes.string,
            name: PropTypes.string,
            status: PropTypes.oneOf(["eligible", "conditional", "not_eligible", "unknown"]),
            reasons: PropTypes.arrayOf(PropTypes.string),
            missing_fields: PropTypes.arrayOf(PropTypes.string),
            explanations: PropTypes.arrayOf(PropTypes.string),
            advantages: PropTypes.arrayOf(PropTypes.string),
            cutoff_date: PropTypes.string,
            source_url: PropTypes.string,
            verified_at: PropTypes.string,
          }),
        ),
      }),
    ),
  }),
};

ExamStreamBreakdown.defaultProps = {
  streams: [],
  examName: undefined,
  examStatus: undefined,
  cycle: null,
  cycleEvaluation: null,
  streamUnit: "stream",
  eligibleStreamCount: 0,
  totalStreamCount: 0,
};
