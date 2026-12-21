import { useEffect } from "react";

const FOCUSABLE =
  'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

/**
 * Focus rules shared by the picker and the card sheet (PLAN-PICK-1).
 *
 * Tab stays inside the dialog, and closing puts focus back on whatever opened
 * it — captured at mount, so the caller does not have to thread a ref through.
 * Escape is left to the dialog: the picker's Escape and the sheet's Escape do
 * the same thing, but each owns its own key handler.
 */
export default function useDialogFocus(containerRef) {
  useEffect(() => {
    const opener = typeof document !== "undefined" ? document.activeElement : null;
    const node = containerRef.current;

    function onKeyDown(event) {
      if (event.key !== "Tab" || !node) return;
      const items = [...node.querySelectorAll(FOCUSABLE)];
      if (items.length === 0) return;
      const first = items[0];
      const last = items[items.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    }

    node?.addEventListener("keydown", onKeyDown);
    return () => {
      node?.removeEventListener("keydown", onKeyDown);
      if (opener && typeof opener.focus === "function" && document.contains(opener)) {
        opener.focus();
      }
    };
  }, [containerRef]);
}
