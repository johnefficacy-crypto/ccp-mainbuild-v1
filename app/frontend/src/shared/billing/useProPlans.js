import { useEffect, useState } from "react";
import { api } from "../../lib/api";
import { proPlansFrom } from "./planCatalog";

// The Pro plans and their prices, from GET /api/plans (public).
// status: loading → live | error. On error there are no prices to show, and
// callers say so rather than print a number that was not read.
export default function useProPlans(enabled = true) {
  const [state, setState] = useState({ plans: [], status: enabled ? "loading" : "idle" });
  useEffect(() => {
    if (!enabled) return undefined;
    let alive = true;
    api
      .get("/api/plans")
      .then((d) => alive && setState({ plans: proPlansFrom(d?.plans), status: "live" }))
      .catch(() => alive && setState({ plans: [], status: "error" }));
    return () => {
      alive = false;
    };
  }, [enabled]);
  return state;
}
