/**
 * AI-1 — the AI page carries a standing accuracy notice under the input, and
 * marks a reply the server could not get from the model as "limited mode".
 */
import React from "react";
import { render, screen, waitFor, fireEvent, within } from "@testing-library/react";
import { api } from "../../lib/api";
import AIChat, { toTurns } from "../AIChat";

jest.mock("../../lib/api", () => ({ api: { get: jest.fn(), post: jest.fn() } }));
jest.mock("../../shared/billing/useSubscription", () => () => ({ data: null, refresh: jest.fn(), isPro: false }));

const NOTICE = "AI answers can be wrong — check the official notification before you act.";
const row = (role, content, model = null) => ({ id: `${role}-${content}`, role, content, model });

let history;
beforeEach(() => {
  history = [];
  window.HTMLElement.prototype.scrollIntoView = jest.fn();
  api.get.mockReset();
  api.post.mockReset();
  api.get.mockImplementation((path) => Promise.resolve(path === "/api/ai/history" ? { items: history } : { prompts: [] }));
});

async function ask(text) {
  await waitFor(() => expect(screen.getByText("Ask anything about your prep.")).toBeInTheDocument());
  await waitFor(() => expect(api.get).toHaveBeenCalledWith("/api/ai/history"));
  await Promise.resolve();
  fireEvent.change(screen.getByTestId("ai-input"), { target: { value: text } });
  fireEvent.submit(screen.getByTestId("ai-form"));
  await waitFor(() => expect(screen.queryByText("thinking…")).not.toBeInTheDocument());
}

test("the notice renders under the input", async () => {
  render(<AIChat />);
  await waitFor(() => expect(api.get).toHaveBeenCalledWith("/api/ai/history"));
  const notice = screen.getByTestId("ai-notice");
  expect(notice).toHaveTextContent(NOTICE);
  const form = screen.getByTestId("ai-form");
  expect(form.compareDocumentPosition(notice) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
});

test("a model reply shows its text and no limited-mode tag", async () => {
  api.post.mockResolvedValue({ conversation_id: "c1", reply: row("assistant", "Do Quant first.", "claude-haiku-5-5"), user_message: row("user", "Plan?") });
  render(<AIChat />);
  await ask("Plan?");
  expect(api.post).toHaveBeenCalledWith("/api/ai/chat", { message: "Plan?", prompt_id: undefined });
  expect(screen.getByTestId("ai-reply")).toHaveTextContent("Do Quant first.");
  expect(screen.queryByTestId("ai-limited-tag")).not.toBeInTheDocument();
});

test("a scripted fallback reply shows the limited-mode tag", async () => {
  api.post.mockResolvedValue({ conversation_id: "c1", reply: row("assistant", "Got it.", "scripted-v1"), user_message: row("user", "Plan?") });
  render(<AIChat />);
  await ask("Plan?");
  const reply = screen.getByTestId("ai-reply");
  expect(reply).toHaveTextContent("Got it.");
  expect(within(reply).getByTestId("ai-limited-tag")).toHaveTextContent(/limited mode/i);
});

test("in history the tag shows only on fallback replies", async () => {
  history = [row("user", "Q1"), row("assistant", "A1", "claude-haiku-5-5"), row("user", "Q2"), row("assistant", "A2", "scripted-v1")];
  render(<AIChat />);
  const replies = await screen.findAllByTestId("ai-reply");
  expect(replies).toHaveLength(2);
  expect(within(replies[0]).queryByTestId("ai-limited-tag")).not.toBeInTheDocument();
  expect(within(replies[1]).getByTestId("ai-limited-tag")).toBeInTheDocument();
  expect(screen.getAllByTestId("ai-limited-tag")).toHaveLength(1);
  expect(screen.queryByText("thinking…")).not.toBeInTheDocument();
});

test("history rows pair into question-and-answer turns", () => {
  expect(toTurns([row("user", "Q1"), row("assistant", "A1", "m"), row("user", "Q2")])).toEqual([
    { message: "Q1", reply: "A1", limited: false },
    { message: "Q2", reply: "" },
  ]);
  expect(toTurns(null)).toEqual([]);
});
