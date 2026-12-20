import React, { useState } from "react";
import PropTypes from "prop-types";
import { Link, useNavigate } from "react-router-dom";
import { Layers } from "lucide-react";

import { api } from "../../lib/api";
import useApiAction from "../../lib/hooks/useApiAction";
import useApiCollection from "../../lib/hooks/useApiCollection";
import { LoadingSkeleton, EmptyState, ErrorState } from "../../shared/ui/core";
import { TopicRadarChart } from "./components/reports";
import SubjectTopicTree from "../../features/study/components/SubjectTopicTree";
import { ExamNotReadyGate } from "../../features/study/components/ExamNotReady";
import useTargetExam, { examIntelligenceHref } from "../../features/study/hooks/useTargetExam";

const TREND_LABEL = { up: "↑ improving", down: "↓ declining", flat: "→ steady" };

const NO_PRACTICE_COPY = "No verified practice set yet";

// GA weekly current-affairs launch outcomes that have no runnable attempt this cycle.
// The backend returns 200 with an `outcome` (and no `route`) rather than a hard error,
// so the card shows a calm inline note instead of the generic error toast.
const CA_STATE_COPY = {
  no_bundle: "No current-affairs set is published for your exam yet. Check back soon.",
  empty_bundle: "This week's current-affairs set has no questions yet.",
  bundle_degraded: "This week's current-affairs set is being refreshed. Check back soon.",
  already_submitted: "You've already completed this week's current-affairs practice.",
};

