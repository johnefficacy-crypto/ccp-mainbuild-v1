import { useCallback, useEffect, useState } from "react";
import { api, getApiErrorMessage } from "../../../lib/api";

/**
 * Data layer for the aspirant's education records (ELIG-1).
 * Components never call the API directly; they use this hook.
 *   GET/POST /api/profile/education, PUT/DELETE /api/profile/education/{id}
 *   PUT /api/profile/education/{id}/subjects    subjects + course duration
 *   GET /api/profile/cgpa-formulas?university=  (verified formulas only)
 */
export default function useEducationRecords({ apiClient = api } = {}) {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const reload = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiClient.get("/api/profile/education");
      setItems(res?.items || []);
    } catch (err) {
      setError(getApiErrorMessage(err) || "Unable to load education records.");
    } finally {
      setLoading(false);
    }
  }, [apiClient]);

  useEffect(() => { reload(); }, [reload]);

  const create = useCallback(async (payload) => {
    const res = await apiClient.post("/api/profile/education", payload);
    if (res?.item) setItems((rows) => [res.item, ...rows]);
    return res?.item;
  }, [apiClient]);

  const update = useCallback(async (id, payload) => {
    const res = await apiClient.put(`/api/profile/education/${id}`, payload);
    if (res?.item) setItems((rows) => rows.map((r) => (r.id === id ? { ...r, ...res.item } : r)));
    return res?.item;
  }, [apiClient]);

  // ELIG-UI-AUDIT L2: subjects and course duration (D17/D27).
  const updateSubjects = useCallback(async (id, body) => {
    const res = await apiClient.put(`/api/profile/education/${id}/subjects`, body);
    if (res?.item) setItems((rows) => rows.map((r) => (r.id === id ? { ...r, ...res.item } : r)));
    return res?.item;
  }, [apiClient]);

  const remove = useCallback(async (id) => {
    await apiClient.delete(`/api/profile/education/${id}`);
    setItems((rows) => rows.filter((r) => r.id !== id));
  }, [apiClient]);

  const searchFormulas = useCallback(async (university) => {
    const q = university ? `?university=${encodeURIComponent(university)}` : "";
    const res = await apiClient.get(`/api/profile/cgpa-formulas${q}`);
    return res?.items || [];
  }, [apiClient]);

  return { items, loading, error, reload, create, update, updateSubjects, remove, searchFormulas };
}
