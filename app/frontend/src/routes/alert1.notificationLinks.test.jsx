/**
 * ALERT-1 — every notification destination is a real route. Mounts the real
 * appRouteElements (plus App.js's catch-all) so a link that matches no route
 * shows the NotFound marker instead of passing silently.
 */
import React, { Suspense } from "react";
import { MemoryRouter, Routes, Route, useParams } from "react-router-dom";
import { render, screen } from "@testing-library/react";
import { routeForNotification } from "../pages/Notifications";

jest.mock("../shared/config/env", () => ({
  __esModule: true,
  BACKEND_URL: "http://backend.test",
  API_TIMEOUT_MS: 15000,
  SUBSCRIPTIONS_ENABLED: false,
  PAYMENTS_ENABLED: false,
}));
jest.mock("../lib/api", () => ({
  api: { get: jest.fn(), post: jest.fn() },
  getApiErrorMessage: (e) => (e && e.message) || "error",
}));
jest.mock("../lib/ProtectedRoute", () => ({ ProtectedRoute: ({ children }) => children }));
jest.mock("../pages/DashShell", () => {
  const { Outlet } = require("react-router-dom");
  return function DashShellStub() {
    return <Outlet />;
  };
});
jest.mock("../pages/eligibility/EligibilityShell", () => {
  const { Outlet } = require("react-router-dom");
  return function EligibilityShellStub() {
    return <Outlet />;
  };
});
jest.mock("../pages/study/StudyShell", () => {
  const { Outlet } = require("react-router-dom");
  return function StudyShellStub() {
    return <Outlet />;
  };
});
jest.mock("../pages/eligibility/EligibleRecruitmentsPage", () => {
  const { useParams: useP } = require("react-router-dom");
  return function RecruitmentsStub() {
    return <div data-testid="page">recruitments:{useP().id || ""}</div>;
  };
});
jest.mock("../pages/NotificationViewer", () => {
  const { useParams: useP } = require("react-router-dom");
  return function ViewerStub() {
    const p = useP();
    return <div data-testid="page">viewer:{p.slug}:{p.documentId}</div>;
  };
});
jest.mock("../pages/eligibility/EligibleExamsPage", () => () => <div data-testid="page">eligible-exams</div>);
jest.mock("../pages/eligibility/EligibilityTrackerPage", () => () => <div data-testid="page">tracker</div>);
jest.mock("../pages/Today", () => () => <div data-testid="page">today</div>);
jest.mock("../pages/Profile", () => () => <div data-testid="page">profile</div>);
jest.mock("../pages/StudyPlan", () => () => <div data-testid="page">study-plan</div>);
jest.mock("../pages/study/WeeklyReview", () => () => <div data-testid="page">weekly-review</div>);

function NotFoundMarker() {
  const params = useParams();
  return <div data-testid="not-found">not found {params["*"]}</div>;
}

async function landOn(path) {
  const { appRouteElements } = require("./appRoutes");
  render(
    <MemoryRouter initialEntries={[path]}>
      <Suspense fallback={<div>loading</div>}>
        <Routes>
          {appRouteElements}
          <Route path="*" element={<NotFoundMarker />} />
        </Routes>
      </Suspense>
    </MemoryRouter>,
  );
  const page = await screen.findByTestId("page");
  expect(screen.queryByTestId("not-found")).toBeNull();
  return page.textContent;
}

const LINK = "/app/eligibility/recruitments/rec-uuid-1";

describe("routeForNotification lands on a real route", () => {
  test.each([
    ["new_match", LINK, "recruitments:rec-uuid-1"],
    ["new_match", null, "recruitments:"],
    ["apply_deadline_urgent", LINK, "recruitments:rec-uuid-1"],
    ["apply_deadline_urgent", null, "eligible-exams"],
    ["monitor_result", LINK, "recruitments:rec-uuid-1"],
    ["monitor_result", null, "tracker"],
    ["some_future_type", LINK, "recruitments:rec-uuid-1"],
    ["some_future_type", null, "today"],
    ["complete_profile", null, "profile"],
    ["continue_application", LINK, "tracker"],
    ["prepare_after_submission", null, "study-plan"],
  ])("%s (link=%s) → %s", async (type, link, expected) => {
    const to = routeForNotification({ type, recruitment_link: link });
    expect(await landOn(to)).toBe(expected);
  });

  test("new_match prefers the recruitment link and falls back to the recruitments list", () => {
    expect(routeForNotification({ alert_type: "new_match", recruitment_link: LINK })).toBe(LINK);
    expect(routeForNotification({ type: "new_match" })).toBe("/app/eligibility/recruitments");
  });
});

describe("old /app/exams links", () => {
  test("/app/exams/<slug> redirects to the recruitment detail", async () => {
    expect(await landOn("/app/exams/ssc-cgl-2026")).toBe("recruitments:ssc-cgl-2026");
  });

  test("/app/exams/<slug>/notification/<doc> still renders the notification viewer", async () => {
    expect(await landOn("/app/exams/ssc-cgl/notification/doc-9")).toBe("viewer:ssc-cgl:doc-9");
  });
});

describe("recruitment detail with an unknown id", () => {
  test("shows the not-listed state instead of crashing", async () => {
    const { api } = require("../lib/api");
    // The page logs the expected 404 outside production; keep the output clean.
    const errSpy = jest.spyOn(console, "error").mockImplementation(() => {});
    api.get.mockImplementation((url) => {
      if (url.startsWith("/api/recruitments?")) return Promise.resolve({ items: [], counts: {} });
      return Promise.reject(Object.assign(new Error("Not found"), { status: 404 }));
    });
    const Page = jest.requireActual("../pages/eligibility/EligibleRecruitmentsPage").default;
    render(
      <MemoryRouter initialEntries={["/app/eligibility/recruitments/no-such-id"]}>
        <Routes>
          <Route path="/app/eligibility/recruitments/:id" element={<Page />} />
        </Routes>
      </MemoryRouter>,
    );
    const msgs = await screen.findAllByText("Recruitment not found, or it's no longer published.");
    expect(msgs.length).toBeGreaterThan(0);
    expect(api.get).toHaveBeenCalledWith("/api/recruitments/no-such-id");
    errSpy.mockRestore();
  });
});
