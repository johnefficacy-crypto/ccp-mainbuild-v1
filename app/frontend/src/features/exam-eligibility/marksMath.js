/* global BigInt */
/**
 * Percentage / CGPA arithmetic for the marks calculator (ELIG-1).
 *
 * This is the client twin of `app/backend/app/eligibility/marks.py` and must
 * agree with it case for case: both are checked against
 * `app/backend/tests/fixtures/marks_cases.json`.
 *
 * All arithmetic is exact. A value is a rational `{ n, d }` of BigInts built
 * from the decimal STRING of the input (never from a float), so 29/50 is 58.00
 * and not 57.99 (the float_trap fixtures). Computed percentages are truncated
 * toward zero to two places (Python ROUND_DOWN); comparisons are exact.
 *
 * No dependency: BigInt only (called as `BigInt(…)`, no `n` literals).
 */

const ZERO = BigInt(0);
const ONE = BigInt(1);
const TEN = BigInt(10);
const HUNDRED = BigInt(100);

export const SOURCE_MARKS = "computed_from_marks";
export const SOURCE_FORMULA = "university_formula";
export const SOURCE_UNCONVERTED = "cgpa_unconverted";
export const SOURCE_SELF_REPORTED = "self_reported";
export const NEEDS_CONVERSION_CERT = "university_conversion_certificate";
export const NEEDS_MARKS = "marks";

const abs = (x) => (x < ZERO ? -x : x);

function gcd(a, b) {
  let x = abs(a);
  let y = abs(b);
  while (y !== ZERO) {
    [x, y] = [y, x % y];
  }
  return x;
}

function rat(n, d = ONE) {
  if (d === ZERO) throw new Error("division by zero");
  if (d < ZERO) {
    n = -n;
    d = -d;
  }
  const g = gcd(n, d) || ONE;
  return { n: n / g, d: d / g };
}

const add = (a, b) => rat(a.n * b.d + b.n * a.d, a.d * b.d);
const sub = (a, b) => rat(a.n * b.d - b.n * a.d, a.d * b.d);
const mul = (a, b) => rat(a.n * b.n, a.d * b.d);
const div = (a, b) => rat(a.n * b.d, a.d * b.n);
const cmp = (a, b) => {
  const l = a.n * b.d;
  const r = b.n * a.d;
  return l < r ? -1 : l > r ? 1 : 0;
};
const fromInt = (i) => rat(BigInt(i));

const DECIMAL_RE = /^([+-]?)(\d*)(?:\.(\d*))?(?:[eE]([+-]?\d+))?$/;

/**
 * Exact rational from a DB / JSON value via its string form (Python's
 * `Decimal(str(value))`). Numbers go through `String()`, the shortest
 * round-trip form, as Python's `str(float)` does. Returns null for anything
 * that is not a finite decimal.
 */
export function toRational(value) {
  if (value === null || value === undefined || typeof value === "boolean") return null;
  if (typeof value === "number" && !Number.isFinite(value)) return null;
  const text = String(value).trim();
  const m = DECIMAL_RE.exec(text);
  if (!m || (m[2] === "" && (m[3] === undefined || m[3] === ""))) return null;
  const [, sign, intPart, fracPart = "", expPart] = m;
  let n = BigInt((intPart || "0") + fracPart);
  let d = TEN ** BigInt(fracPart.length);
  const exp = expPart ? parseInt(expPart, 10) : 0;
  if (exp > 0) n *= TEN ** BigInt(exp);
  if (exp < 0) d *= TEN ** BigInt(-exp);
  if (sign === "-") n = -n;
  return rat(n, d);
}

/** Truncate toward zero to two places (Python quantize ROUND_DOWN). */
export function truncate2(x) {
  return rat((x.n * HUNDRED) / x.d, HUNDRED); // BigInt division truncates toward zero
}

/** Round half-even to two places (Python's `f"{Decimal:.2f}"`). */
function roundHalfEven2(x) {
  const scaled = x.n * HUNDRED;
  let q = scaled / x.d;
  const rem = abs(scaled - q * x.d) * BigInt(2);
  const sign = scaled < ZERO ? -ONE : ONE;
  if (rem > x.d || (rem === x.d && abs(q) % BigInt(2) === ONE)) q += sign;
  return rat(q, HUNDRED);
}

