import React, { useEffect, useState, Suspense } from "react";
import { Sparkles, ArrowRight, ChevronRight } from "lucide-react";
import { api } from "../lib/api";
import { Card, Drawer, Eyebrow, PageHeader, Pill, SectionHeader, StatusDot, Tabs } from "../shared/ui/studyos";
import PlanByTopic from "../features/study/components/PlanByTopic";
import CycleCountdown from "../features/study/components/CycleCountdown";
import WeekTruth, { mockTrendLabel } from "../features/study/components/WeekTruth";
import PlanRiskNotes from "../features/study/components/PlanRiskNotes";
import useApiAction from "../lib/hooks/useApiAction";
import HowItWorksHeaderButton from "../shared/components/HowItWorksHeaderButton";
import useCalibrationPriors from "../features/study/hooks/useCalibrationPriors";
import PrePlanCalibration from "../features/study/components/PrePlanCalibration";
import ExamNotReady from "../features/study/components/ExamNotReady";
import { SYLLABUS_SOON_LABEL } from "../shared/hooks/useExamOptions";

// Lazy so PlanImpactTimeline and its chart deps stay out of the plan page's
// initial chunk — the timeline only loads when the "Plan changes" tab opens.
const PlanTimelineTab = React.lazy(() => import("../features/study/components/PlanTimelineTab"));

// Lazy for the same reason: the board and its palette only load when the
// "Arrange" tab opens, so the plan page's own initial chunk is unchanged.
const PlannerBoard = React.lazy(() =>
  import("../features/study/components/planner-board/PlannerBoard"),
);

const STATUS_TONE = {
  completed: "sage",
  in_progress: "ink",
  skipped: "dusk",
  missed: "rose",
  planned: "outline",
};

// `target` is the daily-hour ceiling used to scale the per-day bar. Defaults
// to 7 when no plan target is known, but the label calls out the reference
// so users in 4h/day or 10h/day plans don't read 75% as their adherence.
function DayCell({ d, target = 7 }) {
  const denom = target > 0 ? target : 7;
  const pct = Math.max(0, Math.min(100, Math.round((d.hrs / denom) * 100)));
  return (
    <div
      className={`rounded-xl border p-3 relative ${
        d.isToday ? "border-[#2E2218] bg-[#FBF6EF]" : "border-[#E7DECB] bg-white/60"
      }`}
    >
      {d.isToday && (
        <div className="absolute -top-2 left-3 px-2 py-0.5 rounded-full bg-[#2E2218] text-[#F3EADB] text-[9px] uppercase tracking-[0.18em] font-semibold">
          Today
        </div>
      )}
      <div className="num-mono text-[10.5px] text-clay-700">{d.label}</div>
      <div className="mt-2.5 flex items-center gap-2 text-[11px] text-clay-700">
        <span className="num-mono">{d.hrs}h focus</span>
      </div>
      <div className="mt-2.5">
        <div className="h-[5px] bg-[#EFE2C9] rounded-full overflow-hidden">
          <div className="h-full bg-sage-500" style={{ width: `${pct}%` }} />
        </div>
        <div className="text-[10.5px] text-clay-700 mt-1 num-mono">
          {pct}% of {denom}h
        </div>
      </div>
    </div>
  );
}

// Planner refusal reasons, in the aspirant's terms. The server sends the
// planner's own vocabulary verbatim; anything unmapped falls back to a plain
// line rather than leaking an internal code onto a learner surface.
const SWITCH_NOTICES = {
  calibration_required:
    "Exam updated. Answer a few quick questions about this exam to get your plan.",
  no_locked_coverage:
    "Exam updated. We're still preparing the syllabus for this exam — your plan will follow.",
  planner_activation_disabled:
    "Exam updated. Planning isn't open for this exam yet.",
  all_topics_muted:
    "Exam updated. Every topic is muted — unmute one to get a plan.",
  no_target_exam: "Exam updated. Pick an exam to get a plan.",
};

// `mockTrendLabel` now lives beside the panel that renders it (WeekTruth), and
// is re-exported here because it was this module's export first.
export { mockTrendLabel };

// "Day N · theme" only when the server knows N. `study_plans.start_date`
// supplies it; a plan without a parseable start date has no day number, and the
// heading drops the segment rather than printing the absence.
export function planHeading(plan) {
  if (!plan) return "Your week, with every change traced.";
  const theme = plan.theme || "Active plan";
  return Number.isFinite(plan.day) && plan.day > 0 ? `Day ${plan.day} · ${theme}` : theme;
}

/** "2h 30m" / "45m" — plain time, never a decimal of an hour. */
function formatMinutes(total) {
  const mins = Math.max(0, Math.round(Number(total) || 0));
  if (!mins) return "";
  const h = Math.floor(mins / 60);
  const m = mins % 60;
  if (!h) return `${m}m`;
  return m ? `${h}h ${m}m` : `${h}h`;
}

function switchNoticeFor(reason) {
  return (
    SWITCH_NOTICES[reason] ||
    "Exam updated. We couldn't build a plan just yet — try again shortly."
  );
}

// PLAN-GUARD-1. A switch that cannot produce a plan is rolled back server-side
// (409 `plan_regeneration_failed`). Why it failed, in the aspirant's terms —
// the planner's code never reaches the page.
const SWITCH_FAILURE_REASONS = {
  no_locked_coverage: "the syllabus for this exam isn't ready for planning yet",
  planner_activation_disabled: "planning isn't open for this exam yet",
  all_topics_muted: "every topic for this exam is muted",
};

export function switchFailureMessage(reason, examName, keptExamName, rolledBack = true) {
  const why =
    SWITCH_FAILURE_REASONS[reason] ||
    "a plan couldn't be built just now — try again shortly";
  const target = examName ? ` to ${examName}` : "";
  // The server could not put everything back. Do not claim "unchanged": the
  // page re-reads the exam and plan, and the no-active-plan banner takes over.
  if (!rolledBack) {
    return `Couldn't switch${target}: ${why}. We couldn't fully undo the change — check your exam and plan below.`;
  }
  const kept = keptExamName
    ? `Your exam is unchanged — still ${keptExamName}.`
    : "Your exam is unchanged.";
  return `Couldn't switch${target}: ${why}. ${kept}`;
}

function isSwitchRollback(e) {
  const code = e?.code || e?.data?.code || e?.detail?.code;
  return e?.status === 409 && code === "plan_regeneration_failed";
}

function planFromResponse(d) {
  return {
    plan: d?.plan || null,
    tasks: Array.isArray(d?.tasks) ? d.tasks : [],
    // "none" = a target exam and zero active plans. Absent on older payloads.
    planState: typeof d?.plan_state === "string" ? d.plan_state : null,
  };
}

/**
 * SYL-1 (L5): `?tab=arrange[&topic_id=<uuid>]` opens Arrange, optionally
 * filtered to one topic (the roadmap's Schedule link). Read once at mount from
 * the URL; `null` when the link did not ask for Arrange.
 */
function arrangeLinkFromLocation() {
  if (typeof window === "undefined") return null;
  const params = new URLSearchParams(window.location.search);
  if (params.get("tab") !== "arrange") return null;
  return { topicId: params.get("topic_id") || null, subjectId: params.get("subject_id") || null };
}

