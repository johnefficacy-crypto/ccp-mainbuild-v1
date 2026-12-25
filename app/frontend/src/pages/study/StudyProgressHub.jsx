import React, { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../../lib/api";
import { AttemptSummaryCard, ScoreTrendChart } from "./components/reports";
import { formatTimeUsed } from "./components/reports/shared/TooltipFormatter";
import SyllabusRoadmap from "./components/roadmap/SyllabusRoadmap";
import OnTrackCard from "../../features/on-track/OnTrackCard";

// TREND-1: a trend compares like with like — full mocks by default; short and
// topic mocks each get their own trend.
const TREND_MODES = [
  { value: "full", label: "Full mocks" },
  { value: "short", label: "Short mocks" },
  { value: "topic", label: "Topic mocks" },
];

export default function StudyProgressHub() {
  const [trend, setTrend] = useState([]);
  const [windowSize, setWindowSize] = useState(12);
  const [mode, setMode] = useState("full");
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    let done = false;
    setLoading(true);
    api.get(`/api/study/reports/mock-trend?days=90&mode=${mode}`).then((d)=>{ if(!done) setTrend(Array.isArray(d)?d:(d?.items||[])); }).finally(()=>!done&&setLoading(false));
    return () => { done = true; };
  }, [mode]);

  const windowed = useMemo(() => trend.slice(Math.max(0, trend.length - windowSize)), [trend, windowSize]);
  const last = trend.length ? trend[trend.length - 1] : null;

  return <section className="space-y-4" data-testid="study-progress-page"><div className="flex items-center justify-between"><h2 className="font-heading text-2xl font-semibold">Progress</h2><div className="flex items-center gap-2"><select className="rounded border px-2 py-1" aria-label="Mock type" data-testid="trend-mode-filter" value={mode} onChange={(e)=>setMode(e.target.value)}>{TREND_MODES.map((m)=><option key={m.value} value={m.value}>{m.label}</option>)}</select><select className="rounded border px-2 py-1" aria-label="Attempts shown" value={windowSize} onChange={(e)=>setWindowSize(Number(e.target.value))}><option value={12}>Last 12</option><option value={24}>Last 24</option><option value={50}>Last 50</option></select></div></div><OnTrackCard /><ScoreTrendChart data={windowed} loading={loading} onPointClick={(p)=>p?.attempt_id && navigate(`/app/study/mocks/attempts/${p.attempt_id}/result`)} /><AttemptSummaryCard scorePct={last?.score_pct} accuracyPct={last?.accuracy_pct} timeUsed={formatTimeUsed(last?.time_used_sec)} label="Last attempt" /><SyllabusRoadmap /></section>;
}
