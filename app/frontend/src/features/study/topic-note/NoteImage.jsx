/**
 * NOTES-IMG-1 — the `image` block of a topic note: a small photo or map that
 * supports the text.
 *
 * The thumbnail sits in the section's flow, never taller than a third of the
 * screen, in a box sized from the block's width and height before anything
 * loads, so the page does not move. Tap or Enter opens a larger view; Escape
 * (or Close, or the backdrop) closes it and focus returns to the thumbnail.
 * Caption and credit are always shown. If the image cannot be loaded, they are
 * all that is shown.
 *
 * The block carries no URL. `NoteMediaContext` says which topic page and note
 * the block belongs to, and `useNoteImage` reads short-lived signed URLs for
 * it. Outside such a context only the caption and credit render.
 */
import React, { createContext, useCallback, useContext, useRef, useState } from "react";
import { createPortal } from "react-dom";
import PropTypes from "prop-types";
import { useFocusTrap } from "../../../shared/a11y/useFocusTrap";
import useNoteImage from "./useNoteImage";

/** `{ topicId, cardCode }` of the note being rendered, or null. */
export const NoteMediaContext = createContext(null);

const THUMB_WIDTH = 480; // the thumbnail rendition is at most this wide

/** Space the thumbnail takes, fixed before it loads. */
export function thumbBoxStyle(width, height) {
  const w = Number(width) > 0 ? Number(width) : 4;
  const h = Number(height) > 0 ? Number(height) : 3;
  const shown = Math.max(1, Math.round((h * Math.min(w, THUMB_WIDTH)) / w));
  return { aspectRatio: `${w} / ${h}`, height: `${shown}px`, maxHeight: "33vh", maxWidth: "100%" };
}

function LargeView({ url, alt, caption, onClose, onLoadError }) {
  const panelRef = useRef(null);
  const closeRef = useRef(null);
  useFocusTrap({ active: true, containerRef: panelRef, onEscape: onClose, initialFocusRef: closeRef });
  // Portalled to <body>: a note can render inside a sheet or a CSS container,
  // which would otherwise trap a fixed overlay.
  return createPortal(
    <div
      ref={panelRef}
      className="fixed inset-0 z-50 flex flex-col overflow-auto bg-black/80 p-3"
      role="dialog"
      aria-modal="true"
      aria-label={alt}
      data-testid="note-image-dialog"
      onClick={onClose}
    >
      <button
        ref={closeRef}
        type="button"
        className="sticky left-0 top-0 mb-2 self-start rounded bg-white px-3 py-1 text-sm font-medium text-gray-900"
        onClick={onClose}
      >
        Close
      </button>
      <img src={url} alt={alt} className="m-auto block max-h-full max-w-full rounded bg-white object-contain" onError={onLoadError} />
      {caption ? <p className="mt-2 text-center text-[13px] text-white">{caption}</p> : null}
    </div>,
    document.body,
  );
}
LargeView.propTypes = {
  url: PropTypes.string.isRequired,
  alt: PropTypes.string,
  caption: PropTypes.string,
  onClose: PropTypes.func.isRequired,
  onLoadError: PropTypes.func,
};

export function ImageBlock({ block }) {
  const media = useContext(NoteMediaContext);
  const { status, thumbUrl, fullUrl, onLoadError } = useNoteImage(media?.topicId, media?.cardCode, block.key);
  const [open, setOpen] = useState(false);
  const triggerRef = useRef(null);
  const close = useCallback(() => {
    setOpen(false);
    triggerRef.current?.focus();
  }, []);

  const box = thumbBoxStyle(block.width, block.height);
  const ready = status === "ready";
  return (
    <figure data-testid={`note-image-${block.key}`}>
      {status === "loading" ? (
        <div className="rounded-md bg-[#F3EADB]" style={box} aria-hidden="true" data-testid={`note-image-space-${block.key}`} />
      ) : null}
      {ready ? (
        <button
          ref={triggerRef}
          type="button"
          className="block cursor-zoom-in overflow-hidden rounded-md bg-transparent p-0"
          style={box}
          onClick={() => setOpen(true)}
          aria-haspopup="dialog"
          title="Enlarge"
          data-testid={`note-image-open-${block.key}`}
        >
          <img
            src={thumbUrl}
            alt={block.alt}
            width={block.width}
            height={block.height}
            loading="lazy"
            decoding="async"
            className="h-full w-full object-contain"
            onError={onLoadError}
          />
        </button>
      ) : null}
      <figcaption className="mt-1 text-[12px] text-clay-700">
        <span className="block text-[13px] text-clay-800">{block.caption}</span>
        <span className="block" data-testid={`note-image-credit-${block.key}`}>
          {block.kind === "map" ? "Map" : "Photo"}: {block.credit}
          {block.licence ? ` · ${block.licence}` : ""}
        </span>
      </figcaption>
      {ready && open ? (
        <LargeView url={fullUrl} alt={block.alt} caption={block.caption} onClose={close} onLoadError={onLoadError} />
      ) : null}
    </figure>
  );
}
ImageBlock.propTypes = {
  block: PropTypes.shape({
    key: PropTypes.string,
    alt: PropTypes.string,
    caption: PropTypes.string,
    credit: PropTypes.string,
    licence: PropTypes.string,
    width: PropTypes.number,
    height: PropTypes.number,
    kind: PropTypes.string,
  }).isRequired,
};
