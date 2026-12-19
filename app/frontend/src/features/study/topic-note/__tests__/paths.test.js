import { noteAnchor, resolveHashTarget, sectionAnchor, topicHref } from "../paths";

const NOTES = [
  { card_code: "rbi-act-a", sections: [{ key: "overview" }, { key: "how-asked" }] },
  { card_code: "rbi-act-b", sections: [{ key: "how-asked" }, { key: "sections" }] },
];

describe("sectionAnchor", () => {
  test("single-note page keeps the N1 anchor", () => {
    expect(sectionAnchor("rbi-act-a", "how-asked", false)).toBe("s-how-asked");
  });
  test("multi-note page scopes by card code", () => {
    expect(sectionAnchor("rbi-act-b", "how-asked", true)).toBe("n-rbi-act-b--s-how-asked");
  });
  test("note anchor", () => {
    expect(noteAnchor("rbi-act-a")).toBe("n-rbi-act-a");
  });
  test("topicHref deep link still uses s-<key>", () => {
    expect(topicHref("t-1", "how-asked")).toBe("/app/study/topics/t-1#s-how-asked");
  });
});

describe("resolveHashTarget", () => {
  test("legacy #s-<key> on a multi-note page → first note with that key", () => {
    expect(resolveHashTarget("#s-how-asked", NOTES)).toBe("n-rbi-act-a--s-how-asked");
    expect(resolveHashTarget("#s-sections", NOTES)).toBe("n-rbi-act-b--s-sections");
  });
  test("scoped and note anchors resolve to themselves", () => {
    expect(resolveHashTarget("#n-rbi-act-b--s-how-asked", NOTES)).toBe("n-rbi-act-b--s-how-asked");
    expect(resolveHashTarget("n-rbi-act-b", NOTES)).toBe("n-rbi-act-b");
  });
  test("single-note page resolves s-<key> as is", () => {
    expect(resolveHashTarget("#s-overview", NOTES.slice(0, 1))).toBe("s-overview");
  });
  test("unknown or empty hash → null", () => {
    expect(resolveHashTarget("#s-nope", NOTES)).toBeNull();
    expect(resolveHashTarget("", NOTES)).toBeNull();
    expect(resolveHashTarget("#top", [])).toBeNull();
  });
});
