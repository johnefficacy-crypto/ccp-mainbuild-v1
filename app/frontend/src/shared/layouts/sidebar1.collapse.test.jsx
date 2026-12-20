/**
 * SIDEBAR-1 — the learner's desktop sidebar collapses to an icon rail, the
 * choice is remembered per browser, and the mobile drawer is never affected.
 */
import React from "react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { act, fireEvent, render, renderHook, screen, within } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import useSidebarCollapsed, { SIDEBAR_COLLAPSED_KEY } from "./useSidebarCollapsed";

jest.mock("../config/env", () => ({
  __esModule: true,
  BACKEND_URL: "http://backend.test",
  API_TIMEOUT_MS: 15000,
  ENABLE_DEMO_DATA: false,
  TURNSTILE_SITE_KEY: "",
  CAPTCHA_REQUIRED_FOR_ANON: false,
  PAYMENTS_ENABLED: false,
  SUBSCRIPTIONS_ENABLED: true,
  LEGAL_NAME: "",
  LEGAL_EMAIL: "",
  LEGAL_CITY: "",
}));
jest.mock("../../lib/api", () => ({
  api: { get: jest.fn(), post: jest.fn() },
  getApiErrorMessage: (e) => (e && e.message) || "error",
}));
const mockAuth = { user: { id: "u1", name: "Asha", role: "admin" }, isAuthed: true, logout: jest.fn() };
jest.mock("../../lib/authContext", () => ({ useAuth: () => mockAuth }));
jest.mock("../billing/SidebarPlanCard", () => () => <div data-testid="plan-card">plan card</div>);
jest.mock("../billing/UpgradePrompt", () => ({ UpgradePromptHost: () => null }));

const { api } = require("../../lib/api");
const DashShell = require("../../pages/DashShell").default;

function renderShell(path = "/app/today") {
  return render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter initialEntries={[path]}>
        <Routes><Route path="/app/*" element={<DashShell />} /></Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}
const desktop = () => document.querySelector(".cc-sidebar-shell");
const toggle = () => screen.getByTestId("sidebar-collapse-toggle");
const press = (init, target = document.body) =>
  act(() => { fireEvent.keyDown(target, { key: "b", bubbles: true, ...init }); });

beforeEach(() => {
  window.localStorage.clear();
  api.get.mockImplementation(() => Promise.resolve({}));
  window.matchMedia = jest.fn().mockReturnValue({ matches: true, addEventListener() {}, removeEventListener() {} });
});
afterEach(() => jest.restoreAllMocks());

test("the toggle collapses and expands, and aria-expanded follows", () => {
  renderShell();
  expect(toggle()).toHaveAttribute("aria-expanded", "true");
  expect(toggle()).toHaveAttribute("aria-label", "Collapse sidebar");
  expect(desktop().querySelector("aside").className).toContain("w-72");

  fireEvent.click(toggle());
  expect(toggle()).toHaveAttribute("aria-expanded", "false");
  expect(toggle()).toHaveAttribute("aria-label", "Expand sidebar");
  expect(desktop().querySelector("aside").className).toContain("w-20");
  expect(window.localStorage.getItem(SIDEBAR_COLLAPSED_KEY)).toBe("1");

  fireEvent.click(toggle());
  expect(toggle()).toHaveAttribute("aria-expanded", "true");
  expect(window.localStorage.getItem(SIDEBAR_COLLAPSED_KEY)).toBe("0");
});

