import React, { useId, useRef, useState } from "react";
import PropTypes from "prop-types";
import MathRenderer from "./MathRenderer";
import MarkdownSafe from "./MarkdownSafe";

/**
 * Solution Strategy — the learner-facing per-question strategy panel (GQR-S1).
 * Contract: docs/architecture/solution-strategies-improvement-lab.md.
 *
 * Subject-agnostic: the same normalized DTO covers Quant ("Methods & Shortcuts")
 * and, later, Reasoning ("Approaches & Patterns"). Renders ONLY in review mode,
 * and returns null when there is nothing verified to show, so it is invisible
 * during an active attempt and backward-compatible with payloads that carry no
 * `solution_strategies` field.
 *
 * IPL-7: `mode="checked"` is the practice shell after a Check (answer locked).
 * It renders like review, except that a strategy with two or more method fields
 * shows them as tabs (WAI-ARIA tabs pattern, Standard method first). Any mode
 * other than `review` or `checked` still renders nothing.
 */

const FIELD_LABELS = [
  ["standard_method", "Standard method"],
  ["faster_method", "Faster method"],
  ["key_observation", "Key observation"],
  ["worked_example", "Worked example"],
  ["common_traps", "Watch out for"],
];

// The method fields that become tabs in `checked` mode. `common_traps` is not a
// method: it stays a plain row below the tabs.
const METHOD_FIELDS = FIELD_LABELS.slice(0, 4);
const TRAP_FIELDS = FIELD_LABELS.slice(4);

function FieldRows({ strategy, fields }) {
  return fields.map(([key, label]) =>
    strategy[key] ? (
      <div key={key} className="mt-1" data-testid={`solution-strategy-${strategy.id}-${key}`}>
        <div className="text-xs font-semibold text-clay-600">{label}</div>
        <MarkdownSafe text={strategy[key]} />
      </div>
    ) : null,
  );
}

/**
 * Method tabs, WAI-ARIA tabs pattern with automatic activation: Left/Right move
 * and select (wrapping), Home/End jump; only the selected tab is in the tab
 * order. Defaults to Standard method when the strategy has one.
 */
function MethodTabs({ strategy, fields }) {
  const baseId = useId();
  const [active, setActive] = useState(fields[0][0]);
  const tabRefs = useRef({});

  const select = (key) => {
    setActive(key);
    tabRefs.current[key]?.focus();
  };
  const onKeyDown = (e) => {
    const i = fields.findIndex(([k]) => k === active);
    const last = fields.length - 1;
    let to = null;
    if (e.key === "ArrowRight") to = i === last ? 0 : i + 1;
    else if (e.key === "ArrowLeft") to = i === 0 ? last : i - 1;
    else if (e.key === "Home") to = 0;
    else if (e.key === "End") to = last;
    if (to == null) return;
    e.preventDefault();
    select(fields[to][0]);
  };

  return (
    <div className="mt-2" data-testid={`solution-strategy-${strategy.id}-tabs`}>
      <div
        role="tablist"
        aria-label={`${strategy.name || "Strategy"} methods`}
        className="flex flex-wrap gap-1 border-b border-clay-200"
        onKeyDown={onKeyDown}
      >
        {fields.map(([key, label]) => {
          const selected = key === active;
          return (
            <button
              key={key}
              type="button"
              role="tab"
              id={`${baseId}-tab-${key}`}
              aria-selected={selected}
              aria-controls={`${baseId}-panel-${key}`}
              tabIndex={selected ? 0 : -1}
              ref={(el) => {
                tabRefs.current[key] = el;
              }}
              onClick={() => select(key)}
              data-testid={`solution-strategy-${strategy.id}-tab-${key}`}
              className={
                "-mb-px border-b-2 px-2 py-1 text-xs font-semibold focus-visible:outline focus-visible:outline-2 " +
                (selected
                  ? "border-clay-900 text-clay-900"
                  : "border-transparent text-clay-600 hover:text-clay-900")
              }
            >
              {label}
            </button>
          );
        })}
      </div>
      {fields.map(([key]) => (
        <div
          key={key}
          role="tabpanel"
          id={`${baseId}-panel-${key}`}
          aria-labelledby={`${baseId}-tab-${key}`}
          tabIndex={0}
          hidden={key !== active}
          data-testid={`solution-strategy-${strategy.id}-${key}`}
          className="pt-2"
        >
          <MarkdownSafe text={strategy[key]} />
        </div>
      ))}
    </div>
  );
}

