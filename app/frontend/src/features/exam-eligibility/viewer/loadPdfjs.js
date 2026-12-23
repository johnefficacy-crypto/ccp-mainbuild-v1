/* pdf.js, loaded on demand so it stays out of the main bundle (ELIG-UI-1 L2).
 * The worker is emitted as its own file by the bundler. The legacy build is
 * used so older phone browsers can still open a notification. */
let pending = null;

/* Options every getDocument call must carry. `isEvalSupported: false` stops
 * pdf.js compiling font programs with `new Function`, which is how a crafted
 * PDF ran script in older releases (GHSA-wgrm-67xf-hhpq). Kept on whatever the
 * pdf.js version. */
export const SAFE_DOCUMENT_OPTIONS = Object.freeze({ isEvalSupported: false });

export default function loadPdfjs() {
  if (!pending) {
    pending = import(/* webpackChunkName: "pdfjs" */ "pdfjs-dist/legacy/build/pdf.mjs").then((mod) => {
      const pdfjs = mod.default && mod.default.getDocument ? mod.default : mod;
      pdfjs.GlobalWorkerOptions.workerSrc = new URL("pdfjs-dist/legacy/build/pdf.worker.min.mjs", import.meta.url).toString();
      return pdfjs;
    });
  }
  return pending;
}
