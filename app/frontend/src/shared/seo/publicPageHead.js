import config from "./publicPages.json";
import useDocumentHead from "./useDocumentHead";

// The public route list (publicPages.json) is the one source for page titles,
// descriptions and the sitemap (scripts/generate-seo.js reads the same file).

export const PUBLIC_PAGES = config.pages;

export function publicPage(path) {
  return PUBLIC_PAGES.find((p) => p.path === path) || null;
}

/**
 * Head tags for one public route, by its route pattern (e.g. "/privacy",
 * "/blog/:slug"). `overrides` lets a data-driven page (a blog post) supply its
 * own title or description once loaded.
 */
export default function usePublicPageHead(path, overrides = {}) {
  const page = publicPage(path) || {};
  useDocumentHead({
    title: overrides.title || page.title,
    description: overrides.description || page.description,
  });
}
