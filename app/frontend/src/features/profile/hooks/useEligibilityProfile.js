import { useCallback, useEffect, useState } from "react";
import { api } from "../../../lib/api";

/**
 * Data layer for the profile's "Eligibility details" (ELIG-UI-AUDIT).
 * Every write goes through FastAPI (SEC-FIX-1); components never call the API.
 * `item` / `items` stay null until loaded (stable identity for effects).
 *   GET  /api/profile/eligibility-options     controlled lists (U2)
 *   GET/PUT /api/profile/eligibility-details  marital, nationality, domicile,
 *                                             state category, ESM, PwBD type
 *   GET/PUT /api/profile/physical             measurements (all null = removed)
 *   GET/PUT /api/profile/languages            the full list
 */

function useLoad(apiClient, path, pick) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const reload = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setData(pick(await apiClient.get(path)));
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps -- pick is a stable module-level selector
  }, [apiClient, path]);
  useEffect(() => { reload(); }, [reload]);
  return { data, setData, loading, error, reload };
}

const asItem = (res) => res?.item || null;
const asItems = (res) => res?.items || [];
const asSelf = (res) => res || null;

export function useEligibilityOptions({ apiClient = api } = {}) {
  const { data, loading, error } = useLoad(apiClient, "/api/profile/eligibility-options", asSelf);
  return { options: data, loading, error };
}

export function useEligibilityDetails({ apiClient = api } = {}) {
  const { data, setData, loading, error, reload } = useLoad(apiClient, "/api/profile/eligibility-details", asItem);
  /** Send only the fields given; null clears one. Throws the API error. */
  const save = useCallback(async (patch) => {
    const res = await apiClient.put("/api/profile/eligibility-details", patch);
    setData((cur) => ({ ...(cur || {}), ...(res?.item || patch) }));
    return res?.item;
  }, [apiClient, setData]);
  return { item: data, loading, error, reload, save };
}

export const EMPTY_PHYSICAL = { height_cm: null, chest_cm: null, chest_expanded_cm: null, weight_kg: null };

export function usePhysicalMeasurements({ apiClient = api } = {}) {
  const { data, setData, loading, error, reload } = useLoad(apiClient, "/api/profile/physical", asItem);
  const save = useCallback(async (values) => {
    const res = await apiClient.put("/api/profile/physical", { ...EMPTY_PHYSICAL, ...values });
    setData(res?.item || null);
    return res?.item;
  }, [apiClient, setData]);
  // PUT with every value null is the API's delete.
  const remove = useCallback(() => save(EMPTY_PHYSICAL), [save]);
  return { item: data, loading, error, reload, save, remove };
}

export function useLanguages({ apiClient = api } = {}) {
  const { data, setData, loading, error, reload } = useLoad(apiClient, "/api/profile/languages", asItems);
  /** Replace the whole list (languages left out are removed). */
  const save = useCallback(async (items) => {
    const res = await apiClient.put("/api/profile/languages", { items });
    setData(res?.items || items);
    return res?.items;
  }, [apiClient, setData]);
  return { items: data, loading, error, reload, save };
}
