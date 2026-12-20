import { useEffect } from "react";
import config from "./publicPages.json";

// SEO-1: per-page <title>, description and link-preview tags.
//
// index.html ships the defaults (so a crawler that does not run JavaScript
// still gets a title, a description and an Open Graph card). A page calls
// useDocumentHead to replace them while it is mounted; on unmount the defaults
// come back, so a page without the hook never shows the previous page's title.

export const SITE_NAME = config.siteName;
export const DEFAULT_TITLE = config.defaultTitle;
export const DEFAULT_DESCRIPTION = config.defaultDescription;
export const SITE_URL = (process.env.REACT_APP_SITE_URL || config.defaultSiteUrl).replace(/\/+$/, "");

// "Privacy Policy" -> "Privacy Policy · Career Copilot". A title that already
// carries the name ("Sell on Career Copilot") is used as written.
export function formatTitle(title) {
  const t = (title || "").trim();
  if (!t) return DEFAULT_TITLE;
  return t.includes(SITE_NAME) ? t : `${t} · ${SITE_NAME}`;
}

function setMeta(attr, key, content) {
  if (typeof document === "undefined") return;
  let el = document.head.querySelector(`meta[${attr}="${key}"]`);
  if (!el) {
    el = document.createElement("meta");
    el.setAttribute(attr, key);
    document.head.appendChild(el);
  }
  el.setAttribute("content", content);
}

function applyPreview(title, description, path) {
  setMeta("name", "description", description);
  setMeta("property", "og:title", title);
  setMeta("property", "og:description", description);
  setMeta("property", "og:url", `${SITE_URL}${path}`);
  setMeta("name", "twitter:title", title);
  setMeta("name", "twitter:description", description);
}

/**
 * @param {object} head
 * @param {string} [head.title]        page title; the site name is appended
 * @param {string} [head.description]  omit for a title-only page (learner app
 *                                     pages): the description and preview tags
 *                                     are then left at the site defaults
 */
export default function useDocumentHead({ title, description } = {}) {
  useEffect(() => {
    if (typeof document === "undefined") return undefined;
    const full = formatTitle(title);
    document.title = full;
    if (description) applyPreview(full, description, window.location.pathname);
    return () => {
      document.title = DEFAULT_TITLE;
      applyPreview(DEFAULT_TITLE, DEFAULT_DESCRIPTION, "/");
    };
  }, [title, description]);
}
