// PRO-OFFER-1: what the yearly plan saves against twelve monthly payments.
// One formatter for the Pricing page and the landing page. Nothing here is a
// fixed number: it is all computed from the two prices GET /api/plans returns
// (in paise).
import { rupees } from "./planCatalog";

// null when either price is missing or the yearly plan saves nothing — the
// caller then shows no badge and no struck-through price.
export function yearlySavings(monthlyPaise, yearlyPaise) {
  const monthly = Number(monthlyPaise);
  const yearly = Number(yearlyPaise);
  if (!Number.isFinite(monthly) || !Number.isFinite(yearly) || monthly <= 0 || yearly <= 0) return null;
  const twelve = monthly * 12;
  const percent = Math.floor(((twelve - yearly) / twelve) * 100);
  if (percent < 1) return null;
  return {
    percent,
    badge: `Save ${percent}%`,
    fullPrice: rupees(twelve),
    perMonth: `≈ ${rupees(Math.round(yearly / 12 / 100) * 100)}/month billed yearly`,
  };
}

// From the plans `proPlansFrom` returns. null unless both plans are on sale.
export function yearlySavingsFromPlans(plans) {
  const price = (code) => (plans || []).find((p) => p.code === code)?.price_inr;
  return yearlySavings(price("pro_monthly"), price("pro_annual"));
}

// CTA-1: the lowest monthly price Pro is on sale at — the monthly plan, or the
// yearly plan spread over 12 months, whichever is less ("from ₹250/month").
// Same rounding as `perMonth` above. null when no plan has a price.
export function lowestMonthlyPrice(plans) {
  const candidates = [];
  for (const p of plans || []) {
    const paise = Number(p?.price_inr);
    if (!Number.isFinite(paise) || paise <= 0) continue;
    if (p.code === "pro_monthly") candidates.push(paise);
    if (p.code === "pro_annual") candidates.push(Math.round(paise / 12 / 100) * 100);
  }
  if (!candidates.length) return null;
  return rupees(Math.min(...candidates));
}
