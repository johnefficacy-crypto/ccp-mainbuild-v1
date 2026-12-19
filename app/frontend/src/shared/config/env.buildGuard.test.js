/**
 * PLAN-GATE-1 — a production build with subscriptions on must carry the
 * seller's published identity. Money cannot be taken without it.
 */
const KEYS = ["NODE_ENV", "REACT_APP_BACKEND_URL", "REACT_APP_SUBSCRIPTIONS_ENABLED", "REACT_APP_LEGAL_NAME", "REACT_APP_LEGAL_EMAIL", "REACT_APP_LEGAL_CITY", "REACT_APP_ENABLE_PROTOTYPE"];
const saved = {};

beforeAll(() => KEYS.forEach((k) => { saved[k] = process.env[k]; }));
afterEach(() => {
  KEYS.forEach((k) => {
    if (saved[k] === undefined) delete process.env[k];
    else process.env[k] = saved[k];
  });
  jest.resetModules();
});

const LEGAL = { REACT_APP_LEGAL_NAME: "John Example", REACT_APP_LEGAL_EMAIL: "seller@example.com", REACT_APP_LEGAL_CITY: "Chennai" };

function loadEnv(vars) {
  jest.resetModules();
  KEYS.forEach((k) => delete process.env[k]);
  Object.assign(process.env, { REACT_APP_BACKEND_URL: "http://backend.test", ...vars });
  return require("./env");
}

test.each(["REACT_APP_LEGAL_NAME", "REACT_APP_LEGAL_EMAIL", "REACT_APP_LEGAL_CITY"])(
  "a production build with subscriptions on throws when %s is missing",
  (missing) => {
    const vars = { NODE_ENV: "production", REACT_APP_SUBSCRIPTIONS_ENABLED: "true", ...LEGAL };
    delete vars[missing];
    expect(() => loadEnv(vars)).toThrow(missing);
    expect(() => loadEnv({ ...vars, [missing]: "   " })).toThrow(missing);
  },
);

test("it builds with all three set, and the values are exported", () => {
  const env = loadEnv({ NODE_ENV: "production", REACT_APP_SUBSCRIPTIONS_ENABLED: "TRUE", ...LEGAL });
  expect(env.SUBSCRIPTIONS_ENABLED).toBe(true);
  expect([env.LEGAL_NAME, env.LEGAL_EMAIL, env.LEGAL_CITY]).toEqual(["John Example", "seller@example.com", "Chennai"]);
});

test("subscriptions off never needs the legal vars, in production or not", () => {
  expect(loadEnv({ NODE_ENV: "production" }).SUBSCRIPTIONS_ENABLED).toBe(false);
  expect(loadEnv({ NODE_ENV: "production", REACT_APP_SUBSCRIPTIONS_ENABLED: "false" }).SUBSCRIPTIONS_ENABLED).toBe(false);
  // Outside production the guard does not apply (local dev, tests).
  expect(loadEnv({ NODE_ENV: "development", REACT_APP_SUBSCRIPTIONS_ENABLED: "true" }).SUBSCRIPTIONS_ENABLED).toBe(true);
});

test.each([[undefined, false], ["", false], ["1", false], ["yes", false], ["true ", false], ["true", true], ["True", true]])(
  "REACT_APP_SUBSCRIPTIONS_ENABLED=%p → %p",
  (raw, expected) => {
    const vars = { NODE_ENV: "test" };
    if (raw !== undefined) vars.REACT_APP_SUBSCRIPTIONS_ENABLED = raw;
    expect(loadEnv(vars).SUBSCRIPTIONS_ENABLED).toBe(expected);
  },
);