/** Two-place string ("58.00"); null passes through. */
export function fmt(x) {
  if (x === null || x === undefined) return null;
  const r = roundHalfEven2(x);
  const cents = (r.n * HUNDRED) / r.d;
  const negative = cents < ZERO;
  const a = abs(cents);
  const whole = a / HUNDRED;
  const frac = (a % HUNDRED).toString().padStart(2, "0");
  return `${negative ? "-" : ""}${whole.toString()}.${frac}`;
}

/**
 * Python `format(Decimal.normalize(), "f")` for a value computed at 60
 * significant digits: exact for terminating decimals, otherwise rounded
 * half-even to 60 significant digits, trailing zeros removed.
 */
export function plainString(x) {
  if (x.n === ZERO) return "0";
  const negative = x.n < ZERO;
  let n = abs(x.n);
  const d = x.d;
  // Terminating? d has only factors 2 and 5.
  let dd = d;
  let twos = 0;
  let fives = 0;
  while (dd % BigInt(2) === ZERO) {
    dd /= BigInt(2);
    twos += 1;
  }
  while (dd % BigInt(5) === ZERO) {
    dd /= BigInt(5);
    fives += 1;
  }
  let digits;
  let scale;
  if (dd === ONE) {
    scale = Math.max(twos, fives);
    digits = (n * TEN ** BigInt(scale)) / d;
  } else {
    // 60 significant digits, half-even.
    const intDigits = (n / d).toString().length;
    const lead = n >= d ? intDigits : -leadingZeros(n, d);
    scale = 60 - lead;
    const scaled = n * TEN ** BigInt(Math.max(scale, 0));
    const den = d * TEN ** BigInt(Math.max(-scale, 0));
    let q = scaled / den;
    const rem = (scaled - q * den) * BigInt(2);
    if (rem > den || (rem === den && q % BigInt(2) === ONE)) q += ONE;
    digits = q;
    scale = Math.max(scale, 0);
  }
  let s = digits.toString();
  if (scale > 0) {
    s = s.padStart(scale + 1, "0");
    s = `${s.slice(0, -scale)}.${s.slice(-scale)}`.replace(/\.?0+$/, "");
  }
  return `${negative ? "-" : ""}${s}`;
}

function leadingZeros(n, d) {
  // number of zeros right after the decimal point before the first significant digit
  let z = 0;
  let x = n * TEN;
  while (x < d) {
    x *= TEN;
    z += 1;
  }
  return z;
}

function scaleOf(record) {
  const basis = toRational(record.cgpa_basis);
  return basis && cmp(basis, fromInt(0)) > 0 ? basis : fromInt(10);
}

function gradingSystem(record) {
  const gs = record.grading_system;
  return gs === "marks" || gs === "cgpa" || gs === "percentage" ? gs : null;
}

function formulaApplies(record, formula) {
  if (!formula || formula.reviewer_status !== "verified") return false;
  const scaleMax = toRational(formula.scale_max);
  return scaleMax !== null && cmp(scaleMax, scaleOf(record)) === 0;
}

/** `{pct, source, needs}` for one education record; pct is a rational or null. */
export function recordPercentage(record, formula = null) {
  let gs = gradingSystem(record);
  if (gs === null) {
    if (toRational(record.percentage) !== null) gs = "percentage";
    else if (toRational(record.cgpa) !== null) gs = "cgpa";
    else return { pct: null, source: null, needs: NEEDS_MARKS };
  }
  if (gs === "marks") {
    const obtained = toRational(record.marks_obtained);
    const maximum = toRational(record.marks_max);
    if (!obtained || !maximum || cmp(maximum, fromInt(0)) <= 0 || cmp(obtained, fromInt(0)) < 0) {
      return { pct: null, source: SOURCE_MARKS, needs: NEEDS_MARKS };
    }
    return { pct: truncate2(div(mul(obtained, fromInt(100)), maximum)), source: SOURCE_MARKS, needs: null };
  }
  if (gs === "percentage") {
    const pct = toRational(record.percentage);
    if (!pct) return { pct: null, source: SOURCE_SELF_REPORTED, needs: NEEDS_MARKS };
    return { pct: truncate2(pct), source: SOURCE_SELF_REPORTED, needs: null };
  }
  const cgpa = toRational(record.cgpa);
  if (!cgpa) return { pct: null, source: SOURCE_UNCONVERTED, needs: NEEDS_MARKS };
  if (formulaApplies(record, formula)) {
    const multiplier = toRational(formula.multiplier);
    const offset = toRational(formula.offset) || fromInt(0);
    if (multiplier) {
      return { pct: truncate2(add(mul(cgpa, multiplier), offset)), source: SOURCE_FORMULA, needs: null };
    }
  }
  return { pct: null, source: SOURCE_UNCONVERTED, needs: NEEDS_CONVERSION_CERT };
}