// A subject card: keeps the mastery summary line (progress / weak / topics +
// trend) and, below it, renders the subject's practice modes. Server-launch
// modes POST the launch endpoint through useApiAction and navigate to the
// returned route; an expected 409 (empty/unprojected pool) is caught inside the
// action and surfaced as a calm inline note rather than the generic error toast
// (mirrors PyqExplorerSection.startPaperPractice). Client-route modes are plain
// react-router links — no POST.
function SubjectPracticeCard({ subject, targetExamSlug = null }) {
  const navigate = useNavigate();
  const { run, busy } = useApiAction();
  const [practiceError, setPracticeError] = useState("");
  const [pendingMode, setPendingMode] = useState(null);

  const subjectId = subject.subject_id || subject.subject;
  const practice = subject.practice || {};
  const modes = practice.available && Array.isArray(practice.modes) ? practice.modes : [];
  // GA current-affairs is bundle-driven and has NO mastery (domain rule) — render a
  // cadence subline instead of the mastery/weak/topics summary.
  const isCurrentAffairs = subject.kind === "current_affairs";

  // In-place topic drill-down (no new nav surface, per the no-new-surface rule):
  // lazily fetch the subject's topic → microtopic tree on first expand from
  // GET /api/study/subjects/{subject_id}/topics (PR #1032). GA has no topic tree.
  const canDrillDown = !isCurrentAffairs && !!subject.subject_id;
  // PYQ-NAV-1 (N4): one click to this subject's past papers in the target
  // exam's PYQ Explorer. Only with a target exam slug and a real subject id
  // (GA current-affairs is a virtual subject); no PYQ read decides it.
  const pastPapersHref =
    targetExamSlug && canDrillDown
      ? examIntelligenceHref(targetExamSlug, {
        section: "pyq-explorer",
        subjectId: subject.subject_id,
      })
      : null;
  const [showTopics, setShowTopics] = useState(false);
  const [topicTree, setTopicTree] = useState(null);
  const [treeStatus, setTreeStatus] = useState("idle"); // idle | loading | ready | error

  const loadTopics = async () => {
    setTreeStatus("loading");
    try {
      const res = await api.get(
        `/api/study/subjects/${encodeURIComponent(subject.subject_id)}/topics`,
      );
      setTopicTree(Array.isArray(res?.topics) ? res.topics : []);
      setTreeStatus("ready");
    } catch {
      setTreeStatus("error");
    }
  };

  const toggleTopics = () => {
    const next = !showTopics;
    setShowTopics(next);
    // Fetch once on first open; re-fetch only after a prior error.
    if (next && (treeStatus === "idle" || treeStatus === "error")) loadTopics();
  };

  const launch = async (mode) => {
    if (busy) return;
    setPendingMode(mode.type);
    setPracticeError("");
    await run({
      action: async () => {
        try {
          return await api.post(`/api/study/subjects/${subjectId}/practice/start`, {
            mode: mode.launch_mode,
            topic_id: mode.target_topic_id ?? null,
          });
        } catch (e) {
          // An expected empty-pool 409 (no eligible prompt / no verified PYQ set) is a
          // calm "no practice" note. An integrity/authority conflict (CA bundle race or
          // corrupted freeze) is NOT — let it surface as a real error toast, not
          // availability copy.
          if (e?.status === 409 && e?.code !== "ca_integrity_conflict") {
            return { noPractice: true };
          }
          throw e;
        }
      },
      onSuccess: (out) => {
        if (out?.noPractice) {
          setPracticeError(`${NO_PRACTICE_COPY}.`);
          return;
        }
        if (out?.route) {
          navigate(out.route);
          return;
        }
        // GA current-affairs: a non-route outcome (no_bundle/empty/degraded/…) maps to
        // a specific calm note; any other routeless response falls back to the default.
        if (out?.outcome && CA_STATE_COPY[out.outcome]) {
          setPracticeError(CA_STATE_COPY[out.outcome]);
          return;
        }
        setPracticeError(`${NO_PRACTICE_COPY}.`);
      },
      errorMessage: "Couldn't start practice. Please try again.",
    });
    setPendingMode(null);
  };

  return (
    <div className="rounded border p-3 text-left" data-testid={`subject-card-${subjectId}`}>
      <div className="flex items-center justify-between">
        <span className="font-medium">{subject.subject}</span>
        {isCurrentAffairs ? null : (
          <span className="text-xs text-slate-500">
            {TREND_LABEL[subject.trend] || subject.trend}
          </span>
        )}
      </div>
      <div className="text-sm text-slate-600">
        {isCurrentAffairs
          ? "Weekly practice · current-affairs only, no mastery"
          : `${subject.progress}% mastery · ${subject.weak_count} weak · ${subject.locked_topics} topics`}
      </div>

      <div className="mt-3 flex flex-wrap gap-2">
        {modes.length === 0 ? (
          <span
            className="text-xs text-slate-500"
            data-testid={`practice-${subjectId}-none`}
          >
            {NO_PRACTICE_COPY}
          </span>
        ) : (
          modes.map((mode) =>
            mode.route_type === "client_route" ? (
              <Link
                key={mode.type}
                to={mode.route}
                className="btn btn-ghost text-xs"
                data-testid={`practice-${subjectId}-${mode.type}`}
              >
                {mode.label}
              </Link>
            ) : (
              <button
                key={mode.type}
                type="button"
                onClick={() => launch(mode)}
                disabled={busy}
                aria-busy={busy && pendingMode === mode.type}
                className="btn btn-ghost text-xs disabled:opacity-40"
                data-testid={`practice-${subjectId}-${mode.type}`}
              >
                {busy && pendingMode === mode.type ? "Starting…" : mode.label}
              </button>
            ),
          )
        )}
      </div>

      {pastPapersHref ? (
        <Link
          to={pastPapersHref}
          className="mt-2 inline-block text-xs font-medium text-slate-600 underline underline-offset-2 hover:text-slate-900"
          data-testid={`subject-past-papers-${subjectId}`}
        >
          Past papers
        </Link>
      ) : null}

      {practiceError ? (
        <p
          className="mt-2 text-xs text-clay-700"
          data-testid={`practice-${subjectId}-notice`}
          role="status"
        >
          {practiceError}
        </p>
      ) : null}

      {canDrillDown ? (
        <div className="mt-3 border-t border-slate-100 pt-2">
          <button
            type="button"
            onClick={toggleTopics}
            aria-expanded={showTopics}
            className="text-xs font-medium text-slate-600 hover:text-slate-900"
            data-testid={`subject-topics-toggle-${subjectId}`}
          >
            {showTopics ? "Hide topics" : "Show topics"}
          </button>
          {showTopics ? (
            <SubjectTopicTree
              topics={topicTree}
              loading={treeStatus === "loading"}
              error={treeStatus === "error"}
              onRetry={loadTopics}
            />
          ) : null}
        </div>
      ) : null}
    </div>
  );
}

