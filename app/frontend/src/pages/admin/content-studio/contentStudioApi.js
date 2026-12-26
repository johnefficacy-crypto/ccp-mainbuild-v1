/**
 * Content Studio API adapter — the only place that knows the
 * `/api/admin/content-studio` endpoint shapes (docs/status/ewp-prompt-bank-frontend-handoff.md).
 *
 * Contract highlights the UI must respect:
 * - every write carries a `reason` (8–500 chars) — missing/short reason is a 422
 * - PATCH and review are CAS-guarded: send back the `updated_at` (and for review,
 *   the `reviewer_status`) the browser actually read; stale token → 409
 * - bulk import is atomic all-or-nothing; success returns
 *   `{ok, result:{created,updated,unchanged}}` — there are no per-row results
 * - activation/deactivation shipped in SP2 (`/writing-prompts/{id}/activate` and
 *   `/deactivate`) under the SEPARATE content_studio.activate authority; the RPC
 *   (migration 226) is the sole eligibility authority, returning a structured
 *   `{eligible, blockers}` verdict at HTTP 200. Neither author nor review may
 *   flip is_active — these mutations are gated on content_studio.activate and
 *   carry the client's `expected_updated_at` (CAS) unchanged + a reason, exactly
 *   like PATCH/review. The UI NEVER computes eligibility: on `{eligible:false,
 *   blockers}` it simply renders the blocker codes the RPC returned.
 */
import { api } from "../../../lib/api";

const BASE = "/api/admin/content-studio";

function qs(params) {
  const cleaned = {};
  Object.entries(params || {}).forEach(([k, v]) => {
    if (v !== "" && v !== null && v !== undefined) cleaned[k] = v;
  });
  const s = new URLSearchParams(cleaned).toString();
  return s ? `?${s}` : "";
}

