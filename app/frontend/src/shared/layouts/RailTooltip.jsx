import { useEffect, useId, useState } from "react";
import { createPortal } from "react-dom";

/**
 * SIDEBAR-1: a visible label for an icon-only control in the collapsed rail.
 * Shown on hover and on keyboard focus, linked with aria-describedby, and
 * dismissed with Escape. It is positioned against the viewport because the
 * rail scrolls and would clip anything that hangs outside it, and rendered
 * into <body> so page content can never paint over it.
 *
 * Usage: <RailTooltip label="Today">{(tip) => <a {...tip}>…</a>}</RailTooltip>
 */
export default function RailTooltip({ label, children }) {
  const id = useId();
  const [pos, setPos] = useState(null);

  const show = (event) => {
    const rect = event.currentTarget.getBoundingClientRect();
    setPos({ left: rect.right + 8, top: rect.top + rect.height / 2 });
  };
  const hide = () => setPos(null);

  useEffect(() => {
    if (!pos) return undefined;
    const onKey = (event) => { if (event.key === "Escape") hide(); };
    document.addEventListener("keydown", onKey);
    window.addEventListener("scroll", hide, true);
    return () => {
      document.removeEventListener("keydown", onKey);
      window.removeEventListener("scroll", hide, true);
    };
  }, [pos]);

  return (
    <>
      {children({
        "aria-describedby": pos ? id : undefined,
        onMouseEnter: show,
        onMouseLeave: hide,
        onFocus: show,
        onBlur: hide,
      })}
      {pos && createPortal(
        <span
          role="tooltip"
          id={id}
          style={{ position: "fixed", left: pos.left, top: pos.top, transform: "translateY(-50%)" }}
          className="z-50 pointer-events-none whitespace-nowrap rounded-md bg-ink px-2.5 py-1.5 text-xs font-medium text-[#F3EADB] shadow-lg"
        >
          {label}
        </span>,
        document.body,
      )}
    </>
  );
}
