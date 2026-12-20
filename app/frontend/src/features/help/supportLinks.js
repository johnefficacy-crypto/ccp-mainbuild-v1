// SUPPORT-1: the two ways to reach a person. Nothing here reads who the
// learner is: the email carries only the build and the page they came from.
export const HELP_PATH = "/app/help";
export const PUBLIC_HELP_PATH = "/help";

export function supportSubject(topic) {
  return `Career Copilot help — ${topic || "Something else"}`;
}

export function supportBody({ version, from }) {
  return [
    "Tell us what happened:",
    "",
    "",
    "---",
    `App version: ${version || "unknown"}`,
    `Page: ${from || "not known"}`,
  ].join("\n");
}

export function supportMailto({ email, topic, version, from }) {
  if (!email) return null;
  const subject = encodeURIComponent(supportSubject(topic));
  const body = encodeURIComponent(supportBody({ version, from }));
  return `mailto:${email}?subject=${subject}&body=${body}`;
}

export function whatsappUrl(number) {
  return number ? `https://wa.me/${number.replace(/^\+/, "")}` : null;
}

// Only an in-app path is ever echoed into the email.
export function safeFrom(value) {
  return typeof value === "string" && /^\/[A-Za-z0-9/_-]*$/.test(value) ? value : null;
}
