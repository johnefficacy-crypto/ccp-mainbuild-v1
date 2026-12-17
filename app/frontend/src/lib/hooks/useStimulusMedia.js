import { useCallback, useEffect, useRef, useState } from "react";

/**
 * useStimulusMedia — the signed URL of one image/chart/diagram stimulus
 * (MEDIA-1).
 *
 * The attempt, check and review payloads carry `media: { ref, alt_text, kind }`
 * per media stimulus and never a URL. The URL is minted per request by
 * `GET /api/study/mocks/attempts/{attemptId}/stimuli/{ref}/media`, lives a few
 * minutes, and is cached here for that long so a question revisited in the
 * same attempt does not fetch again.
 *
 * Returns `{ status: "idle" | "loading" | "ready" | "failed", url, onLoadError }`.
 * `onLoadError` is for the `<img>`: the first failure re-fetches a fresh URL
 * once (the cached one may have expired); a second gives `failed`, and the
 * caller shows the alt text.
 *
 * A background read, not a user-triggered mutation, so it does not go through
 * `useApiAction`: there is nothing to toast, and failure has its own fallback.
 */

// Signed URLs are dropped this long before the server says they expire.
const EXPIRY_MARGIN_MS = 30 * 1000;

// key -> { url, expiresAt } | { promise }
const cache = new Map();

const keyOf = (attemptId, ref) => `${attemptId}:${ref}`;

function fetchMedia(attemptId, ref) {
  const key = keyOf(attemptId, ref);
  const hit = cache.get(key);
  if (hit?.url && hit.expiresAt > Date.now()) return Promise.resolve(hit.url);
  if (hit?.promise) return hit.promise;
  // Loaded on demand: the client pulls in the Supabase session, which the
  // text-only stimulus path has no use for.
  const promise = import("../api")
    .then(({ api }) =>
      api.get(
        `/api/study/mocks/attempts/${encodeURIComponent(attemptId)}/stimuli/${encodeURIComponent(ref)}/media`,
      ),
    )
    .then((out) => {
      if (!out?.url) throw new Error("no media url");
      const ttlMs = Math.max(0, Number(out.expires_in) || 0) * 1000;
      cache.set(key, { url: out.url, expiresAt: Date.now() + ttlMs - EXPIRY_MARGIN_MS });
      return out.url;
    })
    .catch((err) => {
      cache.delete(key);
      throw err;
    });
  cache.set(key, { promise });
  return promise;
}

/** Test seam: forget every cached URL. */
export function clearStimulusMediaCache() {
  cache.clear();
}

export default function useStimulusMedia(attemptId, ref) {
  const enabled = Boolean(attemptId && ref);
  const [state, setState] = useState({ status: enabled ? "loading" : "idle", url: null });
  const retried = useRef(false);
  const live = useRef(true);

  const load = useCallback(() => {
    setState({ status: "loading", url: null });
    fetchMedia(attemptId, ref).then(
      (url) => live.current && setState({ status: "ready", url }),
      () => live.current && setState({ status: "failed", url: null }),
    );
  }, [attemptId, ref]);

  useEffect(() => {
    live.current = true;
    retried.current = false;
    if (enabled) load();
    else setState({ status: "idle", url: null });
    return () => {
      live.current = false;
    };
  }, [enabled, load]);

  const onLoadError = useCallback(() => {
    cache.delete(keyOf(attemptId, ref));
    if (retried.current) {
      setState({ status: "failed", url: null });
      return;
    }
    retried.current = true;
    load();
  }, [attemptId, ref, load]);

  return { ...state, onLoadError };
}
