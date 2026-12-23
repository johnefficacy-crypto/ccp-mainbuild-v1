// Thin API client for Career Copilot backend.
// Auth tokens come from Supabase Auth (managed by lib/supabase.js).

import { API_TIMEOUT_MS, BACKEND_URL } from "../shared/config/env";
import { supabase } from "./supabase";
import { emitPlanLimit, planLimitMessage } from "./planLimit";
import { AUTOSAVE_RETRIES, autosaveDelayMs, emitRateLimited, rateLimitMessage } from "./rateLimit";

if (!BACKEND_URL) {
  // eslint-disable-next-line no-console
  console.warn("Missing REACT_APP_BACKEND_URL — frontend cannot reach the API.");
}

if (!Number.isFinite(API_TIMEOUT_MS) || API_TIMEOUT_MS <= 0) {
  // eslint-disable-next-line no-console
  console.warn("Invalid REACT_APP_API_TIMEOUT_MS; default timeout fallback is active.");
}

async function getAccessToken() {
  try {
    const { data } = await supabase.auth.getSession();
    return data?.session?.access_token || null;
  } catch {
    return null;
  }
}

function formatApiErrorDetail(detail) {
  if (detail == null) return "Something went wrong. Please try again.";
  if (typeof detail === "string") return detail;
  if (detail && detail.code === "plan_limit") return planLimitMessage(detail);
  if (detail && detail.code === "rate_limited" && detail.retry_after_s != null) return rateLimitMessage(detail);
  if (Array.isArray(detail))
    return detail
      .map((e) => (e && typeof e.msg === "string" ? e.msg : JSON.stringify(e)))
      .filter(Boolean)
      .join(" ");
  if (detail && typeof detail.msg === "string") return detail.msg;
  if (detail && typeof detail.message === "string") return detail.message;
  // {"detail": "<human text>", "code": "<machine code>"} — a coded error whose
  // prose is for the learner and whose code is for the caller. FastAPI nests it
  // one level (detail.detail), so without this branch it renders "[object Object]".
  if (detail && typeof detail.detail === "string") return detail.detail;
  if (detail && typeof detail.error === "string") {
    const fields = Array.isArray(detail.blocking_fields) ? detail.blocking_fields : [];
    if (fields.length > 0) return `${detail.error}: ${fields.join(", ")}`;
    return detail.error;
  }
  return String(detail);
}

export function getApiErrorDetail(error) {
  return error?.detail ?? error?.data?.detail ?? error?.data?.message ?? error?.message;
}

export function getApiErrorMessage(error) {
  const detail = getApiErrorDetail(error);
  if (detail && typeof detail === "object" && typeof detail.message === "string") return detail.message;
  return formatApiErrorDetail(detail);
}

export function getApiErrorFieldList(error, key) {
  const detail = getApiErrorDetail(error);
  const value =
    error?.[key] ??
    (detail && typeof detail === "object" ? detail[key] : undefined) ??
    error?.data?.[key];
  return Array.isArray(value) ? value : [];
}

export function getApiBlockingIssues(error) {
  return getApiErrorFieldList(error, "blocking_issues");
}

export function getApiBlockingFields(error) {
  return getApiErrorFieldList(error, "blocking_fields");
}

export function getApiUnverifiedFields(error) {
  return getApiErrorFieldList(error, "unverified_fields");
}

export function getApiExistingRecruitmentId(error) {
  const detail = getApiErrorDetail(error);
  return error?.existing_recruitment_id ??
    (detail && typeof detail === "object" ? detail.existing_recruitment_id : undefined) ??
    error?.data?.existing_recruitment_id;
}

export function getApiNextActions(error) {
  return getApiErrorFieldList(error, "next_actions");
}

function buildApiError({ status, data, detail, message }) {
  const err = new Error(message || formatApiErrorDetail(detail));
  err.status = status;
  err.detail = detail;
  err.data = data;
  err.blocking_issues = getApiErrorFieldList({ data, detail }, "blocking_issues");
  err.blocking_fields = getApiErrorFieldList({ data, detail }, "blocking_fields");
  err.unverified_fields = getApiErrorFieldList({ data, detail }, "unverified_fields");
  err.warnings = getApiErrorFieldList({ data, detail }, "warnings");
  err.code = (detail && typeof detail === "object" ? detail.code : undefined) || data?.code;
  err.existing_recruitment_id = getApiExistingRecruitmentId({ data, detail });
  err.next_actions = getApiNextActions({ data, detail });
  return err;
}

function resolveHeaders(options = {}) {
  const headers = { ...(options.headers || {}) };
  const hasContentType = Object.keys(headers).some((key) => key.toLowerCase() === "content-type");
  const body = options.body;
  const shouldSetJsonContentType =
    body != null && typeof body === "string" && !hasContentType;

  if (shouldSetJsonContentType) {
    headers["Content-Type"] = "application/json";
  }

  return headers;
}

// In-flight GET cache: collapses overlapping GETs to the same path
// (e.g. React StrictMode's double-mount) onto a single promise. Cleared
// the moment the request settles so the next call refetches.
const _inflightGets = new Map();

