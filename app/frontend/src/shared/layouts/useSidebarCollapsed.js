import { useCallback, useEffect, useState } from "react";

// SIDEBAR-1: the learner's desktop sidebar can collapse to an icon rail. The
// choice is remembered per browser; storage that throws reads as "expanded".
export const SIDEBAR_COLLAPSED_KEY = "cc-app-nav-collapsed";

function readCollapsed() {
  try {
    return window.localStorage.getItem(SIDEBAR_COLLAPSED_KEY) === "1";
  } catch {
    return false;
  }
}

function isTyping(target) {
  if (!target || typeof target.closest !== "function") return false;
  if (/^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName)) return true;
  return target.isContentEditable === true
    || !!target.closest('[contenteditable=""], [contenteditable="true"], [contenteditable="plaintext-only"]');
}

// The rail only exists from the lg breakpoint up; below it the drawer is used.
function isDesktop() {
  try {
    return typeof window.matchMedia !== "function" || window.matchMedia("(min-width: 1024px)").matches;
  } catch {
    return true;
  }
}

export default function useSidebarCollapsed() {
  const [collapsed, setCollapsed] = useState(readCollapsed);

  const toggle = useCallback(() => {
    setCollapsed((value) => {
      const next = !value;
      try { window.localStorage.setItem(SIDEBAR_COLLAPSED_KEY, next ? "1" : "0"); } catch { /* ignore */ }
      return next;
    });
  }, []);

  // Ctrl/Cmd + B, except while the learner is typing.
  useEffect(() => {
    function onKey(event) {
      if (!(event.ctrlKey || event.metaKey) || event.altKey || event.shiftKey) return;
      if (String(event.key).toLowerCase() !== "b") return;
      if (isTyping(event.target) || !isDesktop()) return;
      event.preventDefault();
      toggle();
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [toggle]);

  return [collapsed, toggle];
}
