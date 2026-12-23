import React, { useCallback, useEffect, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { api } from "../lib/api";
import loadPdfjs, { SAFE_DOCUMENT_OPTIONS } from "../features/exam-eligibility/viewer/loadPdfjs";
import PdfPageView from "../features/exam-eligibility/viewer/PdfPageView";

/* In-app notification viewer (ELIG-UI-1 L2):
 *   /app/exams/:slug/notification/:documentId?page=N&q=<quote>
 * Opens the official PDF at page N and highlights the quoted clause when it
 * can be found. The file is fetched through a short-lived signed URL; the
 * whole document is read once, so a link that expires later does not break
 * paging. pdf.js is a lazy chunk. */

export function clampPage(value, total) {
  const n = parseInt(value, 10);
  if (!Number.isFinite(n) || n < 1) return 1;
  return total ? Math.min(n, total) : n;
}

export default function NotificationViewer() {
  const { slug, documentId } = useParams();
  const [params, setParams] = useSearchParams();
  const quote = params.get("q") || "";
  const wanted = params.get("page");
  const [state, setState] = useState({ status: "loading", meta: null, pdfjs: null, doc: null });
  const [highlighted, setHighlighted] = useState(null);

  useEffect(() => {
    let cancelled = false;
    let loadingTask = null;
    setState({ status: "loading", meta: null, pdfjs: null, doc: null });
    (async () => {
      let meta;
      try {
        meta = await api.get(`/api/exam-intelligence/eligibility-documents/${documentId}/url`);
      } catch (err) {
        if (!cancelled) setState({ status: err && err.status === 404 ? "missing" : "error", meta: null, pdfjs: null, doc: null });
        return;
      }
      try {
        const pdfjs = await loadPdfjs();
        loadingTask = pdfjs.getDocument({ url: meta.url, disableRange: true, disableStream: true, ...SAFE_DOCUMENT_OPTIONS });
        const doc = await loadingTask.promise;
        if (!cancelled) setState({ status: "ready", meta, pdfjs, doc });
      } catch {
        if (!cancelled) setState({ status: "unreadable", meta, pdfjs: null, doc: null });
      }
    })();
    return () => {
      cancelled = true;
      if (loadingTask && loadingTask.destroy) loadingTask.destroy();
    };
  }, [documentId]);

  const total = state.doc ? state.doc.numPages : null;
  const page = clampPage(wanted, total);
  const goTo = (n) => {
    const next = new URLSearchParams(params);
    next.set("page", String(clampPage(n, total)));
    setHighlighted(null);
    setParams(next, { replace: true });
  };
  const onRendered = useCallback((info) => setHighlighted(info.highlighted), []);

  const back = `/app/exam-intelligence/exams/${encodeURIComponent(slug)}#eligibility-rules`;
  const title = (state.meta && state.meta.title) || "Official notification";
  const original = state.meta && state.meta.original_url;

  return (
    <div className="elig-scope max-w-4xl mx-auto px-3 md:px-6 py-4 space-y-3" data-testid="notification-viewer">
      <header className="soft-card rounded-2xl p-4 space-y-2 sticky top-0 z-10">
        <Link to={back} className="text-[13px] link-under">← Back to eligibility</Link>
        <h1 className="font-heading text-lg font-semibold break-words">{title}</h1>
        <div className="flex flex-wrap items-center gap-3 text-[15px]">
          {state.status === "ready" && (
            <>
              <button type="button" className="btn btn-ghost" onClick={() => goTo(page - 1)} disabled={page <= 1} aria-label="Previous page">←</button>
              <span data-testid="viewer-page-label" aria-live="polite">Page {page} of {total}</span>
              <button type="button" className="btn btn-ghost" onClick={() => goTo(page + 1)} disabled={page >= total} aria-label="Next page">→</button>
            </>
          )}
          {original && (
            <a href={original} target="_blank" rel="noopener noreferrer" className="link-under text-[13px] ml-auto" data-testid="viewer-open-original">
              Open original
            </a>
          )}
        </div>
        {quote && state.status === "ready" && (
          <p className="text-[13px] text-foreground" data-testid="viewer-quote">
            {highlighted === false ? "The quoted words are on this page: " : "Highlighted: "}
            <q>{quote}</q>
          </p>
        )}
      </header>

      {state.status === "loading" && <p className="text-[15px] text-foreground" data-testid="viewer-loading">Opening the notification…</p>}
      {state.status === "missing" && <p className="text-[15px] text-foreground" role="alert" data-testid="viewer-missing">This notification is not available here.</p>}
      {state.status === "error" && <p className="text-[15px] text-foreground" role="alert" data-testid="viewer-error">The notification could not be opened right now. Try again in a moment.</p>}
      {state.status === "unreadable" && (
        <p className="text-[15px] text-foreground" role="alert" data-testid="viewer-unreadable">
          This file could not be shown here.{original ? " Use “Open original” above." : ""}
        </p>
      )}
      {state.status === "ready" && (
        <PdfPageView pdfjs={state.pdfjs} doc={state.doc} pageNumber={page} quote={quote} onRendered={onRendered} />
      )}
    </div>
  );
}
