import { useMemo } from "react";

export function answerParagraphs(item, ctx) {
  const value = typeof item.a === "function" ? item.a(ctx || {}) : item.a;
  return Array.isArray(value) ? value : [String(value || "")];
}

// Groups and items a visitor may see: Pro-only content drops out when
// subscriptions are off, account-only links when signed out.
export function visibleGroups(groups, { subscriptions, signedIn }) {
  const allowed = (node) => node.requires !== "subscriptions" || subscriptions;
  return groups
    .filter(allowed)
    .map((group) => ({
      ...group,
      items: group.items.filter(allowed).map((item) => ({
        ...item,
        links: (item.links || []).filter((link) => signedIn || !link.account),
      })),
    }))
    .filter((group) => group.items.length > 0);
}

// Every word typed must appear in the question or the answer.
export function filterFaq(groups, query, ctx) {
  const words = String(query || "").toLowerCase().split(/\s+/).filter(Boolean);
  if (words.length === 0) return groups;
  return groups
    .map((group) => ({
      ...group,
      items: group.items.filter((item) => {
        const text = `${item.q} ${answerParagraphs(item, ctx).join(" ")}`.toLowerCase();
        return words.every((word) => text.includes(word));
      }),
    }))
    .filter((group) => group.items.length > 0);
}

export default function useFaqSearch(groups, query, ctx) {
  return useMemo(() => filterFaq(groups, query, ctx), [groups, query, ctx]);
}
