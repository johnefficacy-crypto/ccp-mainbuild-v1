import React, { Suspense, lazy, useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api } from "../../../lib/api";
import MockAttemptShell from "./MockAttemptShell";
import TcsIonAttemptShell from "./TcsIonAttemptShell";

// PLAYER-1: an interactive practice attempt plays in the shared PracticeShell
// (Check, hints, boards, primitives, parajumble arrangement), not the mock
// shell. The payload's `presentation_mode` is the marker: the server writes it
// only with the `interactive_practice` runtime (pyq_practice._freeze_interactive)
// and returns null for every other attempt. Lazy: off the mock-shell path.
const PracticeAttemptPage = lazy(() => import("../practice/PracticeAttemptPage"));
export const PRACTICE_PRESENTATION_MODES = Object.freeze(["learn", "practise", "timed"]);

export default function AttemptShellRouter() {
  const { attemptId } = useParams();
  const [state, setState] = useState(null); // { mode, attempt }

  useEffect(() => {
    let alive = true;
    setState(null);
    (async () => {
      const data = await api.get(`/api/study/mocks/attempts/${attemptId}`);
      if (!alive) return;
      const practice = PRACTICE_PRESENTATION_MODES.includes(data?.presentation_mode);
      setState({
        mode: practice ? "practice" : data?.template_interface_mode || data?.template_config?.interface_mode || "simple",
        attempt: data,
      });
    })();
    return () => {
      alive = false;
    };
  }, [attemptId]);

  if (!state) return <div>Loading…</div>;
  if (state.mode === "practice") {
    return (
      <Suspense fallback={<div>Loading…</div>}>
        <PracticeAttemptPage initialAttempt={state.attempt} />
      </Suspense>
    );
  }
  return state.mode === "tcs_ion" ? <TcsIonAttemptShell /> : <MockAttemptShell />;
}