test("the toggle is a real button ahead of the nav, and keeps focus across a toggle", () => {
  renderShell();
  const button = toggle();
  expect(button.tagName).toBe("BUTTON");
  expect(button.compareDocumentPosition(screen.getByTestId("sidebar-today")) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  button.focus();
  fireEvent.click(button);
  expect(document.activeElement).toBe(toggle());
});

test("the choice persists across remounts", () => {
  const first = renderShell();
  fireEvent.click(toggle());
  first.unmount();
  renderShell();
  expect(toggle()).toHaveAttribute("aria-expanded", "false");
  expect(desktop().querySelector("aside").className).toContain("w-20");
});

test("when localStorage throws it defaults to expanded and still toggles", () => {
  jest.spyOn(Storage.prototype, "getItem").mockImplementation(() => { throw new Error("denied"); });
  jest.spyOn(Storage.prototype, "setItem").mockImplementation(() => { throw new Error("denied"); });
  renderShell();
  expect(toggle()).toHaveAttribute("aria-expanded", "true");
  fireEvent.click(toggle());
  expect(toggle()).toHaveAttribute("aria-expanded", "false");
});

test("Ctrl+B and Cmd+B toggle; other chords do not", () => {
  const { result } = renderHook(() => useSidebarCollapsed());
  expect(result.current[0]).toBe(false);
  press({ ctrlKey: true });
  expect(result.current[0]).toBe(true);
  press({ metaKey: true, key: "B" });
  expect(result.current[0]).toBe(false);
  press({});
  press({ ctrlKey: true, shiftKey: true });
  press({ ctrlKey: true, key: "k" });
  expect(result.current[0]).toBe(false);
});

test("the shortcut does nothing while typing", () => {
  const { result } = renderHook(() => useSidebarCollapsed());
  const box = document.createElement("div");
  box.innerHTML = '<input id="i" /><textarea id="t"></textarea><div id="c" contenteditable="true"><span id="s">x</span></div>';
  document.body.appendChild(box);
  ["i", "t", "c", "s"].forEach((id) => press({ ctrlKey: true }, document.getElementById(id)));
  expect(result.current[0]).toBe(false);
  box.remove();
});

test("the shortcut is ignored below the desktop breakpoint", () => {
  window.matchMedia = jest.fn().mockReturnValue({ matches: false });
  const { result } = renderHook(() => useSidebarCollapsed());
  press({ ctrlKey: true });
  expect(result.current[0]).toBe(false);
});

describe("collapsed rail", () => {
  beforeEach(() => window.localStorage.setItem(SIDEBAR_COLLAPSED_KEY, "1"));

  test("nav items show a visible tooltip with the label on focus and on hover", () => {
    renderShell();
    const rail = within(desktop());
    const item = rail.getByTestId("sidebar-eligibility");
    expect(item).toHaveAccessibleName("Eligibility");
    expect(item.textContent).toBe("");
    expect(screen.queryByRole("tooltip")).toBeNull();

    fireEvent.focus(item);
    let tip = screen.getByRole("tooltip");
    expect(tip).toHaveTextContent("Eligibility");
    expect(item).toHaveAttribute("aria-describedby", tip.id);
    fireEvent.blur(item);
    expect(screen.queryByRole("tooltip")).toBeNull();

    const other = rail.getByTestId("sidebar-flashcards");
    fireEvent.mouseEnter(other);
    tip = screen.getByRole("tooltip");
    expect(tip).toHaveTextContent("Flashcards");
    expect(other).toHaveAttribute("aria-describedby", tip.id);
    fireEvent.keyDown(document, { key: "Escape" });
    expect(screen.queryByRole("tooltip")).toBeNull();
    fireEvent.mouseEnter(other);
    fireEvent.mouseLeave(other);
    expect(screen.queryByRole("tooltip")).toBeNull();
  });

  test("the active item stays highlighted, headings are hidden, brand is icon only", () => {
    renderShell("/app/flashcards");
    const rail = within(desktop());
    expect(rail.getByTestId("sidebar-flashcards").className).toContain("active");
    expect(rail.getByTestId("sidebar-flashcards")).toHaveAttribute("aria-current", "page");
    expect(rail.getByTestId("sidebar-today").className).not.toContain("active");
    expect(rail.queryByTestId("sidebar-section-learning")).toBeNull();
    expect(rail.queryByText("Learning")).toBeNull();
    expect(rail.queryByText("Career Copilot")).toBeNull();
    expect(rail.getByText("cc")).toBeInTheDocument();
  });

  test("plan card, legal row and admin link are hidden, and the rail button brings them back", () => {
    renderShell();
    const rail = within(desktop());
    expect(rail.queryByTestId("plan-card")).toBeNull();
    expect(rail.queryByTestId("sidebar-legal-row")).toBeNull();
    expect(rail.queryByTestId("sidebar-admin")).toBeNull();

    const more = rail.getByTestId("sidebar-rail-more");
    expect(more.tagName).toBe("BUTTON");
    expect(more).toHaveAccessibleName("Expand sidebar to show plan and links");
    fireEvent.click(more);

    expect(rail.getByTestId("plan-card")).toBeInTheDocument();
    expect(rail.getByTestId("sidebar-legal-row")).toBeInTheDocument();
    expect(rail.getByTestId("sidebar-admin")).toBeInTheDocument();
    expect(rail.queryByTestId("sidebar-rail-more")).toBeNull();
    expect(toggle()).toHaveAttribute("aria-expanded", "true");
  });

  test("the mobile drawer is always expanded", () => {
    renderShell();
    fireEvent.click(screen.getByTestId("mobile-menu-toggle"));
    const asides = document.querySelectorAll("aside");
    expect(asides).toHaveLength(2);
    const drawer = [...asides].find((a) => !a.closest(".cc-sidebar-shell"));
    expect(drawer.className).toContain("w-72");
    expect(within(drawer).getByText("Career Copilot")).toBeInTheDocument();
    expect(within(drawer).getByText("Eligibility")).toBeInTheDocument();
    expect(within(drawer).getByTestId("sidebar-section-learning")).toBeInTheDocument();
    expect(within(drawer).getByTestId("sidebar-legal-row")).toBeInTheDocument();
    expect(within(drawer).queryByTestId("sidebar-collapse-toggle")).toBeNull();
    expect(within(drawer).queryByTestId("sidebar-rail-more")).toBeNull();
    expect(screen.getAllByTestId("sidebar-collapse-toggle")).toHaveLength(1);
  });

  test("collapsed sidebar snapshot", () => {
    renderShell("/app/today");
    expect(desktop().outerHTML).toMatchSnapshot();
  });
});

test("AppSidebar without a toggle handler renders no toggle and no wrapper", () => {
  const AppSidebar = require("./AppSidebar").default;
  const { container } = render(
    <MemoryRouter><AppSidebar brandTitle="Career Copilot" brandSubtitle="Aspirant OS" sections={[]} collapsed /></MemoryRouter>,
  );
  expect(container.firstChild.tagName).toBe("ASIDE");
  expect(screen.queryByTestId("sidebar-collapse-toggle")).toBeNull();
  expect(screen.queryByTestId("sidebar-rail-more")).toBeNull();
});
