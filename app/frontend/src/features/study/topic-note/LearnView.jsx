/**
 * NOTES-3 — Learn view of one topic's notes, in server order (N4-g).
 *
 * Per note: title, one-line, reading time, a "Remember" box (prompt and answer
 * both visible), then sections. Anchors come from paths.js: `s-<key>` on a
 * single-note page, `n-<card_code>--s-<key>` when several notes render (each
 * <article> is `n-<card_code>`); a legacy `#s-<key>` on a multi-note page
 * resolves to the first note with that key. The section index is grouped by
 * note, sticky on wide screens and a disclosure on narrow ones.
 * Read-only: nothing here records progress.
 */
import React, { useEffect, useMemo } from "react";
import PropTypes from "prop-types";
import { useLocation } from "react-router-dom";
import { NoteBlockList } from "./NoteBlocks";
import { NoteMediaContext } from "./NoteImage";
import { noteAnchor, resolveHashTarget, sectionAnchor } from "./paths";

export function scrollToHash(hash, notes) {
  if (typeof document === "undefined") return false;
  const id = resolveHashTarget(hash, notes);
  const el = id ? document.getElementById(id) : null;
  if (!el) return false;
  if (typeof el.scrollIntoView === "function") el.scrollIntoView({ block: "start" });
  return true;
}

function IndexLinks({ note, multi }) {
  return (
    <ol className="space-y-1 text-[13px]">
      {note.sections.map((s) => {
        const id = sectionAnchor(note.card_code, s.key, multi);
        return (
          <li key={id}>
            <a href={`#${id}`} className="text-clay-800 underline-offset-2 hover:underline">
              {s.title}
            </a>
          </li>
        );
      })}
    </ol>
  );
}
IndexLinks.propTypes = { note: PropTypes.object.isRequired, multi: PropTypes.bool };

/** One group per note (title → note top), its sections in server order. */
function IndexGroups({ notes }) {
  const multi = notes.length > 1;
  if (!multi) return <IndexLinks note={notes[0]} multi={false} />;
  return (
    <div className="space-y-3">
      {notes.map((note) => (
        <div key={note.card_id} data-testid="note-index-group">
          <a
            href={`#${noteAnchor(note.card_code)}`}
            className="block text-[13px] font-semibold text-clay-900 underline-offset-2 hover:underline"
          >
            {note.title}
          </a>
          <div className="mt-1 pl-2">
            <IndexLinks note={note} multi />
          </div>
        </div>
      ))}
    </div>
  );
}
IndexGroups.propTypes = { notes: PropTypes.array.isRequired };

function SectionIndex({ notes }) {
  return (
    <nav aria-label="Sections" data-testid="note-section-index">
      <details className="rounded-lg border border-[#E7DECB] p-3 lg:hidden">
        <summary className="cursor-pointer text-[13px] font-semibold">Sections</summary>
        <div className="mt-2">
          <IndexGroups notes={notes} />
        </div>
      </details>
      <div className="hidden lg:sticky lg:top-4 lg:block">
        <div className="mb-2 text-[11px] font-semibold uppercase tracking-wide text-clay-700">Sections</div>
        <IndexGroups notes={notes} />
      </div>
    </nav>
  );
}
SectionIndex.propTypes = { notes: PropTypes.array.isRequired };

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

function Note({ note, multi, topicId }) {
  const media = useMemo(
    () => (topicId ? { topicId, cardCode: note.card_code } : null),
    [topicId, note.card_code],
  );
  return (
    <NoteMediaContext.Provider value={media}>
      <article id={noteAnchor(note.card_code)} className="scroll-mt-4 space-y-4" data-testid={`note-${note.card_code}`}>
        <header>
          <h2 className="font-heading text-2xl text-clay-900">{note.title}</h2>
          {note.one_line ? <p className="mt-1 text-[15px] text-clay-800">{note.one_line}</p> : null}
          {note.est_minutes ? (
            <p className="mt-1 text-[12px] text-clay-700">{note.est_minutes} min read</p>
          ) : null}
        </header>
        <RememberBox items={note.remember} />
        {note.sections.map((s) => {
          const id = sectionAnchor(note.card_code, s.key, multi);
          return (
            <section key={id} id={id} className="scroll-mt-4 space-y-3" data-testid="note-section">
              <h3 className="font-heading text-xl text-clay-900">{s.title}</h3>
              <NoteBlockList blocks={s.blocks} />
            </section>
          );
        })}
      </article>
    </NoteMediaContext.Provider>
  );
}
Note.propTypes = { note: PropTypes.object.isRequired, multi: PropTypes.bool, topicId: PropTypes.string };

export default function LearnView({ notes, footer, topicId = null }) {
  const { hash } = useLocation();
  const multi = notes.length > 1;
  useEffect(() => {
    scrollToHash(hash, notes);
  }, [hash, notes]);

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_14rem]" data-testid="learn-view">
      <div className="order-2 space-y-10 lg:order-1">
        {notes.map((note) => (
          <Note key={note.card_id} note={note} multi={multi} topicId={topicId} />
        ))}
        {footer}
      </div>
      <div className="order-1 lg:order-2">
        <SectionIndex notes={notes} />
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
  // The page's topic: lets image blocks read their files (NOTES-IMG-1).
  topicId: PropTypes.string,
};
