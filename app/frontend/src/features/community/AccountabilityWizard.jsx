import React, { useCallback, useEffect, useState } from "react";
import PropTypes from "prop-types";
import { useSearchParams } from "react-router-dom";
import { HandHeart } from "lucide-react";
import { api } from "../../lib/api";
import useApiAction from "../../lib/hooks/useApiAction";
import useExamOptions from "../../shared/hooks/useExamOptions";

// SOCIAL-FIX-1 (D3): the accountability-partner wizard. Answers are saved on
// the server (PUT /api/community/partner/preferences). With matching on, the
// learner appears in the candidate list of others preparing for the same exam;
// turning it off takes them out at once.

export const STAGES = ["Just starting", "Mid preparation", "Revision", "Final stretch"];
export const CHECKINS = ["Morning", "Evening", "Flexible"];
export const STYLES = ["Gentle nudges", "Strict / no excuses", "Data-driven"];
export const AVAILABILITY = ["Weekday evenings", "Weekday mornings", "Weekends", "Anytime"];
export const LANGUAGES = ["English", "Hindi", "Bilingual"];

const EMPTY = { exam: "", stage: "", checkin: "", style: "", availability: "", language: "", optedIn: true };

function Field({ label, htmlFor, children }) {
  return (
    <div className="flex flex-col gap-1">
      <label htmlFor={htmlFor} className="text-[11px] uppercase tracking-widest text-muted-foreground font-semibold">
        {label}
      </label>
      {children}
    </div>
  );
}

Field.propTypes = { label: PropTypes.string.isRequired, htmlFor: PropTypes.string.isRequired, children: PropTypes.node };

function Select({ id, value, onChange, options, testId, placeholder }) {
  return (
    <select
      id={id}
      value={value}
      onChange={onChange}
      data-testid={testId}
      className="rounded-lg border border-clay-200 bg-white px-2 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-clay-400"
    >
      <option value="">{placeholder}</option>
      {options.map((o) => (
        <option key={o.value ?? o} value={o.value ?? o}>
          {o.label ?? o}
        </option>
      ))}
    </select>
  );
}

Select.propTypes = {
  id: PropTypes.string.isRequired,
  value: PropTypes.string,
  onChange: PropTypes.func.isRequired,
  options: PropTypes.array.isRequired,
  testId: PropTypes.string,
  placeholder: PropTypes.string,
};

function fromServer(p) {
  if (!p) return null;
  return {
    exam: p.exam || "",
    examName: p.examName || "",
    stage: p.stage || "",
    checkin: p.checkin || "",
    style: p.style || "",
    availability: p.availability || "",
    language: p.language || "",
    optedIn: Boolean(p.optedIn),
  };
}

