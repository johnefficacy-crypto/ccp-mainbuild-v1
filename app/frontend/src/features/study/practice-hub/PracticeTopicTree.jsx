/**
 * PracticeTopicTree — the subject's topics (parents) and microtopics, one row
 * each: name, the learner's mastery when they have one, a "Suggested" chip on
 * up to three weakest topics, and a Practise button that opens the setup
 * sheet. A row that cannot start is muted, with no button and no reason.
 *
 * Keyboard (WAI-ARIA tree): one row is in the tab order; ↑/↓ move, → opens a
 * parent or steps into it, ← closes it or steps out, Home/End jump, Enter or
 * Space on a practicable row opens the sheet (on a parent with nothing to
 * practise it opens or closes the parent).
 */
import React, { useMemo, useRef, useState } from "react";
import PropTypes from "prop-types";

function flatten(tree, expanded) {
  const rows = [];
  const roots = tree || [];
  roots.forEach((node, i) => {
    const kids = Array.isArray(node.children) ? node.children : [];
    rows.push({
      node,
      level: 1,
      parentId: null,
      hasKids: kids.length > 0,
      pos: i + 1,
      size: roots.length,
    });
    if (kids.length && expanded.has(node.topic_id)) {
      kids.forEach((kid, j) =>
        rows.push({
          node: kid,
          level: 2,
          parentId: node.topic_id,
          hasKids: false,
          pos: j + 1,
          size: kids.length,
        }),
      );
    }
  });
  return rows;
}

/**
 * Parents opened at first render: those holding a suggested or the focused
 * topic, and the focused topic itself when it is a parent (a topic page link
 * to a parent shows its microtopics).
 */
export function initiallyExpanded(tree, ids) {
  const want = new Set((ids || []).filter(Boolean));
  return new Set(
    (tree || [])
      .filter(
        (n) =>
          want.has(n.topic_id) ||
          (n.children || []).some((c) => want.has(c.topic_id)),
      )
      .filter((n) => (n.children || []).length > 0)
      .map((n) => n.topic_id),
  );
}

