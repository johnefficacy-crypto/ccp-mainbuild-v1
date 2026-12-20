import React from "react";
import { Link } from "react-router-dom";
import { ChevronsLeft, ChevronsRight, Ellipsis, LifeBuoy } from "lucide-react";
import NavSection from "./NavSection";
import RailTooltip from "./RailTooltip";
import LegalLinkRow from "../../features/legal/LegalLinkRow";
import HelpLink from "../../features/help/HelpLink";

const RAIL_BUTTON = "h-8 w-8 grid place-items-center rounded-lg border border-border bg-white/70 text-clay-700 hover:bg-[#F1E1CD] hover:text-ink";

export default function AppSidebar({ brandTitle, brandSubtitle, sections, footer, user, onClose, tone = "app", collapsed = false, onToggleCollapse }) {
  const canToggle = typeof onToggleCollapse === "function";
  const aside = (
    <aside
      className={`${collapsed ? "w-20" : "w-72"} shrink-0 flex flex-col border-r border-border bg-[#FBF4E8] transition-[width] duration-200${collapsed && canToggle ? " h-full" : ""}`}
    >
      <Link
        to="/"
        className={`h-16 ${collapsed ? "justify-center px-3" : "px-4"} flex items-center gap-2.5 border-b border-border`}
        title={collapsed ? `${brandTitle} ${brandSubtitle}` : undefined}
      >
        <div
          className={`h-8 w-8 rounded-lg ${tone === "admin" ? "bg-dusk-700" : "bg-ink"} grid shrink-0 place-items-center`}
        >
          <span className="font-heading text-[15px] leading-none text-[#F3EADB]">cc</span>
        </div>
        {!collapsed && (
          <div className="min-w-0">
            <div className="truncate font-heading font-semibold text-[15px] leading-tight">{brandTitle}</div>
            <div className="truncate num-mono text-[9.5px] uppercase tracking-[0.1em] text-clay-700">{brandSubtitle}</div>
          </div>
        )}
      </Link>
      {/* Collapsed, the toggle sits under the brand; this keeps its row clear. */}
      {collapsed && canToggle && <div className="h-12 shrink-0 border-b border-border" aria-hidden="true" />}
      <nav className={`${collapsed ? "p-3" : "p-3"} flex-1 overflow-y-auto`}>
        {sections.map((s) => (
          <NavSection
            key={s.label || s.id}
            label={s.label}
            items={s.items}
            onItemClick={onClose}
            tone={tone}
            collapsed={collapsed}
            collapsible={!!s.collapsible}
            defaultOpen={s.defaultOpen !== false}
            testId={s.testId}
          />
        ))}
        {!collapsed && footer?.adminLink && (user?.role === "admin" || user?.role === "super_admin") && (
          <div className="mt-4">{footer.adminLink}</div>
        )}
      </nav>
      {!collapsed && footer?.bottom && <div className="p-4 border-t border-border">{footer.bottom}</div>}
      {/* SUPPORT-1: Help & support in the footer, not a nav destination. */}
      {!collapsed && tone === "app" && (
        <div className="px-3 pt-3 border-t border-border">
          <HelpLink
            onClick={onClose}
            testId="sidebar-help"
            className="flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm text-clay-700 hover:bg-[#F1E1CD] hover:text-ink"
          >
            <LifeBuoy className="h-4 w-4" strokeWidth={1.8} aria-hidden="true" /> Help &amp; support
          </HelpLink>
        </div>
      )}
      {/* LEGAL-1: Privacy / Terms / Refund / Contact on every learner surface
          (desktop sidebar and the mobile drawer, which share this component). */}
      {!collapsed && tone === "app" && <LegalLinkRow onNavigate={onClose} testId="sidebar-legal-row" />}
      {/* SIDEBAR-1: the plan card, legal links and admin link are hidden in the
          rail; this opens the sidebar so they stay reachable. */}
      {collapsed && canToggle && (
        <div className="p-3 border-t border-border flex flex-col items-center gap-2">
          {tone === "app" && (
            <RailTooltip label="Help & support">
              {(tip) => (
                <span {...tip}>
                  <HelpLink testId="sidebar-help-rail" className={RAIL_BUTTON}>
                    <LifeBuoy className="h-4 w-4" strokeWidth={1.8} aria-hidden="true" />
                    <span className="sr-only">Help &amp; support</span>
                  </HelpLink>
                </span>
              )}
            </RailTooltip>
          )}
          <RailTooltip label="More: plan and links">
            {(tip) => (
              <button
                type="button"
                onClick={onToggleCollapse}
                aria-label="Expand sidebar to show plan and links"
                data-testid="sidebar-rail-more"
                className={RAIL_BUTTON}
                {...tip}
              >
                <Ellipsis className="h-4 w-4" strokeWidth={1.8} aria-hidden="true" />
              </button>
            )}
          </RailTooltip>
        </div>
      )}
    </aside>
  );

  // Without a toggle handler (mobile drawer, other shells) nothing changes.
  if (!canToggle) return aside;

  const label = collapsed ? "Expand sidebar" : "Collapse sidebar";
  const Icon = collapsed ? ChevronsRight : ChevronsLeft;
  // One button for both states, ahead of the sidebar in tab order, so focus
  // stays on it across a toggle.
  return (
    // The rail lists every item, so it is pinned to the window and scrolls
    // inside itself; the expand button in its footer never leaves the screen.
    <div className={`cc-sidebar-shell relative${collapsed ? " sticky top-0 h-screen" : ""}`} data-collapsed={collapsed ? "true" : "false"}>
      <div className={collapsed ? "absolute left-0 top-16 z-10 w-20 h-12 grid place-items-center" : "absolute right-3 top-4 z-10"}>
        <RailTooltip label={`${label} (Ctrl/⌘ B)`}>
          {(tip) => (
            <button
              type="button"
              onClick={onToggleCollapse}
              aria-label={label}
              aria-expanded={!collapsed}
              aria-keyshortcuts="Control+B Meta+B"
              data-testid="sidebar-collapse-toggle"
              className={RAIL_BUTTON}
              {...tip}
            >
              <Icon className="h-4 w-4" strokeWidth={1.8} aria-hidden="true" />
            </button>
          )}
        </RailTooltip>
      </div>
      {aside}
    </div>
  );
}