export const contentStudioApi = {
  // Reads — author OR review OR exam_intelligence.manage/review OR super_admin
  listPrompts: (params) => api.get(`${BASE}/writing-prompts${qs(params)}`),
  getPrompt: (id) => api.get(`${BASE}/writing-prompts/${id}`),

  // Selector option feeds (EWP-SP4) — readable, dependent pickers replace raw UUIDs.
  listSubjects: () => api.get(`${BASE}/taxonomy/subjects`),
  listTopics: (params) => api.get(`${BASE}/taxonomy/topics${qs(params)}`),
  listExamFamilies: () => api.get(`${BASE}/exam-scope/families`),
  listExams: (params) => api.get(`${BASE}/exam-scope/exams${qs(params)}`),
  listExamPhases: (params) => api.get(`${BASE}/exam-scope/phases${qs(params)}`),
  listRubrics: () => api.get(`${BASE}/rubrics`),
  listSourceDocuments: () => api.get(`${BASE}/source-documents`),
  // Author read-back of the latest reviewer correction note (needs_correction).
  getCorrectionNote: (id) => api.get(`${BASE}/writing-prompts/${id}/correction-note`),

  // Authoring — content_studio.author
  createPrompt: ({ reason, payload }) =>
    api.post(`${BASE}/writing-prompts`, { reason, payload }),
  updatePrompt: (id, { reason, expected_updated_at, payload }) =>
    api.patch(`${BASE}/writing-prompts/${id}`, { reason, expected_updated_at, payload }),
  bulkImportPrompts: ({ reason, subject_id, rows }) =>
    api.post(`${BASE}/writing-prompts/bulk`, { reason, subject_id, rows }),

  // Review lifecycle — content_studio.review
  reviewPrompt: (id, { status, expected_status, expected_updated_at, reason, reviewer_notes }) =>
    api.post(`${BASE}/writing-prompts/${id}/review`, {
      status,
      expected_status,
      expected_updated_at,
      reason,
      ...(reviewer_notes ? { reviewer_notes } : {}),
    }),

  // Bulk review (WRITE-BULK-1): up to 200 ids per call; action is one of
  // BULK_ACTIONS. The server runs each row through the same review/activate
  // path as the single calls and answers 200 with one result per id.
  bulkReviewPrompts: ({ ids, action, reason, expected_updated_at }) =>
    api.post(`${BASE}/writing-prompts/bulk-review`, { ids, action, reason, expected_updated_at }),

  // Activation lifecycle (is_active) — content_studio.activate authority (EWP-SP2).
  // CAS token (expected_updated_at) is passed through UNCHANGED (no pre-write
  // refetch), mirroring PATCH/review. activate resolves the RPC verdict:
  // {eligible:false, blockers} arrives at HTTP 200 (a valid answer, not an error).
  activateWritingPrompt: (id, { expected_updated_at, reason }) =>
    api.post(`${BASE}/writing-prompts/${id}/activate`, { expected_updated_at, reason }),
  deactivateWritingPrompt: (id, { expected_updated_at, reason }) =>
    api.post(`${BASE}/writing-prompts/${id}/deactivate`, { expected_updated_at, reason }),

  // Exam Assignments (writing_prompt_targets) — J2 propose/review/remove split
  listTargets: (promptId) => api.get(`${BASE}/writing-prompts/${promptId}/targets`),
  proposeTarget: (promptId, body) => api.post(`${BASE}/writing-prompts/${promptId}/targets`, body),
  reviewTarget: (targetId, body) => api.post(`${BASE}/writing-prompt-targets/${targetId}/review`, body),
  removeTarget: (targetId, body) => api.post(`${BASE}/writing-prompt-targets/${targetId}/remove`, body),

  // Content cards — the merged content authority (migration 291, CONTENT-01).
  // One API for every card type; the type is a PARAMETER, not a new endpoint.
  // Read = content_studio reads; review = content_studio.review; activate and
  // deactivate are the SEPARATE, higher-trust content_studio.activate authority
  // (neither author nor review may flip is_active).
  //
  // Every review decision carries an 8-500 char `reason` and is dual-CAS-guarded
  // on BOTH the `expected_status` and the content `expected_updated_at` the
  // client last read, so a reviewer can never verify a revision they did not
  // see; a 409 means the card changed under review - refetch before deciding.
  //
  // Activation is a PRECONDITION MACHINE, not a toggle: a blocked activation
  // comes back as a normal 200 carrying { eligible: false, blockers: [...] }.
  // Callers must read `eligible`, not assume success from the status code.
  listCards: (params) => api.get(`${BASE}/content-cards${qs(params)}`),
  getCard: (id) => api.get(`${BASE}/content-cards/${id}`),
  reviewCard: (id, { status, expected_status, expected_updated_at, reason, reviewer_notes }) =>
    api.post(`${BASE}/content-cards/${id}/review`, {
      status,
      expected_status,
      expected_updated_at,
      reason,
      ...(reviewer_notes ? { reviewer_notes } : {}),
    }),
  activateCard: (id, { expected_updated_at, reason }) =>
    api.post(`${BASE}/content-cards/${id}/activate`, { expected_updated_at, reason }),
  deactivateCard: (id, { expected_updated_at, reason }) =>
    api.post(`${BASE}/content-cards/${id}/deactivate`, { expected_updated_at, reason }),

  // Current-affairs question candidates (GQR-G4). The reviewer approves/rejects/
  // sends-back a shadow-generated candidate; PROMOTION into the objective bank is a
  // separate, higher-trust (`mock_questions:publish`) action. Both CAS-guard on the
  // status the reviewer last saw (`expected_status`) server-side — a 409 means the
  // candidate changed under review; refetch before deciding.
  listCaCandidates: (params) => api.get(`${BASE}/ca-question-candidates${qs(params)}`),
  getCaCandidate: (id) => api.get(`${BASE}/ca-question-candidates/${id}`),
  reviewCaCandidate: (id, { status, expected_status, reviewer_notes }) =>
    api.post(`${BASE}/ca-question-candidates/${id}/review`, {
      status,
      expected_status,
      ...(reviewer_notes ? { reviewer_notes } : {}),
    }),
  promoteCaCandidate: (id, { expected_status = "approved" } = {}) =>
    api.post(`${BASE}/ca-question-candidates/${id}/promote`, { expected_status }),

  // Answer structures (migration 303). AI-drafted, human-verified checklists
  // for descriptive PYQs. Every write is CAS-guarded on the `updated_at` the
  // reviewer read (409 = changed under review) and audited server-side. Edit is
  // content_studio.author OR review; review = content_studio.review;
  // regenerate = content_studio.author and always creates a NEW draft version.
  listAnswerStructures: (params) => api.get(`${BASE}/answer-structures${qs(params)}`),
  getAnswerStructure: (id) => api.get(`${BASE}/answer-structures/${id}`),
  updateAnswerStructure: (id, { expected_updated_at, reason, payload }) =>
    api.patch(`${BASE}/answer-structures/${id}`, { expected_updated_at, reason, payload }),
  reviewAnswerStructure: (id, { status, expected_status, expected_updated_at, review_notes }) =>
    api.post(`${BASE}/answer-structures/${id}/review`, {
      status,
      expected_status,
      expected_updated_at,
      ...(review_notes ? { review_notes } : {}),
    }),
  regenerateAnswerStructure: (id, { reason }) =>
    api.post(`${BASE}/answer-structures/${id}/regenerate`, { reason }),
};