export default function AccountabilityWizard({ onSaved }) {
  const [params] = useSearchParams();
  const examFromLink = params.get("exam") || "";
  const examOptions = useExamOptions();
  const { run, busy } = useApiAction();
  const [status, setStatus] = useState("loading"); // loading | ready | error
  const [form, setForm] = useState(EMPTY);
  const [saved, setSaved] = useState(null); // the server's copy, once saved
  const [editing, setEditing] = useState(true);

  const load = useCallback(async () => {
    setStatus("loading");
    try {
      const d = await api.get("/api/community/partner/preferences");
      const prefs = fromServer(d?.preferences);
      if (prefs) {
        setForm(prefs);
        setSaved(prefs);
        setEditing(false);
      } else {
        // ?exam= (arriving from an exam page) prefills a first-time form.
        setForm({ ...EMPTY, exam: examFromLink });
      }
      setStatus("ready");
    } catch {
      setStatus("error");
    }
  }, [examFromLink]);

  useEffect(() => {
    load();
  }, [load]);

  const set = (key) => (e) => setForm((f) => ({ ...f, [key]: e.target.value }));

  async function save(next) {
    const body = {
      exam: next.exam || null,
      stage: next.stage || null,
      checkin: next.checkin || null,
      style: next.style || null,
      availability: next.availability || null,
      language: next.language || null,
      opted_in: Boolean(next.optedIn),
    };
    await run({
      action: () => api.put("/api/community/partner/preferences", body),
      successMessage: next.optedIn ? "Saved. Matching is on." : "Saved. Matching is off.",
      onSuccess: (d) => {
        const prefs = fromServer(d?.preferences) || next;
        setForm(prefs);
        setSaved(prefs);
        setEditing(false);
        if (onSaved) onSaved(prefs);
      },
    });
  }

  if (status === "loading") {
    return (
      <div className="soft-card rounded-2xl p-6 text-sm text-muted-foreground" role="status" data-testid="accountability-wizard-loading">
        Loading your partner preferences…
      </div>
    );
  }

  if (status === "error") {
    return (
      <div className="soft-card rounded-2xl p-6" role="alert" data-testid="accountability-wizard-error">
        <p className="text-sm">Couldn&apos;t load your partner preferences. Check your connection and try again.</p>
        <button type="button" className="btn btn-ghost mt-3" onClick={load} data-testid="accountability-wizard-retry">
          Retry
        </button>
      </div>
    );
  }

  if (saved && !editing) {
    const examName = saved.examName || examOptions.find((o) => o.value === saved.exam)?.name || "your exam";
    return (
      <div className="soft-card rounded-2xl p-6" data-testid="accountability-wizard-done">
        <div className="flex items-center gap-2">
          <span aria-hidden="true" className="h-8 w-8 grid place-items-center rounded-lg bg-sage-100 text-sage-700">
            <HandHeart className="h-4 w-4" />
          </span>
          <h2 className="font-heading text-lg font-semibold">
            {saved.optedIn ? "You're open to a partner" : "Partner matching is off"}
          </h2>
        </div>
        <p className="text-sm text-muted-foreground mt-2" data-testid="accountability-wizard-summary">
          {saved.optedIn ? (
            <>
              Learners preparing for <strong className="text-foreground/80">{examName}</strong> who are also looking can
              see your display name, stage, check-in time and language, and invite you.
            </>
          ) : (
            "Nobody sees you in their list of matches. Your answers are kept for when you turn it back on."
          )}
        </p>
        <div className="mt-4 flex flex-wrap gap-2">
          <button
            type="button"
            className="btn btn-ghost"
            data-testid="accountability-wizard-restart"
            onClick={() => setEditing(true)}
          >
            Edit preferences
          </button>
          <button
            type="button"
            className="btn btn-ghost"
            data-testid="accountability-wizard-toggle"
            disabled={busy || (!saved.optedIn && !saved.exam)}
            onClick={() => save({ ...saved, optedIn: !saved.optedIn })}
          >
            {saved.optedIn ? "Stop matching me" : "Turn matching on"}
          </button>
        </div>
      </div>
    );
  }

  const needsExam = form.optedIn && !form.exam;
  return (
    <div className="soft-card rounded-2xl p-6" data-testid="accountability-wizard">
      <h2 className="font-heading text-lg font-semibold">Find an accountability partner</h2>
      <p className="text-sm text-muted-foreground mt-1">
        Tell us how you like to be held accountable. We match you with learners preparing for the same exam.
      </p>

      <div className="mt-4 grid sm:grid-cols-2 gap-3">
        <Field label="Target exam" htmlFor="wizard-exam">
          <Select
            id="wizard-exam"
            value={form.exam}
            onChange={set("exam")}
            options={examOptions.map((o) => ({ value: o.value, label: o.label }))}
            testId="wizard-exam"
            placeholder="Select exam"
          />
        </Field>
        <Field label="Preparation stage" htmlFor="wizard-stage">
          <Select id="wizard-stage" value={form.stage} onChange={set("stage")} options={STAGES} testId="wizard-stage" placeholder="Select stage" />
        </Field>
        <Field label="Daily check-in preference" htmlFor="wizard-checkin">
          <Select id="wizard-checkin" value={form.checkin} onChange={set("checkin")} options={CHECKINS} testId="wizard-checkin" placeholder="Select time" />
        </Field>
        <Field label="Accountability style" htmlFor="wizard-style">
          <Select id="wizard-style" value={form.style} onChange={set("style")} options={STYLES} testId="wizard-style" placeholder="Select style" />
        </Field>
        <Field label="Availability window" htmlFor="wizard-availability">
          <Select
            id="wizard-availability"
            value={form.availability}
            onChange={set("availability")}
            options={AVAILABILITY}
            testId="wizard-availability"
            placeholder="Select availability"
          />
        </Field>
        <Field label="Language preference" htmlFor="wizard-language">
          <Select id="wizard-language" value={form.language} onChange={set("language")} options={LANGUAGES} testId="wizard-language" placeholder="Select language" />
        </Field>
      </div>

      <label className="mt-4 flex items-start gap-2 text-sm">
        <input
          type="checkbox"
          className="mt-0.5"
          checked={form.optedIn}
          onChange={(e) => setForm((f) => ({ ...f, optedIn: e.target.checked }))}
          data-testid="wizard-opted-in"
        />
        <span>
          Show me to other learners preparing for this exam. They see only my display name, stage, check-in time and
          language.
        </span>
      </label>

      <div className="mt-4 flex flex-wrap gap-2">
        <button
          type="button"
          className="btn btn-primary inline-flex"
          data-testid="accountability-wizard-submit"
          disabled={busy || needsExam}
          onClick={() => save(form)}
        >
          <HandHeart className="h-4 w-4" /> {busy ? "Saving…" : "Save my preferences"}
        </button>
        {saved ? (
          <button
            type="button"
            className="btn btn-ghost"
            onClick={() => {
              setForm(saved);
              setEditing(false);
            }}
          >
            Cancel
          </button>
        ) : null}
      </div>
      {needsExam ? <p className="text-xs text-muted-foreground mt-2">Pick your target exam to turn matching on.</p> : null}
    </div>
  );
}

AccountabilityWizard.propTypes = { onSaved: PropTypes.func };
