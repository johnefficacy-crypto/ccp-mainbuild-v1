import { useCallback, useEffect, useRef, useState } from "react";
import { noteImageApiPath } from "./paths";

/**
 * useNoteImage — signed URLs of one photo or map in a topic note (NOTES-IMG-1).
 *
 * The note payload carries the image block without any URL. The URLs are
 * minted per request by GET /api/study/topics/{id}/note/media/{card}/{key},
 * live a few minutes, and are cached here for that long (the MEDIA-1 pattern,
 * lib/hooks/useStimulusMedia.js).
 *
 * Returns `{ status: "idle" | "loading" | "ready" | "failed", thumbUrl, fullUrl,
 * onLoadError }`. `onLoadError` is for the `<img>`: the first failure fetches
 * fresh URLs once (the cached ones may have expired); a second gives `failed`,
 * and the caller shows the caption and credit only.
 *
 * A background read with its own fallback, so it does not go through
 * `useApiAction`: there is nothing to toast.
 */

// Signed URLs are dropped this long before the server says they expire.
const EXPIRY_MARGIN_MS = 30 * 1000;

// path -> { thumbUrl, fullUrl, expiresAt } | { promise }
const cache = new Map();

function fetchImage(path) {
  const hit = cache.get(path);
  if (hit?.thumbUrl && hit.expiresAt > Date.now()) return Promise.resolve(hit);
  if (hit?.promise) return hit.promise;
  // Loaded on demand: the block renderer is also used where no API client is
  // needed, and a note without images never pulls it in.
  const promise = import("../../../lib/api")
    .then(({ api }) => api.get(path))
    .then((out) => {
      if (!out?.thumb_url || !out?.full_url) throw new Error("no image url");
      const ttlMs = Math.max(0, Number(out.expires_in) || 0) * 1000;
      const entry = {
        thumbUrl: out.thumb_url,
        fullUrl: out.full_url,
        expiresAt: Date.now() + ttlMs - EXPIRY_MARGIN_MS,
      };
      cache.set(path, entry);
      return entry;
    })
    .catch((err) => {
      cache.delete(path);
      throw err;
    });
  cache.set(path, { promise });
  return promise;
}

/** Test seam: forget every cached URL. */
export function clearNoteImageCache() {
  cache.clear();
}

const EMPTY = { thumbUrl: null, fullUrl: null };

export default function useNoteImage(topicId, cardCode, key) {
  const path = topicId && cardCode && key ? noteImageApiPath(topicId, cardCode, key) : null;
  const [state, setState] = useState({ status: path ? "loading" : "idle", ...EMPTY });
  const retried = useRef(false);
  const live = useRef(true);

  const load = useCallback(() => {
    setState({ status: "loading", ...EMPTY });
    fetchImage(path).then(
      (e) => live.current && setState({ status: "ready", thumbUrl: e.thumbUrl, fullUrl: e.fullUrl }),
      () => live.current && setState({ status: "failed", ...EMPTY }),
    );
  }, [path]);

  useEffect(() => {
    live.current = true;
    retried.current = false;
    if (path) load();
    else setState({ status: "idle", ...EMPTY });
    return () => {
      live.current = false;
    };
  }, [path, load]);

  const onLoadError = useCallback(() => {
    cache.delete(path);
    if (retried.current) {
      setState({ status: "failed", ...EMPTY });
      return;
    }
    retried.current = true;
    load();
  }, [path, load]);

  return { ...state, onLoadError };
}