/** CGPA on a 10-point scale (exact). */
export function normalisedCgpa(record) {
  const cgpa = toRational(record.cgpa);
  return cgpa ? div(mul(cgpa, fromInt(10)), scaleOf(record)) : null;
}

function equivalenceThreshold(marksPolicy, required) {
  const eq = marksPolicy && marksPolicy.cgpa_equivalence;
  if (!eq || typeof eq !== "object") return null;
  for (const point of eq.points || []) {
    if (!Array.isArray(point) || point.length !== 2) continue;
    const cg = toRational(point[0]);
    const pc = toRational(point[1]);
    if (cg && pc && cmp(pc, required) === 0) return cg;
  }
  return null;
}

/**
 * Compare one record with a minimum percentage. Same contract as
 * `marks.meets_min_percentage` + `marks.as_json`: returns
 * `{result, pct, source, method, gap, needs}` with pct/gap as strings.
 */
export function meetsMinPercentage(record, requiredPct, marksPolicy = null, formula = undefined) {
  const required = toRational(requiredPct);
  if (required === null) {
    return { result: "pass", pct: null, source: null, method: null, gap: null, needs: null };
  }
  const f = formula === undefined ? record.cgpa_formula || null : formula;
  const { pct, source, needs } = recordPercentage(record, f);
  if (pct !== null) {
    if (cmp(pct, required) >= 0) {
      return { result: "pass", pct: fmt(pct), source, method: "percentage", gap: "0.00", needs: null };
    }
    return { result: "fail", pct: fmt(pct), source, method: "percentage", gap: fmt(sub(required, pct)), needs: null };
  }
  if (source === SOURCE_UNCONVERTED) {
    const threshold = equivalenceThreshold(marksPolicy, required);
    let norm = normalisedCgpa(record);
    if (norm && marksPolicy && marksPolicy.normalise_to_10 === true) {
      // ELIG-SCHEMA-2 D29: the notification converts other scales to 10
      // (cgpa × 10 / scale), truncated like every other figure (D3).
      norm = truncate2(norm);
    }
    if (threshold && norm) {
      if (cmp(norm, threshold) >= 0) {
        return { result: "pass", pct: null, source, method: "cgpa_equivalence", gap: "0", needs: null };
      }
      return {
        result: "fail", pct: null, source, method: "cgpa_equivalence",
        gap: plainString(sub(threshold, norm)), needs: null,
      };
    }
    return { result: "missing", pct: null, source, method: null, gap: null, needs: NEEDS_CONVERSION_CERT };
  }
  return { result: "missing", pct: null, source, method: null, gap: null, needs: needs || NEEDS_MARKS };
}

const SOURCE_LABEL = {
  [SOURCE_MARKS]: "computed from your marks and truncated to two decimals",
  [SOURCE_FORMULA]: "converted with your university's verified formula and truncated to two decimals",
  [SOURCE_SELF_REPORTED]: "as you entered it",
};

/** One plain-language sentence for a `meetsMinPercentage` result. */
export function explainResult(res, requiredPct) {
  const required = fmt(toRational(requiredPct));
  if (res.method === "percentage") {
    const label = SOURCE_LABEL[res.source] || "";
    return res.result === "pass"
      ? `Your ${res.pct}% (${label}) meets the required ${required}%.`
      : `Your ${res.pct}% (${label}) is ${res.gap} below the required ${required}%. Percentages are truncated, never rounded up.`;
  }
  if (res.method === "cgpa_equivalence") {
    return res.result === "pass"
      ? `Your CGPA meets the notification's CGPA equivalent of ${required}%.`
      : `Your CGPA is ${res.gap} points below the notification's CGPA equivalent of ${required}%.`;
  }
  if (res.needs === NEEDS_CONVERSION_CERT) {
    return `Your CGPA has no verified university conversion and the notification gives no equivalence for ${required}%. You will need your university's CGPA-to-percentage certificate.`;
  }
  return `Add your marks to check the required ${required}%.`;
}
