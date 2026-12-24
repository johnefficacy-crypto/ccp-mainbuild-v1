/**
 * EnglishDrills — verbal-ability drills over the reviewed question corpus
 * (verified PYQs plus the published authored rows the topic launch serves for
 * the learner's exam and tier, CAT-ENG-3). The learner sees one count; the page
 * never says which kind a question is (CE3-c).
 *
 * Every question comes from the corpus through the EXISTING topic-practice path;
 * this page adds no endpoint and ships no questions of its own:
 *
 *   scope    GET  /api/study/topics?subject_id=<English>  — the caller's current
 *            exam's LOCKED coverage (load_scoped_coverage), with verified PYQ
 *            count, authored_count and account mastery per topic. Modules are narrowed to it.
 *   launch   POST /api/study/subjects/<English>/practice/start
 *            {interactive_practice, presentation_mode: learn|practise} —
 *            server resolves the exam, re-checks the topic is locked for this
 *            subject, and assembles a verified, actively-projected PYQ attempt
 *            (the topic_pyq assembly). If the server rejects the new mode with
 *            a 4xx other than 409, the page falls back to {topic_pyq}.
 *   answer   POST /api/study/mocks/attempts/:id/answer   (useAnswerSync: retry
 *            with backoff, idempotent client_seq — the offline path)
 *   check    POST /api/study/mocks/attempts/:id/questions/:qid/check  (IPL-2;
 *            learn/practise only: one answer's verdict, then it is locked)
 *   submit   POST /api/study/mocks/attempts/:id/submit   (server grades; mastery
 *            write-back — the account is the source of truth for progress)
 *   verdict  GET  /api/study/mocks/attempts/:id/review   (correct option,
 *            explanation, reviewed parajumble order)
 *
 * The set renders through the shared practice shell (IPL-3,
 * features/study/practice): a passage shared by several questions shows once.
 * In learn/practise each answer can be checked on its own (buzzer on check);
 * a topic_pyq fallback attempt has no Check and verdicts play after submit.
 */
import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { api } from "../../../lib/api";
import useApiAction from "../../../lib/hooks/useApiAction";
import useApiCollection from "../../../lib/hooks/useApiCollection";
import useAnswerSync, { SYNC } from "../../../pages/study/mocks/useAnswerSync";
import MathRenderer from "../../../pages/study/mocks/components/questions/shared/MathRenderer";
import QuestionStem from "../../../pages/study/mocks/components/questions/shared/QuestionStem";
import PyqExplanationPanel from "../../../pages/study/mocks/components/questions/shared/PyqExplanationPanel";
import { formatOptionLabel } from "../../../pages/study/mocks/optionLabels";
import PracticeShell from "../practice/PracticeShell";
import ReorderList from "../practice/ReorderList";
import { canCheck, tolerateAnswerLocked } from "../practice/practiceSets";
import { ENGLISH_SUBJECT_ID, INTERACTIVE_PRACTICE_ENABLED, MODULES } from "./drillModules";
import {
  clearAttemptPointer,
  DRILL_PRESENTATION_MODES,
  initialArrangement,
  loadAttemptPointer,
  loadPresentationMode,
  REFUSED_ORDER_NOTE,
  isOrderNotInChoices,
  saveAttemptPointer,
  savePresentationMode,
  scopeModules,
  weakestModule,
} from "./drillEngine";
import { playVerdict, shake } from "./drillSound";
import "./englishDrills.css";

const K = {
  ink: "var(--color-text)",
  mut: "var(--color-neutral-700)",
  line: "var(--color-divider)",
  acc: "var(--color-accent)",
  accInk: "var(--color-accent-700)",
  accT: "var(--color-accent-100)",
  ok: "var(--ed-ok)",
  okT: "var(--ed-ok-tint)",
  bad: "var(--ed-bad)",
  badT: "var(--ed-bad-tint)",
  paper: "var(--color-bg)",
};

const TOPICS_URL = "/api/study/topics";
const ATTEMPTS = "/api/study/mocks/attempts";
const LAUNCH_URL = `/api/study/subjects/${ENGLISH_SUBJECT_ID}/practice/start`;

/**
 * Start a drill set for one topic. Posts `interactive_practice` with the
 * learner's Learn | Practise choice when enabled; a
 * 4xx for that mode (e.g. a backend without it) falls back to the existing
 * `topic_pyq` launch. 409 is not a rejection of the mode — it means no verified
 * set for this topic, and `topic_pyq` assembles the same set — so it is
 * returned to the caller as the empty state without a second request.
 */
async function launchDrillSet(topicId, presentationMode) {
  if (INTERACTIVE_PRACTICE_ENABLED) {
    try {
      return await api.post(LAUNCH_URL, {
        mode: "interactive_practice",
        presentation_mode: presentationMode,
        topic_id: topicId,
      });
    } catch (e) {
      const status = e?.status;
      if (!(status >= 400 && status < 500) || status === 409) throw e;
      // eslint-disable-next-line no-console
      console.warn(`English drills: interactive_practice launch rejected (${status}); using topic_pyq`);
    }
  }
  return api.post(LAUNCH_URL, { mode: "topic_pyq", topic_id: topicId });
}

