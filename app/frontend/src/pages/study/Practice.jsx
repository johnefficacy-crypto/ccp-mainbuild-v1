/**
 * Practice — /app/study/practice (PRACTICE-1). One page for practising every
 * subject in the learner's exam; it replaces the Subjects hub in the same
 * sidebar slot (no new destination).
 *
 *   tabs    one per subject, in /api/study/subjects order (?subject=<id>)
 *   header  the subject's mastery, and its past papers in the PYQ Explorer
 *   section "Practise the whole section" → the setup sheet, scope = subject
 *   tree    topics and microtopics; Practise → the setup sheet (?topic=<id>
 *           opens it on arrival); "Suggested" marks up to three weakest
 *   tools   the subject's launchers, Improvement Lab
 *   English (ENG-HUB-1) the tree is grouped (englishTopicGroups.js) with the
 *           parajumble alias as one row, a Daily mix button sits beside the
 *           section button, and a Writing section follows the tree
 *
 * Nothing starts without the setup sheet. Data: features/study/practice-hub.
 */
import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import PropTypes from "prop-types";
import { Link, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { Layers } from "lucide-react";

import useApiCollection from "../../lib/hooks/useApiCollection";
import { EmptyState, ErrorState, LoadingSkeleton } from "../../shared/ui/core";
import { ExamNotReadyGate } from "../../features/study/components/ExamNotReady";
import useTargetExam, { examIntelligenceHref } from "../../features/study/hooks/useTargetExam";
import PracticeTopicTree from "../../features/study/practice-hub/PracticeTopicTree";
import PracticeSetupSheet from "../../features/study/practice-hub/PracticeSetupSheet";
import PracticeTools from "../../features/study/practice-hub/PracticeTools";
import {
  DailyMixCard,
  englishTreeModel,
  WritingSection,
} from "../../features/study/practice-hub/EnglishPractice";
import { ENGLISH_SUBJECT_ID } from "../../features/study/practice-hub/englishSubject";
import {
  NO_SET_COPY,
  startBody,
  subjectTabs,
  usePracticeStart,
  usePracticeTopics,
} from "../../features/study/practice-hub/practiceData";
import { setAttemptReturnContext } from "./mocks/attemptReturnContext";

const tabId = (id) => `practice-tab-${id}`;
const panelId = (id) => `practice-panel-${id}`;

function findNode(tree, id) {
  for (const node of tree || []) {
    if (node.topic_id === id) return node;
    const kid = (node.children || []).find((c) => c.topic_id === id);
    if (kid) return kid;
  }
  return null;
}

function SubjectPanel({ subject, targetExamSlug, topicParam, onTopicHandled }) {
  const navigate = useNavigate();
  const location = useLocation();
  const subjectId = subject.subject_id;
  const isCurrentAffairs = subject.kind === "current_affairs";
  const isEnglish = subjectId === ENGLISH_SUBJECT_ID;
  const { status, tree, ready, refresh } = usePracticeTopics(isCurrentAffairs ? null : subjectId);
  const english = useMemo(
    () => (isEnglish && status === "ready" ? englishTreeModel(tree, ready) : null),
    [isEnglish, status, tree, ready],
  );
  const { post, busy } = usePracticeStart(subjectId);
  const [target, setTarget] = useState(null);
  const [note, setNote] = useState("");
  const handledRef = useRef(null);

  const openSheet = useCallback(
    (next) => {
      setNote("");
      setTarget({ subjectName: subject.subject, ...next });
    },
    [subject.subject],
  );

  // ?topic=<id> opens the sheet once the tab's readiness is in — only for a
  // topic that can start. A topic that cannot is simply not opened.
  useEffect(() => {
    if (status !== "ready" || !topicParam || handledRef.current === topicParam) return;
    handledRef.current = topicParam;
    const info = (ready?.topics || []).find((t) => t.topic_id === topicParam);
    const node = findNode(tree, topicParam);
    if (info?.practicable && node) {
      openSheet({ scope: "topic", topicId: topicParam, topicName: node.name, bands: info.bands || [] });
    }
  }, [status, topicParam, ready, tree, openSheet]);

  const close = () => {
    setTarget(null);
    setNote("");
    if (topicParam) onTopicHandled();
  };

  const start = async (choice) => {
    setNote("");
    const out = await post(
      startBody({ topicId: target.topicId, topicIds: target.topicIds, scope: target.scope, ...choice }),
    );
    if (out.failed) return;
    if (out.noSet || !out.route) {
      setNote(NO_SET_COPY);
      return;
    }
    if (out.attempt_id) {
      setAttemptReturnContext(out.attempt_id, {
        return_to: `${location.pathname}?subject=${encodeURIComponent(subjectId)}`,
        source_label: "Back to Practice",
      });
    }
    navigate(out.route);
  };

  const pastPapersHref =
    targetExamSlug && !isCurrentAffairs
      ? examIntelligenceHref(targetExamSlug, { section: "pyq-explorer", subjectId })
      : null;
  const section = ready?.section;

  return (
    <div
      role="tabpanel"
      id={panelId(subjectId)}
      aria-labelledby={tabId(subjectId)}
      className="space-y-5"
      data-testid={`practice-panel-${subjectId}`}
    >
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div className="min-w-0 space-y-1">
          <h2 className="font-heading text-2xl text-slate-900">{subject.subject}</h2>
          {isCurrentAffairs ? (
            <p className="text-sm text-slate-600">Weekly practice · current affairs</p>
          ) : (
            <div className="flex items-center gap-3" data-testid={`practice-mastery-${subjectId}`}>
              <div className="h-2 w-40 overflow-hidden rounded-full bg-slate-100" aria-hidden="true">
                <div className="h-full rounded-full bg-clay-500" style={{ width: `${Math.max(0, Math.min(100, subject.progress || 0))}%` }} />
              </div>
              <span className="text-sm text-slate-600">{subject.progress || 0}% mastery</span>
            </div>
          )}
        </div>
        {pastPapersHref ? (
          <Link
            to={pastPapersHref}
            className="inline-flex min-h-[44px] items-center text-sm font-medium text-slate-600 underline underline-offset-2 hover:text-slate-900"
            data-testid={`subject-past-papers-${subjectId}`}
          >
            Past papers
          </Link>
        ) : null}
      </header>

      {isCurrentAffairs ? null : status === "loading" ? (
        <LoadingSkeleton />
      ) : status === "error" ? (
        <ErrorState message="Couldn't load this subject's topics." onRetry={refresh} />
      ) : (
        <>
          {section?.practicable ? (
            <div className="flex flex-wrap items-start gap-3">
              <button
                type="button"
                onClick={() => openSheet({ scope: "subject", bands: section.bands || [] })}
                className="btn btn-primary min-h-[44px]"
                data-testid={`practice-section-${subjectId}`}
              >
                Practise the whole section
              </button>
              {english ? <DailyMixCard subjectId={subjectId} /> : null}
            </div>
          ) : null}
          <PracticeTopicTree
            key={subjectId}
            subjectName={subject.subject}
            tree={english ? english.tree : tree}
            ready={english ? english.ready : ready}
            focusTopicId={topicParam}
            onPractise={(t) => {
              const to = english?.targets[t.topic_id];
              if (to && to.scope === "topics") {
                openSheet({ scope: "topics", topicId: t.topic_id, topicIds: to.topicIds, topicName: to.name, bands: t.bands });
                return;
              }
              openSheet({ scope: "topic", topicId: t.topic_id, topicName: t.name, bands: t.bands });
            }}
          />
          {english ? <WritingSection subject={subject} answerWriting={Boolean(ready?.answer_writing)} /> : null}
        </>
      )}

      <PracticeTools subject={subject} />

      <PracticeSetupSheet target={target} onClose={close} onStart={start} busy={busy} note={note} />
    </div>
  );
}

SubjectPanel.propTypes = {
  subject: PropTypes.shape({
    subject_id: PropTypes.string.isRequired,
    subject: PropTypes.string,
    kind: PropTypes.string,
    progress: PropTypes.number,
    practice: PropTypes.object,
  }).isRequired,
  targetExamSlug: PropTypes.string,
  topicParam: PropTypes.string,
  onTopicHandled: PropTypes.func.isRequired,
};

export default function Practice() {
  const { items, status, refresh } = useApiCollection("/api/study/subjects");
  const { exam: targetExam } = useTargetExam();
  const [params, setParams] = useSearchParams();
  const tabs = useMemo(() => subjectTabs(items), [items]);
  const tabRefs = useRef({});

  const wanted = params.get("subject");
  const active = tabs.find((t) => t.subject_id === wanted) || tabs[0] || null;
  const topicParam = active && active.subject_id === wanted ? params.get("topic") : null;

  const select = (id, focus = false) => {
    setParams({ subject: id }, { replace: true });
    if (focus) tabRefs.current[id]?.focus();
  };

  const onTabKey = (event, idx) => {
    const last = tabs.length - 1;
    const to = { ArrowRight: idx === last ? 0 : idx + 1, ArrowLeft: idx === 0 ? last : idx - 1, Home: 0, End: last }[event.key];
    if (to === undefined) return;
    event.preventDefault();
    select(tabs[to].subject_id, true);
  };

  return (
    <section className="space-y-5" data-testid="practice-page">
      <h1 className="font-heading text-3xl">Practice</h1>

      {status === "loading" ? (
        <LoadingSkeleton />
      ) : status === "error" ? (
        <ErrorState message="Couldn't load your subjects." onRetry={refresh} />
      ) : !tabs.length ? (
        <ExamNotReadyGate loadingFallback={<LoadingSkeleton />}>
          <EmptyState
            icon={Layers}
            title="No subjects yet"
            description="Your subjects appear here once your exam's syllabus is set."
          />
        </ExamNotReadyGate>
      ) : (
        <>
          <div
            role="tablist"
            aria-label="Subjects"
            className="-mx-1 flex gap-1 overflow-x-auto border-b border-slate-200 px-1"
            data-testid="practice-tabs"
          >
            {tabs.map((t, idx) => {
              const selected = t.subject_id === active.subject_id;
              return (
                <button
                  key={t.subject_id}
                  type="button"
                  role="tab"
                  id={tabId(t.subject_id)}
                  aria-selected={selected}
                  aria-controls={panelId(t.subject_id)}
                  tabIndex={selected ? 0 : -1}
                  ref={(el) => {
                    tabRefs.current[t.subject_id] = el;
                  }}
                  onClick={() => select(t.subject_id)}
                  onKeyDown={(e) => onTabKey(e, idx)}
                  className={`min-h-[44px] shrink-0 whitespace-nowrap border-b-2 px-4 text-sm focus:outline-none focus-visible:ring-2 focus-visible:ring-clay-500 ${
                    selected ? "border-clay-600 font-semibold text-slate-900" : "border-transparent text-slate-600 hover:text-slate-900"
                  }`}
                  data-testid={tabId(t.subject_id)}
                >
                  {t.subject}
                </button>
              );
            })}
          </div>
          <SubjectPanel
            key={active.subject_id}
            subject={active}
            targetExamSlug={targetExam?.slug || null}
            topicParam={topicParam}
            onTopicHandled={() => setParams({ subject: active.subject_id }, { replace: true })}
          />
        </>
      )}
    </section>
  );
}
