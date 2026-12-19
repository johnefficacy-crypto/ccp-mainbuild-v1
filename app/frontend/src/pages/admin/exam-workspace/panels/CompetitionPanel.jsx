import React, { useCallback, useEffect, useState } from "react";
import { useExamWorkspace } from "../ExamWorkspaceContext";
import { api } from "../../../../lib/api";
import CandidateCountsSection from "./CandidateCountsSection";

// Vertical reservation categories (resolutions §OD-1; seed in migration 216).
// Horizontal codes (pwbd_1..pwbd_5, esm — migration 319) are accepted by the
// API but not entered from this quick-entry form; use the CMS or bulk import.
const CATEGORIES = [
  { code: "general", label: "General" },
  { code: "ews", label: "EWS" },
  { code: "obc", label: "OBC" },
  { code: "sc", label: "SC" },
  { code: "st", label: "ST" },
];

function TrustBadge({ status }) {
  const map = {
    pending:          { cls: "badge pending",  text: "pending" },
    needs_correction: { cls: "badge blocker",  text: "needs fix" },
    draft:            { cls: "badge neutral",  text: "draft" },
    verified:         { cls: "badge info",     text: "verified" },
    locked:           { cls: "badge ink",      text: "locked" },
  };
  const b = map[status] || map.pending;
  return <span className={b.cls}>{b.text}</span>;
}

const EI_BASE = "/api/admin/exam-intelligence";
const CMS_BASE = "/api/admin/exam-intelligence-cms";
const STREAMS_BASE = "/api/admin/exam-eligibility/exams";

// EI-VC-2 VC-D6: the basis of every marks value on a cutoff row.
const SCORE_BASES = [
  { value: "raw", label: "Raw marks" },
  { value: "normalised", label: "Normalised marks" },
];

const emptyCutoffRow = () => ({ marks: "", max_marks: "" });
const emptyCutoffMap = () =>
  Object.fromEntries(CATEGORIES.map((c) => [c.code, emptyCutoffRow()]));
const emptyVacancyMap = () => Object.fromEntries(CATEGORIES.map((c) => [c.code, ""]));
// EI-VC-5 (VC-D29 / VC-D30): status keys a cycle-level row carries in metadata.
const VACANCY_BASES = [
  { value: "final", label: "Final (result)" },
  { value: "advertised", label: "Advertised (notification)" },
];
export const CUTOFFS_NOTE_MAX = 300;

const emptyForm = () => ({
  exam_phase_id: "",
  stream_id: "",
  score_basis: "raw",
  vacancies: "",
  vacancy_basis: "final",
  vacancy_by_category: emptyVacancyMap(),
  cutoff_by_category: emptyCutoffMap(),
  cutoffs_not_published: false,
  cutoffs_status_note: "",
  cutoffs_not_published_phases: [],
  difficulty_level: "stable",
  difficulty_basis: "",
  source_url: "",
});

// The metadata status keys for a cycle-level row (absent keys are not sent).
// vacancy_basis only accompanies a vacancy figure; the note is required with
// cutoffs_status; no phase ticked = the whole cycle.
export function statusMetadata(form, hasVacancy) {
  const meta = {};
  if (hasVacancy) meta.vacancy_basis = form.vacancy_basis;
  if (form.cutoffs_not_published) {
    meta.cutoffs_status = "not_published";
    meta.cutoffs_status_note = form.cutoffs_status_note.trim();
    if (form.cutoffs_not_published_phases.length) {
      meta.cutoffs_not_published_phases = [...form.cutoffs_not_published_phases];
    }
  }
  return meta;
}

function distinctPhaseSlugs(phases) {
  const seen = new Map();
  (phases || []).forEach((p) => {
    if (p?.phase_slug && !seen.has(p.phase_slug)) seen.set(p.phase_slug, p.phase_name || p.phase_slug);
  });
  return Array.from(seen, ([slug, name]) => ({ slug, name }));
}

