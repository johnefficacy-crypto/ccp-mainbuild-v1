import { useCallback, useEffect, useRef, useState } from "react";
import { mistakesService } from "../../../services/studyToolsService";

// Data layer for the Mistakes page (REV-LOOP-1). Source of truth:
// GET /api/mistakes — the mistake book, every source (mock, practice, manual).
// Filters are applied by the server; mutations go through here, never through
// a raw fetch in the page.
export default function useMistakeBook({ source = "", status = "" } = {}) {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const seq = useRef(0);

  const load = useCallback(async () => {
    const mine = ++seq.current;
    setLoading(true);
    setError(false);
    try {
      const params = {};
      if (source) params.source_kind = source;
      if (status) params.status = status;
      const data = await mistakesService.list(params);
      if (mine === seq.current) setItems(Array.isArray(data?.mistakes) ? data.mistakes : []);
    } catch {
      if (mine === seq.current) setError(true);
    } finally {
      if (mine === seq.current) setLoading(false);
    }
  }, [source, status]);

  useEffect(() => {
    load();
  }, [load]);

  // Resolves true on success. A row that no longer matches the status filter
  // leaves the list.
  const update = useCallback(
    async (id, patch) => {
      try {
        const row = await mistakesService.update(id, patch);
        setItems((prev) =>
          prev
            .map((m) => (m.id === id ? { ...m, ...row } : m))
            .filter((m) => !status || m.status === status),
        );
        return true;
      } catch {
        return false;
      }
    },
    [status],
  );

  return { items, loading, error, reload: load, update };
}
