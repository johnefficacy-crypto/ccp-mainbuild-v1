/**
 * Interaction metadata on the client (IPL-5).
 *
 * `question.interaction` is the public half of a frozen `metadata.interaction`
 * record (IPL-4): it never carries a key. The keyed half
 * (`interaction_reveal`) arrives only in a check or review response. Every
 * helper here fails closed: anything it cannot use returns null and the
 * question renders as a plain MCQ (IPL-d).
 */
import { api } from "../../../../lib/api";

export const KINDS = Object.freeze({
  TOKEN: "token_select",
  TEXT: "text_entry",
  ELIMINATION: "reasoned_elimination",
  PIN: "evidence_pin",
});

export const MAX_PINS = 3;
export const TEXT_ANSWER_MAX = 200; // server cap (interaction_meta.TEXT_ANSWER_MAX)

/** Learner-facing words for the elimination reason codes (IPL-4 vocabulary). */
export const REASON_LABELS = Object.freeze({
  contradicts_source: "Contradicts the passage",
  not_supported: "Not supported by the passage",
  too_broad: "Too broad",
  too_narrow: "Too narrow",
  extreme_language: "Extreme language",
  distorts_meaning: "Distorts the meaning",
  out_of_scope: "Out of scope",
  grammatically_wrong: "Grammatically wrong",
  wrong_word_sense: "Wrong sense of the word",
  calculation_error: "Calculation error",
});

export function reasonLabel(code) {
  if (REASON_LABELS[code]) return REASON_LABELS[code];
  const s = String(code || "").replace(/_/g, " ");
  return s ? s[0].toUpperCase() + s.slice(1) : "";
}

/** The server's `_norm`: collapse whitespace, trim edge punctuation, casefold. */
export function normText(text) {
  return String(text ?? "")
    .split(/\s+/)
    .filter(Boolean)
    .join(" ")
    .replace(/^[.,;:!?"'()[\]]+|[.,;:!?"'()[\]]+$/g, "")
    .trim()
    .toLowerCase();
}

function byDisplayOrder(a, b) {
  const ad = a?.display_order;
  const bd = b?.display_order;
  if (ad == null && bd == null) return (a?.option_index ?? 0) - (b?.option_index ?? 0);
  if (ad == null) return 1;
  if (bd == null) return -1;
  return ad - bd;
}

export function orderedOptions(options) {
  return [...(options || [])].sort(byDisplayOrder);
}

/**
 * Token ↔ option mapping for token_select (IPL-5 P1). One-to-one or nothing:
 *   1. by text — every token's normalised text equals exactly one option's,
 *      each option used once; a single leftover option is "No error";
 *   2. else by position — options in display order, count = tokens (no
 *      "No error") or tokens + 1 (the last option is "No error");
 *   3. else null, and the question renders as a plain MCQ.
 * Returns `{ tokenOptionIds: [id…], noErrorOptionId: id | null }`.
 */
export function mapTokensToOptions(tokens, options) {
  if (!Array.isArray(tokens) || !tokens.length) return null;
  const opts = orderedOptions(options).filter((o) => o && o.id);
  const n = tokens.length;
  if (!(opts.length === n || opts.length === n + 1)) return null;

  const byText = new Map();
  let textUnique = true;
  opts.forEach((o) => {
    const k = normText(o.option_text);
    if (byText.has(k)) textUnique = false;
    byText.set(k, o.id);
  });
  const normTokens = tokens.map(normText);
  if (textUnique && new Set(normTokens).size === n && normTokens.every((t) => t && byText.has(t))) {
    const ids = normTokens.map((t) => byText.get(t));
    const left = opts.filter((o) => !ids.includes(o.id));
    return { tokenOptionIds: ids, noErrorOptionId: left.length === 1 ? left[0].id : null };
  }
  return {
    tokenOptionIds: opts.slice(0, n).map((o) => o.id),
    noErrorOptionId: opts.length === n + 1 ? opts[n].id : null,
  };
}

function textStimulus(question, stimulusId) {
  return (question?.stimuli || []).find(
    (s) => s && String(s.id) === String(stimulusId) && typeof s.content_text === "string" && s.content_text,
  );
}

/**
 * The usable interaction for a question, or null (plain MCQ).
 * `{ kind, interaction, map? , stimulus? }`
 */
export function resolveInteraction(question) {
  const it = question?.interaction;
  if (!it || typeof it !== "object") return null;
  const options = question.options || [];
  switch (it.kind) {
    case KINDS.TOKEN: {
      if (!Array.isArray(it.tokens) || !it.tokens.every((t) => typeof t === "string" && t)) return null;
      const map = mapTokensToOptions(it.tokens, options);
      return map ? { kind: it.kind, interaction: it, map } : null;
    }
    case KINDS.TEXT:
      return Number.isInteger(it.max_len) && it.max_len > 0 ? { kind: it.kind, interaction: it } : null;
    case KINDS.ELIMINATION:
      return Array.isArray(it.vocabulary) && it.vocabulary.length && options.length >= 2
        ? { kind: it.kind, interaction: it }
        : null;
    case KINDS.PIN: {
      const stimulus = textStimulus(question, it.stimulus_id);
      return stimulus ? { kind: it.kind, interaction: it, stimulus } : null;
    }
    default:
      return null;
  }
}

/** The reveal block from a check result, only when it matches the question's kind. */
export function revealFor(result, kind) {
  const r = result?.interaction_reveal;
  return r && typeof r === "object" && r.kind === kind ? r : null;
}

/**
 * Telemetry (IPL-g): fire-and-forget into `mock_attempt_events`. Grading and
 * mastery never read it, so a lost event is never shown to the learner.
 */
export function postPracticeEvent(attemptId, eventType, payload) {
  if (!attemptId) return Promise.resolve(null);
  return api
    .post(`/api/study/mocks/attempts/${encodeURIComponent(attemptId)}/events`, {
      events: [{ event_type: eventType, sequence_no: null, occurred_at: new Date().toISOString(), payload }],
    }, { autosave: true })
    .catch(() => null);
}
