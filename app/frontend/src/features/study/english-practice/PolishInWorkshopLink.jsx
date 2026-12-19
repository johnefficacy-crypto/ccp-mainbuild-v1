import React, { useState } from "react";
import PropTypes from "prop-types";
import { useNavigate } from "react-router-dom";

import useEnglishPracticeSession from "./useEnglishPracticeSession";
import { wordCount as countWords } from "./requiredWords";

/**
 * EWP-SW-3 (SW3-b) — "Polish in Sentence Workshop" on an Essay Builder block.
 *
 * The only learner-text entry into English Writing Practice. Clicking it asks
 * the server to start a session on the governed learner-text
 * `sentence_construction` prompt (the browser never picks a prompt id), then
 * opens the existing practice route with the block text in ROUTER STATE. The
 * text never goes into the URL or the launch request; it reaches the server
 * only when the learner submits the unit.
 *
 * Sentence Workshop takes 15–80 words (SW3-a). Over 80 words the control says
 * so instead of launching — it never truncates the learner's text.
 *
 * States: idle → launching → (navigate) | unavailable (409, expected until the
 * prompt is activated) | error (+ retry).
 */

export const WORKSHOP_MAX_WORDS = 80;
const NO_PROMPT = "no_learner_text_prompt";

function isNoPrompt(err) {
  const d = err?.detail;
  const text = typeof d === "string" ? d : d?.error || "";
  return err?.status === 409 && text.includes(NO_PROMPT);
}

export default function PolishInWorkshopLink({ text, testId }) {
  const navigate = useNavigate();
  const { launchLearnerText } = useEnglishPracticeSession();
  const [phase, setPhase] = useState("idle"); // idle | launching | unavailable | error
  const words = countWords(text || "");
  const tid = testId || "polish-in-workshop";

  if (!text || !text.trim()) return null;

  if (words > WORKSHOP_MAX_WORDS) {
    return (
      <p className="text-xs text-muted-foreground" data-testid={`${tid}-too-long`}>
        Sentence Workshop takes up to {WORKSHOP_MAX_WORDS} words; this block has {words}.
        Split it or shorten it to polish it there.
      </p>
    );
  }

  async function launch() {
    if (phase === "launching") return;
    setPhase("launching");
    try {
      const res = await launchLearnerText("sentence_construction");
      if (!res?.practice_route) {
        setPhase("error");
        return;
      }
      // Router state only — never a query string.
      navigate(res.practice_route, {
        state: { prefill: { text, source: "essay_builder" } },
      });
    } catch (err) {
      setPhase(isNoPrompt(err) ? "unavailable" : "error");
    }
  }

  if (phase === "unavailable") {
    return (
      <p className="text-xs text-muted-foreground" role="status" data-testid={`${tid}-unavailable`}>
        Sentence Workshop is not open yet.
      </p>
    );
  }

  return (
    <span className="inline-flex items-center gap-2">
      <button
        type="button"
        className="btn btn-ghost"
        onClick={launch}
        disabled={phase === "launching"}
        aria-busy={phase === "launching"}
        aria-label="Polish this block in Sentence Workshop"
        data-testid={tid}
      >
        {phase === "launching" ? "Opening…" : "Polish in Sentence Workshop"}
      </button>
      {phase === "error" ? (
        <span className="text-xs text-rose-700" role="alert" data-testid={`${tid}-error`}>
          Couldn&apos;t open Sentence Workshop.{" "}
          <button type="button" className="link-under" onClick={launch}>
            Retry
          </button>
        </span>
      ) : null}
    </span>
  );
}

PolishInWorkshopLink.propTypes = {
  // The block text to polish. Prefilled into the workshop; never put in a URL.
  text: PropTypes.string,
  testId: PropTypes.string,
};
