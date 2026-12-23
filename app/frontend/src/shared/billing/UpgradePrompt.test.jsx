/**
 * PLAN-GATE-1 — any 402 `plan_limit` from the api client opens the upgrade
 * prompt: what ran out, when it resets, and a link to Pro.
 */
import React from "react";
import { MemoryRouter } from "react-router-dom";
import { act, fireEvent, render, screen } from "@testing-library/react";

jest.mock("../config/env", () => ({
  __esModule: true,
  BACKEND_URL: "http://backend.test",
  API_TIMEOUT_MS: 15000,
  SUBSCRIPTIONS_ENABLED: true,
}));
jest.mock("../../lib/supabase", () => ({
  supabase: { auth: { getSession: async () => ({ data: { session: { access_token: "t" } } }) } },
}));

const { api } = require("../../lib/api");
const { formatResetsAt, planLimitCopy } = require("../../lib/planLimit");
const { default: UpgradePrompt, UpgradePromptHost } = require("./UpgradePrompt");

function respond(status, body) {
  global.fetch = jest.fn(async () => ({
    ok: status >= 200 && status < 300,
    status,
    headers: { get: () => "application/json" },
    json: async () => body,
    text: async () => JSON.stringify(body),
  }));
}

const tomorrow = () => new Date(Date.now() + 5 * 3600 * 1000).toISOString();
const limit = (over = {}) => ({
  detail: { code: "plan_limit", feature: "practice_q", limit: 25, used: 25, resets_at: tomorrow(), upgrade: true, ...over },
});

function host() {
  return render(<MemoryRouter><UpgradePromptHost /></MemoryRouter>);
}

test("a 402 from any action shows the prompt with what ran out, the reset time and the way to Pro", async () => {
  respond(402, limit());
  host();
  expect(screen.queryByTestId("upgrade-prompt")).toBeNull();
  let error;
  await act(async () => {
    error = await api.post("/api/study/mocks/attempts/a/questions/q/check").catch((e) => e);
  });
  expect(error.status).toBe(402);
  expect(error.message).toBe("You've used today's practice questions.");
  const dialog = screen.getByRole("dialog");
  expect(dialog.textContent).toContain("You've used today's practice questions");
  expect(dialog.textContent).toContain("25 practice questions a day");
  expect(screen.getByTestId("upgrade-prompt-resets").textContent).toBe("Resets at midnight (IST).");
  expect(screen.getByTestId("upgrade-prompt-cta").getAttribute("href")).toBe("/app/pricing");
  // CTA-1: no prices could be read here (every request answers 402), so the
  // button names the plans page rather than a price.
  expect(screen.getByTestId("upgrade-prompt-cta").textContent).toBe("See Pro plans");
  fireEvent.click(screen.getByTestId("upgrade-prompt-close"));
  expect(screen.queryByTestId("upgrade-prompt")).toBeNull();
});

test("a monthly limit names the day it resets; a Pro-only feature has no reset line", async () => {
  respond(402, limit({ feature: "mock_full", limit: 2, used: 2, resets_at: new Date(Date.now() + 12 * 86400000).toISOString() }));
  host();
  await act(async () => { await api.post("/api/study/mocks/generated/start", {}).catch(() => {}); });
  expect(screen.getByTestId("upgrade-prompt-resets").textContent).toMatch(/^Resets on \d{1,2} \w+\.$/);

  respond(402, limit({ feature: "mock_adaptive", limit: 0, used: 0, resets_at: null }));
  await act(async () => { await api.post("/api/study/mocks/generated/start", {}).catch(() => {}); });
  expect(screen.getByRole("dialog").textContent).toContain("The adaptive mock is part of Pro");
  expect(screen.queryByTestId("upgrade-prompt-resets")).toBeNull();
});

test("a refused read does not open a dialog on page load, and other errors never do", async () => {
  host();
  respond(402, limit({ feature: "analysis_history", limit: 0, resets_at: null }));
  await act(async () => { await api.get("/api/study/mocks/attempts/a/correction-tasks").catch(() => {}); });
  expect(screen.queryByTestId("upgrade-prompt")).toBeNull();

  respond(402, { detail: { code: "free_limit_reached", message: "other" } });
  await act(async () => { await api.post("/api/notes", {}).catch(() => {}); });
  respond(409, { detail: { code: "plan_limit" } });
  await act(async () => { await api.post("/api/x", {}).catch(() => {}); });
  expect(screen.queryByTestId("upgrade-prompt")).toBeNull();
});

test("a caller can answer the 402 itself with skipUpgradePrompt, and the flag never reaches fetch", async () => {
  respond(402, limit({ feature: "tracked_exams", limit: 1, used: 1, resets_at: null, can_replace: true }));
  host();
  let error;
  await act(async () => {
    error = await api.put("/api/study/target-exam", {}, { skipUpgradePrompt: true }).catch((e) => e);
  });
  expect(error.detail.can_replace).toBe(true);
  expect(screen.queryByTestId("upgrade-prompt")).toBeNull();
  expect(global.fetch.mock.calls[0][1]).not.toHaveProperty("skipUpgradePrompt");
});

test("the inline card carries the same message and link", () => {
  render(<MemoryRouter><UpgradePrompt inline detail={{ feature: "analysis_history" }} /></MemoryRouter>);
  const card = screen.getByTestId("upgrade-prompt-inline");
  expect(card.textContent).toContain("Deep analysis of older mocks is part of Pro");
  expect(screen.getByTestId("upgrade-prompt-cta").getAttribute("href")).toBe("/app/pricing");
  expect(screen.queryByRole("dialog")).toBeNull();
});

test("every limit the backend can send has its own copy", () => {
  ["practice_q", "mock_full", "mock_short", "ai_msg", "mock_adaptive", "analysis_history", "tracked_exams", "plan_manual_override"].forEach((feature) => {
    const { title, body } = planLimitCopy({ feature, limit: 2 });
    expect(title).not.toBe("This is part of Pro");
    expect(body.length).toBeGreaterThan(10);
  });
  expect(planLimitCopy({ feature: "ai_msg", limit: 50 }).body).toBe("Pro includes 50 AI messages a day.");
  expect(formatResetsAt(null)).toBe("");
  expect(formatResetsAt("not a date")).toBe("");
});