function byDisplayOrder(a, b) {
  const ad = a?.display_order;
  const bd = b?.display_order;
  if (ad == null && bd == null) return 0;
  if (ad == null) return 1;
  if (bd == null) return -1;
  return ad - bd;
}

function orderedOptions(options) {
  return [...(options || [])].sort(byDisplayOrder);
}

function optionLabel(options, id) {
  const ordered = orderedOptions(options);
  const pos = ordered.findIndex((o) => o.id === id);
  return pos === -1 ? "" : formatOptionLabel(ordered[pos], pos);
}

function scrollTop() {
  try {
    window.scrollTo(0, 0);
  } catch (e) {
    /* jsdom */
  }
}

export default function EnglishDrills() {
  const topics = useApiCollection(TOPICS_URL, [], { params: { subject_id: ENGLISH_SUBJECT_ID } });
  const [view, setView] = useState("home");
  const [tabs, setTabs] = useState({});
  const [sound, setSound] = useState(true);

  const scoped = useMemo(() => scopeModules(topics.items), [topics.items]);
  const byModule = useMemo(() => Object.fromEntries(scoped.map((s) => [s.module.id, s])), [scoped]);

  const lockedCount = scoped.reduce((n, s) => n + s.locked.length, 0);
  const verifiedTotal = scoped.reduce((n, s) => n + s.verified, 0);
  const masteries = scoped.flatMap((s) => s.locked.map((t) => t.mastery)).filter((x) => x != null);
  const masteryAvg = masteries.length ? Math.round(masteries.reduce((a, b) => a + b, 0) / masteries.length) : null;

  const go = (id) => {
    setView(id);
    scrollTop();
  };

  return (
    <div className="ed-root" data-testid="english-drills">
      <header className="ed-header">
        <button type="button" className="ed-brand" onClick={() => go("home")}>
          <span className="ed-brand-name">Verbal drills</span>
          <span className="ed-brand-tag">English</span>
        </button>
        <div className="ed-stats">
          <Stat label="Questions" value={topics.status === "live" ? String(verifiedTotal) : "—"} testId="ed-verified" />
          <Stat label="Mastery" value={masteryAvg == null ? "—" : `${masteryAvg}%`} testId="ed-mastery" />
          <button type="button" className="ed-btn ed-btn--sm" aria-pressed={sound} onClick={() => setSound((x) => !x)}>
            {sound ? "♪ Sound on" : "♪ Sound off"}
          </button>
        </div>
      </header>

      <nav className="ed-strip" aria-label="English modules">
        {[{ id: "home", name: "Overview" }, ...MODULES].map((m) => (
          <button
            key={m.id}
            type="button"
            className="ed-strip-item"
            aria-current={view === m.id ? "page" : undefined}
            onClick={() => go(m.id)}
          >
            {m.name}
          </button>
        ))}
      </nav>

      <main className="ed-main">
        <div className="ed-col">
          {topics.status === "loading" && <Note testId="ed-loading">Loading your exam’s English topics…</Note>}
          {topics.status === "error" && (
            <Note testId="ed-error" tone="bad">
              Couldn’t load your exam’s English topics.{" "}
              <button type="button" className="ed-btn ed-btn--sm" onClick={topics.refresh}>
                Retry
              </button>
            </Note>
          )}
          {topics.status === "empty" && (
            <Note testId="ed-no-scope">
              Your current exam has no locked English Language coverage, so there is nothing to drill here. Change your
              target exam in your profile, or check back when English is added to its syllabus.
            </Note>
          )}
          {topics.status === "live" && view === "home" && (
            <Home scoped={scoped} lockedCount={lockedCount} go={go} />
          )}
          {topics.status === "live" && view !== "home" && (
            <ModuleView
              key={view}
              scope={byModule[view]}
              tab={tabs[view]}
              setTab={(id) => setTabs((t) => ({ ...t, [view]: id }))}
              sound={sound}
              onChecked={topics.refresh}
            />
          )}
        </div>
      </main>
    </div>
  );
}

function Stat({ label, value, testId }) {
  return (
    <div className="ed-stat">
      <span className="ed-stat-label">{label}</span>
      <span className="ed-stat-value" data-testid={testId}>
        {value}
      </span>
    </div>
  );
}

function Note({ children, tone, testId }) {
  return (
    <div
      className="ed-note"
      data-testid={testId}
      role={tone === "bad" ? "alert" : "status"}
      style={{ borderColor: tone === "bad" ? K.bad : K.line }}
    >
      {children}
    </div>
  );
}

