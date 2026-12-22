import React from "react";
import { render, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";

// PR3 reorg: Today is scoped to "what to act on today" and no longer
// loads /api/study/mission-control. The page now fans out to at most
// three backend GETs on first mount:
//   /api/recruitments
//   /api/applications/me
//   /api/profile/completion
// Everything mission-control-derived (study tasks, metrics row, truth
// panel, plan reasoning, intelligence layers, study policy) moved out
// of Today; Study Home will fetch its own subset in a later PR.

const mockGet = jest.fn();

jest.mock("../lib/api", () => ({
  __esModule: true,
  api: {
    get: (...args) => mockGet(...args),
    post: jest.fn(),
  },
}));

jest.mock("../lib/authContext", () => ({
  useAuth: () => ({ user: { name: "Tester" } }),
}));

jest.mock("../lib/hooks/useApiAction", () => ({
  __esModule: true,
  default: () => ({ run: jest.fn() }),
}));

// PR5: TodayProfileBanner uses react-query via useProfileCompletion.
// The Today.network test doesn't mount a QueryClientProvider (it only
// cares about the page's own fetch fan-out), so we stub the hook so
// it doesn't crash and doesn't add a phantom GET to the assertion.
jest.mock("../features/profile/hooks/useProfileCompletion", () => ({
  __esModule: true,
  default: () => ({ pct: 90, status: "green", loading: false, error: null }),
}));

// CTA-1: Today now reads SUBSCRIPTIONS_ENABLED for the Pro-ending banner,
// which pulls in env.js; CI runs this suite without REACT_APP_BACKEND_URL,
// so stub the config. Flag off keeps the banner (and its plan GETs) out of
// the fan-out this test asserts.
jest.mock("../shared/config/env", () => ({
  __esModule: true,
  BACKEND_URL: "http://backend.test",
  API_TIMEOUT_MS: 15000,
  ENABLE_DEMO_DATA: false,
  TURNSTILE_SITE_KEY: "",
  CAPTCHA_REQUIRED_FOR_ANON: false,
  PAYMENTS_ENABLED: false,
  SUBSCRIPTIONS_ENABLED: false,
  LEGAL_NAME: "",
  LEGAL_EMAIL: "",
  LEGAL_CITY: "",
}));

import Today from "./Today";

beforeEach(() => {
  mockGet.mockReset();
  mockGet.mockImplementation((path) => {
    if (path === "/api/recruitments") return Promise.resolve({ items: [], counts: {} });
    if (path === "/api/applications/me") return Promise.resolve({ items: [] });
    if (path === "/api/profile/completion") return Promise.resolve({ pct: 0 });
    if (path === "/api/study/on-track") return Promise.resolve({ status: "not_enough_data", next_step: "" });
    return Promise.reject(new Error(`unexpected GET ${path}`));
  });
});

const ALLOWED = new Set([
  "/api/recruitments",
  "/api/applications/me",
  "/api/profile/completion",
  // CUT-1: the compact "on track?" chip — one read-only verdict, linking to
  // /app/study/progress. Not mission-control, not a study plan read.
  "/api/study/on-track",
]);

const FORBIDDEN = new Set([
  "/api/study/mission-control",
  "/api/study/plan",
  "/api/study/focus/summary",
  "/api/study/weekly-review",
  "/api/recommendations/me",
  "/api/persona/questions/next",
  "/api/exams/eligibility-summary",
]);

test("Today first mount fetches only the allowed dashboard endpoints", async () => {
  render(
    <MemoryRouter>
      <Today />
    </MemoryRouter>,
  );
  await waitFor(() => expect(mockGet).toHaveBeenCalledWith("/api/recruitments"));
  await waitFor(() => expect(mockGet).toHaveBeenCalledWith("/api/applications/me"));
  await waitFor(() => expect(mockGet).toHaveBeenCalledWith("/api/profile/completion"));

  const paths = mockGet.mock.calls.map(([p]) => p);
  const unique = new Set(paths);
  for (const p of unique) {
    expect(ALLOWED.has(p)).toBe(true);
    expect(FORBIDDEN.has(p)).toBe(false);
  }
  expect(unique.size).toBeLessThanOrEqual(4);
});

test("Today does not call mission-control or deprecated dashboard endpoints", async () => {
  render(
    <MemoryRouter>
      <Today />
    </MemoryRouter>,
  );
  await waitFor(() => expect(mockGet).toHaveBeenCalledWith("/api/profile/completion"));
  const paths = mockGet.mock.calls.map(([p]) => p);
  for (const banned of FORBIDDEN) {
    expect(paths).not.toContain(banned);
  }
});
