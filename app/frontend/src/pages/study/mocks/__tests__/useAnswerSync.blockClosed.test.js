/**
 * useAnswerSync — MOCK-FIX-3: a 409 block_closed save ends in the terminal
 * CLOSED state (never FAILED), resolves flushes and notifies the shell.
 */
import { act, renderHook } from "@testing-library/react";
import useAnswerSync, { SYNC, isBlockClosedError } from "../useAnswerSync";

const closed = () =>
  Object.assign(new Error("closed"), { status: 409, detail: { code: "block_closed", current_block_index: 2 } });

beforeEach(() => jest.useFakeTimers());
afterEach(() => jest.useRealTimers());

test("isBlockClosedError matches only the coded 409", () => {
  expect(isBlockClosedError(closed())).toBe(true);
  expect(isBlockClosedError({ status: 409, detail: "stale" })).toBe(false);
  expect(isBlockClosedError({ status: 422, detail: { code: "block_closed" } })).toBe(false);
});

test("a block_closed save is CLOSED, not failed, and calls onBlockClosed", async () => {
  const onBlockClosed = jest.fn();
  const postAnswer = jest.fn(() => Promise.reject(closed()));
  const { result } = renderHook(() => useAnswerSync({ postAnswer, onBlockClosed, debounceMs: 10 }));
  act(() => result.current.queueSave("q1", { question_id: "q1", selected_option_id: "a" }));
  let out;
  await act(async () => {
    out = await result.current.flushAll();
  });
  expect(result.current.syncStates.q1.state).toBe(SYNC.CLOSED);
  expect(out.failedIds).toEqual([]);
  expect(result.current.failedCount).toBe(0);
  expect(result.current.pendingCount).toBe(0);
  expect(onBlockClosed).toHaveBeenCalledWith({ code: "block_closed", current_block_index: 2 });
  expect(postAnswer).toHaveBeenCalledTimes(1);               // never retried
});