function CheckedFields({ strategy }) {
  const methods = METHOD_FIELDS.filter(([key]) => strategy[key]);
  return (
    <>
      {methods.length >= 2 ? (
        <MethodTabs strategy={strategy} fields={methods} />
      ) : (
        <FieldRows strategy={strategy} fields={methods} />
      )}
      <FieldRows strategy={strategy} fields={TRAP_FIELDS} />
    </>
  );
}

// `formula_latex` is stored as raw LaTeX (no delimiters); MathRenderer keys off
// `$…$`/`$$…$$`, so wrap a bare formula in block delimiters. An already-delimited
// string passes through untouched.
function asMath(latex) {
  const s = (latex || "").trim();
  if (!s) return "";
  return /\$[^$]+\$/.test(s) ? s : `$$${s}$$`;
}

export default function SolutionStrategyPanel({
  mode,
  strategies,
  title = "Solution Strategy",
  ariaLabel = "Solution strategies",
  testId = "solution-strategy-panel",
}) {
  if (mode !== "review" && mode !== "checked") return null;
  const list = Array.isArray(strategies) ? strategies : [];
  if (list.length === 0) return null;

  return (
    <section
      aria-label={ariaLabel}
      data-testid={testId}
      className="mt-4 rounded border border-clay-200 bg-clay-50 p-3"
    >
      <h4 className="font-heading text-sm text-clay-900">{title}</h4>
      <div className="mt-2 space-y-3">
        {list.map((s) => (
          <div
            key={`${s.subject_family || "s"}:${s.id}`}
            data-testid={`solution-strategy-${s.id}`}
            className="rounded bg-white p-2 text-sm"
          >
            <div className="font-medium text-clay-900">
              {s.name}
              {s.strategy_type ? (
                <span className="ml-2 text-xs text-clay-600">
                  · {String(s.strategy_type).replaceAll("_", " ")}
                </span>
              ) : null}
            </div>
            {s.formula_latex ? (
              <div className="mt-1" data-testid={`solution-strategy-${s.id}-formula`}>
                <MathRenderer text={asMath(s.formula_latex)} />
              </div>
            ) : null}
            {mode === "checked" ? (
              <CheckedFields strategy={s} />
            ) : (
              FIELD_LABELS.map(([key, label]) =>
                s[key] ? (
                  <div key={key} className="mt-1" data-testid={`solution-strategy-${s.id}-${key}`}>
                    <div className="text-xs font-semibold text-clay-600">{label}</div>
                    <MarkdownSafe text={s[key]} />
                  </div>
                ) : null,
              )
            )}
          </div>
        ))}
      </div>
    </section>
  );
}

const fieldsShape = PropTypes.arrayOf(PropTypes.arrayOf(PropTypes.string)).isRequired;
FieldRows.propTypes = { strategy: PropTypes.object.isRequired, fields: fieldsShape };
MethodTabs.propTypes = { strategy: PropTypes.object.isRequired, fields: fieldsShape };
CheckedFields.propTypes = { strategy: PropTypes.object.isRequired };

SolutionStrategyPanel.propTypes = {
  mode: PropTypes.string,
  strategies: PropTypes.arrayOf(PropTypes.object),
  title: PropTypes.string,
  ariaLabel: PropTypes.string,
  testId: PropTypes.string,
};
