import React, { useEffect, useRef, useState } from "react";
import PropTypes from "prop-types";
import { useNavigate } from "react-router-dom";
import { X } from "lucide-react";

import { api } from "../../../../lib/api";
import useApiAction from "../../../../lib/hooks/useApiAction";
import {
  FlagBadge,
  StateChip,
} from "../../../../pages/study/components/roadmap/SyllabusRoadmap";
import { setAttemptReturnContext } from "../../../../pages/study/mocks/attemptReturnContext";
import { NoteBlockList } from "../../topic-note/NoteBlocks";
import { NoteMediaContext } from "../../topic-note/NoteImage";
import useTopicNote from "../../topic-note/useTopicNote";
import { PLEX } from "./TopicPicker";
import { PRACTICE_NONE, attemptRoute, resolveTopicPractice } from "./topicPractice";
import useDialogFocus from "./useDialogFocus";

export const ARRANGE_RETURN = "/app/study/plan?tab=arrange";
export const READ_NOTES_NONE = "No revision notes for this topic yet.";
export const MY_NOTES_NONE = "You haven't written any notes on this topic.";
export const NOTES_PENDING = "Checking…";
export const NOTES_UNAVAILABLE = "Notes are unavailable right now.";
export const TOPIC_UNAVAILABLE = "This topic's details are unavailable right now.";
export const MOVE_NONE = "There is no other day to move it to.";
export const PRACTICE_ERROR = "Couldn't start practice. Try again.";
export const PRACTICE_NAME =
  "Practice — opens a full-screen session and leaves this week view";

/**
 * The aspirant's own notes on one topic. A background read for a read-only
 * panel: it blocks nothing, and a failure disables one button with a reason.
 */
function usePersonalNotes(topicId) {
  const [state, setState] = useState({ status: "loading", notes: [] });
  useEffect(() => {
    let cancelled = false;
    setState({ status: "loading", notes: [] });
    api
      .get("/api/notes?limit=500")
      .then((data) => {
        if (cancelled) return;
        const notes = (Array.isArray(data?.notes) ? data.notes : []).filter(
          (n) => n && String(n.topic_id || "") === String(topicId),
        );
        setState({ status: "ready", notes });
      })
      .catch(() => {
        if (!cancelled) setState({ status: "error", notes: [] });
      });
    return () => {
      cancelled = true;
    };
  }, [topicId]);
  return state;
}

/** What the topic's subject offers in the practice hub; null until known. */
function useSubjectModes(subjectId) {
  const [modes, setModes] = useState(null);
  useEffect(() => {
    if (!subjectId) return undefined;
    let cancelled = false;
    // Background read: PYQ practice does not depend on it (topicPractice.js).
    api
      .get("/api/study/subjects")
      .then((data) => {
        if (cancelled) return;
        const subject = (Array.isArray(data?.items) ? data.items : []).find(
          (s) => String(s.subject_id) === String(subjectId),
        );
        setModes(subject?.practice?.modes || []);
      })
      .catch(() => {
        if (!cancelled) setModes([]);
      });
    return () => {
      cancelled = true;
    };
  }, [subjectId]);
  return modes;
}

function formatDay(iso) {
  const date = iso ? new Date(iso) : null;
  if (!date || Number.isNaN(date.getTime())) return null;
  return date.toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
}

/** One action: a button, and — when it is off — the reason, in text. */
function Action({ id, label, ariaLabel, reason, pressed, busy, onClick, tone = "default" }) {
  const reasonId = `sheet-${id}-reason`;
  const off = Boolean(reason);
  return (
    <div data-testid={`sheet-action-${id}`}>
      <button
        type="button"
        data-testid={`sheet-${id}`}
        aria-label={ariaLabel}
        aria-pressed={pressed}
        aria-describedby={off ? reasonId : undefined}
        disabled={off || busy}
        onClick={onClick}
        className={
          "w-full rounded-lg border px-3 py-2 text-left text-[13.5px] font-medium focus:outline-none focus-visible:ring-2 focus-visible:ring-[#2E2218] disabled:cursor-not-allowed disabled:opacity-55 " +
          (tone === "danger"
            ? "border-rose-300 bg-white text-rose-800 hover:bg-rose-50"
            : pressed
              ? "border-[#2E2218] bg-[#2E2218] text-white"
              : "border-[#E7DECB] bg-white text-[#2E2218] hover:bg-[#F3EADB]")
        }
      >
        {label}
      </button>
      {off ? (
        <p id={reasonId} data-testid={reasonId} className="mt-1 text-[11.5px] text-clay-700">
          {reason}
        </p>
      ) : null}
    </div>
  );
}
Action.propTypes = {
  id: PropTypes.string.isRequired,
  label: PropTypes.node.isRequired,
  ariaLabel: PropTypes.string,
  reason: PropTypes.string,
  pressed: PropTypes.bool,
  busy: PropTypes.bool,
  onClick: PropTypes.func,
  tone: PropTypes.oneOf(["default", "danger"]),
};

