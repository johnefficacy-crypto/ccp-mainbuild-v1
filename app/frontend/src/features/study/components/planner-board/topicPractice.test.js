import {
  PRACTICE_INTERACTIVE,
  PRACTICE_NONE,
  PRACTICE_NONE_REASON,
  PRACTICE_PYQ,
  PYQ_START_PATH,
  attemptRoute,
  resolveTopicPractice,
} from "./topicPractice";

const INTERACTIVE = [
  { type: "interactive_practice", route_type: "server_launch", launch_mode: "interactive_practice" },
  { type: "mock_section", route_type: "client_route", route: "/app/study/mocks" },
];
const PYQ_ONLY = [{ type: "topic_pyq", route_type: "server_launch", launch_mode: "topic_pyq" }];
const leaf = { kind: "pyq_topic", launch: { mode: "topic", target_id: "t1", exam_id: "e1", limit: 200 } };
const rollup = { kind: "pyq_topic", launch: { mode: "topic_rollup", target_id: "t1", exam_id: "e1", limit: 200 } };

test("interactive engine where the subject has it", () => {
  expect(
    resolveTopicPractice({ topicId: "t1", subjectId: "s1", topicPractice: leaf, subjectModes: INTERACTIVE }),
  ).toEqual({
    kind: PRACTICE_INTERACTIVE,
    path: "/api/study/subjects/s1/practice/start",
    body: { mode: "interactive_practice", topic_id: "t1" },
  });
});

test("PYQ practice where the subject has no interactive engine", () => {
  expect(
    resolveTopicPractice({ topicId: "t1", subjectId: "s1", topicPractice: leaf, subjectModes: PYQ_ONLY }),
  ).toEqual({ kind: PRACTICE_PYQ, path: PYQ_START_PATH, body: leaf.launch });
});

test("a parent topic practises across its subtopics through PYQ practice", () => {
  const out = resolveTopicPractice({
    topicId: "t1", subjectId: "s1", topicPractice: rollup, subjectModes: INTERACTIVE,
  });
  expect(out.kind).toBe(PRACTICE_PYQ);
  expect(out.body.mode).toBe("topic_rollup");
});

test("subject modes unknown still reaches PYQ practice", () => {
  expect(
    resolveTopicPractice({ topicId: "t1", subjectId: "s1", topicPractice: leaf, subjectModes: null }).kind,
  ).toBe(PRACTICE_PYQ);
});

test("nothing practicable is disabled with a reason", () => {
  expect(
    resolveTopicPractice({
      topicId: "t1", subjectId: "s1", topicPractice: { kind: "none", reason: "not_practicable" }, subjectModes: INTERACTIVE,
    }),
  ).toEqual({ kind: PRACTICE_NONE, reason: PRACTICE_NONE_REASON });
  expect(resolveTopicPractice({ topicPractice: null }).kind).toBe(PRACTICE_NONE);
});

test("either start endpoint's answer resolves to the attempt route", () => {
  expect(attemptRoute({ route: "/app/study/mocks/attempts/a1", attempt_id: "a1" })).toBe("/app/study/mocks/attempts/a1");
  expect(attemptRoute({ attempt_id: "a2" })).toBe("/app/study/mocks/attempts/a2");
  expect(attemptRoute({})).toBeNull();
});
