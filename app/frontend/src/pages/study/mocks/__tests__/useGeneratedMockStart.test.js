import { act, renderHook } from "@testing-library/react";

import { api } from "../../../../lib/api";
import useGeneratedMockStart, {
  ACTIVE_ATTEMPT_MESSAGE,
  classifyStartError,
} from "../useGeneratedMockStart";

jest.mock("../../../../lib/api", () => ({ __esModule: true, api: { post: jest.fn() } }));

beforeEach(() => api.post.mockReset());

test("posts the start body and returns the attempt", async () => {
  api.post.mockResolvedValue({ attempt_id: "att-9" });
  const { result } = renderHook(() => useGeneratedMockStart());
  let out;
  await act(async () => {
    out = await result.current.start({ exam_id: "e", exam_phase_id: "p", mode: "full" });
  });
  expect(api.post).toHaveBeenCalledWith("/api/study/mocks/generated/start", {
    exam_id: "e",
    exam_phase_id: "p",
    mode: "full",
  });
  expect(out).toEqual({ ok: true, data: { attempt_id: "att-9" } });
  expect(result.current.starting).toBe("");
});

test("classifies the three failure kinds", () => {
  expect(classifyStartError({ status: 409, data: { detail: "active attempt already exists" } })).toEqual({
    message: ACTIVE_ATTEMPT_MESSAGE,
    reasons: [],
  });
  expect(
    classifyStartError({
      status: 409,
      data: { detail: { sections: [{ reasons: ["pool_below_target"] }], time_reasons: ["duration_missing"] } },
    }),
  ).toEqual({ message: "This mock can't start right now.", reasons: ["pool_below_target", "duration_missing"] });
  expect(classifyStartError({ status: 500 })).toEqual({
    message: "Could not start mock. Please try again.",
    reasons: [],
  });
});