function AuthoredNotes({ notes, topicId = null }) {
  return (
    <div data-testid="sheet-authored-notes" className="space-y-6">
      {notes.map((note) => (
        <article key={note.card_id || note.card_code} className="space-y-3">
          <h4 className="font-heading text-[17px] leading-snug text-[#2E2218]">{note.title}</h4>
          {note.one_line ? <p className="text-[13.5px] text-clay-800">{note.one_line}</p> : null}
          {(note.sections || []).map((section) => (
            <section key={section.key} className="space-y-2">
              <h5 className="font-heading text-[15px] text-[#2E2218]">{section.title}</h5>
              <NoteMediaContext.Provider value={topicId ? { topicId, cardCode: note.card_code } : null}>
                <NoteBlockList blocks={section.blocks} />
              </NoteMediaContext.Provider>
            </section>
          ))}
        </article>
      ))}
    </div>
  );
}
AuthoredNotes.propTypes = { notes: PropTypes.array.isRequired, topicId: PropTypes.string };

function PersonalNotes({ notes }) {
  return (
    <div data-testid="sheet-personal-notes" className="space-y-4">
      {notes.map((note) => (
        <article key={note.id} className="rounded-lg border border-[#E7DECB] bg-white p-3">
          <h4 className="font-heading text-[15px] leading-snug text-[#2E2218]">{note.title}</h4>
          <p className="mt-1.5 whitespace-pre-wrap text-[13.5px] leading-relaxed text-clay-800">
            {note.body}
          </p>
        </article>
      ))}
    </div>
  );
}
PersonalNotes.propTypes = { notes: PropTypes.array.isRequired };

/**
 * PLAN-PICK-1 — what a placed card opens.
 *
 * A sheet, not a navigation: the board stays mounted underneath, so reading a
 * note never costs the aspirant their week. Notes — the authored revision
 * notes and their own — render here. Practice is the one action that leaves,
 * because it is timed and wants the whole screen; its accessible name says so.
 *
 * Everything shown is an existing read: the topic page's payload for state,
 * notes and practice readiness, the notes list for personal notes. Nothing is
 * edited from here.
 */