// Lifecycle actions matching the DB transition matrix (migration 216):
// draft -> pending_review -> reviewed -> locked, with locked -> reviewed
// reopen (notes required) and rejected -> draft reset. Publication
// (aspirant visibility) happens at pending_review -> reviewed, NOT at
// reviewed -> locked (reviewed and locked are both published states per
// AGENTS.md "reviewed or locked feed the planner, locked preferred").
const NEXT_ACTION = {
  draft: { to: "pending_review", label: "Submit for review" },
  pending_review: { to: "reviewed", label: "Mark reviewed" },
  reviewed: { to: "locked", label: "Lock" },
  locked: { to: "reviewed", label: "Reopen", requiresNotes: true },
  rejected: { to: "draft", label: "Reset to draft" },
};

const CLAIM_FIELDS = [
  { value: "vacancy_total", label: "Vacancy total" },
  { value: "vacancy_by_category", label: "Vacancy by category" },
  { value: "cutoff_by_category", label: "Cutoff by category" },
  { value: "difficulty_assessment", label: "Difficulty assessment" },
  { value: "competition_pressure_score", label: "Competition pressure score" },
];
const CATEGORY_CLAIMS = new Set(["vacancy_by_category", "cutoff_by_category"]);
const EVIDENCE_KINDS = [
  "official_notification", "official_result", "official_statistics",
  "corrigendum", "official_page", "reviewed_analysis",
];