// Answer-structure review transitions — mirror of `TRANSITIONS` in
// app/study_os/answer_structure_schema.py and the RPC in migration 303.
// Rejected is terminal: regenerate creates a new version instead.
export const ANSWER_STRUCTURE_TRANSITIONS = {
  draft: ["in_review", "verified", "rejected"],
  in_review: ["verified", "rejected", "draft"],
  verified: ["rejected"],
  rejected: [],
};
export const ANSWER_STRUCTURE_STATUSES = ["draft", "in_review", "verified", "rejected"];

// Legal candidate review transitions (mirror of the backend `_CA_REVIEW_TRANSITIONS`).
// Promotion (approved → promoted) is NOT here — it is the separate publish action.
export const CA_REVIEW_TRANSITIONS = {
  review_ready: ["approved", "rejected"],
  approved: ["rejected", "review_ready"],
  rejected: ["review_ready"],
};

export const EXERCISE_TYPES = [
  "sentence_construction",
  "sentence_correction",
  "vocabulary_in_context",
  "sentence_rewrite",
  "sentence_reconstruction",
  "paragraph_writing",
  "summary_writing",
  "precis_practice",
  "essay_practice",
  "letter_practice",
];

export const REVIEWER_STATUSES = ["pending", "verified", "rejected", "needs_correction"];

// Legal review transitions (mirror of the backend map; `rejected` is terminal).
export const REVIEW_TRANSITIONS = {
  pending: ["verified", "rejected", "needs_correction"],
  needs_correction: ["verified", "rejected", "pending"],
  verified: ["rejected", "needs_correction"],
  rejected: [],
};

// WRITE-BULK-1: the three bulk actions and the per-call cap (mirrors the backend).
export const BULK_REVIEW_MAX = 200;
export const BULK_ACTIONS = {
  verify_activate: { label: "Verify + activate", needsActivate: true },
  verify: { label: "Verify only", needsActivate: false },
  reject: { label: "Reject", needsActivate: false },
};

export function isValidReason(reason) {
  const r = (reason || "").trim();
  return r.length >= 8 && r.length <= 500;
}

// Human-readable text for the activation blocker codes the RPC (migration 226)
// returns in `{eligible:false, blockers}`. The UI NEVER computes these — it only
// translates the codes the server sent. An unrecognised code falls back to the
// raw code so a newly-added server blocker is surfaced, never silently dropped.
export const ACTIVATION_BLOCKER_LABELS = {
  prompt_not_verified: "Prompt is not verified — only a verified prompt can be activated.",
  already_active: "Prompt is already active.",
  no_active_applicability_target:
    "No active exam applicability target — assign the prompt to an exam/family/phase (or global) and have it reviewed active first.",
  exercise_type_not_runtime_ready:
    "This exercise type is not runtime-ready yet (server-owned readiness allowlist).",
  semantic_evaluator_not_live:
    "The semantic evaluator gate is not live for this source-dependent exercise type.",
  rubric_missing: "A rubric is required for this exercise type but none is attached.",
  paragraph_gate_closed: "The paragraph-writing release gate is closed.",
  invalid_scope: "The prompt's subject/topic scope no longer validates.",
  reason_required: "A reason (8–500 characters) is required.",
};

export function describeActivationBlocker(code) {
  return ACTIVATION_BLOCKER_LABELS[code] || code;
}

// The review transition matrix. It is the SAME for every card type (migrations
// 243, 262 and 291 all declare it identically) and DIFFERS from writing prompts:
// needs_correction routes back to pending (never straight to verified), a
// verified card can only be reopened for correction, and rejected can be
// reopened to pending for rework.
export const CARD_REVIEW_TRANSITIONS = {
  pending: ["verified", "rejected", "needs_correction"],
  needs_correction: ["pending", "rejected"],
  verified: ["needs_correction"],
  rejected: ["pending"],
};

// The card-type registry. ADDING A TYPE IS AN ENTRY HERE — no new component, no
// new endpoint, no new constant pair. `subtypes` mirrors the per-type CHECK in
// migration 291; `label` and `subtypeLabel` are display only.
export const CARD_TYPES = {
  quant_heuristic: {
    label: "Quant heuristic",
    subtypeLabel: "Heuristic type",
    subtypes: ["shortcut", "standard_method", "trap", "estimation"],
  },
  reasoning_strategy: {
    label: "Reasoning strategy",
    subtypeLabel: "Strategy type",
    subtypes: ["approach", "pattern", "elimination", "diagram_method", "set_method", "trap"],
  },
};

export const CARD_TYPE_KEYS = Object.keys(CARD_TYPES);
