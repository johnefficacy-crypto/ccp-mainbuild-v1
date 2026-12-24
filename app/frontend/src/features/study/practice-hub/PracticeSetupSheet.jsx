/**
 * PracticeSetupSheet — the one way into a practice set (PRACTICE-1 L3).
 *
 * A labelled modal dialog: Mode (Learn · Practise · Timed), Questions
 * (10 · 20 · 40) and Difficulty (Mixed plus the bands the topic or section can
 * serve; hidden when only Mixed would show), then Start. Focus is trapped
 * while open and returns to the control that opened it; Escape or the
 * backdrop closes it. The sheet never decides a question set: it posts the
 * choices and the server selects.
 *
 * The component stays mounted while closed so focus can be handed back.
 */
import React, { useRef, useState } from "react";
import PropTypes from "prop-types";

import { useFocusTrap } from "../../../shared/a11y/useFocusTrap";
import { BANDS, COUNTS, DEFAULTS, MIXED, MODES, SECTION_DEFAULTS } from "./practiceData";

function Choice({ legend, name, options, value, onChange, testId, inputRef = null }) {
  return (
    <fieldset className="space-y-2" data-testid={testId}>
      <legend className="text-xs font-semibold uppercase tracking-wide text-slate-500">{legend}</legend>
      <div className="flex flex-wrap gap-2">
        {options.map((o) => {
          const checked = String(o.value) === String(value);
          return (
            <label
              key={o.value}
              className={`relative flex min-h-[44px] min-w-[64px] cursor-pointer items-center justify-center rounded-lg border px-3 text-sm focus-within:ring-2 focus-within:ring-clay-500 focus-within:ring-offset-1 ${
                checked ? "border-clay-600 bg-clay-50 font-medium text-clay-900" : "border-slate-200 bg-white text-slate-700"
              }`}
            >
              <input
                type="radio"
                name={name}
                value={o.value}
                checked={checked}
                ref={checked ? inputRef : undefined}
                onChange={() => onChange(o.value)}
                className="sr-only"
                data-testid={`${testId}-${o.value}`}
              />
              {o.label}
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}

Choice.propTypes = {
  legend: PropTypes.string.isRequired,
  name: PropTypes.string.isRequired,
  options: PropTypes.arrayOf(
    PropTypes.shape({ value: PropTypes.oneOfType([PropTypes.string, PropTypes.number]), label: PropTypes.string }),
  ).isRequired,
  value: PropTypes.oneOfType([PropTypes.string, PropTypes.number]).isRequired,
  onChange: PropTypes.func.isRequired,
  testId: PropTypes.string.isRequired,
  inputRef: PropTypes.oneOfType([PropTypes.func, PropTypes.object]),
};

export default function PracticeSetupSheet({ target, onClose, onStart, busy = false, note = "" }) {
  const open = Boolean(target);
  const containerRef = useRef(null);
  const initialRef = useRef(null);
  const isSection = target?.scope === "subject";
  // Choices belong to one target: a new target starts from the defaults (a
  // whole-section set preselects Timed), with no render on stale choices.
  const targetKey = target ? `${target.scope}:${target.topicId || ""}` : "";
  const [picked, setPicked] = useState({ key: "", choice: DEFAULTS });
  const choice = picked.key === targetKey ? picked.choice : isSection ? SECTION_DEFAULTS : DEFAULTS;

  useFocusTrap({ active: open, containerRef, onEscape: onClose, initialFocusRef: initialRef });

  if (!open) return null;

  const bands = BANDS.filter((b) => (target.bands || []).includes(b.value));
  const band = bands.some((b) => b.value === choice.band) ? choice.band : MIXED;
  const titleId = "practice-sheet-title";
  const set = (key) => (value) => setPicked({ key: targetKey, choice: { ...choice, [key]: value } });

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center sm:items-center" data-testid="practice-sheet-layer">
      <div className="absolute inset-0 bg-black/30" aria-hidden="true" onClick={onClose} data-testid="practice-sheet-backdrop" />
      <div
        ref={containerRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        tabIndex={-1}
        className="relative z-10 w-full max-w-md space-y-5 rounded-t-2xl bg-white p-5 shadow-xl sm:rounded-2xl"
        data-testid="practice-sheet"
        data-scope={target.scope}
      >
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
              {isSection ? "Whole section" : target.subjectName}
            </p>
            <h2 id={titleId} className="font-heading text-xl text-slate-900">
              {isSection ? target.subjectName : target.topicName}
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="grid h-11 w-11 shrink-0 place-items-center rounded-lg text-slate-500 hover:bg-slate-100"
            aria-label="Close"
            data-testid="practice-sheet-close"
          >
            ×
          </button>
        </div>

        <form
          className="space-y-5"
          onSubmit={(e) => {
            e.preventDefault();
            if (!busy) onStart({ ...choice, band });
          }}
        >
          <Choice
            legend="Mode"
            name="practice-mode"
            options={MODES}
            value={choice.mode}
            onChange={set("mode")}
            testId="practice-sheet-mode"
            inputRef={initialRef}
          />
          <Choice
            legend="Questions"
            name="practice-count"
            options={COUNTS.map((n) => ({ value: n, label: String(n) }))}
            value={choice.count}
            onChange={(v) => set("count")(Number(v))}
            testId="practice-sheet-count"
          />
          {bands.length ? (
            <Choice
              legend="Difficulty"
              name="practice-band"
              options={[{ value: MIXED, label: "Mixed" }, ...bands]}
              value={band}
              onChange={set("band")}
              testId="practice-sheet-band"
            />
          ) : null}
          {note ? (
            <p className="text-sm text-clay-700" role="status" data-testid="practice-sheet-note">
              {note}
            </p>
          ) : null}
          <button
            type="submit"
            disabled={busy}
            aria-busy={busy}
            className="btn btn-primary min-h-[44px] w-full disabled:opacity-60"
            data-testid="practice-sheet-start"
          >
            {busy ? "Starting…" : "Start"}
          </button>
        </form>
      </div>
    </div>
  );
}

PracticeSetupSheet.propTypes = {
  target: PropTypes.shape({
    scope: PropTypes.oneOf(["topic", "subject", "topics"]).isRequired,
    subjectName: PropTypes.string,
    topicId: PropTypes.string,
    topicIds: PropTypes.arrayOf(PropTypes.string),
    topicName: PropTypes.string,
    bands: PropTypes.arrayOf(PropTypes.string),
  }),
  onClose: PropTypes.func.isRequired,
  onStart: PropTypes.func.isRequired,
  busy: PropTypes.bool,
  note: PropTypes.string,
};
