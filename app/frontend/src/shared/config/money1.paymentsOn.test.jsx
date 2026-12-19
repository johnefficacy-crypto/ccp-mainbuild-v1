/**
 * MONEY-1 — with REACT_APP_PAYMENTS_ENABLED=true the marketplace and mentor
 * screens render exactly as on main. The snapshots in
 * __snapshots__/money1.paymentsOn.test.jsx.snap were recorded against main's
 * source (before MONEY-1) and must not change.
 *
 * PLAN-GATE-1 moved Pricing (route, sidebar, landing) from PAYMENTS_ENABLED to
 * SUBSCRIPTIONS_ENABLED, so with payments on and subscriptions off those three
 * surfaces are hidden; planGate1.subscriptionsOn.test.jsx covers them when on.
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
  PAYMENTS_ENABLED: true,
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
jest.mock("../../lib/ProtectedRoute", () => ({ ProtectedRoute: ({ children }) => children }));
jest.mock("../../pages/DashShell", () => {
  const { Outlet } = require("react-router-dom");
  return function DashShellStub() {
    return <Outlet />;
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

test("/app/pricing is not served by PAYMENTS_ENABLED alone", async () => {
  const { appRouteElements } = require("../../routes/appRoutes");
  render(
    <MemoryRouter initialEntries={["/app/pricing"]}>
      <Suspense fallback={<div>loading</div>}><Routes>{appRouteElements}</Routes></Suspense>
    </MemoryRouter>,
  );
  expect(await screen.findByTestId("today-page")).toBeTruthy();
  expect(screen.queryByTestId("pricing-page")).toBeNull();
});

test("sidebar has no Pricing item on PAYMENTS_ENABLED alone", async () => {
  const DashShell = jest.requireActual("../../pages/DashShell").default;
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
});

test("landing shows no pricing on PAYMENTS_ENABLED alone", () => {
  const Landing = require("../../landingapp").default;
  const { container } = render(<MemoryRouter><Landing /></MemoryRouter>);
  expect(container.querySelector("#pricing")).toBeNull();
  expect(container.querySelector('nav a[href="#pricing"]')).toBeNull();
});

test.each(["c-paid", "c-free"])("resource detail %s matches main", async (id) => {
  const ResourceDetail = require("../../pages/ResourceDetail").default;
  const { container } = at(`/app/marketplace/${id}`, <ResourceDetail />, "/app/marketplace/:id");
  await screen.findByTestId("buy-btn");
  expect(container.innerHTML).toMatchSnapshot();
});

test("mentors screen matches main", async () => {
  const MentorsScreen = require("../../features/community/MentorsScreen").default;
  const { container } = at("/app/mentors", <MentorsScreen />);
  expect((await screen.findByTestId("book-s-paid")).textContent).toBe("Book · ₹299");
  expect(container.innerHTML).toMatchSnapshot();
});

test("mentor detail matches main", async () => {
  const MentorDetail = require("../../pages/MentorDetail").default;
  const { container } = at("/app/mentors/m1", <MentorDetail />, "/app/mentors/:id");
  await screen.findByTestId("mentor-book");
  expect(container.innerHTML).toMatchSnapshot();
});

test("Notes at the cap shows the Upgrade to Pro notice as on main", async () => {
  notesService.list.mockResolvedValue(notesAtCap({ capEnforced: true }));
  const Notes = require("../../pages/Notes").default;
  const { container } = render(<Notes />);
  await waitFor(() => expect(notesService.list).toHaveBeenCalled());
  expect(await screen.findByText(/Upgrade to Pro for unlimited notes/)).toBeTruthy();
  expect(screen.getByTestId("notes-new").disabled).toBe(true);
  expect(container.innerHTML).toMatchSnapshot();
});
