import React, { useEffect, useState } from "react";
import { api } from "../../../lib/api";
import {
  Eyebrow,
  Pill,
  SectionHeader,
  StatusDot,
  StudyCard,
} from "../../../shared/ui/studyos";
import ExamTimeline from "./exam-timeline/ExamTimeline";
import PlannedVsActualChart from "./PlannedVsActualChart";
import CycleSubjectProgress from "./CycleSubjectProgress";
import PlanRiskFlags from "./PlanRiskFlags";
import { RegenTriggerStrip } from "./PlanChangeLogCard";

const STATUS_TONE = {
  ahead: { tone: "sage", label: "Ahead" },
  on_track: { tone: "ink", label: "On track" },
  behind: { tone: "rose", label: "Behind" },
  not_connected: { tone: "outline", label: "Not connected" },
};

const STATUS_DOT = {
  ahead: "live",
  on_track: "live",
  behind: "preview",
  not_connected: "not-connected",
};

// ExamCycleTimeline — the exam-cycle view on Study home. Wires to
// GET /api/study/plan/timeline and renders:
//   • the shared ExamTimeline (CYC-UX-1): stages, countdown, study-plan mode
//   • planned vs actual chart
//   • per-subject cycle progress
//   • risk flags
export default function ExamCycleTimeline() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      try {
        const d = await api.get("/api/study/plan/timeline");
        if (!cancelled) {
          setData(d || null);
          setError("");
        }
      } catch (e) {
        if (!cancelled) {
          setError("Cycle timeline temporarily unavailable.");
          if (process.env.NODE_ENV !== "production") console.error(e);
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, []);

  if (loading) {
    return (
      <StudyCard data-testid="exam-cycle-timeline-loading">
        <div className="h-6 w-48 bg-clay-50 rounded animate-pulse" />
        <div className="mt-3 h-4 w-72 bg-clay-50 rounded animate-pulse" />
        <div className="mt-5 h-24 bg-clay-50 rounded animate-pulse" />
      </StudyCard>
    );
  }

  if (error) {
    return (
      <StudyCard data-testid="exam-cycle-timeline-error">
        <Eyebrow>Exam cycle timeline</Eyebrow>
        <p className="mt-2 text-[13px] text-[#7A3925]">{error}</p>
      </StudyCard>
    );
  }

  const safe = data || {};
  const exam = safe.exam_context || {};
  const progress = safe.cycle_progress || {};
  const series = Array.isArray(safe.series) ? safe.series : [];
  const subjects = Array.isArray(safe.subjects) ? safe.subjects : [];
  const flags = Array.isArray(safe.risk_flags) ? safe.risk_flags : [];
  const regenTriggers = Array.isArray(safe.regen_triggers) ? safe.regen_triggers : [];
  const status = progress.status || "not_connected";
  const tone = STATUS_TONE[status] || STATUS_TONE.not_connected;

  return (
    <div className="space-y-4" data-testid="exam-cycle-timeline">
      <ExamTimeline timeline={safe} examName={exam.exam_name} cycleName={safe.cycle_name || exam.cycle} />

      <StudyCard>
        <div className="space-y-5">
          <RegenTriggerStrip triggers={regenTriggers} />
          <SectionHeader
            eyebrow="Cumulative progress"
            title="Planned vs actual"
            sub="A steady-pace planner curve vs the work you have actually completed so far."
          />
          <div className="flex items-center gap-2">
            <Pill tone={tone.tone}>{tone.label}</Pill>
            <StatusDot state={STATUS_DOT[status] || "preview"} label="" />
          </div>
          <PlannedVsActualChart
            series={series}
            status={status}
            unit={progress.unit || "minutes"}
          />

          <div className="rule pt-5">
            <CycleSubjectProgress subjects={subjects} />
          </div>

          <div className="rule pt-5">
            <PlanRiskFlags flags={flags} />
          </div>
        </div>
      </StudyCard>
    </div>
  );
}