SubjectPracticeCard.propTypes = {
  subject: PropTypes.shape({
    subject_id: PropTypes.string,
    subject: PropTypes.string,
    kind: PropTypes.string,
    progress: PropTypes.number,
    trend: PropTypes.string,
    weak_count: PropTypes.number,
    locked_topics: PropTypes.number,
    practice: PropTypes.shape({
      available: PropTypes.bool,
      modes: PropTypes.arrayOf(
        PropTypes.shape({
          type: PropTypes.string,
          label: PropTypes.string,
          target_topic_id: PropTypes.string,
          route_type: PropTypes.oneOf(["server_launch", "client_route"]),
          route: PropTypes.string,
          launch_mode: PropTypes.string,
        }),
      ),
    }),
  }).isRequired,
  targetExamSlug: PropTypes.string,
};

/**
 * SYL-GROUP-1: consecutive cards sharing a paper heading, in server order.
 * The server already sorts by paper, so grouping never reorders cards.
 */
export function groupSubjectItems(items) {
  const groups = [];
  for (const item of items) {
    const key = item.group_key || `subject:${item.subject_id || item.subject}`;
    const last = groups[groups.length - 1];
    if (last && last.key === key) {
      last.items.push(item);
    } else {
      groups.push({
        key,
        type: item.group_type || "subject",
        label: item.group_label || item.subject,
        items: [item],
      });
    }
  }
  return groups;
}

function cardKey(subject) {
  return `${subject.group_key || ""}|${subject.subject_id || subject.subject}`;
}

export default function Subjects() {
  const { items, status, refresh } = useApiCollection("/api/study/subjects");
  const { exam: targetExam } = useTargetExam();
  const targetExamSlug = targetExam?.slug || null;

  const radar = items
    // GA current-affairs has no mastery (domain rule) — never plot it on the mastery
    // radar, where progress:0 would misread as a 0%-mastery subject.
    .filter((i) => i.kind !== "current_affairs")
    // A subject can sit under two papers (Prelims and Mains); plot it once.
    .filter(
      (i, idx, all) =>
        all.findIndex((j) => (j.subject_id || j.subject) === (i.subject_id || i.subject)) === idx,
    )
    .slice(0, 10)
    .map((i) => ({ topic: i.subject || i.subject_id, mastery: i.progress || 0 }));

  return (
    <section className="space-y-4" data-testid="subjects-page">
      <h1 className="font-heading text-3xl">Subject practice hub</h1>

      {status === "loading" ? (
        <LoadingSkeleton />
      ) : status === "error" ? (
        <ErrorState
          message="Couldn't load your subjects."
          onRetry={refresh}
        />
      ) : status === "empty" ? (
        <ExamNotReadyGate loadingFallback={<LoadingSkeleton />}>
          <EmptyState
            icon={Layers}
            title="No subjects yet"
            description="Your subject mastery will appear here once you start practicing."
          />
        </ExamNotReadyGate>
      ) : (
        <>
          <TopicRadarChart data={radar} loading={false} />
          {items.some((i) => i.group_type === "section") ? (
            groupSubjectItems(items).map((group) => (
              <div key={group.key} className="space-y-2" data-testid="subject-paper-group">
                <h2 className="font-heading text-lg text-neutral-900">{group.label}</h2>
                <div className="grid md:grid-cols-2 gap-3">
                  {group.items.map((subject) => (
                    <SubjectPracticeCard
                      key={cardKey(subject)}
                      subject={subject}
                      targetExamSlug={targetExamSlug}
                    />
                  ))}
                </div>
              </div>
            ))
          ) : (
            <div className="grid md:grid-cols-2 gap-3">
              {items.map((subject) => (
                <SubjectPracticeCard
                      key={cardKey(subject)}
                      subject={subject}
                      targetExamSlug={targetExamSlug}
                    />
              ))}
            </div>
          )}
        </>
      )}
    </section>
  );
}
