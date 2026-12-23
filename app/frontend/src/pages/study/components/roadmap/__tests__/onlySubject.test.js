jest.mock("../../../../../lib/api", () => ({ api: { get: jest.fn(), put: jest.fn(), del: jest.fn() } }));
jest.mock("../../../../../shared/config/env", () => ({ __esModule: true, BACKEND_URL: "http://localhost", default: {} }));
jest.mock("../../../../../features/study/components/ExamNotReady", () => () => null);

/* eslint-disable-next-line import/first */
import { onlySubject } from "../SyllabusRoadmap";

// JOURNEY-1: `?subject=<group_key>` narrows the roadmap to one subject.
const data = { rollup: { pct_covered: 10 }, subjects: [{ group_key: "quant", macros: [] }, { subject_id: "eng", macros: [] }] };

test("narrows to the matching group, by group_key or subject_id", () => {
  expect(onlySubject(data, "quant").subjects).toEqual([{ group_key: "quant", macros: [] }]);
  expect(onlySubject(data, "eng").subjects).toHaveLength(1);
  expect(onlySubject(data, "quant").rollup).toEqual(data.rollup);
});

test("no key, or a key that matches nothing, leaves the whole roadmap", () => {
  expect(onlySubject(data, null)).toBeNull();
  expect(onlySubject(data, "nope")).toBeNull();
});