function EvidencePanel({ metric }) {
  const [items, setItems] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [form, setForm] = useState({
    claim_field: "vacancy_total",
    category: CATEGORIES[0].code,
    evidence_kind: "official_notification",
    evidence_url: "",
    value: "",
    max_marks: "",
    basis: "",
  });
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const d = await api.get(`${EI_BASE}/competition-metrics/${encodeURIComponent(metric.id)}/evidence`);
      setItems(d?.items || []);
    } catch (e) {
      setError(e?.message || "Failed to load evidence");
    } finally {
      setLoading(false);
    }
  }, [metric.id]);

  useEffect(() => { load(); }, [load]);

  async function attach() {
    setSaving(true);
    setError("");
    try {
      let claim_value;
      if (form.claim_field === "cutoff_by_category") {
        claim_value = { marks: Number(form.value) };
        if (form.max_marks !== "") claim_value.max_marks = Number(form.max_marks);
      } else if (form.claim_field === "vacancy_by_category") {
        claim_value = { count: Number(form.value) };
      } else if (form.claim_field === "difficulty_assessment") {
        claim_value = { level: form.value || undefined, basis: form.basis };
      } else {
        claim_value = { [form.claim_field]: Number(form.value) };
      }
      const payload = {
        claim_field: form.claim_field,
        evidence_kind: form.evidence_kind,
        evidence_url: form.evidence_url.trim() || null,
        claim_value,
      };
      if (CATEGORY_CLAIMS.has(form.claim_field)) payload.reservation_category_code = form.category;
      await api.post(`${EI_BASE}/competition-metrics/${encodeURIComponent(metric.id)}/evidence`, payload);
      await load();
    } catch (e) {
      setError(e?.message || "Failed to attach evidence");
    } finally {
      setSaving(false);
    }
  }

  const canAttach = metric.reviewer_status === "draft" || metric.reviewer_status === "pending_review";

  return (
    <div className="card" style={{ marginTop: 6, background: "var(--panel-2, #fafafa)" }} data-testid={`evidence-panel-${metric.id}`}>
      <div className="card-head"><h4 className="oc-title">Evidence</h4></div>
      <div className="card-body">
        {loading && <div>Loading…</div>}
        {error && <div className="err-row">{error}</div>}
        {!loading && (items || []).length === 0 && <div className="text-[12px] text-clay-500">No evidence attached yet.</div>}
        {!loading && (items || []).length > 0 && (
          <ul style={{ fontSize: 12, listStyle: "none", padding: 0, margin: 0 }}>
            {items.map((it) => (
              <li key={it.id} style={{ padding: "4px 0", borderBottom: "1px solid var(--border, #eee)" }}>
                <strong>{it.claim_field}</strong>
                {it.reservation_category_code ? ` (${it.reservation_category_code})` : ""}
                {" — "}
                {it.evidence_kind}
                {it.evidence_url ? (
                  <>
                    {" — "}
                    <a href={it.evidence_url} target="_blank" rel="noreferrer">{it.evidence_url}</a>
                  </>
                ) : null}
                {" — claim: "}
                {JSON.stringify(it.claim_value)}
              </li>
            ))}
          </ul>
        )}
        {canAttach && (
          <div className="row" style={{ gap: 6, flexWrap: "wrap", marginTop: 10 }}>
            <select
              className="input"
              style={{ maxWidth: 190 }}
              value={form.claim_field}
              onChange={(e) => setForm((f) => ({ ...f, claim_field: e.target.value }))}
            >
              {CLAIM_FIELDS.map((c) => <option key={c.value} value={c.value}>{c.label}</option>)}
            </select>
            {CATEGORY_CLAIMS.has(form.claim_field) && (
              <select
                className="input"
                style={{ maxWidth: 110 }}
                value={form.category}
                onChange={(e) => setForm((f) => ({ ...f, category: e.target.value }))}
              >
                {CATEGORIES.map((c) => <option key={c.code} value={c.code}>{c.label}</option>)}
              </select>
            )}
            <select
              className="input"
              style={{ maxWidth: 170 }}
              value={form.evidence_kind}
              onChange={(e) => setForm((f) => ({ ...f, evidence_kind: e.target.value }))}
            >
              {EVIDENCE_KINDS.map((k) => <option key={k} value={k}>{k}</option>)}
            </select>
            <input
              className="input"
              style={{ maxWidth: 220 }}
              placeholder="evidence URL"
              value={form.evidence_url}
              onChange={(e) => setForm((f) => ({ ...f, evidence_url: e.target.value }))}
            />
            {form.claim_field === "difficulty_assessment" ? (
              <>
                <select className="input" style={{ maxWidth: 110 }} value={form.value}
                  onChange={(e) => setForm((f) => ({ ...f, value: e.target.value }))}>
                  <option value="">level</option>
                  <option value="harder">harder</option>
                  <option value="stable">stable</option>
                  <option value="easier">easier</option>
                </select>
                <input className="input" style={{ maxWidth: 220 }} placeholder="basis"
                  value={form.basis} onChange={(e) => setForm((f) => ({ ...f, basis: e.target.value }))} />
              </>
            ) : (
              <input
                className="input"
                style={{ maxWidth: 110 }}
                placeholder={form.claim_field === "cutoff_by_category" ? "marks" : "value"}
                value={form.value}
                onChange={(e) => setForm((f) => ({ ...f, value: e.target.value }))}
              />
            )}
            {form.claim_field === "cutoff_by_category" && (
              <input
                className="input"
                style={{ maxWidth: 120 }}
                placeholder="max marks (optional)"
                value={form.max_marks}
                onChange={(e) => setForm((f) => ({ ...f, max_marks: e.target.value }))}
              />
            )}
            <button className="btn small primary" disabled={saving} onClick={attach}>
              {saving ? "Attaching…" : "Attach evidence"}
            </button>
          </div>
        )}
        {!canAttach && (
          <div className="text-[11px] text-clay-500" style={{ marginTop: 8 }}>
            Evidence is append-only and frozen once this row is reviewed/locked.
          </div>
        )}
      </div>
    </div>
  );
}

