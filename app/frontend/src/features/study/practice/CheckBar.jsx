/**
 * CheckBar — per-question Check for learn / practise attempts (IPL-a, IPL-b).
 *
 * Renders nothing for `timed` or any attempt without a checkable presentation
 * mode (a `topic_pyq` fallback, a mock). Otherwise:
 *   - unanswered: nothing (a check never reveals the key for free);
 *   - answered: a Check button;
 *   - checked: the verdict with the correct answer, then the explanation and
 *     strategies through the shared panels in `mode="checked"` (IPL-7:
 *     steps reveal one at a time; two or more methods show as tabs).
 * The answer is locked server-side once checked; the shell disables the
 * question's controls.
 */
import React from "react";
import PropTypes from "prop-types";

import MathRenderer from "../../../pages/study/mocks/components/questions/shared/MathRenderer";
import PyqExplanationPanel from "../../../pages/study/mocks/components/questions/shared/PyqExplanationPanel";
import SolutionStrategyPanel from "../../../pages/study/mocks/components/questions/shared/SolutionStrategyPanel";
import { formatOptionLabel } from "../../../pages/study/mocks/optionLabels";
import { canCheck } from "./practiceSets";
import TrapInsightBlock from "./TrapInsightBlock";

function byDisplayOrder(a, b) {
  const ad = a?.display_order;
  const bd = b?.display_order;
  if (ad == null && bd == null) return 0;
  if (ad == null) return 1;
  if (bd == null) return -1;
  return ad - bd;
}

/** The correct answer as the learner saw it on the paper. */
export function correctAnswerText(result, options) {
  if (!result) return "";
  // IPL-5: a typed answer shows the accepted form; a token item names the token.
  const reveal = result.interaction_reveal;
  if (reveal?.kind === "text_entry" && typeof reveal.answer === "string") return `“${reveal.answer}”`;
  if (reveal?.kind === "token_select" && Array.isArray(reveal.tokens)) {
    if (reveal.error_index == null) return "No error";
    const tok = reveal.tokens[reveal.error_index];
    if (typeof tok === "string") return `“${tok}”`;
  }
  if (Array.isArray(result.correct_order) && result.correct_order.length) {
    return result.correct_order.join(" ");
  }
  const spec = result.numeric_answer_spec;
  if (spec && spec.value != null) {
    return spec.tolerance ? `${spec.value} (± ${spec.tolerance})` : String(spec.value);
  }
  const ordered = [...(options || [])].sort(byDisplayOrder);
  const pos = ordered.findIndex((o) => o.id === result.correct_option_id);
  return pos === -1 ? "" : formatOptionLabel(ordered[pos], pos);
}

function setStrategies(result) {
  return (result?.stimulus_solution_strategies || []).flatMap((s) => s.strategies || []);
}

export default function CheckBar({ question, presentationMode, answered, check, onCheck }) {
  if (!canCheck(presentationMode)) return null;
  const qid = question.question_id;
  const result = check?.result;

  if (!result) {
    if (!answered) return null;
    const busy = check?.status === "checking";
    return (
      <div className="ps-checkbar">
        <button
          type="button"
          className="ps-btn ps-btn--primary"
          data-testid={`ps-check-${qid}`}
          onClick={() => onCheck(qid)}
          disabled={busy}
        >
          {busy ? "Checking…" : "Check answer"}
        </button>
        <span className="ps-hint">Checking locks this answer.</span>
        {check?.error && (
          <p className="ps-note ps-note--bad" role="alert" data-testid={`ps-check-error-${qid}`}>
            {check.error}
          </p>
        )}
      </div>
    );
  }

  const snap = result.question_snapshot || {};
  const ok = result.is_correct === true;
  const answer = correctAnswerText(result, snap.options || question.options);
  const explanation = result.explanation || snap.explanation;
  return (
    <div className="ps-verdict" data-testid={`ps-verdict-${qid}`} data-verdict={ok ? "correct" : "incorrect"}>
      <div role="status" aria-live="polite" className="ps-verdict-head">
        <span className="ps-verdict-icon" aria-hidden="true">
          {ok ? "✓" : "✗"}
        </span>
        <span className="ps-verdict-title">
          {ok ? "Correct" : answer ? `Not quite — the answer is ${answer}` : "Not quite"}
        </span>
      </div>
      <TrapInsightBlock insights={result.trap_insights} options={snap.options || question.options} questionId={qid} />
      {explanation && (
        <div className="ps-explanation" data-testid={`ps-explanation-${qid}`}>
          <MathRenderer text={explanation} />
        </div>
      )}
      {typeof result.common_trap === "string" && result.common_trap && (
        <p className="ps-trap">
          <span className="ps-kicker">Watch out</span> {result.common_trap}
        </p>
      )}
      <PyqExplanationPanel mode="checked" explanation={result.pyq_explanation} options={snap.options || question.options} />
      <SolutionStrategyPanel mode="checked" strategies={result.solution_strategies} />
      <SolutionStrategyPanel
        mode="checked"
        strategies={setStrategies(result)}
        title="Strategy for this set"
        ariaLabel="Strategies for this set"
        testId={`ps-set-strategies-${qid}`}
      />
    </div>
  );
}

CheckBar.propTypes = {
  question: PropTypes.shape({
    question_id: PropTypes.string.isRequired,
    options: PropTypes.arrayOf(PropTypes.object),
  }).isRequired,
  presentationMode: PropTypes.string,
  answered: PropTypes.bool,
  check: PropTypes.shape({
    status: PropTypes.string,
    result: PropTypes.object,
    error: PropTypes.string,
  }),
  onCheck: PropTypes.func.isRequired,
};
