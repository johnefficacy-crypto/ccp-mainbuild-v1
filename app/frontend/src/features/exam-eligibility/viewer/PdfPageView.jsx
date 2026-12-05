import React, { useEffect, useRef, useState } from "react";
import PropTypes from "prop-types";
import { highlightRects, matchQuote } from "./quoteMatch";

/* One PDF page, fitted to the width of its container, with the quoted clause
 * highlighted when it can be found in the page's text layer. */
export default function PdfPageView({ pdfjs, doc, pageNumber, quote, onRendered }) {
  const wrapRef = useRef(null);
  const canvasRef = useRef(null);
  const [rects, setRects] = useState([]);
  const [size, setSize] = useState({ width: 0, height: 0 });
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let cancelled = false;
    let task = null;
    setRects([]);
    setFailed(false);
    (async () => {
      try {
        const page = await doc.getPage(pageNumber);
        if (cancelled) return;
        const base = page.getViewport({ scale: 1 });
        const available = (wrapRef.current && wrapRef.current.clientWidth) || base.width;
        const viewport = page.getViewport({ scale: available / base.width });
        const ratio = Math.min(window.devicePixelRatio || 1, 2);
        const canvas = canvasRef.current;
        canvas.width = Math.floor(viewport.width * ratio);
        canvas.height = Math.floor(viewport.height * ratio);
        setSize({ width: viewport.width, height: viewport.height });
        task = page.render({
          canvasContext: canvas.getContext("2d"), viewport,
          transform: ratio === 1 ? undefined : [ratio, 0, 0, ratio, 0, 0],
        });
        await task.promise;
        if (cancelled) return;
        let found = false;
        if (quote) {
          try {
            const text = await page.getTextContent();
            const hits = matchQuote(text.items, quote);
            if (!cancelled && hits.length) {
              setRects(highlightRects(text.items, hits, viewport, pdfjs.Util));
              found = true;
            }
          } catch {
            /* highlighting is best effort */
          }
        }
        if (!cancelled && onRendered) onRendered({ pageNumber, highlighted: found });
      } catch (err) {
        if (!cancelled && !(err && err.name === "RenderingCancelledException")) setFailed(true);
      }
    })();
    return () => {
      cancelled = true;
      if (task && task.cancel) task.cancel();
    };
  }, [pdfjs, doc, pageNumber, quote, onRendered]);

  return (
    <div ref={wrapRef} className="w-full" data-testid="pdf-page" data-page={pageNumber}>
      {failed && <p role="alert" className="text-[15px] text-foreground">This page could not be drawn.</p>}
      <div className="relative mx-auto" style={{ width: size.width || "100%", height: size.height || undefined }}>
        <canvas
          ref={canvasRef}
          role="img"
          aria-label={`Notification page ${pageNumber}`}
          style={{ width: size.width || "100%", height: size.height || "auto", display: "block" }}
        />
        {rects.map((r, i) => (
          <span
            // eslint-disable-next-line react/no-array-index-key
            key={i}
            data-testid="pdf-highlight"
            aria-hidden="true"
            className="absolute bg-amber-300/40 pointer-events-none rounded-sm"
            style={{ left: r.left, top: r.top, width: r.width, height: r.height }}
          />
        ))}
      </div>
    </div>
  );
}

PdfPageView.propTypes = {
  pdfjs: PropTypes.object.isRequired,
  doc: PropTypes.object.isRequired,
  pageNumber: PropTypes.number.isRequired,
  quote: PropTypes.string,
  onRendered: PropTypes.func,
};
