import React, { useEffect, useMemo, useState } from "react";
import { Layers } from "lucide-react";
import PropTypes from "prop-types";

import { api } from "../../lib/api";

/**
 * Paper composition — what ONE paper was made of, by topic.
 *
 * A different question from the reachability trend, off a different column, so
 * it carries its own eligibility: a paper qualifies here when its questions
 * carry verified primary topic tags, whether or not difficulty was ever
 * assessed. As of 2026-09-04 that excludes three of the four CSAT papers and
 * most of Mains, which render the empty state rather than an empty chart.
 *
 * A RANKED LIST OF BARS, NOT A PIE. A pie with twenty-plus slices is
 * unreadable, and these are counts of questions — what happened to be asked,
 * not a budget someone allocated. Each row carries the topic's name, its
 * question count and its share of the paper; the ten largest topics are listed
 * and the remainder collapse into a single "Other topics" row, so a long tail
 * of one-question topics cannot bury the ones that made up the paper.
 *
 * NO INTERNAL STATE. Tagging coverage, tag roles and the shape of the topic
 * tree are the platform's to-do list, not something an aspirant can act on, so
 * none of it is rendered. A paper whose breakdown covers only part of it says
 * so once, quietly, at the bottom — how many questions the list is based on,
 * and nothing about what is missing or why.
 */

const BAR_COLOR = "#54794E";
const OTHER_COLOR = "#94B28A";
export const TOP_TOPIC_COUNT = 10;

/**
 * Topics ranked by question count, cut to the top ten plus one "Other" row.
 *
 * `total` is the paper's question count, so a share reads as "% of paper" even
 * when only part of the paper has a breakdown. Ties break on name so the order
 * does not shuffle between reads.
 */
export function rankedTopicRows(groups, total, limit = TOP_TOPIC_COUNT) {
  const ranked = (groups || [])
    .map((g) => ({
      key: g.topic_id,
      label: g.topic_name || g.topic_id,
      questions: Number(g.questions) || 0,
    }))
    .sort((a, b) => b.questions - a.questions || String(a.label).localeCompare(String(b.label)));
  const top = ranked.slice(0, limit);
  const rest = ranked.slice(limit);
  const rows = top.map((r) => ({ ...r, other: false }));
  if (rest.length > 0) {
    rows.push({
      key: "__other__",
      label: `Other topics (${rest.length})`,
      questions: rest.reduce((sum, r) => sum + r.questions, 0),
      other: true,
    });
  }
  const sum = ranked.reduce((n, r) => n + r.questions, 0);
  const denominator = Number(total) > 0 ? Number(total) : sum;
  return rows.map((r) => ({
    ...r,
    percent: denominator > 0 ? Math.round((r.questions / denominator) * 100) : 0,
  }));
}

function CardShell({ testId, children }) {
  return (
    <div className="soft-card rounded-2xl p-5" data-testid={testId}>
      <div className="flex items-center gap-2">
        <Layers className="h-4 w-4 text-clay-500" />
        <div>
          <div className="text-[11px] uppercase tracking-[0.22em] text-muted-foreground font-semibold">
            Paper composition · by topic
          </div>
          <div className="font-heading text-lg font-semibold mt-0.5">
            What this paper was made of
          </div>
        </div>
      </div>
      {children}
    </div>
  );
}

export default function PaperCompositionCard({ paperId = null, paperLabel = null }) {
  const [payload, setPayload] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    if (!paperId) {
      setPayload(null);
      return undefined;
    }
    setLoading(true);
    api
      .get(`/api/exam-intelligence/pyq-papers/${paperId}/composition`)
      .then((d) => {
        if (cancelled) return;
        setPayload(d);
        setError("");
      })
      .catch((e) => {
        if (cancelled) return;
        setPayload(null);
        setError(e?.message || "Failed to load the paper composition.");
      })
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [paperId]);

  const groups = useMemo(
    () => (Array.isArray(payload?.groups) ? payload.groups : []),
    [payload]
  );
  const rows = useMemo(
    () => rankedTopicRows(groups, payload?.total_questions),
    [groups, payload]
  );

  if (!paperId) return null;

  if (loading) {
    return (
      <CardShell testId="paper-composition-loading">
        <div className="mt-4 text-sm text-muted-foreground" aria-busy="true">
          Loading the topic breakdown…
        </div>
      </CardShell>
    );
  }

  if (error) {
    return (
      <CardShell testId="paper-composition-error">
        <p className="mt-4 text-sm text-muted-foreground" role="alert">
          {error}
        </p>
      </CardShell>
    );
  }

  if (groups.length === 0) {
    return (
      <CardShell testId="paper-composition-empty">
        <p className="mt-4 text-sm text-muted-foreground">
          No topic breakdown is available for{" "}
          {paperLabel ? paperLabel : "this paper"} yet.
        </p>
      </CardShell>
    );
  }

  // Said once, at the bottom, and only when it applies. Never what is missing.
  const partial =
    payload.total_questions > 0 &&
    payload.tagged_questions < payload.total_questions;

  // Bars scale to the largest row, so the list fills its width whatever the
  // paper's size.
  const maxQuestions = rows.reduce((m, r) => Math.max(m, r.questions), 0) || 1;

  return (
    <CardShell testId="paper-composition-card">
      <ol className="mt-4 space-y-2.5" data-testid="paper-composition-chart">
        {rows.map((r) => (
          <li
            key={r.key}
            data-testid={
              r.other ? "paper-composition-other" : `paper-composition-row-${r.key}`
            }
          >
            <div className="flex items-baseline justify-between gap-3 text-xs">
              <span
                className={`min-w-0 truncate ${r.other ? "text-muted-foreground" : "font-medium"}`}
                title={r.label}
              >
                {r.label}
              </span>
              <span className="shrink-0 text-muted-foreground">
                {r.questions} {r.questions === 1 ? "question" : "questions"} · {r.percent}%
              </span>
            </div>
            <div className="mt-1 h-2 w-full rounded bg-clay-50" aria-hidden="true">
              <div
                className="h-full rounded"
                style={{
                  width: `${(r.questions / maxQuestions) * 100}%`,
                  backgroundColor: r.other ? OTHER_COLOR : BAR_COLOR,
                }}
              />
            </div>
          </li>
        ))}
      </ol>

      {partial ? (
        <p
          className="mt-3 text-[11px] leading-relaxed text-muted-foreground"
          data-testid="paper-composition-basis"
        >
          Based on {payload.tagged_questions} of {payload.total_questions}{" "}
          questions.
        </p>
      ) : null}
    </CardShell>
  );
}

PaperCompositionCard.propTypes = {
  /** A verified pyq_paper id. Composition is per paper, never per exam. */
  paperId: PropTypes.string,
  /** Display name for the paper, used only in the empty state. */
  paperLabel: PropTypes.string,
};