export async function apiFetch(path, options = {}) {
  if (!BACKEND_URL) {
    throw new Error("Missing REACT_APP_BACKEND_URL. Set it in frontend .env before running the app.");
  }

  const method = (options.method || "GET").toUpperCase();
  const dedupable = method === "GET" && !options.signal;
  if (dedupable && _inflightGets.has(path)) {
    return _inflightGets.get(path);
  }

  const promise = options.autosave ? _apiFetchAutosave(path, options) : _apiFetchOnce(path, options);
  if (dedupable) {
    _inflightGets.set(path, promise);
    // Settle handler that swallows the rejection on this *side* branch
    // so we don't leak an unhandledRejection — the awaiter still sees
    // the original rejection on `promise`.
    promise.then(
      () => { if (_inflightGets.get(path) === promise) _inflightGets.delete(path); },
      () => { if (_inflightGets.get(path) === promise) _inflightGets.delete(path); },
    );
  }
  return promise;
}

const isRateLimited = (error) => error?.status === 429 && error?.code === "rate_limited";
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

// RATE-1: an autosave (`options.autosave`) refused with 429 waits and tries
// again, quietly. The learner is never shown a toast for a background save;
// if it still fails the caller gets the error and keeps its own "not saved"
// state.
async function _apiFetchAutosave(path, options) {
  for (let attempt = 0; ; attempt += 1) {
    try {
      return await _apiFetchOnce(path, options);
    } catch (error) {
      if (!isRateLimited(error) || attempt >= AUTOSAVE_RETRIES) throw error;
      await sleep(autosaveDelayMs(error.detail, attempt));
    }
  }
}

async function _apiFetchOnce(path, options = {}) {
  const token = await getAccessToken();
  const controller = new AbortController();
  const timeoutMs = Number.isFinite(API_TIMEOUT_MS) && API_TIMEOUT_MS > 0 ? API_TIMEOUT_MS : 15000;
  const timeoutId = setTimeout(() => controller.abort(), timeoutMs);
  const signal = options.signal || controller.signal;
  const headers = resolveHeaders(options);
  if (token) headers.Authorization = `Bearer ${token}`;

  let res;
  try {
    const { skipUpgradePrompt: _skipUpgradePrompt, autosave: _autosave, ...fetchOptions } = options;
    res = await fetch(`${BACKEND_URL}${path}`, {
      ...fetchOptions,
      signal,
      headers,
    });
  } catch (error) {
    clearTimeout(timeoutId);
    if (error?.name === "AbortError") {
      throw buildApiError({ status: 408, data: null, detail: "Request timed out", message: "Request timed out" });
    }
    throw buildApiError({ status: 0, data: null, detail: error?.message || "Network error", message: "Network error" });
  }

  clearTimeout(timeoutId);
  const ct = res.headers.get("content-type") || "";
  const data = ct.includes("application/json") ? await res.json() : await res.text();

  if (!res.ok) {
    const detail = typeof data === "object" ? data?.detail || data?.message : data;
    const message = getApiErrorMessage({ data, detail }) || `API ${res.status}`;
    // PLAN-GATE-1: every 402 plan_limit is announced here, once, so no screen
    // has to know about limits. A refused read (GET) is marked passive: the
    // page shows it inline rather than have a dialog open on load.
    if (res.status === 402 && detail && typeof detail === "object" && detail.code === "plan_limit" && !options.skipUpgradePrompt) {
      emitPlanLimit({ ...detail, passive: (options.method || "GET").toUpperCase() === "GET" });
    }
    // RATE-1: every 429 rate_limited is announced here, once (rateLimit.js
    // collapses a burst into one toast). Autosaves stay silent.
    if (res.status === 429 && detail && typeof detail === "object" && detail.code === "rate_limited" && detail.retry_after_s != null && !options.autosave) {
      emitRateLimited(detail);
    }
    throw buildApiError({ status: res.status, data, detail, message });
  }

  return data;
}

// PRIV-1: fetch a file (the learner's data export). No timeout — a large
// archive may take longer than an ordinary call — and no GET dedup. Errors
// have the same shape as apiFetch's.
export async function apiDownload(path) {
  const token = await getAccessToken();
  const headers = token ? { Authorization: `Bearer ${token}` } : {};
  let res;
  try {
    res = await fetch(`${BACKEND_URL}${path}`, { headers });
  } catch (error) {
    throw buildApiError({ status: 0, data: null, detail: error?.message || "Network error", message: "Network error" });
  }
  if (!res.ok) {
    const ct = res.headers.get("content-type") || "";
    const data = ct.includes("application/json") ? await res.json() : await res.text();
    const detail = typeof data === "object" ? data?.detail || data?.message : data;
    throw buildApiError({ status: res.status, data, detail, message: getApiErrorMessage({ data, detail }) || `API ${res.status}` });
  }
  const match = /filename="?([^";]+)"?/.exec(res.headers.get("content-disposition") || "");
  return { blob: await res.blob(), filename: match ? match[1] : null };
}

export const api = {
  get: (p, options = {}) => apiFetch(p, options),
  post: (p, body, options = {}) => apiFetch(p, { ...options, method: "POST", body: JSON.stringify(body || {}) }),
  put: (p, body, options = {}) => apiFetch(p, { ...options, method: "PUT", body: JSON.stringify(body || {}) }),
  patch: (p, body, options = {}) => apiFetch(p, { ...options, method: "PATCH", body: JSON.stringify(body || {}) }),
  delete: (p, options = {}) => apiFetch(p, { ...options, method: "DELETE" }),
  del: (p, options = {}) => apiFetch(p, { ...options, method: "DELETE" }),
};

export const auth = {
  me: () => api.get("/api/auth/me"),
};