export default function TopicCardSheet({ task, days, busy, onMove, onRemove, onClose }) {
  const panelRef = useRef(null);
  const closeRef = useRef(null);
  const navigate = useNavigate();
  const { run, busy: starting } = useApiAction();
  const topicId = task.topic_id;

  const topic = useTopicNote(topicId);
  const personal = usePersonalNotes(topicId);
  const subjectId = topic.data?.topic?.subject?.id || task.subject_id || null;
  const subjectModes = useSubjectModes(topic.status === "ready" ? subjectId : null);

  const [panel, setPanel] = useState(null); // null | "authored" | "personal"
  const [practiceError, setPracticeError] = useState("");
  const otherDays = days.filter((d) => d.date !== task.scheduled_date);
  const [moveTo, setMoveTo] = useState(otherDays[0]?.date || "");

  useDialogFocus(panelRef);
  useEffect(() => {
    closeRef.current?.focus();
  }, []);

  const state = topic.data?.state || null;
  const authored = topic.data?.notes || [];
  const name = topic.data?.topic?.name || task.topic || task.title;
  const subjectName = topic.data?.topic?.subject?.name || task.subject || "";
  const lastPractised = formatDay(state?.last_practiced);
  const topicFailed = topic.status !== "loading" && topic.status !== "ready";

  const practice =
    topic.status === "ready"
      ? resolveTopicPractice({
          topicId,
          subjectId,
          topicPractice: topic.data?.practice || { kind: "none" },
          subjectModes,
        })
      : resolveTopicPractice({ topicPractice: topicFailed ? { kind: "none" } : null });

  const readReason =
    topic.status === "loading"
      ? NOTES_PENDING
      : topicFailed
        ? NOTES_UNAVAILABLE
        : authored.length === 0
          ? READ_NOTES_NONE
          : "";
  const myReason =
    personal.status === "loading"
      ? NOTES_PENDING
      : personal.status === "error"
        ? NOTES_UNAVAILABLE
        : personal.notes.length === 0
          ? MY_NOTES_NONE
          : "";

  async function startPractice() {
    if (practice.kind === PRACTICE_NONE) return;
    setPracticeError("");
    const result = await run({
      action: () => api.post(practice.path, practice.body),
      // Inline, beside the button that failed — the sheet is the context.
      errorMessage: PRACTICE_ERROR,
    });
    const route = result.ok ? attemptRoute(result.data) : null;
    if (!route) {
      setPracticeError(PRACTICE_ERROR);
      return;
    }
    if (result.data?.attempt_id) {
      setAttemptReturnContext(result.data.attempt_id, {
        return_to: ARRANGE_RETURN,
        source_label: "Back to your week",
      });
    }
    navigate(route);
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-end justify-center bg-[#2E2218]/40 sm:items-stretch sm:justify-end"
      data-testid="topic-sheet-backdrop"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      {/* eslint-disable-next-line jsx-a11y/no-noninteractive-element-interactions */}
      <div
        ref={panelRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="topic-sheet-title"
        data-testid="topic-sheet"
        style={PLEX}
        onKeyDown={(e) => {
          if (e.key === "Escape") {
            e.preventDefault();
            onClose();
          }
        }}
        className="flex max-h-[88vh] w-full flex-col rounded-t-2xl bg-[#FBF6EF] shadow-xl sm:max-h-none sm:w-[480px] sm:rounded-none sm:border-l sm:border-[#E7DECB]"
      >
        <header className="flex items-start gap-3 border-b border-[#E7DECB] px-4 pb-3 pt-4">
          <div className="min-w-0 flex-1">
            {subjectName ? (
              <p className="text-[11.5px] uppercase tracking-wide text-clay-700" data-testid="sheet-subject">
                {subjectName}
              </p>
            ) : null}
            <h2 id="topic-sheet-title" className="font-heading text-[21px] leading-tight text-[#2E2218]">
              {name}
            </h2>
            {state ? (
              <div className="mt-2 flex flex-wrap items-center gap-2" data-testid="sheet-state">
                <StateChip state={state.state} />
                {state.weak ? <FlagBadge testId="sheet-weak-badge">Weak</FlagBadge> : null}
                {state.revise ? <FlagBadge testId="sheet-revise-badge">Revise</FlagBadge> : null}
                {state.score != null ? (
                  <span className="num-mono text-[12px] text-clay-700" data-testid="sheet-score">
                    Score {Math.round(state.score)}
                  </span>
                ) : null}
                {state.attempts ? (
                  <span className="num-mono text-[12px] text-clay-700" data-testid="sheet-attempts">
                    {state.attempts} {state.attempts === 1 ? "attempt" : "attempts"}
                  </span>
                ) : null}
              </div>
            ) : null}
            {lastPractised ? (
              <p className="mt-1.5 text-[12px] text-clay-700" data-testid="sheet-last-practised">
                Last practised <span className="num-mono">{lastPractised}</span>
              </p>
            ) : null}
            {topicFailed ? (
              <p role="status" className="mt-2 text-[12px] text-clay-700" data-testid="sheet-topic-error">
                {TOPIC_UNAVAILABLE}
              </p>
            ) : null}
          </div>
          <button
            ref={closeRef}
            type="button"
            onClick={onClose}
            aria-label="Close and return to your week"
            className="rounded p-1.5 text-clay-700 hover:bg-[#F3EADB] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#2E2218]"
          >
            <X size={18} aria-hidden="true" />
          </button>
        </header>

        <div className="min-h-0 flex-1 overflow-y-auto px-4 py-4">
          <div className="grid gap-2.5 sm:grid-cols-2">
            <Action
              id="read-notes"
              label="Read notes"
              reason={readReason}
              pressed={panel === "authored"}
              onClick={() => setPanel(panel === "authored" ? null : "authored")}
            />
            <Action
              id="my-notes"
              label="My notes"
              reason={myReason}
              pressed={panel === "personal"}
              onClick={() => setPanel(panel === "personal" ? null : "personal")}
            />
          </div>

          <div className="mt-2.5">
            <Action
              id="practice"
              label={
                <>
                  {starting ? "Starting…" : "Practice"}
                  <span className="ml-2 text-[11.5px] font-normal opacity-80">
                    Opens a full-screen session
                  </span>
                </>
              }
              ariaLabel={PRACTICE_NAME}
              reason={practice.kind === PRACTICE_NONE ? practice.reason : ""}
              busy={starting}
              onClick={startPractice}
            />
            {practiceError ? (
              <p role="alert" className="mt-1 text-[11.5px] text-rose-700" data-testid="sheet-practice-error">
                {practiceError}
              </p>
            ) : null}
          </div>

          {panel === "authored" && authored.length > 0 ? (
            <section aria-label="Revision notes" className="mt-4 border-t border-[#E7DECB] pt-4">
              <AuthoredNotes notes={authored} topicId={topicId} />
            </section>
          ) : null}
          {panel === "personal" && personal.notes.length > 0 ? (
            <section aria-label="My notes" className="mt-4 border-t border-[#E7DECB] pt-4">
              <PersonalNotes notes={personal.notes} />
            </section>
          ) : null}

          <div className="mt-5 border-t border-[#E7DECB] pt-4">
            <label htmlFor="sheet-move-day" className="block text-[12px] text-clay-700">
              Move to another day
            </label>
            <div className="mt-1 flex gap-2">
              <select
                id="sheet-move-day"
                value={moveTo}
                onChange={(e) => setMoveTo(e.target.value)}
                disabled={otherDays.length === 0 || busy}
                className="min-w-0 flex-1 rounded-lg border border-[#E7DECB] bg-white px-2 py-2 text-[13px] text-[#2E2218] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#2E2218] disabled:opacity-55"
              >
                {otherDays.map((d) => (
                  <option key={d.date} value={d.date}>
                    {d.label}
                  </option>
                ))}
              </select>
              <button
                type="button"
                data-testid="sheet-move"
                disabled={otherDays.length === 0 || busy || !moveTo}
                aria-describedby={otherDays.length === 0 ? "sheet-move-reason" : undefined}
                onClick={() => onMove(task, moveTo)}
                className="rounded-lg border border-[#2E2218] px-3 py-2 text-[13px] font-semibold text-[#2E2218] hover:bg-[#F3EADB] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#2E2218] disabled:cursor-not-allowed disabled:opacity-55"
              >
                Move
              </button>
            </div>
            {otherDays.length === 0 ? (
              <p id="sheet-move-reason" data-testid="sheet-move-reason" className="mt-1 text-[11.5px] text-clay-700">
                {MOVE_NONE}
              </p>
            ) : null}
          </div>

          <div className="mt-3">
            <Action
              id="remove"
              label="Remove from plan"
              tone="danger"
              busy={busy}
              onClick={() => onRemove(task)}
            />
          </div>
        </div>
      </div>
    </div>
  );
}

TopicCardSheet.propTypes = {
  task: PropTypes.shape({
    id: PropTypes.string.isRequired,
    topic_id: PropTypes.string.isRequired,
    topic: PropTypes.string,
    title: PropTypes.string,
    subject: PropTypes.string,
    subject_id: PropTypes.string,
    scheduled_date: PropTypes.string,
  }).isRequired,
  days: PropTypes.arrayOf(
    PropTypes.shape({ date: PropTypes.string, label: PropTypes.string }),
  ).isRequired,
  busy: PropTypes.bool,
  onMove: PropTypes.func.isRequired,
  onRemove: PropTypes.func.isRequired,
  onClose: PropTypes.func.isRequired,
};