// ── overview ────────────────────────────────────────────────────────────
function Home({ scoped, lockedCount, go }) {
  const weak = weakestModule(scoped);
  return (
    <div className="ed-stack" style={{ gap: 32 }}>
      <div>
        <div className="ed-kicker">Verbal ability · reviewed questions for your exam</div>
        <h1 className="ed-hero-title">The English section, drilled daily.</h1>
        <p className="ed-lede">
          Every question here is reviewed and set for your current exam. Answer a set, check it, and
          each miss buzzes and shows the correct answer with its explanation. Progress is saved to your account.
        </p>
        <p className="ed-kicker ed-num" style={{ marginTop: 12 }} data-testid="ed-scope-line">
          {lockedCount} English topics are locked for your exam
        </p>
      </div>

      {weak && (
        <div className="ed-weak" data-testid="ed-weakest">
          <span>
            <span className="ed-kicker ed-kicker--bad" style={{ marginRight: 10 }}>
              Weakest area
            </span>
            <em>{weak.module.name}</em> — {weak.mastery}% mastery
          </span>
          <button type="button" className="ed-btn" onClick={() => go(weak.module.id)}>
            Practise it
          </button>
        </div>
      )}

      <div className="ed-stack" style={{ gap: 16 }}>
        <h3 style={{ fontWeight: 600, fontSize: 26 }}>Practise by module</h3>
        <div className="ed-modgrid">
          {scoped.map((s, k) => {
            const m = s.module;
            const foot = !s.locked.length
              ? "Not in your exam"
              : !s.practiceable.length
                ? "No reviewed questions yet"
                : s.mastery == null
                  ? "Not started"
                  : `${s.mastery}% mastery`;
            const ink = !s.practiceable.length ? K.mut : s.mastery == null ? K.mut : s.mastery >= 75 ? K.ok : s.mastery >= 45 ? K.ink : K.bad;
            return (
              <button key={m.id} type="button" className="ed-modcard" data-testid={`ed-module-${m.id}`} onClick={() => go(m.id)}>
                <span className="ed-kicker ed-num" style={{ fontSize: 10.5 }}>
                  {String(k + 1).padStart(2, "0")} · {m.tag}
                </span>
                <span className="ed-modcard-name">{m.name}</span>
                <span className="ed-modcard-desc">{m.desc}</span>
                <span className="ed-modcard-foot">
                  <span>{s.verified} questions</span>
                  <span style={{ color: ink }}>{foot}</span>
                </span>
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
}

// ── one module ──────────────────────────────────────────────────────────
function ModuleView({ scope, tab, setTab, sound, onChecked }) {
  const m = scope.module;
  const names = (list) => list.map((t) => t.label).join(", ");
  const active = scope.locked.find((t) => t.id === tab) || scope.practiceable[0] || scope.locked[0] || null;

  return (
    <div data-testid={`ed-view-${m.id}`}>
      <div className="ed-stack" style={{ gap: 16, marginBottom: 20 }}>
        <div>
          <div className="ed-kicker">{m.tag}</div>
          <h2 style={{ fontWeight: 600, fontSize: 36, margin: "6px 0 0", lineHeight: 1.1 }}>{m.name}</h2>
          <p style={{ margin: "6px 0 0", fontSize: 15, color: "var(--color-neutral-800)", maxWidth: "62ch" }}>{m.desc}</p>
        </div>
        {scope.locked.length > 1 && (
          <div className="ed-tabs" role="group" aria-label={`${m.name} topics`}>
            {scope.locked.map((t) => (
              <button
                key={t.id}
                type="button"
                className="ed-tab"
                aria-pressed={active?.id === t.id}
                data-testid={`ed-tab-${t.id}`}
                onClick={() => setTab(t.id)}
              >
                {t.label} <span className="ed-num" style={{ fontWeight: 400, opacity: 0.7 }}>· {t.verified}</span>
              </button>
            ))}
          </div>
        )}
      </div>

      {!scope.locked.length && (
        <Note testId="ed-module-empty">
          None of this module’s topics are in your exam’s locked coverage: {names(m.topics)}. There is nothing to drill
          here for your exam.
        </Note>
      )}
      {active && active.verified === 0 && (
        <Note testId="ed-topic-empty">
          No reviewed questions yet for “{active.label}” in your exam.
        </Note>
      )}
      {active && active.verified > 0 && (
        <DrillSet key={active.id} topic={active} module={m} sound={sound} onChecked={onChecked} />
      )}
    </div>
  );
}

// ── one practice set (a topic-mode PYQ attempt) ─────────────────────────
function DrillSet({ topic, module, sound, onChecked }) {
  const [phase, setPhase] = useState("idle"); // idle | loading | answering | review | empty | error
  const [attempt, setAttempt] = useState(null);
  const [answers, setAnswers] = useState({});
  const [texts, setTexts] = useState({}); // qid -> typed answer (IPL-5 text_entry)
  const [idx, setIdx] = useState(0);
  const [review, setReview] = useState(null);
  const [message, setMessage] = useState("");
  const [presentationMode, setPresentationMode] = useState(loadPresentationMode);
  const [checkedIds, setCheckedIds] = useState(() => new Set());
  // EWP-SW-2-FIX1/FIX2: a sequence answer is an arrangement the SERVER
  // resolves. `arrangements` holds each question's last saved arrangement;
  // `refused` the last one the server said no choice names (PYQ only). An
  // authored item saves any arrangement and learns nothing until Check.
  const [arrangements, setArrangements] = useState({});
  const [refused, setRefused] = useState({});
  const { run, busy } = useApiAction();
  const attemptId = attempt?.attempt_id || null;

  // IPL-b: a save that lands after its question was checked is refused 409
  // answer_locked. The checked answer is the one the server holds, so that
  // refusal is success here, never an error shown to the learner.
  const postAnswer = useCallback(
    async (payload) => {
      const post = tolerateAnswerLocked((p) => api.post(`${ATTEMPTS}/${attemptId}/answer`, p, { autosave: true }));
      if (!Array.isArray(payload.arrangement)) return post(payload);
      const qid = payload.question_id;
      try {
        const res = await post(payload);
        if (res?.locked) return res;
        // A PYQ save names the option its order matched; an authored save
        // never does (SW2F2-a) and is answered by its arrangement alone.
        if (res?.selected_option_id) setAnswers((a) => ({ ...a, [qid]: res.selected_option_id }));
        setArrangements((m) => ({ ...m, [qid]: payload.arrangement }));
        setRefused((m) => ({ ...m, [qid]: null }));
        return res;
      } catch (e) {
        // 422 order_not_in_choices: nothing was written, the server keeps the
        // previous answer. A refusal the learner fixes by rearranging, not a
        // failed save to retry.
        if (isOrderNotInChoices(e)) {
          setRefused((m) => ({ ...m, [qid]: payload.arrangement }));
          return { ok: false, refused: true };
        }
        throw e;
      }
    },
    [attemptId],
  );
  const sync = useAnswerSync({ postAnswer, debounceMs: 300 });

  const loadReview = useCallback(async (id) => {
    const r = await api.get(`${ATTEMPTS}/${id}/review`);
    setReview(r);
    setIdx(0);
    setPhase("review");
  }, []);

  const loadAttempt = useCallback(
    async (id) => {
      setPhase("loading");
      const a = await api.get(`${ATTEMPTS}/${id}`);
      if (a?.status && a.status !== "in_progress") {
        setAttempt(a);
        await loadReview(id);
        return;
      }
      setAttempt(a);
      const restored = {};
      (a?.questions || []).forEach((q) => {
        if (q.selected_option_id) restored[q.question_id] = q.selected_option_id;
      });
      setAnswers(restored);
      const arranged = {};
      (a?.questions || []).forEach((q) => {
        if (Array.isArray(q.arrangement)) arranged[q.question_id] = q.arrangement;
      });
      setArrangements(arranged);
      setRefused({});
      const typed = {};
      (a?.questions || []).forEach((q) => {
        if (typeof q.text_answer === "string" && q.text_answer) typed[q.question_id] = q.text_answer;
      });
      setTexts(typed);
      setCheckedIds(new Set((a?.questions || []).filter((q) => q.checked).map((q) => q.question_id)));
      setIdx(0);
      setPhase("answering");
    },
    [loadReview],
  );

  // Resume: background read of the set this device last had open for the
  // topic. Not a mutation — the server copy decides what renders.
  useEffect(() => {
    const pointer = loadAttemptPointer(topic.id);
    if (!pointer) return;
    loadAttempt(pointer).catch(() => {
      clearAttemptPointer(topic.id);
      setPhase("idle");
    });
  }, [topic.id, loadAttempt]);

  const start = () => {
    setMessage("");
    run({
      action: async () => {
        try {
          return await launchDrillSet(topic.id, presentationMode);
        } catch (e) {
          // 409 = no verified, projected set for this topic in this exam: an
          // honest empty state, not an error toast.
          if (e?.status === 409) return { empty: true };
          throw e;
        }
      },
      onSuccess: async (out) => {
        if (out?.empty) {
          setPhase("empty");
          return;
        }
        if (!out?.attempt_id) {
          setPhase("error");
          return;
        }
        saveAttemptPointer(topic.id, out.attempt_id);
        try {
          await loadAttempt(out.attempt_id);
        } catch (e) {
          setPhase("error");
        }
      },
      errorMessage: "Couldn’t start this set. Please try again.",
    });
  };

  // `seconds`: the question's cumulative active seconds from PracticeShell
  // (TIME-1 parity, IPL-9). The server keeps the max, so it never decreases.
  const choose = (qid, optionId, seconds) => {
    if (checkedIds.has(qid)) return; // locked by Check (IPL-b)
    setAnswers((a) => ({ ...a, [qid]: optionId }));
    sync.queueSave(qid, {
      question_id: qid,
      selected_option_id: optionId,
      is_marked_for_review: false,
      time_spent_sec: Math.max(0, Number(seconds) || 0),
    });
  };

  // EWP-SW-2-FIX1: a sequence question saves the arrangement itself; the
  // server maps it to an option (or refuses it 422) and the reply updates
  // `answers` in postAnswer. Nothing is matched on the device.
  const arrange = (qid, order, seconds) => {
    if (checkedIds.has(qid)) return; // locked by Check (IPL-b)
    sync.queueSave(qid, {
      question_id: qid,
      arrangement: order,
      is_marked_for_review: false,
      time_spent_sec: Math.max(0, Number(seconds) || 0),
    });
  };

  // IPL-5: a typed answer for a text_entry item. Saved as `text_answer`; the
  // server grades it against the frozen accepted forms.
  const type = (qid, text, seconds) => {
    if (checkedIds.has(qid)) return; // locked by Check (IPL-b)
    setTexts((t) => ({ ...t, [qid]: text }));
    sync.queueSave(qid, {
      question_id: qid,
      text_answer: text,
      is_marked_for_review: false,
      time_spent_sec: Math.max(0, Number(seconds) || 0),
    });
  };

  // Before a Check: the server grades what it holds, so this question's save
  // must have landed. The save carries the latest active seconds.
  const beforeCheck = async (qid, seconds) => {
    if (texts[qid] && !checkedIds.has(qid)) {
      sync.queueSave(qid, {
        question_id: qid,
        text_answer: texts[qid],
        is_marked_for_review: false,
        time_spent_sec: Math.max(0, Number(seconds) || 0),
      });
    } else if (arrangements[qid] && !checkedIds.has(qid)) {
      sync.queueSave(qid, {
        question_id: qid,
        arrangement: arrangements[qid],
        is_marked_for_review: false,
        time_spent_sec: Math.max(0, Number(seconds) || 0),
      });
    } else if (answers[qid] != null && !checkedIds.has(qid)) {
      sync.queueSave(qid, {
        question_id: qid,
        selected_option_id: answers[qid],
        is_marked_for_review: false,
        time_spent_sec: Math.max(0, Number(seconds) || 0),
      });
    }
    const { failedIds } = await sync.flushAll();
    return !failedIds.includes(qid);
  };

  const onQuestionChecked = (qid, result) => {
    setCheckedIds((s) => new Set(s).add(qid));
    if (sound) playVerdict(result?.is_correct === true);
  };

  const chooseMode = (mode) => {
    setPresentationMode(mode);
    savePresentationMode(mode);
  };

  const submit = async () => {
    setMessage("");
    const { failedIds, answeredCount } = await sync.flushAll();
    if (failedIds.length) {
      setMessage(`${failedIds.length} answer(s) didn’t save. Retry before checking.`);
      return;
    }
    await run({
      action: () => api.post(`${ATTEMPTS}/${attemptId}/submit`, { claimed_answered_count: answeredCount || null }),
      onSuccess: async () => {
        await loadReview(attemptId);
        if (onChecked) onChecked();
      },
      errorMessage: "Couldn’t check this set. Your answers are saved — try again.",
    });
  };

  const newSet = () => {
    clearAttemptPointer(topic.id);
    setAttempt(null);
    setReview(null);
    setAnswers({});
    setTexts({});
    setArrangements({});
    setRefused({});
    setCheckedIds(new Set());
    setPhase("idle");
  };

  if (phase === "idle" || phase === "empty" || phase === "error") {
    return (
      <div className="ed-card" data-testid="ed-set-start">
        <div className="ed-kicker ed-kicker--acc">{topic.label}</div>
        <h3 style={{ fontWeight: 600, fontSize: 28, margin: "6px 0 8px" }}>
          {topic.verified} reviewed question{topic.verified === 1 ? "" : "s"}
        </h3>
        <p style={{ margin: "0 0 16px", fontSize: 15 }}>
          Check each answer as you go, or answer them all and finish the set to see every verdict.
        </p>
        {INTERACTIVE_PRACTICE_ENABLED && (
          <div className="ed-stack" style={{ gap: 8, marginBottom: 8 }}>
            <div className="ed-tabs" role="group" aria-label="How to work through this set" data-testid="ed-mode">
              {DRILL_PRESENTATION_MODES.map((m) => (
                <button
                  key={m}
                  type="button"
                  className="ed-tab"
                  aria-pressed={presentationMode === m}
                  data-testid={`ed-mode-${m}`}
                  onClick={() => chooseMode(m)}
                >
                  {m === "learn" ? "Learn" : "Practise"}
                </button>
              ))}
            </div>
            <span className="ed-kicker" style={{ textTransform: "none", letterSpacing: 0 }} data-testid="ed-mode-note">
              {presentationMode === "learn"
                ? "Learn: work slowly; check each answer and read the explanation before moving on."
                : "Practise: answer at exam pace; check any answer when you want its verdict."}
            </span>
          </div>
        )}
        {phase === "empty" && (
          <Note testId="ed-set-empty">
            No practice set is ready for “{topic.label}” in your exam yet.
          </Note>
        )}
        {phase === "error" && <Note tone="bad" testId="ed-set-error">Couldn’t open this set. Please try again.</Note>}
        <button type="button" className="ed-btn ed-btn--primary ed-btn--lg" onClick={start} disabled={busy} style={{ marginTop: 12 }}>
          {busy ? "Starting…" : "Start set →"}
        </button>
      </div>
    );
  }

  if (phase === "loading") return <Note testId="ed-set-loading">Loading set…</Note>;

  if (phase === "review") {
    return (
      <ReviewWalk review={review} idx={idx} setIdx={setIdx} sound={sound} onNewSet={newSet} topic={topic} checkedIds={checkedIds} />
    );
  }

  const qs = attempt?.questions || [];
  const isAnswered = (q) =>
    answers[q.question_id] != null || !!(texts[q.question_id] || "").trim() || !!arrangements[q.question_id];
  const answered = qs.filter(isAnswered).length;
  const pending = sync.pendingCount;
  const checking = canCheck(attempt?.presentation_mode);
  return (
    <div data-testid="ed-answering">
      <PracticeShell
        attempt={attempt}
        isAnswered={isAnswered}
        answerFor={(q) => ({ selectedOptionId: answers[q.question_id] || null, textAnswer: texts[q.question_id] || "" })}
        onAnswer={(qid, patch, seconds) =>
          "text_answer" in patch ? type(qid, patch.text_answer, seconds) : choose(qid, patch.selected_option_id, seconds)
        }
        beforeCheck={beforeCheck}
        onChecked={onQuestionChecked}
        meta={
          <span className="ed-kicker ed-num" data-testid="ed-sync">
            {topic.label} · {answered} answered
            {pending ? " · saving…" : ""}
            {sync.failedCount ? ` · ${sync.failedCount} not saved` : ""}
          </span>
        }
        renderQuestion={(q, { locked, verdict, secondsSpent, primitive }) => (
          <>
            <QuestionBody
              q={q}
              selected={answers[q.question_id]}
              onChoose={(opt) => choose(q.question_id, opt, secondsSpent())}
              onArrange={(order) => arrange(q.question_id, order, secondsSpent())}
              arrangement={arrangements[q.question_id] || null}
              refusedOrder={refused[q.question_id] || null}
              sequenceModule={!!module.sequence}
              locked={locked}
              verdict={verdict}
              primitive={primitive}
            />
            {sync.syncStates[q.question_id]?.state === SYNC.FAILED && (
              <Note tone="bad" testId="ed-save-failed">
                This answer didn’t save.{" "}
                <button type="button" className="ed-btn ed-btn--sm" onClick={() => sync.retryNow(q.question_id)}>
                  Retry
                </button>
              </Note>
            )}
          </>
        )}
        footer={
          <button type="button" className="ed-btn ed-btn--primary" style={{ padding: "10px 22px" }} onClick={submit} disabled={busy}>
            {busy ? "Submitting…" : `${checking ? "Finish set" : "Check set"} (${answered}/${qs.length})`}
          </button>
        }
      />
      {message && <Note tone="bad" testId="ed-message">{message}</Note>}
    </div>
  );
}

function Passage({ stimuli }) {
  const text = (stimuli || [])
    .slice()
    .sort((a, b) => (a.display_order ?? 0) - (b.display_order ?? 0))
    .map((s) => s.content_text)
    .filter(Boolean);
  if (!text.length) return null;
  return (
    <div className="ed-stack" style={{ gap: 8, maxHeight: 420, overflow: "auto", paddingRight: 6, marginBottom: 20 }} data-testid="ed-passage">
      <span className="ed-kicker">Passage</span>
      {text.map((t, i) => (
        <div key={i} className="qtext qtext--stimulus ed-passage-text" dir="auto">
          <MathRenderer text={t} />
        </div>
      ))}
    </div>
  );
}

function QuestionBody({ q, selected, onChoose, onArrange, arrangement, refusedOrder, sequenceModule, locked, verdict, primitive }) {
  // The passage is rendered once per set by the practice shell's StimulusPanel.
  return (
    <>
      {q.sequence ? (
        <SequenceAnswer
          q={q}
          selected={selected}
          arrangement={arrangement}
          refusedOrder={refusedOrder}
          onArrange={onArrange}
          locked={locked}
        />
      ) : (
        <>
          <div className="ed-stem" data-testid="ed-stem">
            <QuestionStem text={q.question_text} topic={q.topic_name} subject="english" />
          </div>
          {sequenceModule && (
            <p className="ed-kicker" style={{ textTransform: "none", letterSpacing: 0, margin: "0 0 12px" }} data-testid="ed-mcq-fallback">
              This question has no reviewed order yet, so it is answered as a choice.
            </p>
          )}
          {primitive || <Options options={q.options} selected={selected} onChoose={onChoose} verdict={verdict} locked={locked} />}
        </>
      )}
    </>
  );
}

function Options({ options, selected, onChoose, verdict, locked }) {
  const ordered = orderedOptions(options);
  return (
    <div className="ed-stack" style={{ gap: 8 }}>
      {ordered.map((o, pos) => {
        let border = K.line;
        let bg = K.paper;
        if (verdict) {
          if (o.id === verdict.correct) {
            border = K.ok;
            bg = K.okT;
          } else if (o.id === selected) {
            border = K.bad;
            bg = K.badT;
          }
        } else if (o.id === selected) {
          border = K.acc;
          bg = K.accT;
        }
        return (
          <button
            key={o.id}
            type="button"
            className="ed-opt"
            data-testid={`ed-opt-${pos}`}
            aria-pressed={o.id === selected}
            disabled={!!verdict || !!locked}
            onClick={() => onChoose && onChoose(o.id)}
            style={{ display: "flex", alignItems: "center", gap: 12, padding: "12px 15px", borderColor: border, background: bg, fontSize: 16, lineHeight: 1.4 }}
          >
            <span className="ed-key" style={{ width: 30, height: 26, fontSize: 14, borderColor: border }}>
              {formatOptionLabel(o, pos)}
            </span>
            <MathRenderer text={o.option_text || ""} inline className="qtext-option" />
          </button>
        );
      })}
    </div>
  );
}

/**
 * Sequence answer over N segments (N from the reviewed record — 4, 5, 6…),
 * a thin wrapper over the shared ReorderList (IPL-h). "Use this order" sends
 * the ARRANGEMENT; the server resolves it to an option (EWP-SW-2-FIX1,
 * SW2F-b) — an option's own order, or for a workshop item any other correct
 * order, which grades as the key — and grades that option. An arrangement the
 * server refuses (422) is not one of the choices. A question whose record did
 * not validate arrives with no `sequence` and renders as a plain MCQ.
 */
function SequenceAnswer({ q, selected, arrangement, refusedOrder, onArrange, locked }) {
  const seq = q.sequence;
  const textByLabel = useMemo(() => Object.fromEntries(seq.segments.map((s) => [s.label, s.text])), [seq]);
  const [order, setOrder] = useState(
    () => arrangement || (selected && seq.option_orders[selected]) || initialArrangement(seq),
  );
  const same = (a, b) => Array.isArray(a) && Array.isArray(b) && a.join("\u0001") === b.join("\u0001");

  const authored = seq.kind === "authored";
  const commit = () => onArrange(order);
  // SW2F2-e: an authored item is never told an arrangement is "not a
  // choice" — the server saves it and grades it at Check. PYQ unchanged.
  const note = !authored && same(refusedOrder, order) ? REFUSED_ORDER_NOTE.pyq : "";
  const saved = arrangement || (selected ? seq.option_orders[selected] : null);
  const chosenIsThis = same(saved, order) && (authored || !!selected);
  // A PYQ save names its option; an authored save names none before Check.
  const chosenLabel =
    !authored && chosenIsThis && same(seq.option_orders[selected], order) ? optionLabel(q.options, selected) : "";

  return (
    <div className="ed-stack" style={{ gap: 16 }}>
      {seq.lead && <MathRenderer text={seq.lead} />}
      <div className="ed-kicker">
        {seq.segments.length} parts · drag, tap two rows to swap, or press Space and use the arrow keys
      </div>
      <ReorderList
        order={order}
        onChange={(next) => setOrder(next)}
        disabled={!!locked}
        label="Parts in your order"
        testIdPrefix="ed-pj"
        itemName={(label) => `Part ${label}`}
        describeItem={(label) => textByLabel[label]}
        renderItem={(label) => (
          <>
            <span className="ed-pj-badge">{label}</span>
            <span style={{ flex: 1, minWidth: 0, fontSize: 18, lineHeight: 1.5, textWrap: "pretty" }}>{textByLabel[label]}</span>
          </>
        )}
      />
      {seq.tail && <MathRenderer text={seq.tail} />}
      <div style={{ display: "flex", alignItems: "center", gap: 14, flexWrap: "wrap" }}>
        <span style={{ fontSize: 13, color: K.mut }}>Your sequence</span>
        <span data-testid="ed-pj-code" style={{ fontFamily: "var(--font-heading)", fontSize: 24, fontWeight: 600, letterSpacing: "0.14em" }}>
          {order.join(" ")}
        </span>
        {!locked && (
          <button type="button" className="ed-btn ed-btn--primary" onClick={commit}>
            Use this order
          </button>
        )}
        {chosenIsThis && (
          <span className="ed-kicker ed-kicker--acc" data-testid="ed-pj-chosen">
            {chosenLabel ? `Answer saved · option ${chosenLabel}` : "Answer saved"}
          </span>
        )}
      </div>
      {note && <Note testId="ed-pj-note">{note}</Note>}
    </div>
  );
}

// ── verdicts after the set is checked ───────────────────────────────────
function ReviewWalk({ review, idx, setIdx, sound, onNewSet, topic, checkedIds }) {
  const items = review?.questions || [];
  const cardRef = useRef(null);
  const played = useRef(new Set());
  const it = items[idx];
  const snap = it?.question_snapshot || {};
  // EWP-SW-2-FIX2: an authored arrangement that resolved to no option was
  // still answered — and is wrong, not skipped.
  const answeredItem = (x) => x.selected_option_id != null || Array.isArray(x.arrangement);
  const verdict = it ? (!answeredItem(it) ? "skipped" : it.is_correct ? "ok" : "bad") : null;

  const wasChecked = !!(it && checkedIds && checkedIds.has(it.question_id));

  useEffect(() => {
    if (!it || played.current.has(it.question_id)) return;
    played.current.add(it.question_id);
    // A question checked during the set already played its verdict.
    if (verdict === "skipped" || wasChecked) return;
    if (sound) playVerdict(verdict === "ok");
    if (verdict === "bad") shake(cardRef.current);
  }, [it, verdict, sound, wasChecked]);

  const correct = items.filter((x) => answeredItem(x) && x.is_correct).length;
  const wrong = items.filter((x) => answeredItem(x) && !x.is_correct).length;
  const skipped = items.length - correct - wrong;
  const seq = snap.sequence;
  const textByLabel = seq ? Object.fromEntries((seq.segments || []).map((s) => [s.label, s.text])) : {};
  const correctLabel = optionLabel(snap.options, snap.correct_option_id);

  return (
    <div className="ed-stack" style={{ gap: 20 }} data-testid="ed-review">
      <div>
        <div className="ed-kicker ed-kicker--acc">{topic.label} · checked</div>
        <div style={{ display: "flex", alignItems: "baseline", gap: 14, marginTop: 8, flexWrap: "wrap" }}>
          <span className="ed-res-big" data-testid="ed-score">
            {correct}
          </span>
          <span style={{ fontFamily: "var(--font-heading)", fontSize: 28 }}>of {items.length} correct</span>
        </div>
        <p className="ed-kicker ed-num" style={{ marginTop: 8 }}>
          {wrong} wrong · {skipped} not answered · saved to your account
        </p>
      </div>
      <div className="ed-dots" aria-hidden="true">
        {items.map((x, k) => (
          <span
            key={x.question_id}
            className="ed-dot"
            style={{ background: k === idx ? K.ink : x.selected_option_id == null ? "var(--color-neutral-300)" : x.is_correct ? K.ok : K.bad }}
          />
        ))}
      </div>

      {it && (
        <div ref={cardRef} className="ed-card" data-testid="ed-card">
          <span className="ed-kicker ed-num">
            Question {idx + 1} of {items.length}
            {wasChecked && (
              <span className="ed-kicker--acc" data-testid="ed-checked-mark">
                {" "}
                · checked during the set
              </span>
            )}
          </span>
          <Passage stimuli={snap.stimuli} />
          {seq ? (
            <div className="ed-stack" style={{ gap: 8, margin: "8px 0 16px" }} data-testid="ed-review-order">
              {seq.lead && <MathRenderer text={seq.lead} />}
              <span className="ed-kicker ed-kicker--ok">Correct order · {(seq.correct_order || []).join(" ")}</span>
              {(seq.correct_order || []).map((label, pos) => (
                <div key={label} className="ed-pj-row" style={{ cursor: "default", borderColor: K.ok, background: K.okT }}>
                  <span className="ed-num" style={{ fontSize: 12, width: 14 }}>{pos + 1}</span>
                  <span className="ed-pj-badge" style={{ borderColor: K.ok, color: K.ok }}>{label}</span>
                  <span style={{ flex: 1, fontSize: 17, lineHeight: 1.5 }}>{textByLabel[label]}</span>
                </div>
              ))}
            </div>
          ) : (
            <div className="ed-stem">
              <QuestionStem text={snap.question_text} topic={snap.topic_name} subject="english" afterStimulus={(snap.stimuli || []).length > 0} />
            </div>
          )}
          <Options options={snap.options} selected={it.selected_option_id} verdict={{ correct: snap.correct_option_id }} />
        </div>
      )}

      {it && (
        <div role="status" aria-live="polite">
          <div
            className="ed-fb"
            data-testid="ed-feedback"
            style={{
              background: verdict === "ok" ? K.okT : verdict === "bad" ? K.badT : "transparent",
              borderColor: verdict === "ok" ? K.ok : verdict === "bad" ? K.bad : K.line,
            }}
          >
            <span className="ed-fb-icon" aria-hidden="true" style={{ borderColor: verdict === "ok" ? K.ok : verdict === "bad" ? K.bad : K.mut, color: verdict === "ok" ? K.ok : verdict === "bad" ? K.bad : K.mut }}>
              {verdict === "ok" ? "✓" : verdict === "bad" ? "✗" : "–"}
            </span>
            <div className="ed-stack" style={{ gap: 6, minWidth: 0 }}>
              <div className="ed-fb-title" style={{ color: verdict === "ok" ? K.ok : verdict === "bad" ? K.bad : K.mut }}>
                {verdict === "ok" ? "Correct" : verdict === "bad" ? `Not quite — the answer is ${correctLabel}` : `Not answered — the answer is ${correctLabel}`}
              </div>
              {(it.explanation || snap.explanation) && (
                <div style={{ fontSize: 15, lineHeight: 1.6 }} data-testid="ed-explanation">
                  <MathRenderer text={it.explanation || snap.explanation} />
                </div>
              )}
              <PyqExplanationPanel mode="review" explanation={it.pyq_explanation} options={snap.options} />
            </div>
          </div>
        </div>
      )}

      <div className="ed-actions">
        <div style={{ display: "flex", gap: 10 }}>
          <button type="button" className="ed-btn" disabled={idx === 0} onClick={() => setIdx((i) => Math.max(0, i - 1))}>
            ← Previous
          </button>
          <button type="button" className="ed-btn" disabled={idx >= items.length - 1} onClick={() => setIdx((i) => Math.min(items.length - 1, i + 1))}>
            Next →
          </button>
        </div>
        <button type="button" className="ed-btn ed-btn--primary" onClick={onNewSet}>
          New set
        </button>
      </div>
    </div>
  );
}

