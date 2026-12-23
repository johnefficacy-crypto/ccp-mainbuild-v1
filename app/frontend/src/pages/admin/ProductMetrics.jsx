import React, { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import ChartContainer from "../study/components/reports/shared/ChartContainer";
import { adminProductMetricsService } from "../../services/studyToolsService";

// ANALYTICS-1 — admin "Product metrics": funnel, daily activity, retention,
// OTP health and Pro counts, all from our own product_events table.

const STEP_LABELS = {
  signup_started: "Started sign-up",
  signed_up: "Signed up",
  consent_accepted: "Accepted terms",
  onboarding_completed: "Finished onboarding",
  target_exam_set: "Set a target exam",
  plan_generated: "Got a study plan",
  first_practice_or_mock: "First practice or mock",
};

const pct = (share) => (share == null ? "—" : `${Math.round(share * 100)}%`);
const shortDay = (iso) => {
  const [, m, d] = String(iso || "").split("-");
  return m && d ? `${d}/${m}` : String(iso || "");
};
const sum = (rows, key) => rows.reduce((total, r) => total + (Number(r[key]) || 0), 0);

function useLoad(load, deps) {
  const [state, setState] = useState({ loading: true, error: null, data: null });
  useEffect(() => {
    let live = true;
    setState((s) => ({ ...s, loading: true, error: null }));
    load()
      .then((data) => live && setState({ loading: false, error: null, data }))
      .catch((e) => live && setState({ loading: false, error: e?.message || "Could not load this section.", data: null }));
    return () => { live = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  return state;
}

function Section({ title, hint, testId, children }) {
  return (
    <section className="space-y-3" data-testid={testId} aria-label={title}>
      <div>
        <h2 className="font-heading text-lg font-semibold">{title}</h2>
        {hint ? <p className="text-xs text-muted-foreground mt-0.5">{hint}</p> : null}
      </div>
      {children}
    </section>
  );
}

function Note({ state, empty }) {
  if (state.loading) return <div className="soft-card rounded-xl p-4 text-sm text-muted-foreground" role="status">Loading…</div>;
  if (state.error) return <div className="soft-card rounded-xl p-4 text-sm text-red-600" role="alert">{state.error}</div>;
  if (empty) return <div className="soft-card rounded-xl p-4 text-sm text-muted-foreground">No events in this period yet.</div>;
  return null;
}

function Lines({ rows, series, testId, title, summary }) {
  const data = useMemo(() => rows.map((r) => ({ ...r, label: shortDay(r.day) })), [rows]);
  return (
    <ChartContainer title={title} summary={summary} isEmpty={!rows.length} height={240} dataTestId={testId}>
      <ResponsiveContainer width="100%" height={220}>
        <LineChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="label" tick={{ fontSize: 11 }} />
          <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
          <Tooltip />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          {series.map((s) => (
            <Line key={s.key} dataKey={s.key} name={s.name} stroke={s.color} strokeDasharray={s.dash} dot={false} strokeWidth={2} />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </ChartContainer>
  );
}

function Funnel({ days }) {
  const state = useLoad(() => adminProductMetricsService.funnel(days), [days]);
  const rows = state.data?.rows || [];
  const top = Math.max(1, ...rows.map((r) => r.total));
  const empty = !rows.some((r) => r.total > 0);
  return (
    <>
      <Note state={state} empty={empty} />
      {!state.loading && !state.error && !empty ? (
        <ol className="soft-card rounded-2xl p-4 space-y-2" data-testid="pm-funnel-steps">
          {rows.map((r) => (
            <li key={r.step} className="grid grid-cols-[11rem_1fr_7rem] items-center gap-3 text-sm" data-testid={`pm-funnel-${r.step}`}>
              <span>{STEP_LABELS[r.step] || r.step}</span>
              <span className="h-3 rounded bg-slate-100" aria-hidden="true">
                <span className="block h-3 rounded bg-dusk-500" style={{ width: `${Math.round((r.total / top) * 100)}%` }} />
              </span>
              <span className="text-right tabular-nums">
                {r.total.toLocaleString()}
                {r.share_of_signups != null ? <span className="text-muted-foreground"> · {pct(r.share_of_signups)}</span> : null}
              </span>
            </li>
          ))}
        </ol>
      ) : null}
    </>
  );
}

function Tile({ label, value, testId }) {
  return (
    <div className="soft-card rounded-2xl p-4" data-testid={testId}>
      <div className="text-xs uppercase tracking-wide text-muted-foreground">{label}</div>
      <div className="text-2xl font-heading font-semibold mt-1 tabular-nums">{Number(value || 0).toLocaleString()}</div>
    </div>
  );
}

export default function ProductMetrics() {
  const [days, setDays] = useState(7);
  const daily = useLoad(() => adminProductMetricsService.daily(30), []);
  const retention = useLoad(() => adminProductMetricsService.retention(8), []);
  const dayRows = daily.data?.rows || [];
  const cohorts = retention.data?.rows || [];
  const otpRate = sum(dayRows, "otp_requested") ? sum(dayRows, "otp_verified") / sum(dayRows, "otp_requested") : null;

  return (
    <div className="space-y-8" data-testid="product-metrics-page">
      <div className="flex items-end justify-between gap-4">
        <div>
          <div className="text-[11px] uppercase tracking-[0.22em] text-muted-foreground font-semibold">Leadership</div>
          <h1 className="font-heading text-3xl font-semibold tracking-tight mt-1">Product metrics</h1>
          <p className="text-muted-foreground mt-1 text-sm">
            Sign-up funnel, activity and retention from our own event log. Days are India days. Numbers refresh every 10 minutes.
          </p>
        </div>
        <Link className="btn btn-secondary" to="/admin/kpis">Leadership KPIs</Link>
      </div>

      <Section
        title="Sign-up funnel"
        testId="pm-funnel"
        hint="Sign-up starts are counted as attempts. Every later step counts the people who signed up in the period and have reached it since."
      >
        <div className="inline-flex rounded-xl border border-border overflow-hidden" role="group" aria-label="Funnel period">
          {[7, 30].map((d) => (
            <button
              key={d}
              type="button"
              aria-pressed={days === d}
              onClick={() => setDays(d)}
              className={`px-3 py-1.5 text-sm ${days === d ? "bg-dusk-600 text-white" : "bg-background"}`}
            >
              Last {d} days
            </button>
          ))}
        </div>
        <Funnel days={days} />
      </Section>

      <Section title="Daily activity" testId="pm-daily" hint="Last 30 days. Active learners are people with at least one event that day.">
        <Note state={daily} />
        {!daily.loading && !daily.error ? (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <Lines
              rows={dayRows}
              testId="pm-chart-signups"
              title="Sign-ups and active learners"
              summary="Per day"
              series={[
                { key: "signups", name: "Sign-ups", color: "#2563eb" },
                { key: "active_learners", name: "Active learners", color: "#0f766e", dash: "6 3" },
              ]}
            />
            <Lines
              rows={dayRows}
              testId="pm-chart-mocks"
              title="Mocks"
              summary="Started and submitted per day"
              series={[
                { key: "mocks_started", name: "Started", color: "#2563eb" },
                { key: "mocks_submitted", name: "Submitted", color: "#b45309", dash: "6 3" },
              ]}
            />
            <Lines
              rows={dayRows}
              testId="pm-chart-ai"
              title="AI messages"
              summary="Answered by the model, or by the limited fallback"
              series={[
                { key: "ai_messages_model", name: "Model", color: "#2563eb" },
                { key: "ai_messages_limited", name: "Limited", color: "#b91c1c", dash: "6 3" },
              ]}
            />
          </div>
        ) : null}
      </Section>

      <Section
        title="Retention"
        testId="pm-retention"
        hint="By week of sign-up. Each share is of the learners whose day 1, 7 or 30 has already passed; a dash means it has not yet."
      >
        <Note state={retention} empty={!cohorts.length} />
        {!retention.loading && !retention.error && cohorts.length ? (
          <div className="soft-card rounded-2xl overflow-x-auto">
            <table className="w-full text-sm" data-testid="pm-retention-table">
              <caption className="sr-only">Share of each week's sign-ups active on day 1, day 7 and day 30</caption>
              <thead>
                <tr className="text-left text-xs uppercase tracking-wide text-muted-foreground">
                  <th scope="col" className="p-3">Week of</th>
                  <th scope="col" className="p-3 text-right">Sign-ups</th>
                  <th scope="col" className="p-3 text-right">Day 1</th>
                  <th scope="col" className="p-3 text-right">Day 7</th>
                  <th scope="col" className="p-3 text-right">Day 30</th>
                </tr>
              </thead>
              <tbody>
                {cohorts.map((c) => (
                  <tr key={c.cohort_week} className="border-t border-border">
                    <th scope="row" className="p-3 font-normal text-left">{c.cohort_week}</th>
                    <td className="p-3 text-right tabular-nums">{c.signups.toLocaleString()}</td>
                    {["d1", "d7", "d30"].map((n) => (
                      <td key={n} className="p-3 text-right tabular-nums" title={`${c[`${n}_active`]} of ${c[`${n}_due`]}`}>
                        {pct(c[`${n}_share`])}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : null}
      </Section>

      <Section
        title="OTP"
        testId="pm-otp"
        hint="What the app sees when it asks Supabase Auth to send or check a code. SMS delivery itself is in Supabase's Auth logs."
      >
        <Note state={daily} />
        {!daily.loading && !daily.error ? (
          <>
            <p className="text-sm" data-testid="pm-otp-rate">
              Last 30 days: {sum(dayRows, "otp_verified").toLocaleString()} verified of {sum(dayRows, "otp_requested").toLocaleString()} requested
              {otpRate != null ? ` (${pct(otpRate)})` : ""}, {sum(dayRows, "otp_failed").toLocaleString()} failed.
            </p>
            <Lines
              rows={dayRows}
              testId="pm-chart-otp"
              title="Codes requested and verified"
              summary="Per day"
              series={[
                { key: "otp_requested", name: "Requested", color: "#2563eb" },
                { key: "otp_verified", name: "Verified", color: "#0f766e", dash: "6 3" },
                { key: "otp_failed", name: "Failed", color: "#b91c1c", dash: "2 3" },
              ]}
            />
          </>
        ) : null}
      </Section>

      <Section title="Pro" testId="pm-pro" hint="Counts for the last 30 days.">
        <Note state={daily} />
        {!daily.loading && !daily.error ? (
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
            <Tile label="Trials started" value={sum(dayRows, "trials_started")} testId="pm-pro-trials" />
            <Tile label="Upgrade prompts shown" value={sum(dayRows, "upgrade_prompts_shown")} testId="pm-pro-prompts" />
            <Tile label="Checkouts started" value={sum(dayRows, "checkouts_started")} testId="pm-pro-checkouts" />
            <Tile label="Payments" value={sum(dayRows, "payments_succeeded")} testId="pm-pro-payments" />
          </div>
        ) : null}
      </Section>
    </div>
  );
}