export default function StudyPlan() {
  const [plan, setPlan] = useState({ tasks: [], plan: null });
  const [focus, setFocus] = useState({ total_hours_7d: 0, week: [] });
  const [review, setReview] = useState(null);
  // One read of the cycle for the whole page: the countdown line and the
  // dates behind it come from the same payload, and so do the risk notes.
  const [timeline, setTimeline] = useState(null);
  const [subjectsOpen, setSubjectsOpen] = useState(false);
  const [err, setErr] = useState("");
  const [draft, setDraft] = useState(null);
  const [draftLoading, setDraftLoading] = useState(false);
  const [draftOpen, setDraftOpen] = useState(false);
  const [applying, setApplying] = useState(false);
  const [applyError, setApplyError] = useState("");
  const [examItems, setExamItems] = useState([]);
  const [examsLoading, setExamsLoading] = useState(true);
  const [examsError, setExamsError] = useState("");
  const [selectedExamId, setSelectedExamId] = useState("");
  const [trackedExams, setTrackedExams] = useState([]);
  // Exam selector is drawer-driven now: the page shows the current selection as
  // chips plus one "Change or add exam" control, and the full searchable list —
  // planner-ready first, not-ready collapsed under "Other exams" — lives in the
  // drawer instead of rendering every exam inline.
  // Set from PUT /api/study/target-exam. A switch either lands with a plan, or
  // lands needing calibration (the notice says what is still needed), or is
  // rolled back by the server — then `switchError` says why and that the exam
  // was left unchanged.
  const [switchNotice, setSwitchNotice] = useState("");
  const [switchError, setSwitchError] = useState("");
  const [generateHint, setGenerateHint] = useState("");
  const calibrationGateRef = React.useRef(null);
  const [selectorOpen, setSelectorOpen] = useState(false);
  const [examSearch, setExamSearch] = useState("");
  const [showOtherExams, setShowOtherExams] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);
  const [arrangeLink] = useState(arrangeLinkFromLocation);
  const [tab, setTab] = useState(arrangeLink ? "arrange" : "plan");
  const [arrangeTopicId, setArrangeTopicId] = useState(arrangeLink?.topicId || null);
  // JOURNEY-1: `&subject_id=<uuid>` narrows Arrange to one subject.
  const [arrangeSubjectId, setArrangeSubjectId] = useState(arrangeLink?.subjectId || null);
  const { run: runTaskAction } = useApiAction();
  const { run: runApply } = useApiAction();
  const {
    calibrated,
    checkFailed,
    needsUpdate,
    requiredSubjects,
    items: calibrationItems,
    attemptsUsed: calibrationAttempts,
    loading: calibrationLoading,
    saving: calibrationSaving,
    error: calibrationError,
    submit: submitCalibration,
    skip: skipCalibration,
    refetch: refetchCalibration,
  } = useCalibrationPriors(selectedExamId);
  // Edit affordance for already-calibrated users ("update anytime").
  const [showEditCalibration, setShowEditCalibration] = useState(false);

  async function refetchPlan() {
    try {
      const d = await api.get("/api/study/plan");
      setPlan(planFromResponse(d));
    } catch (e) {
      if (process.env.NODE_ENV !== "production") console.error(e);
    }
  }

  useEffect(() => {
    api
      .get("/api/study/plan")
      .then((d) => setPlan(planFromResponse(d)))
      .catch((e) => {
        setErr("Study plan is temporarily unavailable.");
        if (process.env.NODE_ENV !== "production") console.error(e);
      });
    api
      .get("/api/study/focus/summary")
      .then((d) => setFocus({ total_hours_7d: d?.total_hours_7d || 0, week: Array.isArray(d?.week) ? d.week : [] }))
      .catch(() => setFocus({ total_hours_7d: 0, week: [] }));
    api
      .get("/api/study/weekly-review")
      .then((d) => setReview(d || null))
      .catch(() => setReview(null));
    api
      .get("/api/study/plan/timeline")
      .then((d) => setTimeline(d || null))
      .catch(() => setTimeline(null));
    setExamsLoading(true);
    setExamsError("");
    api
      .get("/api/study/exams")
      .then((d) => {
        setExamItems(Array.isArray(d?.items) ? d.items : []);
        setExamsError("");
      })
      .catch((e) => {
        if (process.env.NODE_ENV !== "production") console.error(e);
        // The endpoint fails as a whole or not at all, so "try again in a
        // moment" was advice that could not work. Say what is true and give the
        // one action that helps.
        setExamsError(
          "Exams aren't loading. Reload the page — if it keeps failing, your saved exam still drives your plan.",
        );
      })
      .finally(() => setExamsLoading(false));
    // Hydrate the picker from the user's stored target so the "Choose your
    // exam" empty state only shows when nothing is selected server-side.
    api
      .get("/api/study/target-exam")
      .then((d) => {
        const id = d?.selected_exam?.id;
        if (id) setSelectedExamId(id);
      })
      .catch(() => {});
    api
      .get("/api/study/tracked-exams")
      .then((d) => setTrackedExams(Array.isArray(d?.items) ? d.items : []))
      .catch(() => setTrackedExams([]));
  }, [reloadKey]);

  // Exam-switch reset: clear the previous exam's plan/tasks so stale tasks
  // from a prior selection can't suppress the calibration gate for a freshly
  // selected exam. The hook independently refetches calibration for the new
  // exam, so switching from a calibrated exam to an uncalibrated one re-shows
  // the interstitial.
  //
  // We must clear ONLY on a genuine A→B switch between two non-empty exam ids.
  // The initial empty→hydrated transition (target-exam GET populating the
  // stored exam id) is NOT a switch: clearing there races the concurrent
  // /api/study/plan hydration and nondeterministically erases the active plan.
  // Tracking the previous NON-EMPTY id (instead of skipping only the first
  // run) makes that initial hydration safe regardless of response ordering.
  const prevNonEmptyExamId = React.useRef("");
  useEffect(() => {
    if (!selectedExamId) return; // cleared selection — nothing to reset against
    const prev = prevNonEmptyExamId.current;
    prevNonEmptyExamId.current = selectedExamId;
    // Only an actual change between two real exams clears the plan. Initial
    // empty→B hydration (prev === "") falls through untouched.
    if (prev && prev !== selectedExamId) {
      setPlan({ tasks: [], plan: null });
      setShowEditCalibration(false);
    }
  }, [selectedExamId]);

  async function handleCalibrationSubmit(bands, attemptsUsed) {
    try {
      const result = await submitCalibration(bands, attemptsUsed);
      // Close the edit panel only once the save fully succeeds and the
      // required set is covered (calibrated stays true / becomes true).
      setShowEditCalibration(false);
      return result;
    } catch (e) {
      if (process.env.NODE_ENV !== "production") console.error(e);
    }
  }

  async function handleCalibrationSkip() {
    try {
      await skipCalibration();
      setShowEditCalibration(false);
    } catch (e) {
      if (process.env.NODE_ENV !== "production") console.error(e);
    }
  }

  async function refreshTrackedExams() {
    try {
      const d = await api.get("/api/study/tracked-exams");
      setTrackedExams(Array.isArray(d?.items) ? d.items : []);
    } catch {
      // best-effort UI refresh; the picker grid below still works.
    }
  }

  async function removeTrackedExam(examId, examName, confirmPrimary = false) {
    const suffix = confirmPrimary ? "?confirm=true" : "";
    try {
      await api.del(`/api/study/tracked-exams/${examId}${suffix}`);
      await refreshTrackedExams();
      // If we cleared the primary, mirror that in local state so the picker
      // grid drops back to "Choose your exam".
      if (confirmPrimary && selectedExamId === examId) setSelectedExamId("");
    } catch (e) {
      if (e?.status === 409 && !confirmPrimary) {
        const ok = window.confirm(
          `Remove ${examName}? It is your primary exam — this will clear your plan target.`,
        );
        if (ok) return removeTrackedExam(examId, examName, true);
      }
      throw e;
    }
  }

  async function chooseExam(examId, confirm = false, replace = false) {
    const params = [confirm ? "confirm_archive=true" : "", replace ? "replace=true" : ""].filter(Boolean);
    const suffix = params.length ? `?${params.join("&")}` : "";
    try {
      // skipUpgradePrompt: a free plan covers one exam, and switching to a
      // different one is allowed — so this 402 is answered here with a
      // "switch instead" question, not with the generic upgrade dialog.
      const resp = await api.put(`/api/study/target-exam${suffix}`, { exam_id: examId }, { skipUpgradePrompt: true });
      setSwitchError("");
      setGenerateHint("");
      setSelectedExamId(examId);
      // The switch stood without a plan only when calibration is what is
      // missing. Say so, and open on the calibration step for the new exam.
      const planless = resp?.plan && resp.plan.created === false;
      setSwitchNotice(planless ? switchNoticeFor(resp.plan.reason) : "");
      if (planless) setTab("plan");
      await refreshTrackedExams();
      // Re-read the plan for the exam now in force (also refreshes plan_state).
      await refetchPlan();
    } catch (e) {
      if (isSwitchRollback(e)) {
        // Rolled back server-side: nothing about the switch persisted. Say why,
        // in words, and that the exam is unchanged. Never a silent no-op.
        const body = e?.data || e?.detail || {};
        const attempted = examItems.find((x) => x.id === examId);
        const kept = examItems.find((x) => x.id === selectedExamId);
        setSwitchNotice("");
        setSwitchError(
          switchFailureMessage(
            body.reason,
            attempted?.name,
            kept?.name,
            body.rolled_back !== false,
          ),
        );
        // Close the drawer so the message is not hidden behind it.
        closeSelector();
        // A partial unwind may have left a different exam or no plan: re-read
        // both so the page (and the no-active-plan banner) shows what is true.
        if (body.rolled_back === false) setReloadKey((k) => k + 1);
        return;
      }
      if (e?.status === 409 && !confirm) {
        const ok = window.confirm("Replace current plan for the selected exam?");
        if (ok) return chooseExam(examId, true, replace);
      }
      if (e?.status === 402 && e?.detail?.feature === "tracked_exams" && !replace) {
        const limit = Number(e.detail.limit || 1);
        const ok = window.confirm(
          limit > 1
            ? `Pro plans for up to ${limit} exams. Switch to this exam and drop your oldest one?`
            : "The free plan covers one exam. Switch your plan to this exam instead? Pro plans for up to 3 exams.",
        );
        if (ok) return chooseExam(examId, confirm, true);
        return undefined;
      }
      throw e;
    }
  }

  // Close the selector and reset its transient view state so a stale search or
  // expanded "Other exams" section doesn't persist into the next open.
  function closeSelector() {
    setSelectorOpen(false);
    setExamSearch("");
    setShowOtherExams(false);
  }

  // Pick an exam from the selector drawer, then close it on success. Only
  // planner-ready exams are selectable (not-ready exams render as informational
  // rows), matching the tracked-strip rule. A failed choose (e.g. the user
  // cancels the replace-plan confirm, or the PUT errors) keeps the drawer open
  // so the selection isn't silently lost.
  async function chooseExamFromSelector(examId) {
    try {
      await chooseExam(examId);
      closeSelector();
    } catch (e) {
      if (process.env.NODE_ENV !== "production") console.error(e);
    }
  }

  // PLAN-UX-01. auto_regenerate decides whether the header may promise that
  // nothing changes without an apply — with the nightly sweep on, that promise
  // is false. Read from the existing preferences endpoint; null while in
  // flight so the copy never flips mid-load.
  const [autoRegenerate, setAutoRegenerate] = useState(null);
  useEffect(() => {
    let done = false;
    api
      .get("/api/study/plan/preferences")
      .then((d) => {
        if (!done) setAutoRegenerate(d?.auto_regenerate !== false);
      })
      // A failed preferences read must not change the promise the page makes.
      // Leaving it null keeps the neutral copy rather than asserting either way.
      .catch(() => {});
    return () => {
      done = true;
    };
  }, []);

  function routeToCalibration() {
    setTab("plan");
    setGenerateHint("Set your starting point first — your plan is built from it.");
    // After the tab swap has rendered the calibration step.
    setTimeout(() => {
      const el = calibrationGateRef.current;
      if (!el) return;
      if (typeof el.scrollIntoView === "function") el.scrollIntoView({ block: "start" });
      if (typeof el.focus === "function") el.focus();
    }, 0);
  }

  // The no-active-plan banner's one action. It is the existing regenerate path;
  // when calibration is what stands in the way it goes there instead of
  // no-opping (previewRegenerate fails closed on calibrated !== true).
  function generateFromBanner() {
    setGenerateHint("");
    if (calibrated === true) {
      setTab("plan");
      previewRegenerate();
      return;
    }
    if (calibrated === false && !checkFailed) {
      routeToCalibration();
      return;
    }
    // Calibration state unknown (loading or the check failed): re-check, say so.
    setGenerateHint("Checking your setup — try again in a moment.");
    refetchCalibration();
  }

  async function previewRegenerate() {
    if (!selectedExamId) return;
    // Defense-in-depth: never let plan generation proceed unless calibration
    // has RESOLVED to calibrated === true. Blocking only on `false` would fail
    // open while the GET is still in flight (calibrated === null). The UI also
    // hides these controls until calibrated === true.
    if (calibrated !== true) return;
    setDraftLoading(true);
    setDraftOpen(true);
    setApplyError("");
    try {
      const d = await api.get("/api/study/plan/draft");
      if (d?.calibration_required || d?.reason === "calibration_required") {
        // The planner is asking for calibration. Route there instead of showing
        // a dead "cannot regenerate" drawer.
        setDraftOpen(false);
        setDraft(null);
        routeToCalibration();
        refetchCalibration();
        return;
      }
      setDraft(d || null);
    } catch (e) {
      setDraft({ generated: false, reason: "error", error: e?.message });
    } finally {
      setDraftLoading(false);
    }
  }

  async function applyDraft() {
    if (!selectedExamId) return;
    // Same fail-closed rule as previewRegenerate: only proceed once calibration
    // has resolved to true (blocks the loading `null` state too).
    if (calibrated !== true) return;
    setApplying(true);
    setApplyError("");
    const result = await runApply({
      action: async () => {
        const resp = await api.post("/api/study/plan/apply", {});
        // The apply only counts as success when the planner persisted. A
        // failed persist now comes back as a non-2xx (api.post throws), but
        // guard the 2xx-with-flags case too so we never close the drawer or
        // toast success on a half-written plan.
        if (resp && (resp.generated === false || resp.applied === false)) {
          const err = new Error(resp.reason || "apply_failed");
          err.reason = resp.reason;
          err.detail = { reason: resp.reason };
          throw err;
        }
        return resp;
      },
      successMessage: "Plan applied.",
      errorMessage: "Couldn't apply plan — try again.",
    });
    // Success UI (close drawer, reload) only when neither flag was false.
    if (result?.ok) {
      setDraftOpen(false);
      setDraft(null);
      setReloadKey((k) => k + 1);
    } else {
      const e = result?.error;
      const reason =
        e?.detail?.reason || e?.reason || e?.data?.detail?.reason || "";
      setApplyError(reason || e?.message || "Couldn't apply plan — try again.");
    }
    setApplying(false);
  }

  async function toggle(t) {
    const wasStatus = t.status || (t.done ? "completed" : "planned");
    const nextStatus = wasStatus === "completed" ? "planned" : "completed";
    const patchTo = (status, serverRow) => (p) => ({
      ...p,
      tasks: p.tasks.map((x) =>
        x.id === t.id
          ? {
              // Accept the server-returned row as state-of-record if present.
              // The server may canonicalise the status to something other than
              // "completed"/"planned" (e.g. "carried_forward" / "rescheduled");
              // forcing the local state to "completed" would mis-reconcile.
              ...(serverRow || x),
              done: (serverRow?.status || status) === "completed",
              status: serverRow?.status || status,
            }
          : x,
      ),
    });
    await runTaskAction({
      optimistic: () => setPlan(patchTo(nextStatus)),
      action: () => api.put(`/api/study/tasks/${t.id}`, { status: nextStatus }),
      onSuccess: (resp) => {
        if (resp && typeof resp === "object" && resp.id) {
          setPlan(patchTo(nextStatus, resp));
        }
      },
      rollback: () => setPlan(patchTo(wasStatus)),
      errorMessage: "Couldn't save task — try again.",
    });
  }

  async function updateStatus(t, status) {
    const wasStatus = t.status || (t.done ? "completed" : "planned");
    const patchTo = (s) => (p) => ({
      ...p,
      tasks: p.tasks.map((x) =>
        x.id === t.id ? { ...x, done: s === "completed", status: s } : x,
      ),
    });
    const result = await runTaskAction({
      optimistic: () => setPlan(patchTo(status)),
      action: () => api.put(`/api/study/tasks/${t.id}`, { status }),
      rollback: () => setPlan(patchTo(wasStatus)),
      errorMessage: "Couldn't update task — try again.",
    });
    if (result.ok) refetchPlan();
  }

  async function carryForward() {
    const result = await runTaskAction({
      action: () => api.post("/api/study/tasks/carry-forward", {}),
      successMessage: "Backlog carried forward.",
      errorMessage: "Couldn't carry forward backlog — try again.",
    });
    if (result.ok) refetchPlan();
  }

  const tasks = Array.isArray(plan.tasks) ? plan.tasks : [];
  // Compare on `YYYY-MM-DD` derived from each side's local timezone, not on
  // weekday-short. Parsing the backend's `YYYY-MM-DD` string with `new Date`
  // treats it as UTC midnight; asking for the local weekday near midnight
  // in IST/PST etc. shifted "Today" to the wrong tile.
  const todayLocalIso = (() => {
    const d = new Date();
    const tz = d.getTimezoneOffset() * 60000;
    return new Date(d.getTime() - tz).toISOString().slice(0, 10);
  })();
  const week = (focus.week || []).map((d) => {
    const isoDate = typeof d.date === "string" ? d.date.slice(0, 10) : "";
    // For the label, parse the date-only string as local (append T00:00:00
    // to anchor it) — otherwise UTC midnight is one day earlier in negative
    // offsets.
    const labelDate = isoDate ? new Date(`${isoDate}T00:00:00`) : new Date(d.date);
    const label = labelDate.toLocaleDateString("en-US", { weekday: "short" });
    return {
      label,
      hrs: Number(((d.minutes || 0) / 60).toFixed(1)),
      isToday: isoDate === todayLocalIso,
    };
  });
  const hasWeek = week.some((x) => x.hrs > 0);
  // Resolve a daily-hour target from whichever signal the backend provides.
  // Falls back to the weekly planned hours / 7, then to 7h as the visual
  // baseline. Per-day bars are scaled against this so a user on a 4h/day
  // plan no longer reads "75% of 7h" as their adherence.
  const dailyTargetHours = (() => {
    const explicit = Number(plan.plan?.daily_target_hours);
    if (Number.isFinite(explicit) && explicit > 0) return explicit;
    const weekly = Number(review?.hours_planned);
    if (Number.isFinite(weekly) && weekly > 0) return Math.round((weekly / 7) * 10) / 10;
    return 7;
  })();
  const done = tasks.filter((t) => t.done || t.status === "completed").length;
  // Total planned time for today, straight from the blocks. Shown beside the
  // count because "6 blocks" says nothing about whether the day fits.
  const plannedMinutes = tasks.reduce(
    (sum, t) => sum + Number(t.planned_minutes || t.duration_mins || 0),
    0,
  );
  const selectedExam = examItems.find((e) => e.id === selectedExamId);

  // Selector drawer lists: planner-ready exams first, not-ready exams collapsed
  // under "Other exams". Both honour the search box. When the user is actively
  // searching we auto-reveal the not-ready group so a matching exam isn't hidden
  // behind a collapsed section.
  const examQuery = examSearch.trim().toLowerCase();
  const examMatches = (e) => !examQuery || (e.name || "").toLowerCase().includes(examQuery);
  const readyExams = examItems.filter((e) => e.planner_ready && examMatches(e));
  const otherExams = examItems.filter((e) => !e.planner_ready && examMatches(e));
  const otherExamsExpanded = showOtherExams || Boolean(examQuery);

  // Calibration gating, derived from the authoritative hook state.
  // - Unresolved: an exam is selected but calibration has not resolved yet
  //   (still loading OR calibrated === null). We must NOT render plan action
  //   controls here — doing so fails open and lets an ungated user generate a
  //   plan before the GET lands. Show a small "checking" state instead.
  // - Blocking gate: calibration resolved and the user is NOT calibrated
  //   (calibrated === false). The interstitial replaces the plan controls.
  // - Edit (non-blocking): a calibrated user who needs an update or explicitly
  //   chose to edit; the same interstitial renders prefilled without blocking.
  const hasExam = Boolean(selectedExamId);
  const calibrationReady = hasExam && !calibrationLoading;
  // Fail-closed read error: the server couldn't determine the gate. Surface a
  // retry state INSTEAD of the interstitial (which would render with no
  // subjects) and INSTEAD of the plan controls. Takes priority over every
  // calibrated/uncalibrated branch below.
  const calibrationCheckFailed = calibrationReady && checkFailed;
  // Unresolved = exam chosen but we don't yet have a definitive boolean.
  const calibrationUnresolved = hasExam && (calibrationLoading || calibrated === null);
  // Plan action controls (Suggest changes / Regenerate / Apply) may render ONLY
  // once calibration has resolved to true and the check did not fail. Everything
  // else hides them.
  const planControlsReady =
    calibrationReady && !calibrationCheckFailed && calibrated === true;
  const planControlsBlocked =
    calibrationReady && !calibrationCheckFailed && calibrated === false;
  // Only offer the edit affordance when there are subjects to edit. With an
  // empty required set the user is auto-calibrated and opening the interstitial
  // would hang on an empty "no subjects" state.
  const hasEditableSubjects = requiredSubjects.length > 0;
  const showEditPanel =
    planControlsReady && hasEditableSubjects && showEditCalibration;
  // The blocking interstitial must NEVER render when the read failed: a failed
  // GET has no authoritative required set, so the interstitial would show with
  // no subjects. `calibrationCheckFailed` takes priority and the retry state is
  // shown instead. (planControlsBlocked / showEditPanel already exclude the
  // check-failed case; the explicit `!calibrationCheckFailed` guard here makes
  // that invariant load-bearing and robust against future refactors.)
  const showCalibrationGate =
    !calibrationCheckFailed && (planControlsBlocked || showEditPanel);
  // PLAN-GUARD-1: a target exam and zero active plans. Nothing regenerates a
  // plan for this account on its own, so the page must offer the route back.
  const noActivePlan = hasExam && plan.planState === "none";
  const noPlanMessage = noActivePlan
    ? selectedExam?.name
      ? `No active plan for ${selectedExam.name}.`
      : "No active plan for your exam."
    : "";
  const showUpdateBanner =
    planControlsReady &&
    hasEditableSubjects &&
    needsUpdate &&
    !showEditCalibration;

  return (
    <div className="space-y-6" data-testid="study-plan-page">
      {err && <div className="rounded-xl bg-clay-50 text-clay-800 text-xs px-3 py-2">{err}</div>}
      <Card>
        <SectionHeader eyebrow="Study OS setup" title="Choose your exam" />
        {trackedExams.length > 0 && (
          <div className="mt-3" data-testid="tracked-exams-strip">
            <div className="text-[11px] uppercase tracking-[0.18em] text-clay-700 mb-2">
              Your tracked exams
            </div>
            <div className="flex flex-wrap gap-2">
              {trackedExams.map((e) => (
                <div
                  key={e.id}
                  className={`inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs ${
                    e.is_primary
                      ? "border-[#2E2218] bg-[#FBF6EF] text-[#2E2218]"
                      : "border-clay-300 bg-white/70 text-clay-700"
                  }`}
                  data-testid={`tracked-exam-${e.slug}`}
                  data-primary={e.is_primary ? "true" : "false"}
                >
                  {e.is_primary ? (
                    <span className="font-semibold">{e.name}</span>
                  ) : (
                    <button
                      type="button"
                      className="link-under"
                      onClick={() => chooseExam(e.id)}
                      disabled={!e.planner_ready}
                      title={
                        e.planner_ready
                          ? "Make primary"
                          : SYLLABUS_SOON_LABEL
                      }
                    >
                      {e.name}
                    </button>
                  )}
                  {e.is_primary && (
                    <span className="num-mono text-[9px] uppercase tracking-[0.18em] rounded-full border border-sage-400 bg-sage-50 text-sage-700 px-1.5 py-0.5">
                      Primary
                    </span>
                  )}
                  <button
                    type="button"
                    aria-label={`Remove ${e.name}`}
                    onClick={() => removeTrackedExam(e.id, e.name)}
                    className="text-clay-700 hover:text-clay-900"
                  >
                    ×
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}
        {examsLoading ? (
          <p className="text-sm text-clay-700 mt-3" data-testid="exams-loading">
            Loading exams…
          </p>
        ) : examsError ? (
          <p className="text-sm text-amber-700 mt-3" data-testid="exams-error">
            {examsError}
          </p>
        ) : examItems.length === 0 ? (
          <p className="text-sm text-clay-700 mt-3" data-testid="exams-empty">
            No active exams configured. Contact admin.
          </p>
        ) : (
          <div className="mt-3 flex flex-wrap items-center gap-2">
            {/* Keep the current selection visible even while the selector is
                closed AND before it lands in the tracked strip (fresh hydration
                from /api/study/target-exam returns the id before the tracked
                list has it). The strip above covers the tracked case. */}
            {selectedExam && trackedExams.length === 0 && (
              <span
                className="inline-flex items-center gap-2 rounded-full border border-[#2E2218] bg-[#FBF6EF] px-3 py-1.5 text-xs text-[#2E2218]"
                data-testid="selected-exam-chip"
              >
                <span className="font-semibold">{selectedExam.name}</span>
                <span className="num-mono text-[9px] uppercase tracking-[0.18em] rounded-full border border-sage-400 bg-sage-50 text-sage-700 px-1.5 py-0.5">
                  Primary
                </span>
              </span>
            )}
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setSelectorOpen(true)}
              data-testid="open-exam-selector"
            >
              {selectedExamId || trackedExams.length ? "Change or add exam" : "Choose your exam"}
            </button>
          </div>
        )}
        {switchNotice ? (
          <p className="text-sm text-clay-700 mt-3" data-testid="exam-switch-notice">
            {switchNotice}
          </p>
        ) : null}
        {switchError ? (
          <p
            role="alert"
            className="mt-3 rounded-xl border border-rose-300 bg-rose-50 px-3 py-2 text-sm font-medium text-rose-900"
            data-testid="exam-switch-error"
          >
            {switchError}
          </p>
        ) : null}
        {!examsLoading && !examsError && examItems.length > 0 && !selectedExamId && (
          <p className="text-sm text-clay-700 mt-2">Choose the exam you are preparing for.</p>
        )}
        {selectedExam && !selectedExam.planner_ready && (
          <div className="mt-3" data-testid="study-plan-exam-not-ready">
            <ExamNotReady
              examSlug={selectedExam.slug}
              examName={selectedExam.name}
              compact
              onSwitched={() => setReloadKey((k) => k + 1)}
            />
          </div>
        )}
      </Card>

      {noActivePlan && (
        <div
          role="status"
          className="rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 flex flex-wrap items-center justify-between gap-3"
          data-testid="no-active-plan-banner"
        >
          <div>
            <p className="text-[13px] font-medium text-amber-900">{noPlanMessage}</p>
            {generateHint ? (
              <p className="text-[12px] text-amber-800 mt-0.5" data-testid="no-active-plan-hint">
                {generateHint}
              </p>
            ) : null}
          </div>
          <button
            type="button"
            className="btn btn-primary shrink-0"
            onClick={generateFromBanner}
            data-testid="generate-plan-btn"
          >
            Generate plan
          </button>
        </div>
      )}

      <Tabs
        value={tab}
        onChange={setTab}
        options={[
          { value: "plan", label: "This week" },
          { value: "arrange", label: "Arrange" },
          { value: "changes", label: "Plan changes" },
        ]}
      />

      {tab === "arrange" ? (
        <Suspense
          fallback={
            <Card>
              <p className="text-sm text-clay-700">Loading your board…</p>
            </Card>
          }
        >
          <PlannerBoard
            topicId={arrangeTopicId}
            subjectId={arrangeSubjectId}
            onClearTopic={() => {
              setArrangeTopicId(null);
              setArrangeSubjectId(null);
            }}
            noPlanMessage={noPlanMessage}
          />
        </Suspense>
      ) : tab === "changes" ? (
        <Suspense
          fallback={
            <Card>
              <p className="text-sm text-clay-700">Loading plan changes…</p>
            </Card>
          }
        >
          <PlanTimelineTab />
        </Suspense>
      ) : (
        <>
      {/* Calibration gate: a not-yet-calibrated user must calibrate before any
          plan generation. The interstitial replaces the plan action controls
          (no plan.tasks.length escape hatch — stale tasks must not bypass it).
          A calibrated user who needs an update (or clicked the edit link) gets
          the same component prefilled, NON-blocking. */}
      {showCalibrationGate && (
        <div className="mt-6" ref={calibrationGateRef} tabIndex={-1} data-testid="calibration-gate">
          {planControlsBlocked && selectedExam?.name ? (
            <h2 className="mb-3 text-[15px] font-semibold text-[#2E2218]" data-testid="calibration-gate-heading">
              Set your starting point for {selectedExam.name}
            </h2>
          ) : null}
          <PrePlanCalibration
            requiredSubjects={requiredSubjects}
            items={calibrationItems}
            attemptsUsed={calibrationAttempts}
            onSubmit={handleCalibrationSubmit}
            onSkip={handleCalibrationSkip}
            saving={calibrationSaving}
            error={calibrationError}
          />
        </div>
      )}

      {/* Non-blocking "needs update" banner for calibrated users. */}
      {showUpdateBanner && (
        <div
          className="mt-6 rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 flex items-center justify-between gap-3"
          data-testid="calibration-update-banner"
        >
          <div>
            <div className="text-[13px] font-medium text-amber-900">
              Update your starting point
            </div>
            <p className="text-[12px] text-amber-800 mt-0.5">
              Your subjects changed. Recalibrate so your plan stays accurate.
            </p>
          </div>
          <button
            type="button"
            className="btn btn-secondary shrink-0"
            onClick={() => setShowEditCalibration(true)}
            data-testid="calibration-update-btn"
          >
            Update
          </button>
        </div>
      )}

      <PageHeader
        eyebrow="Your study plan"
        title={planHeading(plan.plan)}
        sub={
          plan.plan
            ? planHeaderSub(autoRegenerate)
            : "Create or regenerate a study plan to start tracking progress."
        }
        right={
          <div className="text-right">
            <div className="mb-2 flex justify-end items-center gap-2">
              <StatusDot state="live" label="" />
              <HowItWorksHeaderButton
                defaultTopic="study_plan"
                pageName="Study Plan"
              />
            </div>
            {calibrationUnresolved ? (
              // Gate not resolved yet — render neither the controls (which would
              // fail open) nor the interstitial, just a lightweight loading note.
              <p className="text-[12px] text-clay-700" data-testid="plan-controls-checking">
                Checking your setup…
              </p>
            ) : calibrationCheckFailed ? (
              // Fail-closed read error — non-blocking retry, no controls, no
              // interstitial. Plan generation handlers stay gated on
              // calibrated === true so they no-op here regardless.
              <div
                className="flex items-center justify-end gap-2"
                data-testid="plan-controls-check-failed"
              >
                <span className="text-[12px] text-clay-700">
                  Couldn't check your study setup.
                </span>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={refetchCalibration}
                  data-testid="calibration-retry-btn"
                >
                  Retry
                </button>
              </div>
            ) : planControlsBlocked ? (
              <p className="text-[12px] text-clay-700" data-testid="plan-controls-gated">
                Calibrate your starting point to generate a plan.
              </p>
            ) : planControlsReady ? (
              <div className="flex items-center justify-end gap-2">
                {hasEditableSubjects ? (
                  <button
                    type="button"
                    className="text-[12px] link-under text-clay-700"
                    onClick={() => setShowEditCalibration(true)}
                    data-testid="calibration-edit-link"
                  >
                    Update starting point
                  </button>
                ) : null}
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={previewRegenerate}
                  disabled={!planControlsReady}
                  data-testid="regenerate-plan-btn"
                >
                  <Sparkles className="h-3.5 w-3.5" /> Regenerate plan
                </button>
              </div>
            ) : null}
          </div>
        }
      />

      {isAutoRefreshedToday(plan.plan?.last_refresh) ? (
        <p
          className="text-[12.5px] text-clay-700"
          role="status"
          data-testid="auto-refresh-notice"
        >
          Auto-refreshed today · arranged tasks kept ·{" "}
          <button
            type="button"
            className="underline underline-offset-2 hover:text-clay-900"
            onClick={() => setTab("changes")}
            data-testid="auto-refresh-notice-link"
          >
            See plan changes
          </button>
        </p>
      ) : null}

      {/* 1. How long is left. One line; the dates expand in place. */}
      <CycleCountdown timeline={timeline} />

      {/* 2. Today. The page's subject, and the first substantive thing on it. */}
      <Card padded={false} data-testid="today-section">
        <div className="px-7 pt-6 pb-3 flex items-end justify-between gap-4">
          <div>
            <h2 className="font-heading text-[22px] leading-tight">
              {tasks.length} {tasks.length === 1 ? "block" : "blocks"} today
              {plannedMinutes ? (
                <span className="text-clay-700 text-base"> · {formatMinutes(plannedMinutes)}</span>
              ) : null}
            </h2>
            <button type="button" className="text-[12px] mt-1 link-under text-clay-700" onClick={carryForward}>
              Bring forward what you missed
            </button>
          </div>
          <div className="num-mono text-[11.5px] text-clay-700">
            {done}/{tasks.length} done
          </div>
        </div>
        <div className="hairline mx-7" />
        <div className="px-7 pb-6 pt-2">
          {tasks.length ? (
            tasks.map((t) => (
              <TaskRow
                key={t.id}
                task={t}
                onToggle={() => toggle(t)}
                onSetStatus={(status) => updateStatus(t, status)}
              />
            ))
          ) : (
            <p className="py-6 text-sm text-clay-700">
              Nothing is scheduled for today yet. Regenerate your plan, or arrange
              the week yourself.
            </p>
          )}
          <button
            type="button"
            className="mt-3 btn btn-secondary"
            onClick={() => setTab("arrange")}
            data-testid="go-arrange-btn"
          >
            Arrange your week
          </button>
        </div>
      </Card>

      {/* 3. What you actually studied, beside what was planned. */}
      <Card padded={false}>
        <div className="px-7 pt-6 pb-3 flex items-end justify-between gap-4 flex-wrap">
          <div>
            <Eyebrow>This week</Eyebrow>
            <h2 className="font-heading text-[24px] mt-1">
              {review?.hours_studied || 0}h{" "}
              <span className="text-clay-700 text-base">
                studied of {review?.hours_planned || 0}h planned
              </span>
            </h2>
          </div>
        </div>
        <div className="hairline mx-7" />
        <div className="px-7 py-5">
          <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
            {(week.length ? week : [{ label: "—", hrs: 0 }]).map((w, i) => (
              <DayCell key={`${w.label}-${i}`} d={w} target={dailyTargetHours} />
            ))}
          </div>
          {!hasWeek && (
            <div className="mt-3 text-xs text-clay-700">
              No focus sessions yet this week. Start one and your hours land here.
            </div>
          )}
        </div>
      </Card>

      {/* 4. Real numbers only — absent rows rather than invented ones. */}
      <WeekTruth review={review} />

      {/* 5. Why the plan looks like this. */}
      <PlanRiskNotes flags={timeline?.risk_flags} />

      {/* Subject breakdown, for when the week above raises a question. */}
      <div>
        <button
          type="button"
          onClick={() => setSubjectsOpen((v) => !v)}
          aria-expanded={subjectsOpen}
          data-testid="subjects-toggle"
          className="text-[12.5px] link-under text-clay-700"
        >
          {subjectsOpen ? "Hide this week by subject" : "See this week by subject"}
        </button>
        {subjectsOpen && (
          <div className="mt-3">
            <PlanByTopic />
          </div>
        )}
      </div>
        </>
      )}

      <Drawer
        open={selectorOpen}
        onClose={closeSelector}
        title="Choose or add exam"
        width={460}
      >
        <div className="space-y-4" data-testid="exam-selector">
          <input
            type="text"
            value={examSearch}
            onChange={(e) => setExamSearch(e.target.value)}
            placeholder="Search exams…"
            aria-label="Search exams"
            className="w-full rounded-xl border border-[#E7DECB] bg-white/70 px-3 py-2 text-sm text-clay-900 outline-none focus:border-[#2E2218]"
            data-testid="exam-search-input"
          />

          <div>
            <div className="text-[11px] uppercase tracking-[0.18em] text-clay-700 mb-2">
              Planner-ready
            </div>
            {readyExams.length ? (
              <div className="flex flex-col gap-1.5">
                {readyExams.map((e) => (
                  <button
                    key={e.id}
                    type="button"
                    onClick={() => chooseExamFromSelector(e.id)}
                    className={`flex items-center justify-between rounded-xl border px-3 py-2 text-left text-sm ${
                      selectedExamId === e.id
                        ? "border-[#2E2218] bg-[#FBF6EF] text-[#2E2218]"
                        : "border-[#E7DECB] bg-white/60 text-clay-800 hover:bg-clay-50"
                    }`}
                    data-testid={`exam-option-${e.id}`}
                  >
                    <span className="font-medium">{e.name}</span>
                    <span className="num-mono text-[9px] uppercase tracking-[0.18em] text-sage-700">
                      {selectedExamId === e.id ? "Selected" : "Ready"}
                    </span>
                  </button>
                ))}
              </div>
            ) : (
              <p className="text-[12px] text-clay-700" data-testid="exam-selector-no-ready">
                {examQuery
                  ? "No planner-ready exams match your search."
                  : "No planner-ready exams yet."}
              </p>
            )}
          </div>

          {otherExams.length > 0 && (
            <div>
              <button
                type="button"
                onClick={() => setShowOtherExams((v) => !v)}
                aria-expanded={otherExamsExpanded}
                className="flex items-center gap-1 text-[11px] uppercase tracking-[0.18em] text-clay-700 hover:text-clay-900"
                data-testid="toggle-other-exams"
              >
                <ChevronRight
                  className={`h-3 w-3 transition-transform ${otherExamsExpanded ? "rotate-90" : ""}`}
                  aria-hidden="true"
                />
                Other exams ({otherExams.length})
              </button>
              {otherExamsExpanded && (
                <div className="mt-2 flex flex-col gap-1.5" data-testid="other-exams-list">
                  {/* Not-ready exams are informational only — they cannot be
                      made the target (no locked topic coverage yet), matching
                      the tracked-strip rule that disables non-ready switching.
                      Rendered as static rows, never as a mutating control. */}
                  {otherExams.map((e) => (
                    <div
                      key={e.id}
                      className="flex items-center justify-between rounded-xl border border-[#E7DECB] bg-white/40 px-3 py-2 text-sm text-clay-600"
                      data-testid={`exam-option-${e.id}`}
                    >
                      <span>{e.name}</span>
                      <span
                        className="num-mono text-[9px] uppercase tracking-[0.18em] text-clay-500"
                        data-testid={`exam-option-soon-${e.id}`}
                      >
                        {SYLLABUS_SOON_LABEL}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </Drawer>

      <Drawer
        open={draftOpen}
        onClose={() => setDraftOpen(false)}
        title={`Preview changes${selectedExam?.name ? ` · ${selectedExam.name}` : ""}`}
        width={520}
      >
        {draftLoading ? (
          <p className="text-sm text-clay-700">Computing draft plan…</p>
        ) : !draft ? (
          <p className="text-sm text-clay-700">No draft to preview.</p>
        ) : !draft.generated ? (
          <div className="space-y-3">
            <p className="text-sm text-clay-700">
              Cannot regenerate right now.
            </p>
            <p className="text-xs num-mono text-clay-700">{draft.reason || "unknown"}</p>
            {draft.reason === "no_locked_coverage" ? (
              <p className="text-[12px] text-clay-700">
                Locked topic coverage is required before the planner can produce a plan. Ask an
                admin to lock topics in /admin/exam-intelligence.
              </p>
            ) : null}
          </div>
        ) : (
          <DraftDiff
            draft={draft}
            onApply={applyDraft}
            onKeepCurrent={() => setDraftOpen(false)}
            applying={applying}
            applyError={applyError}
            applyDisabled={!selectedExamId || (selectedExam && !selectedExam.planner_ready)}
          />
        )}
      </Drawer>
    </div>
  );
}

// PLAN-UX-01 — the header promise, and the auto-refresh notice.
//
// The old copy ("Nothing changes until you preview and approve it.") was
// false whenever auto_regenerate was on: regen.py's nightly sweep calls
// generate_plan directly, with no draft and no approval step. These two pure
// helpers keep the page honest about which of the two worlds a user is in.

export function planHeaderSub(autoRegenerate) {
  // null = preferences not loaded (or the read failed). Say the part that is
  // true either way rather than picking a side and being wrong half the time.
  if (autoRegenerate === null || autoRegenerate === undefined) {
    return "Preview a plan before you apply it.";
  }
  return autoRegenerate
    ? "We refresh today's tasks each night. Tasks you've arranged stay put."
    : "Nothing changes until you preview and apply it.";
}

export function isAutoRefreshedToday(lastRefresh, now = new Date()) {
  // Both conditions are required and neither is inferred: the trigger must
  // SAY it was the sweep, and the timestamp must be today in UTC. A missing
  // or malformed field means no notice — never a guess from recency alone.
  if (!lastRefresh || lastRefresh.trigger !== "scheduled" || !lastRefresh.at) {
    return false;
  }
  const at = new Date(lastRefresh.at);
  if (Number.isNaN(at.valueOf())) return false;
  return at.toISOString().slice(0, 10) === now.toISOString().slice(0, 10);
}

function DraftDiff({
  draft,
  onApply,
  onKeepCurrent,
  applying,
  applyError = "",
  applyDisabled = false,
}) {
  const changes = draft.changes || { added: [], removed: [], unchanged_count: 0 };
  const risk = draft.risk_level || "low";
  const before = draft.before_tasks || [];
  const after = draft.after_tasks || [];
  return (
    <div className="space-y-5" data-testid="plan-draft-diff">
      <div className="flex flex-wrap items-center gap-2">
        <Pill tone="ink">{draft.exam_name || draft.exam || "Plan"}</Pill>
        <Pill tone={risk === "high" ? "rose" : risk === "medium" ? "amber" : "sage"}>
          {risk} risk
        </Pill>
        <Pill tone="dusk">{after.length} tasks</Pill>
        {draft.competition_pressure && draft.competition_pressure !== "unknown" ? (
          <Pill tone="clay">pressure · {draft.competition_pressure}</Pill>
        ) : null}
      </div>

      <div className="grid grid-cols-2 gap-3">
        <div className="rounded-xl border border-[#E7DECB] bg-white/60 p-3">
          <Eyebrow>Before</Eyebrow>
          <p className="text-[11.5px] text-clay-700 mt-1">{before.length} tasks</p>
          <ul className="mt-2 space-y-1">
            {before.length === 0 ? (
              <li className="text-[11.5px] text-clay-700">No active plan yet.</li>
            ) : (
              before.slice(0, 8).map((t) => (
                <li key={t.topic_id || t.title} className="text-[12px] text-clay-800">
                  · {t.title}
                </li>
              ))
            )}
          </ul>
        </div>
        <div className="rounded-xl border border-[#2E2218] bg-white/80 p-3">
          <Eyebrow>After</Eyebrow>
          <p className="text-[11.5px] text-clay-700 mt-1">{after.length} tasks</p>
          <ul className="mt-2 space-y-1">
            {after.slice(0, 8).map((t) => (
              <li key={t.topic_id || t.title} className="text-[12px] text-clay-800">
                · {t.title}
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div>
        <Eyebrow>Changes</Eyebrow>
        <div className="mt-2 space-y-2 text-[12px]">
          <p>
            <span className="num-mono text-clay-700">added</span>{" "}
            <span className="text-sage-700 font-semibold">{changes.added_count}</span> ·{" "}
            <span className="num-mono text-clay-700">removed</span>{" "}
            <span className="text-rose-700 font-semibold">{changes.removed_count}</span> ·{" "}
            <span className="num-mono text-clay-700">unchanged</span>{" "}
            <span className="font-semibold">{changes.unchanged_count}</span>
          </p>
          {(changes.added || []).slice(0, 5).map((t) => (
            <div key={`a-${t.topic_id || t.title}`} className="text-clay-800">
              <ArrowRight className="inline h-3 w-3 text-sage-600" /> add · {t.title}
            </div>
          ))}
          {(changes.removed || []).slice(0, 5).map((t) => (
            <div key={`r-${t.topic_id || t.title}`} className="text-clay-700">
              · drop · {t.title}
            </div>
          ))}
        </div>
      </div>

      <DraftTradeoffs tradeoffs={draft.tradeoffs} />

      <DraftTimelinePreview timeline={draft.timeline} />

      {applyError ? (
        <div
          className="rounded-xl bg-clay-50 px-3 py-2"
          role="alert"
          data-testid="apply-error"
        >
          <p className="text-sm text-clay-800">Couldn't apply plan.</p>
          <p className="text-xs num-mono text-clay-700 mt-0.5">{applyError}</p>
        </div>
      ) : null}

      <div className="flex justify-end gap-2 pt-2 border-t border-[#E7DECB]">
        {/* PLAN-UX-01. "Keep current plan" is the honest opposite of Apply:
            it closes the preview and does nothing else — no request, no state
            change. Before this the only way out of the drawer was the close
            control, which reads as dismissal rather than a decision. */}
        <button
          type="button"
          className="btn btn-ghost"
          onClick={onKeepCurrent}
          disabled={applying}
          data-testid="keep-current-plan-btn"
        >
          Keep current plan
        </button>
        <button
          type="button"
          className="btn btn-primary"
          onClick={onApply}
          disabled={applying || applyDisabled}
          data-testid="apply-draft-btn"
        >
          {/* "Apply this plan", not "Apply selected changes": there is no
              per-change selection and never has been — apply replaces the
              whole plan. */}
          {applying ? "Applying…" : "Apply this plan"}
        </button>
      </div>
    </div>
  );
}

// DraftTradeoffs renders the deterministic backend-built tradeoff list
// from the draft endpoint. Each entry is shaped
// `{gained, cost, magnitude_hours, magnitude_minutes, risk_delta,
// gained_priority, cost_priority}` and is rendered verbatim — no
// client-side scoring.
function DraftTradeoffs({ tradeoffs }) {
  if (!Array.isArray(tradeoffs) || tradeoffs.length === 0) return null;
  return (
    <div className="rounded-xl border border-[#E7DECB] bg-white/60 p-3" data-testid="plan-draft-tradeoffs">
      <Eyebrow>Trade-offs</Eyebrow>
      <ul className="mt-2 space-y-1.5 text-[12px] text-clay-800">
        {tradeoffs.map((t, i) => {
          const parts = [];
          const hours = Number(t.magnitude_hours) || 0;
          const hoursLabel = hours > 0
            ? `${hours}h`
            : `${Number(t.magnitude_minutes) || 0}m`;
          if (t.gained && t.cost) {
            parts.push(
              <span key="g">
                <span className="font-semibold text-sage-700">{t.gained}</span> up by {hoursLabel}
              </span>,
            );
            parts.push(<span key="sep1"> · </span>);
            parts.push(
              <span key="c">
                <span className="font-semibold text-rose-700">{t.cost}</span> down by {hoursLabel}
              </span>,
            );
          } else if (t.gained) {
            parts.push(
              <span key="g">
                <span className="font-semibold text-sage-700">{t.gained}</span> up by {hoursLabel}
              </span>,
            );
          } else if (t.cost) {
            parts.push(
              <span key="c">
                <span className="font-semibold text-rose-700">{t.cost}</span> down by {hoursLabel}
              </span>,
            );
          }
          const riskDelta = Number(t.risk_delta);
          if (Number.isFinite(riskDelta) && riskDelta > 0 && t.cost) {
            parts.push(<span key="sep2"> · </span>);
            parts.push(
              <span key="r" className="text-rose-700">
                risk on <span className="font-semibold">{t.cost}</span> rises (+{riskDelta} pts)
              </span>,
            );
          } else if (Number.isFinite(riskDelta) && riskDelta < 0 && t.gained) {
            parts.push(<span key="sep2"> · </span>);
            parts.push(
              <span key="r" className="text-sage-700">
                risk on <span className="font-semibold">{t.gained}</span> falls ({riskDelta} pts)
              </span>,
            );
          }
          return (
            <li
              key={`tradeoff-${i}`}
              data-testid="plan-draft-tradeoff"
              className="flex flex-wrap items-baseline gap-1"
            >
              {parts}
            </li>
          );
        })}
      </ul>
    </div>
  );
}

// TaskRow — single task in the schedule list. Renders the deterministic
// `why_this_task_summary` one-liner from the backend always, and on expand
// fetches the full `reasoning_trace + evidence` via
// `/api/study/task-reasoning/:task_id`. No client-side derivation of
// reasoning copy — the row only displays what the backend returns.
function TaskRow({ task: t, onToggle, onSetStatus }) {
  const [open, setOpen] = useState(false);
  const [detail, setDetail] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState("");
  const status = t.status || "planned";
  const isDone = t.done || status === "completed";
  const oneLiner = t.why_this_task_summary || "";

  async function toggleExpand() {
    const next = !open;
    setOpen(next);
    if (next && !detail && !detailLoading) {
      setDetailLoading(true);
      setDetailError("");
      try {
        const d = await api.get(`/api/study/task-reasoning/${t.id}`);
        setDetail(d || null);
      } catch (e) {
        setDetailError("Couldn't load reasoning detail.");
        if (process.env.NODE_ENV !== "production") console.error(e);
      } finally {
        setDetailLoading(false);
      }
    }
  }

  const panelId = `task-reasoning-${t.id}`;
  return (
    <div className="task-row !grid-cols-[22px_70px_1fr_auto]" data-testid={`task-row-${t.id}`}>
      <button
        onClick={onToggle}
        aria-label={isDone ? "Mark task incomplete" : "Mark task complete"}
        className="mt-1.5 outline-none"
      >
        <span
          className={`tick ${isDone ? "done" : ""} ${status === "skipped" ? "skip" : ""}`}
        />
      </button>
      <div className="num-mono text-[12px] text-clay-700 pt-1">{t.time || "—"}</div>
      <div>
        <div
          className={`text-[15px] leading-snug ${
            isDone ? "line-through text-[#A68057]" : "text-clay-900 font-medium"
          }`}
        >
          {t.title}
        </div>
        {oneLiner ? (
          <button
            type="button"
            onClick={toggleExpand}
            aria-expanded={open}
            aria-controls={panelId}
            className="mt-1 flex items-start gap-1 text-[12px] text-clay-700 hover:text-clay-900 text-left"
            data-testid={`task-reasoning-toggle-${t.id}`}
          >
            <ChevronRight
              className={`h-3 w-3 mt-0.5 transition-transform shrink-0 ${open ? "rotate-90" : ""}`}
              aria-hidden="true"
            />
            <span className="leading-snug">{oneLiner}</span>
          </button>
        ) : null}
        {open ? (
          <div
            id={panelId}
            role="region"
            aria-label="Task reasoning detail"
            className="mt-2 rounded-xl border border-[#E7DECB] bg-[#FBF8F2] p-3 text-[12px] text-clay-800"
            data-testid={`task-reasoning-panel-${t.id}`}
          >
            {detailLoading ? (
              <p className="text-clay-700">Loading reasoning…</p>
            ) : detailError ? (
              <p className="text-amber-700">{detailError}</p>
            ) : detail ? (
              <div className="space-y-3">
                {detail.safe_user_copy ? (
                  <p className="text-clay-800">{detail.safe_user_copy}</p>
                ) : null}
                {Array.isArray(detail.reasoning_trace) && detail.reasoning_trace.length ? (
                  <div>
                    <Eyebrow>Reasoning trace</Eyebrow>
                    <ul className="mt-1 space-y-1">
                      {detail.reasoning_trace.map((row, i) => (
                        <li key={`${row.rule_key || "trace"}-${i}`} className="flex items-start gap-2">
                          <span className="num-mono text-[10px] uppercase tracking-[0.18em] text-clay-700 mt-0.5 shrink-0">
                            {row.layer || "—"}
                          </span>
                          <span className="text-clay-800">
                            {row.label}
                            {row.status ? (
                              <span className="ml-1 num-mono text-[10px] text-clay-700">
                                · {row.status}
                              </span>
                            ) : null}
                          </span>
                        </li>
                      ))}
                    </ul>
                  </div>
                ) : null}
                {Array.isArray(detail.evidence) && detail.evidence.length ? (
                  <div>
                    <Eyebrow>Evidence</Eyebrow>
                    <ul className="mt-1 space-y-1">
                      {detail.evidence.map((ev, i) => (
                        <li key={`${ev.label || ev.type || "ev"}-${i}`} className="flex items-center gap-2">
                          <span className="num-mono text-[10px] uppercase tracking-[0.18em] text-clay-700 shrink-0">
                            {ev.type || "—"}
                          </span>
                          <span className="text-clay-800">
                            {ev.label}
                            {ev.value !== undefined && ev.value !== null ? (
                              <span className="num-mono text-clay-700"> · {String(ev.value)}</span>
                            ) : null}
                          </span>
                        </li>
                      ))}
                    </ul>
                  </div>
                ) : null}
              </div>
            ) : (
              <p className="text-clay-700">No reasoning detail available.</p>
            )}
          </div>
        ) : null}
        <div className="mt-2 flex flex-wrap gap-1.5 items-center">
          <button
            type="button"
            aria-pressed={status === "in_progress"}
            disabled={status === "in_progress"}
            className={`text-[11px] px-2.5 py-1 rounded-full border font-semibold transition ${
              status === "in_progress"
                ? "border-[#2E2218] bg-[#2E2218] text-[#F3EADB] cursor-default"
                : "border-[#E7DECB] text-clay-700 hover:bg-clay-50"
            }`}
            onClick={() => onSetStatus("in_progress")}
          >
            In progress
          </button>
          <button
            type="button"
            aria-pressed={status === "skipped"}
            disabled={status === "skipped"}
            className={`text-[11px] px-2.5 py-1 rounded-full border font-semibold transition ${
              status === "skipped"
                ? "border-[#2E2218] bg-[#2E2218] text-[#F3EADB] cursor-default"
                : "border-[#E7DECB] text-clay-700 hover:bg-clay-50"
            }`}
            onClick={() => onSetStatus("skipped")}
          >
            Skip
          </button>
          <button
            type="button"
            aria-pressed={status === "missed"}
            disabled={status === "missed"}
            className={`text-[11px] px-2.5 py-1 rounded-full border font-semibold transition ${
              status === "missed"
                ? "border-[#2E2218] bg-[#2E2218] text-[#F3EADB] cursor-default"
                : "border-[#E7DECB] text-clay-700 hover:bg-clay-50"
            }`}
            onClick={() => onSetStatus("missed")}
          >
            Mark missed
          </button>
        </div>
      </div>
      <div className="pt-1.5">
        <Pill tone={STATUS_TONE[status] || "outline"}>{status.replace("_", " ")}</Pill>
      </div>
    </div>
  );
}

// DraftTimelinePreview — only renders when the draft payload includes a
// timeline preview. We never invent these numbers; if the draft doesn't
// carry them, the section stays out of the drawer entirely.
function DraftTimelinePreview({ timeline }) {
  if (!timeline || typeof timeline !== "object") return null;
  const before = timeline.before_projected_completion;
  const after = timeline.after_projected_completion;
  const pressureChange = timeline.changed_phase_pressure;
  const moved = Array.isArray(timeline.subjects_moved_earlier)
    ? timeline.subjects_moved_earlier
    : [];
  const hasContent =
    before || after || pressureChange || moved.length > 0;
  if (!hasContent) return null;
  return (
    <div className="rounded-xl border border-[#E7DECB] bg-[#FBF8F2] p-3">
      <Eyebrow>Cycle impact (preview)</Eyebrow>
      <ul className="mt-2 space-y-1.5 text-[12px] text-clay-800">
        {before || after ? (
          <li>
            Projected completion{" "}
            <span className="num-mono">{before || "—"}</span> →{" "}
            <span className="num-mono">{after || "—"}</span>
          </li>
        ) : null}
        {pressureChange ? (
          <li>
            Phase pressure shift ·{" "}
            <span className="num-mono">{pressureChange}</span>
          </li>
        ) : null}
        {moved.length ? (
          <li>
            Subjects moved earlier ·{" "}
            <span className="num-mono">{moved.join(", ")}</span>
          </li>
        ) : null}
      </ul>
    </div>
  );
}
