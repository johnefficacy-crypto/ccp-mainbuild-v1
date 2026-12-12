/**
 * NOTES-3 — Learn view of one topic's notes, in server order (N4-g).
 *
 * Per note: title, one-line, reading time, a "Remember" box (prompt and answer
 * both visible), then sections. Each section has DOM id `s-<key>` so
 * `#s-<key>` deep links land on it. A sticky section index sits beside the
 * notes on wide screens and collapses into a disclosure on narrow ones.
 * Read-only: nothing here records progress.
 */
import React, { useEffect, useMemo } from "react";
import PropTypes from "prop-types";
import { useLocation } from "react-router-dom";
import { NoteBlockList } from "./NoteBlocks";

/** `s-<key>`; a key already used by an earlier note gets the card code too. */
export function sectionAnchors(notes) {
  const used = new Set();
  return (notes || []).map((note) =>
    (note.sections || []).map((s) => {
      let id = `s-${s.key}`;
      if (used.has(id)) id = `s-${note.card_code}-${s.key}`;
      used.add(id);
      return id;
    }),
  );
}

export function scrollToHash(hash) {
  if (!hash || hash.length < 2 || typeof document === "undefined") return false;
  const el = document.getElementById(decodeURIComponent(hash.slice(1)));
  if (!el) return false;
  if (typeof el.scrollIntoView === "function") el.scrollIntoView({ block: "start" });
  return true;
}

function SectionIndex({ notes, anchors }) {
  const links = (
    <ol className="space-y-1 text-[13px]">
      {notes.map((note, n) =>
        note.sections.map((s, i) => (
          <li key={anchors[n][i]}>
            <a href={`#${anchors[n][i]}`} className="text-clay-800 underline-offset-2 hover:underline">
              {s.title}
            </a>
          </li>
        )),
      )}
    </ol>
  );
  return (
    <nav aria-label="Sections" data-testid="note-section-index">
      <details className="rounded-lg border border-[#E7DECB] p-3 lg:hidden">
        <summary className="cursor-pointer text-[13px] font-semibold">Sections</summary>
        <div className="mt-2">{links}</div>
      </details>
      <div className="hidden lg:sticky lg:top-4 lg:block">
        <div className="mb-2 text-[11px] font-semibold uppercase tracking-wide text-clay-700">Sections</div>
        {links}
      </div>
    </nav>
  );
}
SectionIndex.propTypes = { notes: PropTypes.array.isRequired, anchors: PropTypes.array.isRequired };

function RememberBox({ items }) {
  if (!items?.length) return null;
  return (
    <aside className="rounded-lg border border-[#E7DECB] bg-[#FBF7EF] p-3" data-testid="note-remember">
      <h3 className="text-[11px] font-semibold uppercase tracking-wide text-clay-700">Remember</h3>
      <dl className="mt-2 space-y-2">
        {items.map((r) => (
          <div key={r.key}>
            <dt className="text-[14px] font-medium text-clay-900">{r.prompt}</dt>
            <dd className="text-[14px] text-clay-800">{r.answer}</dd>
          </div>
        ))}
      </dl>
    </aside>
  );
}
RememberBox.propTypes = { items: PropTypes.array };

function Note({ note, anchors }) {
  return (
    <article className="space-y-4" data-testid={`note-${note.card_code}`}>
      <header>
        <h2 className="font-heading text-2xl text-clay-900">{note.title}</h2>
        {note.one_line ? <p className="mt-1 text-[15px] text-clay-800">{note.one_line}</p> : null}
        {note.est_minutes ? (
          <p className="mt-1 text-[12px] text-clay-700">{note.est_minutes} min read</p>
        ) : null}
      </header>
      <RememberBox items={note.remember} />
      {note.sections.map((s, i) => (
        <section key={anchors[i]} id={anchors[i]} className="scroll-mt-4 space-y-3" data-testid="note-section">
          <h3 className="font-heading text-xl text-clay-900">{s.title}</h3>
          <NoteBlockList blocks={s.blocks} />
        </section>
      ))}
    </article>
  );
}
Note.propTypes = { note: PropTypes.object.isRequired, anchors: PropTypes.array.isRequired };

export default function LearnView({ notes, footer }) {
  const { hash } = useLocation();
  const anchors = useMemo(() => sectionAnchors(notes), [notes]);
  useEffect(() => {
    scrollToHash(hash);
  }, [hash, notes]);

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_14rem]" data-testid="learn-view">
      <div className="order-2 space-y-10 lg:order-1">
        {notes.map((note, n) => (
          <Note key={note.card_id} note={note} anchors={anchors[n]} />
        ))}
        {footer}
      </div>
      <div className="order-1 lg:order-2">
        <SectionIndex notes={notes} anchors={anchors} />
      </div>
    </div>
  );
}
LearnView.propTypes = {
  notes: PropTypes.arrayOf(
    PropTypes.shape({
      card_id: PropTypes.string,
      card_code: PropTypes.string,
      title: PropTypes.string,
      one_line: PropTypes.string,
      est_minutes: PropTypes.number,
      remember: PropTypes.array,
      sections: PropTypes.array,
    }),
  ).isRequired,
  footer: PropTypes.node,
};