export default function PracticeTopicTree({
  subjectName,
  tree,
  ready,
  onPractise,
  focusTopicId = null,
}) {
  const byId = useMemo(
    () =>
      Object.fromEntries(
        ((ready && ready.topics) || []).map((t) => [t.topic_id, t]),
      ),
    [ready],
  );
  const suggested = useMemo(
    () => new Set((ready && ready.suggested) || []),
    [ready],
  );
  const [expanded, setExpanded] = useState(() =>
    initiallyExpanded(tree, [
      ...((ready && ready.suggested) || []),
      focusTopicId,
    ]),
  );
  const rows = useMemo(() => flatten(tree, expanded), [tree, expanded]);
  const [activeId, setActiveId] = useState(null);
  const itemRefs = useRef({});

  const current = rows.find((r) => r.node.topic_id === activeId)
    ? activeId
    : rows[0]?.node.topic_id;

  const focusRow = (id) => {
    setActiveId(id);
    const el = itemRefs.current[id];
    if (el && typeof el.focus === "function") el.focus();
  };

  const toggle = (id, open) =>
    setExpanded((prev) => {
      const next = new Set(prev);
      if (open ?? !next.has(id)) next.add(id);
      else next.delete(id);
      return next;
    });

  const practicable = (node) => Boolean(byId[node.topic_id]?.practicable);
  const practise = (node) =>
    onPractise({
      topic_id: node.topic_id,
      name: node.name,
      bands: byId[node.topic_id]?.bands || [],
    });

  const onKeyDown = (event, idx) => {
    const row = rows[idx];
    const id = row.node.topic_id;
    switch (event.key) {
      case "ArrowDown":
        if (idx < rows.length - 1) focusRow(rows[idx + 1].node.topic_id);
        break;
      case "ArrowUp":
        if (idx > 0) focusRow(rows[idx - 1].node.topic_id);
        break;
      case "Home":
        focusRow(rows[0].node.topic_id);
        break;
      case "End":
        focusRow(rows[rows.length - 1].node.topic_id);
        break;
      case "ArrowRight":
        if (row.hasKids && !expanded.has(id)) toggle(id, true);
        else if (row.hasKids && rows[idx + 1])
          focusRow(rows[idx + 1].node.topic_id);
        break;
      case "ArrowLeft":
        if (row.hasKids && expanded.has(id)) toggle(id, false);
        else if (row.parentId) focusRow(row.parentId);
        break;
      case "Enter":
      case " ":
        if (practicable(row.node)) practise(row.node);
        else if (row.hasKids) toggle(id);
        break;
      default:
        return;
    }
    event.preventDefault();
  };

  if (!rows.length) {
    return (
      <p className="text-sm text-slate-500" data-testid="practice-tree-empty">
        Topics for this subject are being prepared.
      </p>
    );
  }

  return (
    <ul
      role="tree"
      aria-label={`${subjectName} topics`}
      className="divide-y divide-slate-100 rounded-xl border border-slate-200 bg-white"
      data-testid="practice-tree"
    >
      {rows.map((row, idx) => {
        const { node } = row;
        const id = node.topic_id;
        const info = byId[id];
        const can = practicable(node);
        const isOpen = expanded.has(id);
        return (
          <li
            key={id}
            role="treeitem"
            aria-level={row.level}
            aria-setsize={row.size}
            aria-posinset={row.pos}
            aria-expanded={row.hasKids ? isOpen : undefined}
            aria-selected={id === current}
            tabIndex={id === current ? 0 : -1}
            ref={(el) => {
              itemRefs.current[id] = el;
            }}
            onFocus={() => setActiveId(id)}
            onKeyDown={(e) => onKeyDown(e, idx)}
            data-testid={`practice-topic-${id}`}
            data-practicable={can ? "true" : "false"}
            className={`flex min-h-[44px] flex-wrap items-center gap-x-2 gap-y-1 px-3 py-1.5 outline-none focus-visible:bg-clay-50 focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-clay-500 ${
              row.level === 2 ? "pl-11 sm:pl-[4.75rem]" : ""
            }`}
          >
            {row.hasKids ? (
              <button
                type="button"
                tabIndex={-1}
                aria-hidden="true"
                onClick={() => toggle(id)}
                className="grid h-11 w-8 shrink-0 place-items-center text-slate-500"
              >
                <span
                  className={`inline-block transition-transform ${isOpen ? "rotate-90" : ""}`}
                >
                  ›
                </span>
              </button>
            ) : row.level === 1 ? (
              <span className="w-8 shrink-0" aria-hidden="true" />
            ) : null}
            <span
              className={`min-w-[9rem] flex-1 text-sm ${can || row.hasKids ? "text-slate-900" : "text-slate-400"} ${
                row.hasKids ? "font-semibold" : ""
              }`}
            >
              {node.name}
            </span>
            {suggested.has(id) || info?.mastery != null || can ? (
              <span className="ml-auto flex shrink-0 items-center gap-2">
                {suggested.has(id) ? (
                  <span
                    className="shrink-0 rounded-full bg-clay-100 px-2 py-0.5 text-[11px] font-medium text-clay-800"
                    data-testid={`practice-suggested-${id}`}
                  >
                    Suggested
                  </span>
                ) : null}
                {info?.mastery != null ? (
                  <span
                    className={`shrink-0 text-xs tabular-nums ${can ? "text-slate-600" : "text-slate-400"}`}
                  >
                    {info.mastery}%
                  </span>
                ) : null}
                {can ? (
                  <button
                    type="button"
                    tabIndex={-1}
                    onClick={() => {
                      setActiveId(id);
                      practise(node);
                    }}
                    className="btn btn-ghost min-h-[44px] shrink-0 px-3 text-xs"
                    data-testid={`practice-start-${id}`}
                  >
                    Practise<span className="sr-only"> {node.name}</span>
                  </button>
                ) : null}
              </span>
            ) : null}
          </li>
        );
      })}
    </ul>
  );
}

const nodeShape = PropTypes.shape({
  topic_id: PropTypes.string.isRequired,
  name: PropTypes.string,
  children: PropTypes.array,
});

PracticeTopicTree.propTypes = {
  subjectName: PropTypes.string.isRequired,
  tree: PropTypes.arrayOf(nodeShape),
  ready: PropTypes.shape({
    topics: PropTypes.arrayOf(
      PropTypes.shape({
        topic_id: PropTypes.string,
        practicable: PropTypes.bool,
        bands: PropTypes.arrayOf(PropTypes.string),
        mastery: PropTypes.number,
      }),
    ),
    suggested: PropTypes.arrayOf(PropTypes.string),
  }),
  onPractise: PropTypes.func.isRequired,
  focusTopicId: PropTypes.string,
};
