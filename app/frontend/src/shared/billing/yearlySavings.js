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
