/**
 * MONEY-1 — with REACT_APP_PAYMENTS_ENABLED unset, no learner surface offers
 * a way to pay or an upsell. Free paths keep working.
 */
import React, { Suspense } from "react";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import { render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

jest.mock("./env", () => ({
  __esModule: true,
  BACKEND_URL: "http://backend.test",
  API_TIMEOUT_MS: 15000,
  ENABLE_DEMO_DATA: false,
  TURNSTILE_SITE_KEY: "",
  CAPTCHA_REQUIRED_FOR_ANON: false,
  PAYMENTS_ENABLED: false,
}));
jest.mock("../../lib/api", () => ({
  api: { get: jest.fn(), post: jest.fn() },
  getApiErrorMessage: (e) => (e && e.message) || "error",
}));
jest.mock("../../lib/authContext", () => ({
  useAuth: () => ({ user: { name: "Asha", role: "user" }, isAuthed: false, logout: jest.fn() }),
}));
jest.mock("../../services/studyToolsService", () => ({
  notesService: { list: jest.fn(), update: jest.fn(), remove: jest.fn(), create: jest.fn() },
}));
// Route-level stand-ins so the real appRouteElements can mount without the app.
jest.mock("../../lib/ProtectedRoute", () => ({ ProtectedRoute: ({ children }) => children }));
jest.mock("../../pages/DashShell", () => {
  const { Outlet, useLocation: useLoc } = require("react-router-dom");
  return function DashShellStub() {
    return <><div data-testid="probe-path">{useLoc().pathname}</div><Outlet /></>;
  };
});
jest.mock("../../pages/Today", () => () => <div data-testid="today-page">today</div>);
jest.mock("../../pages/Pricing", () => () => <div data-testid="pricing-page">pricing</div>);

const { api } = require("../../lib/api");
const { notesService } = require("../../services/studyToolsService");
const { apiGet, notesAtCap } = require("./money1.testFixtures");

beforeEach(() => {
  api.get.mockImplementation(apiGet);
  api.post.mockReset();
});

function at(path, element, routePath = path) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes><Route path={routePath} element={element} /></Routes>
    </MemoryRouter>,
  );
}

test("/app/pricing redirects to /app/today", async () => {
  const { appRouteElements } = require("../../routes/appRoutes");
  render(
    <MemoryRouter initialEntries={["/app/pricing"]}>
      <Suspense fallback={<div>loading</div>}><Routes>{appRouteElements}</Routes></Suspense>
    </MemoryRouter>,
  );
  expect(await screen.findByTestId("today-page")).toBeTruthy();
  expect(screen.getByTestId("probe-path").textContent).toBe("/app/today");
  expect(screen.queryByTestId("pricing-page")).toBeNull();
});

test("sidebar has no Pricing item and no Upgrade card", async () => {
  const DashShell = jest.requireActual("../../pages/DashShell").default;
  // /app/notifications sits in the "More" section, so it auto-opens.
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter initialEntries={["/app/notifications"]}>
        <Routes><Route path="/app/*" element={<DashShell />} /></Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
  expect(await screen.findByTestId("sidebar-notifications")).toBeTruthy();
  expect(screen.queryByTestId("sidebar-pricing")).toBeNull();
  expect(screen.queryByTestId("sidebar-upgrade")).toBeNull();
  expect(screen.queryByText("See plans")).toBeNull();
  expect(screen.queryByText("Unlock the full study OS")).toBeNull();
});

test("landing has no #pricing section, no Pricing nav link and no price copy", () => {
  const Landing = require("../../landingapp").default;
  const { container } = render(<MemoryRouter><Landing /></MemoryRouter>);
  expect(container.querySelector("#pricing")).toBeNull();
  expect(container.querySelector('a[href="#pricing"]')).toBeNull();
  const text = container.textContent;
  expect(text).not.toMatch(/₹/);
  expect(text).not.toMatch(/Upgrade/);
  expect(text).not.toMatch(/are paid/);
});

test("a paid marketplace item shows its price and a disabled Coming soon", async () => {
  const ResourceDetail = require("../../pages/ResourceDetail").default;
  at("/app/marketplace/c-paid", <ResourceDetail />, "/app/marketplace/:id");
  const btn = await screen.findByTestId("buy-btn");
  expect(btn.textContent).toBe("Coming soon");
  expect(btn.disabled).toBe(true);
  expect(screen.getByText("₹1,500")).toBeTruthy();
  expect(screen.getByTestId("paid-coming-soon-hint").textContent).toBe("Paid courses open soon.");
  expect(document.querySelector('script[src*="razorpay"]')).toBeNull();
  expect(api.post).not.toHaveBeenCalled();
});

test("a free marketplace item still shows Enrol free", async () => {
  const ResourceDetail = require("../../pages/ResourceDetail").default;
  at("/app/marketplace/c-free", <ResourceDetail />, "/app/marketplace/:id");
  const btn = await screen.findByTestId("buy-btn");
  expect(btn.textContent).toBe("Enrol free");
  expect(btn.disabled).toBe(false);
});

test("a paid mentor session shows its price and a disabled Coming soon; a free one books", async () => {
  const MentorsScreen = require("../../features/community/MentorsScreen").default;
  at("/app/mentors", <MentorsScreen />);
  const paid = await screen.findByTestId("book-s-paid");
  expect(paid.textContent).toBe("Coming soon");
  expect(paid.disabled).toBe(true);
  expect(screen.getByTestId("price-s-paid").textContent).toBe("₹299");
  const free = screen.getByTestId("book-s-free");
  expect(free.disabled).toBe(false);
  expect(screen.queryByText(/confirmed before payment/)).toBeNull();
  expect(screen.queryByText(/payment and refund handling/)).toBeNull();
});

test("mentor detail shows the hourly price with a disabled Coming soon", async () => {
  const MentorDetail = require("../../pages/MentorDetail").default;
  at("/app/mentors/m1", <MentorDetail />, "/app/mentors/:id");
  const btn = await screen.findByTestId("mentor-book");
  expect(btn.textContent).toMatch(/Coming soon/);
  expect(btn.disabled).toBe(true);
  expect(screen.getByText("₹999/hr")).toBeTruthy();
  expect(screen.queryByText(/secure checkout/)).toBeNull();
});

test.each([
  ["cap_enforced=false from the API", false],
  ["no cap_enforced from an older API (falls back to the flag)", undefined],
])("Notes never shows the Upgrade to Pro notice — %s", async (_label, capEnforced) => {
  notesService.list.mockResolvedValue(notesAtCap({ capEnforced }));
  const Notes = require("../../pages/Notes").default;
  render(<Notes />);
  await waitFor(() => expect(notesService.list).toHaveBeenCalled());
  expect(await screen.findByText("25 notes.")).toBeTruthy();
  expect(screen.queryByText(/Upgrade to Pro/)).toBeNull();
  expect(screen.getByTestId("notes-new").disabled).toBe(false);
});
