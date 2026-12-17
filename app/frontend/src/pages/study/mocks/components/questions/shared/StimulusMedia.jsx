import React, { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import PropTypes from "prop-types";
import useStimulusMedia from "../../../../../../lib/hooks/useStimulusMedia";

/**
 * The alt text of a media stimulus, shown as text. Used whenever the image
 * itself cannot be shown, so the reference is never blank or unreadable.
 */
export function MediaAltText({ alt, index }) {
  return (
    <div
      className="mt-1 text-sm italic text-gray-600"
      data-testid={`question-stimulus-media-fallback-${index}`}
      role="img"
      aria-label={alt}
    >
      {alt}
    </div>
  );
}

MediaAltText.propTypes = { alt: PropTypes.string, index: PropTypes.number.isRequired };

/**
 * StimulusMedia — one image, chart or diagram stimulus (MEDIA-1).
 *
 * Fetches a short-lived signed URL when it mounts (a stimulus mounts when its
 * question shows) and renders the image to fit its column. Tapping it opens it
 * at full size, which is how a dense chart stays readable on a narrow screen.
 * The full-size view is portalled to `document.body`: the practice shell is a
 * CSS container, which would otherwise trap a fixed overlay inside the panel.
 * The alt text is the `<img alt>` and is shown as text if the image cannot be
 * loaded.
 */
export default function StimulusMedia({ attemptId, mediaRef, alt, index }) {
  const { status, url, onLoadError } = useStimulusMedia(attemptId, mediaRef);
  const [zoomed, setZoomed] = useState(false);

  useEffect(() => {
    if (!zoomed) return undefined;
    const onKey = (e) => e.key === "Escape" && setZoomed(false);
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [zoomed]);

  if (status === "failed") return <MediaAltText alt={alt} index={index} />;
  if (status !== "ready") {
    return (
      <div className="mt-1 text-sm text-gray-500" role="status" data-testid={`question-stimulus-media-loading-${index}`}>
        Loading image…
      </div>
    );
  }
  return (
    <>
      <button
        type="button"
        className="mt-1 block w-full cursor-zoom-in rounded bg-transparent p-0 text-left"
        onClick={() => setZoomed(true)}
        aria-haspopup="dialog"
        title="Enlarge"
        data-testid={`question-stimulus-media-zoom-${index}`}
      >
        <img
          src={url}
          alt={alt}
          className="h-auto max-w-full rounded"
          data-testid={`question-stimulus-media-${index}`}
          onError={onLoadError}
        />
      </button>
      {zoomed && createPortal(
        <div
          className="fixed inset-0 z-50 overflow-auto bg-black/80 p-3"
          role="dialog"
          aria-modal="true"
          aria-label={alt}
          data-testid={`question-stimulus-media-dialog-${index}`}
          onClick={() => setZoomed(false)}
        >
          <button
            type="button"
            // eslint-disable-next-line jsx-a11y/no-autofocus
            autoFocus
            className="sticky left-0 top-0 mb-2 rounded bg-white px-3 py-1 text-sm font-medium text-gray-900"
            onClick={() => setZoomed(false)}
          >
            Close
          </button>
          <img src={url} alt={alt} className="block max-w-none rounded bg-white" onError={onLoadError} />
        </div>,
        document.body,
      )}
    </>
  );
}

StimulusMedia.propTypes = {
  attemptId: PropTypes.string.isRequired,
  mediaRef: PropTypes.string.isRequired,
  alt: PropTypes.string,
  index: PropTypes.number.isRequired,
};
