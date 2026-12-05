/* pdf.js, loaded on demand so it stays out of the main bundle (ELIG-UI-1 L2).
 * The worker is emitted as its own file by the bundler. */
let pending = null;

export default function loadPdfjs() {
  if (!pending) {
    pending = import(/* webpackChunkName: "pdfjs" */ "pdfjs-dist/build/pdf").then((mod) => {
      const pdfjs = mod.default && mod.default.getDocument ? mod.default : mod;
      pdfjs.GlobalWorkerOptions.workerSrc = new URL("pdfjs-dist/build/pdf.worker.min.js", import.meta.url).toString();
      return pdfjs;
    });
  }
  return pending;
}
