// OBS-1: production error monitoring through Sentry, off unless configured.
//
// With REACT_APP_SENTRY_DSN unset nothing changes: the Sentry SDK is never
// downloaded and every function here is a no-op. With it set, the SDK is
// loaded after first paint (a separate chunk, so the initial bundle does not
// grow) and every event and breadcrumb passes the scrubbers below:
//
// - no request body, cookies, query strings or headers (bar User-Agent);
// - any key matching phone|email|otp|token|password|secret|dob|date_of_birth|name
//   is replaced with "[Filtered]", however deeply nested;
// - email addresses, phone numbers and bearer/JWT tokens in text are redacted;
// - the user is the Supabase user id only;
// - breadcrumbs never carry input values or console arguments;
// - no session replay.
//
// Errors are sampled at 100%; tracing at REACT_APP_SENTRY_TRACES_SAMPLE_RATE
// (default 0.05).

export const FILTERED = "[Filtered]";
export const DEFAULT_TRACES_SAMPLE_RATE = 0.05;
export const DEFAULT_ENVIRONMENT = "production";

const PII_KEY_RE = /phone|email|otp|token|password|secret|dob|date_of_birth|name/i;
const EMAIL_RE = /[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g;
const JWT_RE = /\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+/g;
const BEARER_RE = /\bbearer\s+[A-Za-z0-9._~+/=-]+/gi;
// Indian mobile numbers, with or without +91 / 0, optionally split 5-5.
// No lookbehind: older Safari cannot parse it, and this module loads eagerly.
const PHONE_RE = /(^|\D)((?:\+?91[\s-]?|0)?[6-9]\d{4}[\s-]?\d{5})(?!\d)/g;

// Sentry's own platform contexts: their "name" keys are the browser or OS.
const SAFE_CONTEXTS = new Set(["browser", "os", "device", "runtime", "trace", "app", "culture", "react", "response"]);
const SAFE_HEADERS = new Set(["user-agent"]);

// Noise: stale deploy chunks, browser extensions, a benign layout warning.
export const IGNORE_ERRORS = [
  /ChunkLoadError/,
  /Loading chunk [\w-]+ failed/i,
  /Loading CSS chunk [\w-]+ failed/i,
  /ResizeObserver loop/i,
];
export const DENY_URLS = [
  /^(chrome|moz|safari|safari-web|ms-browser)-extension:\/\//i,
  /^webkit-masked-url:/i,
  /extensions\//i,
];

export function redactText(value) {
  if (typeof value !== "string" || !value) return value;
  return value
    .replace(JWT_RE, FILTERED)
    .replace(BEARER_RE, `Bearer ${FILTERED}`)
    .replace(EMAIL_RE, FILTERED)
    .replace(PHONE_RE, (_m, before) => `${before}${FILTERED}`);
}

export function scrubValue(value, depth = 0) {
  if (depth > 12) return FILTERED;
  if (Array.isArray(value)) return value.map((v) => scrubValue(v, depth + 1));
  if (value && typeof value === "object") {
    const out = {};
    Object.keys(value).forEach((key) => {
      out[key] = PII_KEY_RE.test(key) ? FILTERED : scrubValue(value[key], depth + 1);
    });
    return out;
  }
  return redactText(value);
}

export function stripQuery(url) {
  if (typeof url !== "string" || !url) return url;
  return url.split("#")[0].split("?")[0];
}

function scrubRequest(request) {
  if (!request || typeof request !== "object") return undefined;
  const out = {};
  if (request.method) out.method = request.method;
  if (request.url) out.url = stripQuery(request.url);
  if (request.headers && typeof request.headers === "object") {
    const headers = {};
    Object.keys(request.headers).forEach((k) => {
      if (SAFE_HEADERS.has(k.toLowerCase())) headers[k] = request.headers[k];
    });
    out.headers = headers;
  }
  // data, cookies, query_string and env are dropped on purpose.
  return out;
}

export function scrubBreadcrumb(crumb) {
  if (!crumb || typeof crumb !== "object") return crumb;
  const out = { ...crumb };
  const category = String(out.category || "");
  if (out.message !== undefined) out.message = redactText(out.message);
  let data = out.data && typeof out.data === "object" ? { ...out.data } : undefined;
  if (category.startsWith("ui.")) {
    // Clicks and key presses: keep only the element selector in `message`.
    data = undefined;
  }
  if (data) {
    delete data.arguments; // console.* arguments are raw values
    delete data.value;
    delete data.request_body;
    delete data.response_body;
    delete data["http.query"];
    delete data["http.fragment"];
    ["url", "from", "to"].forEach((k) => {
      if (k in data) data[k] = stripQuery(data[k]);
    });
    data = scrubValue(data);
  }
  if (data && Object.keys(data).length) out.data = data;
  else delete out.data;
  return out;
}

function exceptionOf(hint) {
  const exc = hint && hint.originalException;
  return exc && typeof exc === "object" ? exc : null;
}

export function isIgnored(event, hint) {
  const exc = exceptionOf(hint);
  if (exc && exc.name === "ChunkLoadError") return true;
  const texts = [];
  if (event && event.message) texts.push(String(event.message));
  if (exc && exc.message) texts.push(String(exc.message));
  const values = (event && event.exception && event.exception.values) || [];
  values.forEach((v) => texts.push(`${v.type || ""}: ${v.value || ""}`));
  if (texts.some((t) => IGNORE_ERRORS.some((re) => re.test(t)))) return true;
  const frames = values.flatMap((v) => (v.stacktrace && v.stacktrace.frames) || []);
  const top = frames[frames.length - 1];
  if (top && top.filename && DENY_URLS.some((re) => re.test(top.filename))) return true;
  return false;
}

function scrubCommon(event) {
  const out = { ...event };
  if (out.request) out.request = scrubRequest(out.request);
  const id = out.user && out.user.id;
  if (id) out.user = { id: String(id) };
  else delete out.user;
  if (out.message !== undefined) out.message = redactText(out.message);
  if (out.extra) out.extra = scrubValue(out.extra);
  if (out.tags) out.tags = scrubValue(out.tags);
  if (out.contexts && typeof out.contexts === "object") {
    const contexts = {};
    Object.keys(out.contexts).forEach((name) => {
      contexts[name] = SAFE_CONTEXTS.has(name) ? out.contexts[name] : scrubValue(out.contexts[name]);
    });
    out.contexts = contexts;
  }
  if (Array.isArray(out.breadcrumbs)) out.breadcrumbs = out.breadcrumbs.map(scrubBreadcrumb);
  if (out.exception && Array.isArray(out.exception.values)) {
    out.exception = {
      ...out.exception,
      values: out.exception.values.map((v) => ({ ...v, value: redactText(v.value) })),
    };
  }
  return out;
}

// beforeSend: drop noise, strip everything but technical data.
export function scrubEvent(event, hint) {
  if (!event) return event;
  if (isIgnored(event, hint)) return null;
  return scrubCommon(event);
}

// beforeSendTransaction: performance traces carry URLs too.
export function scrubTransaction(event) {
  if (!event) return event;
  const out = scrubCommon(event);
  if (typeof out.transaction === "string") out.transaction = stripQuery(out.transaction);
  if (Array.isArray(out.spans)) {
    out.spans = out.spans.map((span) => {
      const next = { ...span };
      if (typeof next.description === "string") next.description = redactText(next.description.replace(/\?\S*/, ""));
      if (next.data && typeof next.data === "object") {
        const data = { ...next.data };
        delete data["http.query"];
        delete data["http.fragment"];
        if ("url" in data) data.url = stripQuery(data.url);
        next.data = scrubValue(data);
      }
      return next;
    });
  }
  return out;
}

export function tracesSampleRate(raw) {
  if (raw === undefined || raw === null || String(raw).trim() === "") return DEFAULT_TRACES_SAMPLE_RATE;
  const rate = Number(raw);
  if (!Number.isFinite(rate) || rate < 0 || rate > 1) return DEFAULT_TRACES_SAMPLE_RATE;
  return rate;
}

function readEnv() {
  const env = process.env;
  return {
    dsn: (env.REACT_APP_SENTRY_DSN || "").trim(),
    environment: (env.REACT_APP_SENTRY_ENVIRONMENT || "").trim() || DEFAULT_ENVIRONMENT,
    release: (env.REACT_APP_SENTRY_RELEASE || env.REACT_APP_VERCEL_GIT_COMMIT_SHA || "").trim() || undefined,
    tracesSampleRate: tracesSampleRate(env.REACT_APP_SENTRY_TRACES_SAMPLE_RATE),
  };
}

export function sentryOptions(Sentry, env) {
  return {
    dsn: env.dsn,
    environment: env.environment,
    release: env.release,
    sendDefaultPii: false,
    sampleRate: 1.0,
    tracesSampleRate: env.tracesSampleRate,
    // No session replay, ever.
    replaysSessionSampleRate: 0,
    replaysOnErrorSampleRate: 0,
    integrations: (defaults) => [
      ...defaults.filter((i) => !/replay/i.test(i && i.name)),
      Sentry.browserTracingIntegration(),
    ],
    ignoreErrors: IGNORE_ERRORS,
    denyUrls: DENY_URLS,
    beforeSend: scrubEvent,
    beforeSendTransaction: scrubTransaction,
    beforeBreadcrumb: scrubBreadcrumb,
  };
}

// ── runtime state ────────────────────────────────────────────────────────
const MAX_QUEUED = 20;
let sdk = null;
let loading = null;
let queue = [];
let pendingUserId = null;

const loadSentrySdk = () => import(/* webpackChunkName: "sentry" */ "./sentrySdk");

export function isEnabled() {
  return Boolean(readEnv().dsn);
}

/**
 * Load and start Sentry if REACT_APP_SENTRY_DSN is set. Resolves to whether
 * it is on. Without a DSN nothing is imported or sent.
 */
export function initSentry({ loadSdk = loadSentrySdk } = {}) {
  const env = readEnv();
  if (!env.dsn) {
    queue = [];
    return Promise.resolve(false);
  }
  if (sdk) return Promise.resolve(true);
  if (loading) return loading;
  loading = loadSdk()
    .then((Sentry) => {
      Sentry.init(sentryOptions(Sentry, env));
      sdk = Sentry;
      if (pendingUserId !== null) Sentry.setUser(pendingUserId ? { id: pendingUserId } : null);
      const queued = queue;
      queue = [];
      queued.forEach(([error, context]) => Sentry.captureException(error, context));
      return true;
    })
    .catch(() => {
      // Monitoring must never break the app; drop what was queued.
      queue = [];
      loading = null;
      return false;
    });
  return loading;
}

/** Report an error. Queued until the SDK loads; a no-op without a DSN. */
export function captureException(error, context) {
  if (sdk) {
    sdk.captureException(error, context);
    return;
  }
  if (!isEnabled()) return;
  if (queue.length < MAX_QUEUED) queue.push([error, context]);
}

/** Identify the learner by Supabase user id only. */
export function setUserId(id) {
  const value = id ? String(id) : "";
  if (sdk) {
    sdk.setUser(value ? { id: value } : null);
    return;
  }
  if (isEnabled()) pendingUserId = value;
}

export function __resetObservabilityForTests() {
  sdk = null;
  loading = null;
  queue = [];
  pendingUserId = null;
}
