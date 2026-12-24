/**
 * English tab extras (ENG-HUB-1): the grouped tree model, the Daily mix card
 * and the Writing section. One English home: objective practice (grouped
 * tree), the Daily mix and writing all live in Practice's English tab.
 *
 *   englishTreeModel  the PRACTICE-1 tree, regrouped by englishTopicGroups.js
 *                     into parent groups (a Practise button for the whole
 *                     group) with the parajumble alias as one row. It returns
 *                     the same {tree, ready} shape PracticeTopicTree reads, so
 *                     the tree keeps its keyboard model unchanged.
 *   DailyMixCard      a button: ten questions on the shared engine, in
 *                     Practise (POST scope "daily_mix"; the server owns the
 *                     recipe).
 *   WritingSection    Sentence practice (the existing english_writing launch)
 *                     and Answer writing (a link, shown only when the exam has
 *                     verified descriptive English questions).
 */
import React, { useState } from "react";
import PropTypes from "prop-types";
import { Link, useLocation, useNavigate } from "react-router-dom";

import { setAttemptReturnContext } from "../../../pages/study/mocks/attemptReturnContext";
import { groupEnglishTree } from "./englishTopicGroups";
import { DAILY_MIX_BODY, toolModes, usePracticeStart } from "./practiceData";

export const ANSWER_WRITING_ROUTE = "/app/study/answer-writing";
export const SENTENCE_PRACTICE_MODE = "english_writing";

const DAILY_MIX_EMPTY = "No questions are ready for the Daily mix yet.";

const groupNodeId = (id) => `group:${id}`;

/**
 * {tree, ready, targets} for PracticeTopicTree. `targets[rowId]` says what a
 * Practise on that row starts: one topic, or a multi-topic set (a group, or
 * an alias row) with its topic ids.
 */
export function englishTreeModel(tree, ready) {
  const groups = groupEnglishTree(tree, ready);
  const topics = [];
  const targets = {};
  const nodes = groups.map((g) => {
    const gid = groupNodeId(g.id);
    topics.push({ topic_id: gid, practicable: true, bands: g.bands, mastery: null });
    targets[gid] = { scope: "topics", topicIds: g.topicIds, name: g.name };
    g.rows.forEach((r) => {
      topics.push({ topic_id: r.id, practicable: true, bands: r.bands, mastery: r.mastery });
      targets[r.id] = r.isAlias
        ? { scope: "topics", topicIds: r.topicIds, name: r.name }
        : { scope: "topic", topicId: r.id, name: r.name };
    });
    return { topic_id: gid, name: g.name, children: g.rows.map((r) => ({ topic_id: r.id, name: r.name })) };
  });
  const suggested = groups.flatMap((g) => g.rows.filter((r) => r.suggested).map((r) => r.id));
  return { tree: nodes, ready: { topics, suggested }, targets };
}

const CARD =
  "flex min-h-[44px] flex-col items-start gap-0.5 rounded-xl border border-slate-200 bg-white px-4 py-3 text-left hover:border-clay-300 focus:outline-none focus-visible:ring-2 focus-visible:ring-clay-500 disabled:opacity-60";

export function DailyMixCard({ subjectId }) {
  const navigate = useNavigate();
  const location = useLocation();
  const { post, busy } = usePracticeStart(subjectId);
  const [note, setNote] = useState("");

  const start = async () => {
    if (busy) return;
    setNote("");
    const out = await post({ ...DAILY_MIX_BODY });
    if (out.failed) return;
    if (out.noSet || !out.route) {
      setNote(DAILY_MIX_EMPTY);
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

  return (
    <div className="space-y-1">
      <button
        type="button"
        onClick={start}
        disabled={busy}
        aria-busy={busy}
        className={`${CARD} w-full sm:w-auto`}
        data-testid="english-daily-mix"
      >
        <span className="text-sm font-medium text-slate-900">{busy ? "Starting…" : "Start today's Daily mix"}</span>
        <span className="text-xs text-slate-500">Ten questions: your weakest topics, a reading passage and a mix.</span>
      </button>
      {note ? (
        <p className="text-xs text-clay-700" role="status" data-testid="english-daily-mix-note">
          {note}
        </p>
      ) : null}
    </div>
  );
}

DailyMixCard.propTypes = { subjectId: PropTypes.string.isRequired };

export function WritingSection({ subject, answerWriting }) {
  const navigate = useNavigate();
  const subjectId = subject.subject_id;
  const { post, busy } = usePracticeStart(subjectId);
  const [note, setNote] = useState("");
  const sentence = toolModes(subject).find(
    (m) => m.type === SENTENCE_PRACTICE_MODE && m.route_type === "server_launch",
  );

  if (!sentence && !answerWriting) return null;

  const launchSentence = async () => {
    if (busy) return;
    setNote("");
    const out = await post({ mode: sentence.launch_mode, topic_id: sentence.target_topic_id ?? null });
    if (out.failed) return;
    if (out.route) {
      navigate(out.route);
      return;
    }
    setNote("Nothing is ready to start here yet.");
  };

  return (
    <section aria-labelledby="english-writing-heading" className="space-y-2" data-testid="english-writing">
      <h3 id="english-writing-heading" className="text-xs font-semibold uppercase tracking-wide text-slate-500">
        Writing
      </h3>
      <div className="grid gap-2 sm:grid-cols-2">
        {sentence ? (
          <button
            type="button"
            onClick={launchSentence}
            disabled={busy}
            aria-busy={busy}
            className={CARD}
            data-testid="english-writing-sentence"
          >
            <span className="text-sm font-medium text-slate-900">{busy ? "Starting…" : sentence.label || "Sentence practice"}</span>
            <span className="text-xs text-slate-500">Write sentences and get them checked.</span>
          </button>
        ) : null}
        {answerWriting ? (
          <Link to={ANSWER_WRITING_ROUTE} className={CARD} data-testid="english-writing-answer">
            <span className="text-sm font-medium text-slate-900">Answer writing</span>
            <span className="text-xs text-slate-500">Write past descriptive English questions and review your answer.</span>
          </Link>
        ) : null}
      </div>
      {note ? (
        <p className="text-xs text-clay-700" role="status" data-testid="english-writing-note">
          {note}
        </p>
      ) : null}
    </section>
  );
}

WritingSection.propTypes = {
  subject: PropTypes.shape({
    subject_id: PropTypes.string.isRequired,
    practice: PropTypes.shape({ available: PropTypes.bool, modes: PropTypes.array }),
  }).isRequired,
  answerWriting: PropTypes.bool,
};
