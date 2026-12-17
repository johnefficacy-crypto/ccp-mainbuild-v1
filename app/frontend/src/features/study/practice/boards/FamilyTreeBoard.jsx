/**
 * FamilyTreeBoard — draw the family from the statements (IPL-8, P16).
 *
 * The learner adds links (parent of / spouse of) with two pickers and a
 * button, removes them, and marks genders; the tree draws by generation.
 * All controls are native, so the board works from the keyboard. After a
 * check the reviewed tree shows beside the learner's.
 */
import React, { useState } from "react";
import PropTypes from "prop-types";

const KIND_WORD = { parent: "is a parent of", spouse: "is married to" };
const G_WORD = { M: "male", F: "female" };

/** Generation per person: parents one row above their children. */
export function generations(persons, links) {
  const parents = {};
  persons.forEach((p) => {
    parents[p] = [];
  });
  links.filter((l) => l.kind === "parent").forEach((l) => parents[l.b]?.push(l.a));
  const depth = {};
  const visit = (p, seen = new Set()) => {
    if (depth[p] != null) return depth[p];
    if (seen.has(p)) return 0;
    seen.add(p);
    const d = parents[p].length ? Math.max(...parents[p].map((q) => visit(q, seen) + 1)) : 0;
    depth[p] = d;
    return d;
  };
  persons.forEach((p) => visit(p));
  // Spouses share a generation.
  links.filter((l) => l.kind === "spouse").forEach((l) => {
    const d = Math.max(depth[l.a] ?? 0, depth[l.b] ?? 0);
    depth[l.a] = d;
    depth[l.b] = d;
  });
  const rows = [];
  persons.forEach((p) => {
    (rows[depth[p] || 0] = rows[depth[p] || 0] || []).push(p);
  });
  return rows.filter(Boolean);
}

function Tree({ persons, links, genders, label, testId }) {
  return (
    <div className="bd-tree" aria-label={label} data-testid={testId}>
      {generations(persons, links).map((row, i) => (
        <div key={i} className="bd-tree-row">
          {row.map((p) => (
            <span key={p} className="bd-chip bd-chip--static">
              {p}
              {genders[p] ? ` (${genders[p]})` : ""}
            </span>
          ))}
        </div>
      ))}
      <ul className="bd-links">
        {links.map((l, i) => (
          <li key={i}>
            {l.a} {KIND_WORD[l.kind]} {l.b}
          </li>
        ))}
      </ul>
    </div>
  );
}

Tree.propTypes = {
  persons: PropTypes.arrayOf(PropTypes.string).isRequired,
  links: PropTypes.arrayOf(PropTypes.object).isRequired,
  genders: PropTypes.object.isRequired,
  label: PropTypes.string.isRequired,
  testId: PropTypes.string,
};

export default function FamilyTreeBoard({ tool, disabled, revealed }) {
  const [links, setLinks] = useState([]);
  const [genders, setGenders] = useState({});
  const [draft, setDraft] = useState({ a: tool.persons[0], kind: "parent", b: tool.persons[1] });
  const tree = revealed?.tree;

  const add = () => {
    if (draft.a === draft.b) return;
    if (links.some((l) => l.a === draft.a && l.b === draft.b && l.kind === draft.kind)) return;
    setLinks((ls) => [...ls, { ...draft }]);
  };

  return (
    <div className="bd-family" data-testid="bd-family">
      <ol className="bd-statements">
        {tool.statements.map((s, i) => (
          <li key={i}>{s}</li>
        ))}
      </ol>
      <div className="bd-row" role="group" aria-label="Add a link">
        <select aria-label="First person" value={draft.a} disabled={disabled} onChange={(e) => setDraft({ ...draft, a: e.target.value })}>
          {tool.persons.map((p) => (
            <option key={p}>{p}</option>
          ))}
        </select>
        <select aria-label="Relation" value={draft.kind} disabled={disabled} onChange={(e) => setDraft({ ...draft, kind: e.target.value })}>
          <option value="parent">is a parent of</option>
          <option value="spouse">is married to</option>
        </select>
        <select aria-label="Second person" value={draft.b} disabled={disabled} onChange={(e) => setDraft({ ...draft, b: e.target.value })}>
          {tool.persons.map((p) => (
            <option key={p}>{p}</option>
          ))}
        </select>
        <button type="button" className="ps-btn" disabled={disabled || draft.a === draft.b} onClick={add} data-testid="bd-family-add">
          Add link
        </button>
      </div>
      <div className="bd-row" role="group" aria-label="Genders">
        {tool.persons.map((p) => (
          <label key={p} className="bd-radio">
            {p}
            <select
              aria-label={`${p} gender`}
              value={genders[p] || ""}
              disabled={disabled}
              onChange={(e) => setGenders((g) => ({ ...g, [p]: e.target.value }))}
            >
              <option value="">?</option>
              <option value="M">male</option>
              <option value="F">female</option>
            </select>
          </label>
        ))}
      </div>
      <Tree
        persons={tool.persons}
        links={links}
        genders={Object.fromEntries(Object.entries(genders).filter(([, v]) => v).map(([k, v]) => [k, G_WORD[v]]))}
        label="Your tree"
        testId="bd-family-mine"
      />
      {links.length > 0 && !disabled && (
        <div className="bd-row">
          {links.map((l, i) => (
            <button
              key={i}
              type="button"
              className="ps-btn"
              aria-label={`Remove: ${l.a} ${KIND_WORD[l.kind]} ${l.b}`}
              onClick={() => setLinks((ls) => ls.filter((_, j) => j !== i))}
            >
              Remove {l.a}–{l.b}
            </button>
          ))}
        </div>
      )}
      {tree && (
        <Tree
          persons={tool.persons}
          links={[
            ...(tree.parents || []).map((e) => ({ a: e.parent, kind: "parent", b: e.child })),
            ...(tree.spouses || []).map(([a, b]) => ({ a, kind: "spouse", b })),
          ]}
          genders={Object.fromEntries(Object.entries(tree.genders || {}).map(([k, v]) => [k, G_WORD[v]]))}
          label="The family"
          testId="bd-family-reveal"
        />
      )}
    </div>
  );
}

FamilyTreeBoard.propTypes = {
  tool: PropTypes.shape({
    persons: PropTypes.arrayOf(PropTypes.string).isRequired,
    statements: PropTypes.arrayOf(PropTypes.string).isRequired,
  }).isRequired,
  disabled: PropTypes.bool,
  revealed: PropTypes.object,
};
