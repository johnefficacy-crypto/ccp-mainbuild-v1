/**
 * Parajumble order helpers (ENG-HUB-1: moved here from the retired
 * english-drills/drillEngine.js so the practice primitives own them beside
 * ReorderList). Pure: no React, no network.
 *
 * A question with a reviewed order carries `sequence.segments` (the printed
 * segments, each with a `label`). The learner starts from the printed order;
 * the server resolves an arrangement, never the client.
 */

/** Printed segment order — the arrangement a learner starts from. */
export function initialArrangement(sequence) {
  return (sequence?.segments || []).map((s) => s.label);
}

/**
 * EWP-SW-2-FIX1/FIX2: an arrangement is resolved by the server, never here.
 * A PYQ order no option names is refused 422 `order_not_in_choices` with this
 * note. A workshop (authored) item is never refused for its order: the
 * server saves any arrangement and grades it at Check (SW2F2-b/e).
 */
export const REFUSED_ORDER_NOTE = Object.freeze({
  pyq: "That order isn’t one of the answer choices on the paper. Rearrange and try again.",
});

export function isOrderNotInChoices(e) {
  return e?.status === 422 && e?.detail?.code === "order_not_in_choices";
}