export default function CompetitionPanel() {
  const { exam, cycle, phases } = useExamWorkspace();

  const [metrics, setMetrics] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [busyId, setBusyId] = useState(null);

  const [adding, setAdding] = useState(false);
  const [form, setForm] = useState(emptyForm);
  // Streams of this exam (RBI DR-General / DEPR, SSC post groups, ...). A row
  // with no stream is exam-wide. Background read: when it fails the panel
  // still works, offering exam-wide rows only.
  const [streams, setStreams] = useState([]);
  const [savingNew, setSavingNew] = useState(false);
  const isPhaseScoped = !!form.exam_phase_id;
  const [reopenNotes, setReopenNotes] = useState({});
  const [expandedId, setExpandedId] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const qs = new URLSearchParams({ status: "all", limit: "100" });
      if (exam?.id) qs.set("exam_id", exam.id);
      if (cycle?.id) qs.set("cycle_id", cycle.id);
      const d = await api.get(`${EI_BASE}/competition-metrics?${qs}`);
      setMetrics(d?.items || []);
    } catch (e) {
      setError(e?.message || "Failed to load metrics");
    } finally {
      setLoading(false);
    }
  }, [exam?.id, cycle?.id]);

  useEffect(() => { load(); }, [load]);

  useEffect(() => {
    let cancelled = false;
    setStreams([]);
    if (!exam?.id) return undefined;
    api
      .get(`${STREAMS_BASE}/${encodeURIComponent(exam.id)}/streams`)
      .then((d) => !cancelled && setStreams(d?.streams || []))
      .catch(() => !cancelled && setStreams([]));
    return () => {
      cancelled = true;
    };
  }, [exam?.id]);

  async function advanceMetric(metric) {
    const action = NEXT_ACTION[metric.reviewer_status];
    if (!action) return;
    const notes = action.requiresNotes ? (reopenNotes[metric.id] || "").trim() : undefined;
    if (action.requiresNotes && !notes) {
      setError("Reopening a locked row requires reviewer notes.");
      return;
    }
    setBusyId(metric.id);
    setError("");
    try {
      // Competition review uses the draft/pending_review/reviewed/locked/
      // rejected lifecycle enforced server-side by the cms_review_competition_metric
      // RPC (migration 216) — publication happens at pending_review->reviewed;
      // reviewed->locked is a status bump on the already-published row.
      await api.patch(`${EI_BASE}/competition-metrics/${encodeURIComponent(metric.id)}/review`, {
        reviewer_status: action.to,
        ...(notes ? { reviewer_notes: notes } : {}),
      });
      setReopenNotes((n) => ({ ...n, [metric.id]: "" }));
      await load();
    } catch (e) {
      setError(e?.message || "Transition failed");
    } finally {
      setBusyId(null);
    }
  }

  async function saveMetric() {
    if (!form.exam_phase_id && form.cutoffs_not_published && !form.cutoffs_status_note.trim()) {
      setError("Say where the cutoffs were searched: the note is required when cutoffs were not published.");
      return;
    }
    setSavingNew(true);
    setError("");
    try {
      // Allowed fields = _COMPETITION_FIELDS (admin_exam_intel_cms.py).
      // metric_kind is server-derived from exam_phase_id (OD-11): a row with
      // exam_phase_id set is phase_cutoff (owns cutoff/difficulty only); a
      // row without it is cycle_summary (owns vacancy/pressure only) — the
      // two field groups are therefore mutually exclusive here, matching the
      // server-side field-ownership check.
      const payload = {
        exam_id: exam?.id || null,
        exam_cycle_id: cycle?.id || null,
      };
      if (form.stream_id) payload.stream_id = form.stream_id;
      if (form.exam_phase_id) {
        payload.exam_phase_id = form.exam_phase_id;
        payload.score_basis = form.score_basis;
        const cutoff_by_category = {};
        for (const c of CATEGORIES) {
          const row = form.cutoff_by_category[c.code];
          if (row.marks !== "") {
            cutoff_by_category[c.code] = { marks: Number(row.marks) };
            if (row.max_marks !== "") cutoff_by_category[c.code].max_marks = Number(row.max_marks);
          }
        }
        if (Object.keys(cutoff_by_category).length) payload.cutoff_by_category = cutoff_by_category;
        if (form.difficulty_basis.trim()) {
          payload.difficulty_assessment = { level: form.difficulty_level, basis: form.difficulty_basis.trim() };
        }
      } else {
        if (form.vacancies) payload.vacancy_total = parseInt(form.vacancies, 10);
        // applicant_count is NO LONGER written (resolutions §1.2 PR-2 atomic
        // switch / OD-6): the ambiguous legacy volume column is deprecated in
        // place and the write allowlist (_COMPETITION_FIELDS) rejects it. The
        // applied-vs-appeared distinction lives in exam_candidate_counts,
        // edited through a dedicated candidate-count workflow (deferred UI —
        // see PR body). No new applicant_count values are created here.
        const vacancy_by_category = {};
        for (const c of CATEGORIES) {
          const v = form.vacancy_by_category[c.code];
          if (v !== "") vacancy_by_category[c.code] = parseInt(v, 10);
        }
        if (Object.keys(vacancy_by_category).length) payload.vacancy_by_category = vacancy_by_category;
      }
      const sourceUrl = form.source_url.trim();
      const metadata = {
        ...(sourceUrl ? { source_url: sourceUrl } : {}),
        ...(form.exam_phase_id
          ? {}
          : statusMetadata(form, payload.vacancy_total != null || !!payload.vacancy_by_category)),
      };
      if (Object.keys(metadata).length) payload.metadata = metadata;
      await api.post(`${CMS_BASE}/exam-competition-metrics`, {
        reason: "Add competition metric via workspace panel",
        payload,
      });
      setAdding(false);
      setForm(emptyForm());
      await load();
    } catch (e) {
      setError(e?.message || "Failed to save metric");
    } finally {
      setSavingNew(false);
    }
  }

  function setCutoffField(code, field, value) {
    setForm((f) => ({
      ...f,
      cutoff_by_category: { ...f.cutoff_by_category, [code]: { ...f.cutoff_by_category[code], [field]: value } },
    }));
  }

  function setVacancyField(code, value) {
    setForm((f) => ({ ...f, vacancy_by_category: { ...f.vacancy_by_category, [code]: value } }));
  }

  if (!adding && metrics.length === 0 && !loading) {
    return (
      <div className="stack">
        <div className="scrn-head">
          <div className="scrn-tag">Readiness · competition metrics</div>
          <h2 className="oc-title disp" style={{ fontSize: 20, marginTop: 3 }}>Competition</h2>
        </div>
        {error && <div className="err-row">{error}</div>}
        <div className="card" style={{ borderStyle: "dashed" }}>
          <div className="empty" style={{ padding: "34px 18px" }}>
            <div className="empty-title">No competition metric for this cycle</div>
            <div style={{ maxWidth: 440, margin: "0 auto 14px" }}>
              Add vacancy, applicant ratio and cutoff trends. The planner only adapts to a locked
              metric — drafts stay internal.
            </div>
            <button className="btn primary" onClick={() => setAdding(true)}>
              Add competition metric
            </button>
          </div>
        </div>
        <CandidateCountsSection />
      </div>
    );
  }

  return (
    <div className="stack">
      <div className="scrn-head">
        <div>
          <div className="scrn-tag">Readiness · competition metrics</div>
          <h2 className="oc-title disp" style={{ fontSize: 20, marginTop: 3 }}>Competition</h2>
        </div>
        <div className="row" style={{ justifyContent: "flex-end" }}>
          <button className="btn small" onClick={load} disabled={loading}>
            {loading ? "Loading…" : "Refresh"}
          </button>
          {!adding && (
            <button className="btn primary small" onClick={() => setAdding(true)}>
              + Add metric
            </button>
          )}
        </div>
      </div>

      {error && <div className="err-row">{error}</div>}

      {adding && (
        <div className="card">
          <div className="card-head">
            <h4 className="oc-title">New competition metric</h4>
          </div>
          <div className="card-body grid3">
            <div className="field" style={{ gridColumn: "span 2" }}>
              <div className="field-lbl">Phase (leave unset for a cycle-level vacancy row)</div>
              <select
                className="input"
                data-testid="competition-phase-select"
                value={form.exam_phase_id}
                onChange={(e) => setForm((f) => ({ ...f, exam_phase_id: e.target.value }))}
              >
                <option value="">— cycle-level (vacancy / applicants) —</option>
                {(phases || []).map((p) => (
                  <option key={p.id} value={p.id}>{p.phase_name}</option>
                ))}
              </select>
            </div>
            {streams.length > 0 && (
              <div className="field">
                <div className="field-lbl">Stream (leave unset for exam-wide)</div>
                <select
                  className="input"
                  data-testid="competition-stream-select"
                  value={form.stream_id}
                  onChange={(e) => setForm((f) => ({ ...f, stream_id: e.target.value }))}
                >
                  <option value="">— exam-wide —</option>
                  {streams.map((s) => (
                    <option key={s.id} value={s.id}>{s.name || s.stream_key}</option>
                  ))}
                </select>
              </div>
            )}
            {isPhaseScoped && (
              <div className="field">
                <div className="field-lbl">Marks basis</div>
                <select
                  className="input"
                  data-testid="competition-score-basis-select"
                  value={form.score_basis}
                  onChange={(e) => setForm((f) => ({ ...f, score_basis: e.target.value }))}
                >
                  {SCORE_BASES.map((b) => (
                    <option key={b.value} value={b.value}>{b.label}</option>
                  ))}
                </select>
              </div>
            )}
            <div className="field">
              <div className="field-lbl">Source URL</div>
              <input
                className="input"
                placeholder="official URL"
                value={form.source_url}
                onChange={(e) => setForm((f) => ({ ...f, source_url: e.target.value }))}
              />
            </div>
          </div>

          {!isPhaseScoped && (
            <div className="card-body grid3">
              <div className="field">
                <div className="field-lbl">Vacancies (total)</div>
                <input
                  className="input"
                  placeholder="e.g. 1056"
                  value={form.vacancies}
                  onChange={(e) => setForm((f) => ({ ...f, vacancies: e.target.value }))}
                />
              </div>
              <div className="field">
                <label className="field-lbl" htmlFor="competition-vacancy-basis">Vacancy figure</label>
                <select
                  id="competition-vacancy-basis"
                  className="input"
                  data-testid="competition-vacancy-basis-select"
                  value={form.vacancy_basis}
                  onChange={(e) => setForm((f) => ({ ...f, vacancy_basis: e.target.value }))}
                >
                  {VACANCY_BASES.map((b) => (
                    <option key={b.value} value={b.value}>{b.label}</option>
                  ))}
                </select>
              </div>
              <div className="field" style={{ gridColumn: "span 2" }}>
                <div className="field-lbl">Applicants</div>
                <div className="text-[11px] text-clay-500" data-testid="applicant-count-deprecated-note">
                  Applied vs appeared candidate counts are no longer entered here.
                  The ambiguous legacy “applicants” field is deprecated (resolutions
                  §1.2 / OD-6); capture applied/appeared counts as evidence-backed
                  rows in the candidate-count workflow instead.
                </div>
              </div>
              <div className="field" style={{ gridColumn: "span 3" }}>
                <div className="field-lbl">Vacancy by category</div>
                <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
                  {CATEGORIES.map((c) => (
                    <div key={c.code} className="field" style={{ minWidth: 90 }}>
                      <div className="field-lbl">{c.label}</div>
                      <input
                        className="input"
                        data-testid={`vacancy-${c.code}`}
                        placeholder="—"
                        value={form.vacancy_by_category[c.code]}
                        onChange={(e) => setVacancyField(c.code, e.target.value)}
                      />
                    </div>
                  ))}
                </div>
              </div>
              <div className="field" style={{ gridColumn: "span 3" }} data-testid="competition-cutoffs-status">
                <label className="row" style={{ gap: 6, alignItems: "center" }}>
                  <input
                    type="checkbox"
                    data-testid="competition-cutoffs-not-published"
                    checked={form.cutoffs_not_published}
                    onChange={(e) => setForm((f) => ({ ...f, cutoffs_not_published: e.target.checked }))}
                  />
                  <span className="field-lbl" style={{ margin: 0 }}>
                    Cutoffs not published by the conducting body for this cycle
                  </span>
                </label>
                {form.cutoffs_not_published && (
                  <>
                    <label className="field-lbl" htmlFor="competition-cutoffs-note" style={{ marginTop: 6 }}>
                      Where it was searched (required, {CUTOFFS_NOTE_MAX} characters max)
                    </label>
                    <textarea
                      id="competition-cutoffs-note"
                      className="input"
                      data-testid="competition-cutoffs-note"
                      maxLength={CUTOFFS_NOTE_MAX}
                      rows={2}
                      placeholder="e.g. Checked the results page and notices archive on 2026-12-01; no cutoff notice."
                      value={form.cutoffs_status_note}
                      onChange={(e) => setForm((f) => ({ ...f, cutoffs_status_note: e.target.value }))}
                    />
                    {distinctPhaseSlugs(phases).length > 0 && (
                      <div style={{ marginTop: 6 }}>
                        <div className="field-lbl">Only these phases (leave all unticked for the whole cycle)</div>
                        <div className="row" style={{ gap: 10, flexWrap: "wrap" }}>
                          {distinctPhaseSlugs(phases).map((p) => (
                            <label key={p.slug} className="row" style={{ gap: 4, alignItems: "center" }}>
                              <input
                                type="checkbox"
                                data-testid={`competition-cutoffs-phase-${p.slug}`}
                                checked={form.cutoffs_not_published_phases.includes(p.slug)}
                                onChange={(e) =>
                                  setForm((f) => ({
                                    ...f,
                                    cutoffs_not_published_phases: e.target.checked
                                      ? [...f.cutoffs_not_published_phases, p.slug]
                                      : f.cutoffs_not_published_phases.filter((s) => s !== p.slug),
                                  }))
                                }
                              />
                              <span>{p.name}</span>
                            </label>
                          ))}
                        </div>
                      </div>
                    )}
                  </>
                )}
              </div>
            </div>
          )}

          {isPhaseScoped && (
            <div className="card-body">
              <div className="field">
                <div className="field-lbl">Cutoff by category (marks / max marks)</div>
                <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
                  {CATEGORIES.map((c) => (
                    <div key={c.code} className="field" style={{ minWidth: 140 }}>
                      <div className="field-lbl">{c.label}</div>
                      <input
                        className="input"
                        data-testid={`cutoff-marks-${c.code}`}
                        placeholder="marks"
                        value={form.cutoff_by_category[c.code].marks}
                        onChange={(e) => setCutoffField(c.code, "marks", e.target.value)}
                      />
                      <input
                        className="input"
                        style={{ marginTop: 4 }}
                        placeholder="max marks (optional)"
                        value={form.cutoff_by_category[c.code].max_marks}
                        onChange={(e) => setCutoffField(c.code, "max_marks", e.target.value)}
                      />
                    </div>
                  ))}
                </div>
              </div>
              <div className="field" style={{ marginTop: 10 }}>
                <div className="field-lbl">Difficulty assessment (descriptive only — not planner input)</div>
                <div className="row" style={{ gap: 8 }}>
                  <select
                    className="input"
                    style={{ maxWidth: 140 }}
                    value={form.difficulty_level}
                    onChange={(e) => setForm((f) => ({ ...f, difficulty_level: e.target.value }))}
                  >
                    <option value="harder">harder</option>
                    <option value="stable">stable</option>
                    <option value="easier">easier</option>
                  </select>
                  <input
                    className="input"
                    placeholder="basis (8-500 chars, e.g. 'cutoff rose 4th consecutive year')"
                    value={form.difficulty_basis}
                    onChange={(e) => setForm((f) => ({ ...f, difficulty_basis: e.target.value }))}
                  />
                </div>
              </div>
            </div>
          )}

          <div className="card-foot" style={{ justifyContent: "flex-start" }}>
            <button className="btn primary small" onClick={saveMetric} disabled={savingNew}>
              {savingNew ? "Saving…" : "Save as draft"}
            </button>
            <button
              className="btn ghost small"
              onClick={() => { setAdding(false); setError(""); }}
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      {/* D4: Competition metrics are always pre-filtered to this exam (exam_id set in query).
           The "Exam" column is not shown — all rows belong to the current exam context.
           This table is display-only for the exam column; use the Exam selector above to switch exams. */}
      {metrics.length > 0 && (
        <p className="text-[11px] text-clay-500" data-testid="competition-exam-filter-note">
          Showing metrics for this exam only. The exam column is not displayed — all rows are pre-filtered by exam context and cannot be filtered further here.
        </p>
      )}
      {metrics.length > 0 && (
        <div className="card">
          <table className="t">
            <thead>
              <tr>
                <th>Cycle</th>
                <th>Vacancies</th>
                <th>Applicants (legacy)</th>
                <th>Selection rate</th>
                <th>Cutoff</th>
                <th>Difficulty</th>
                <th>Trust</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {metrics.map((m) => {
                // Ratio is NEVER computed client-side (resolutions §0.3 fixes
                // the inverse applicant_count/vacancy_total bug). The server
                // derives selection_rate from a provenance-proven appeared/
                // applied denominator (exam_candidate_counts). When that
                // derived value is present it is authoritative and labelled by
                // its denominator; the raw legacy selection_ratio/applicant_count
                // are shown only as explicitly-labelled legacy values.
                const hasDerivedRate =
                  m.selection_rate != null && m.ratio_denominator;
                const cutoffEntries = Object.entries(m.cutoff_by_category || {});
                const difficulty = m.difficulty_assessment || {};
                const action = NEXT_ACTION[m.reviewer_status];
                const expanded = expandedId === m.id;
                return (
                  <React.Fragment key={m.id}>
                    <tr>
                      <td className="row-sub">{m.exam_cycle_id ?? cycle?.cycle_name ?? "—"}</td>
                      <td className="num">{m.vacancy_total?.toLocaleString() ?? "—"}</td>
                      <td className="num" title="Deprecated legacy volume — ambiguous applied/appeared (resolutions §1.2 / OD-6)">
                        {m.applicant_count != null ? `${m.applicant_count.toLocaleString()} (legacy)` : "—"}
                      </td>
                      <td className="num" data-testid={`selection-rate-${m.id}`}>
                        {hasDerivedRate ? (
                          <span title={`Derived from ${m.ratio_denominator} candidate counts`}>
                            {Number(m.selection_rate).toFixed(6)}
                            <span className="text-[10px] text-clay-500"> ({m.ratio_denominator})</span>
                          </span>
                        ) : m.selection_ratio != null ? (
                          <span title="No provenance-proven denominator yet — legacy value only">
                            {m.selection_ratio} <span className="text-[10px] text-clay-500">(legacy)</span>
                          </span>
                        ) : "—"}
                      </td>
                      <td>
                        {cutoffEntries.length ? (
                          <span className="badge neutral no-dot">
                            {cutoffEntries.map(([code, v]) => `${code}:${v?.marks ?? "—"}`).join(", ")}
                          </span>
                        ) : "—"}
                      </td>
                      <td>
                        {difficulty.level ? (
                          <span className="badge neutral no-dot">{difficulty.level}</span>
                        ) : "—"}
                      </td>
                      <td><TrustBadge status={m.reviewer_status ?? "pending"} /></td>
                      <td style={{ textAlign: "right" }}>
                        <div className="row" style={{ justifyContent: "flex-end", gap: 6, flexWrap: "wrap" }}>
                          <button
                            className="btn small"
                            onClick={() => setExpandedId(expanded ? null : m.id)}
                          >
                            {expanded ? "Hide evidence" : "Evidence"}
                          </button>
                          {action?.requiresNotes && (
                            <input
                              className="input"
                              style={{ maxWidth: 140 }}
                              placeholder="reopen notes (required)"
                              value={reopenNotes[m.id] || ""}
                              onChange={(e) => setReopenNotes((n) => ({ ...n, [m.id]: e.target.value }))}
                            />
                          )}
                          {action && (
                            <button
                              className="btn small primary"
                              disabled={busyId === m.id}
                              onClick={() => advanceMetric(m)}
                            >
                              {busyId === m.id ? "…" : action.label}
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                    {expanded && (
                      <tr>
                        <td colSpan={8}><EvidencePanel metric={m} /></td>
                      </tr>
                    )}
                  </React.Fragment>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      <CandidateCountsSection />
    </div>
  );
}
