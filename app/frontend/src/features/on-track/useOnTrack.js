import { useEffect, useState } from "react";
import { api } from "../../lib/api";

// CUT-1: GET /api/study/on-track — one read, the four-state contract
// (loading → data | error). Read-only; the verdict is computed server-side.
export default function useOnTrack() {
  const [state, setState] = useState({ status: "loading", data: null });
  useEffect(() => {
    let live = true;
    api
      .get("/api/study/on-track")
      .then((data) => live && setState({ status: data && data.status ? "data" : "error", data: data || null }))
      .catch(() => live && setState({ status: "error", data: null }));
    return () => {
      live = false;
    };
  }, []);
  return state;
}
