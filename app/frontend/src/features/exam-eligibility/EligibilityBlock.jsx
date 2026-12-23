import React, { useId, useState } from "react";
import PropTypes from "prop-types";
import { Link } from "react-router-dom";
import { Pill } from "../../shared/ui/studyos";
import { profileFieldHref } from "../profile/profileDeepLink";
import { RULE_TITLE, formatIsoDate, ruleSummary, sourceLabel } from "./ruleText";
import { notificationHref } from "./requirementsText";
import { blockExamples, blockSource, layoutBlock } from "./blocks";

/* ELIG-UI-3: one question, one block (D-A). A block is a heading, the
 * aspirant's own lines, a two-column table (or a sentence when there is one
 * value), one source line, and two toggles: "Exact wording" (the verbatim
 * quotes and plain-words explainers) and "Example" (the worked examples).
 * Nothing here decides a value; it lays out what the payloads say. */

export const ADD_CATEGORY_ROW = "Add your category to see your row";

function RowMarks({ row, cycleName }) {
  const changed = row.rules.filter((r) => r.changed_since_previous === true);
  return (
    <>
      {row.desirable && <> <Pill tone="outline">Desirable</Pill></>}
      {changed.length > 0 && (
        <span data-testid={`rule-changed-${changed[0].id}`}> <Pill tone="outline">Changed in {cycleName || "this notification"}</Pill></span>
      )}
    </>
  );
}
RowMarks.propTypes = { row: PropTypes.object.isRequired, cycleName: PropTypes.string };

function RowDetails({ row }) {
  return (
    <>
      {row.rules.filter((r) => (r.notes || []).length > 0).map((r) => (
        <ul key={`n-${r.id}`} className="elig-secondary list-disc pl-5" data-testid={`rule-notes-${r.id}`}>
          {r.notes.map((n) => <li key={n}>{n}.</li>)}
        </ul>
      ))}
      {row.rules.filter((r) => r.changed_since_previous === true).map((r) => {
        const before = r.previous_value ? ruleSummary({ ...r, ...r.previous_value, plain_text: r.previous_value.plain_text }) : null;
        return (
          <p key={`p-${r.id}`} className="elig-secondary" data-testid={`rule-previous-${r.id}`}>
            {before ? `Previously: ${before}` : "Not in the previous notification."}
          </p>
        );
      })}
      {row.rules.filter((r) => r.cutoff_date).slice(0, 1).map((r) => (
        <p key={`c-${r.id}`} className="elig-secondary">Reckoned on {formatIsoDate(r.cutoff_date)}.</p>
      ))}
    </>
  );
}
RowDetails.propTypes = { row: PropTypes.object.isRequired };

/** Exact wording: every rule of the block with its verbatim quote (when there
 * is one), its clause and page, and a link to that page in the viewer. */
function ExactWording({ rules, slug, extra }) {
  const sourced = rules.filter((r) => r.source || r.clause_ref);
  const explained = [...new Map(rules.filter((r) => r.explainer).map((r) => [r.explainer, r])).values()];
  return (
    <div className="space-y-3">
      {sourced.map((r) => {
        const href = notificationHref(slug, r.source);
        const ref = [r.clause_ref, sourceLabel(r.source)].filter(Boolean).join(" · ");
        return (
          <blockquote key={r.id} className="border-l-2 border-border pl-3" data-testid={r.source?.quote ? `rule-quote-${r.id}` : `rule-ref-${r.id}`}>
            {r.source?.quote ? <q>{r.source.quote}</q> : <span className="font-medium">{RULE_TITLE[r.rule_type] || r.rule_type}</span>}
            <span className="elig-secondary block">
              {ref}
              {href && <>{ref ? " · " : ""}<Link to={href} className="elig-link">See it in the notification</Link></>}
            </span>
          </blockquote>
        );
      })}
      {explained.length > 0 && (
        <div data-testid="block-explainers">
          <p className="font-medium">In plain words</p>
          <ul className="list-disc pl-5 space-y-1">
            {explained.map((r) => <li key={r.id}>{r.explainer}</li>)}
          </ul>
        </div>
      )}
      {extra}
    </div>
  );
}
ExactWording.propTypes = { rules: PropTypes.array.isRequired, slug: PropTypes.string, extra: PropTypes.node };

function Toggle({ id, label, openLabel, children, testid }) {
  const [open, setOpen] = useState(false);
  const bodyId = `${useId()}-${id}`;
  return (
    <>
      <button
        type="button"
        className="elig-link"
        aria-expanded={open}
        aria-controls={bodyId}
        onClick={() => setOpen((x) => !x)}
        data-testid={testid}
      >
        {open ? openLabel : label}
      </button>
      {open && <div id={bodyId} className="basis-full mt-2" data-testid={`${testid}-body`}>{children}</div>}
    </>
  );
}
Toggle.propTypes = {
  id: PropTypes.string.isRequired, label: PropTypes.string.isRequired, openLabel: PropTypes.string.isRequired,
  children: PropTypes.node, testid: PropTypes.string.isRequired,
};

/** The single source line: "Para 3(IV), pp. 14–15 · Open notice · Exact wording", plus "Example". */
export function SourceLine({ id, slug, rules, sources = [], extraWording = null }) {
  const src = blockSource(slug, [...rules, ...sources]);
  const hasWording = rules.some((r) => r.source || r.clause_ref || r.explainer) || Boolean(extraWording);
  const examples = blockExamples(rules);
  if (!src && !hasWording && !examples.length) return null;
  return (
    <div className="elig-secondary flex flex-wrap items-baseline gap-x-2 gap-y-1" data-testid={`elig-source-${id}`}>
      {src?.text && <span data-testid={`elig-source-${id}-ref`}>{src.text}</span>}
      {src?.href && (
        <>
          <span aria-hidden="true">·</span>
          <Link to={src.href} className="elig-link" data-testid={`elig-source-${id}-open`}>Open notice</Link>
        </>
      )}
      {hasWording && (
        <>
          <span aria-hidden="true">·</span>
          <Toggle id={`${id}-wording`} label="Exact wording" openLabel="Hide exact wording" testid={`elig-wording-${id}`}>
            <ExactWording rules={rules} slug={slug} extra={extraWording} />
          </Toggle>
        </>
      )}
      {examples.length > 0 && (
        <>
          <span aria-hidden="true">·</span>
          <Toggle id={`${id}-example`} label="Example" openLabel="Hide example" testid={`elig-example-${id}`}>
            <ul className="space-y-1">{examples.map((e) => <li key={e}>{e}</li>)}</ul>
          </Toggle>
        </>
      )}
    </div>
  );
}
SourceLine.propTypes = {
  id: PropTypes.string.isRequired, slug: PropTypes.string, rules: PropTypes.array.isRequired,
  sources: PropTypes.array, extraWording: PropTypes.node,
};

/** One row of a two-column table; `you` adds the highlight and "· you". */
export function TableRow({ head, you = false, testid, ruleIds = [], children }) {
  return (
    <tr className={`border-t border-border align-top ${you ? "elig-you-row" : ""}`} data-testid={testid} data-you={you ? "true" : undefined} data-rule-ids={ruleIds.join(" ") || undefined}>
      <th scope="row" className="py-2 pr-3 text-left font-medium">
        {head}
        {you && <span className="elig-you-mark" data-testid="elig-you"> · you</span>}
      </th>
      <td className="py-2">{children}</td>
    </tr>
  );
}
TableRow.propTypes = {
  head: PropTypes.node.isRequired, you: PropTypes.bool, testid: PropTypes.string, ruleIds: PropTypes.array, children: PropTypes.node,
};

export function BlockTable({ caption, columns, children, testid }) {
  return (
    <table className="elig-table" data-testid={testid}>
      <caption className="sr-only">{caption}</caption>
      <thead>
        <tr className="text-left">
          {columns.map((c) => <th key={c} scope="col" className="elig-secondary pb-1 pr-3 font-medium">{c}</th>)}
        </tr>
      </thead>
      <tbody>{children}</tbody>
    </table>
  );
}
BlockTable.propTypes = { caption: PropTypes.string.isRequired, columns: PropTypes.array.isRequired, children: PropTypes.node, testid: PropTypes.string };

const ADD_ROW_TEXT = {
  domicile_state: "Add your state of domicile to see your row",
  state_category: "Add your state reservation category to see your row",
};

export function AddCategoryLine({ id, field = "category" }) {
  return (
    <p className="elig-secondary" data-testid={`elig-add-category-${id}`}>
      <Link to={profileFieldHref(field)} className="elig-link">{ADD_ROW_TEXT[field] || ADD_CATEGORY_ROW}</Link>
    </p>
  );
}
AddCategoryLine.propTypes = { id: PropTypes.string.isRequired, field: PropTypes.string };

/** A block's rows: sentences, then one table (or a sentence for a single row). */
export function BlockRows({ id, title, rules, cycleName = null, applied = null, hasCategory = true, tableTestid = null }) {
  const { sentences, table, columns } = layoutBlock(rules);
  const youOn = Boolean(applied) && hasCategory;
  const isYou = (row) => youOn && row.ruleIds.some((rid) => applied.has(rid));
  return (
    <>
      {sentences.map((row) => (
        <div key={row.key} data-testid={`rule-${row.ruleIds[0]}`} data-rule-ids={row.ruleIds.join(" ")}>
          <p>{row.value}<RowMarks row={row} cycleName={cycleName} /></p>
          <RowDetails row={row} />
        </div>
      ))}
      {table.length === 1 && (
        <div
          className={isYou(table[0]) ? "elig-you-row px-2 -mx-2 rounded-md" : undefined}
          data-testid={`rule-${table[0].ruleIds[0]}`}
          data-rule-ids={table[0].ruleIds.join(" ")}
          data-you={isYou(table[0]) ? "true" : undefined}
        >
          <p>
            <span className="font-medium">{table[0].head}:</span> {table[0].value}
            {isYou(table[0]) && <span className="elig-you-mark" data-testid="elig-you"> · you</span>}
            <RowMarks row={table[0]} cycleName={cycleName} />
          </p>
          <RowDetails row={table[0]} />
        </div>
      )}
      {table.length > 1 && (
        <BlockTable caption={title} columns={columns} testid={tableTestid || `elig-table-${id}`}>
          {table.map((row) => (
            <TableRow
              key={row.key}
              head={<>{row.head}<RowMarks row={row} cycleName={cycleName} /></>}
              you={isYou(row)}
              testid={`rule-${row.ruleIds[0]}`}
              ruleIds={row.ruleIds}
            >
              {row.value}
              <RowDetails row={row} />
            </TableRow>
          ))}
        </BlockTable>
      )}
    </>
  );
}
BlockRows.propTypes = {
  id: PropTypes.string.isRequired, title: PropTypes.string.isRequired, rules: PropTypes.array.isRequired, cycleName: PropTypes.string,
  applied: PropTypes.instanceOf(Set), hasCategory: PropTypes.bool, tableTestid: PropTypes.string,
};

/**
 * A block built from verified rules. `applied` is the set of rule ids the
 * requirements endpoint applied; `hasCategory` decides between "· you" and
 * the "Add your category" line. `rowRules` (default: `rules`) are laid out as
 * rows; `rules` feed the source line and its toggles.
 */
export default function EligibilityBlock({
  id, title, slug, rules = [], rowRules = null, cycleName = null, applied = null, hasCategory = true, children = null, after = null,
  emptyText = null, sources = [], extraWording = null, tableTestid = null,
}) {
  const laid = rowRules || rules;
  const { table } = layoutBlock(laid);
  const perCategory = table.some((row) => row.kind !== "all" && row.kind !== "other");
  return (
    <section className="soft-card rounded-2xl px-5 py-4 space-y-3" data-testid={`elig-section-${id}`} aria-labelledby={`elig-h-${id}`}>
      <h4 className="font-heading text-[18px] font-semibold" id={`elig-h-${id}`}>{title}</h4>
      {children}
      <BlockRows id={id} title={title} rules={laid} cycleName={cycleName} applied={applied} hasCategory={hasCategory} tableTestid={tableTestid} />
      {!rules.length && emptyText && <p data-testid={`elig-empty-${id}`}>{emptyText}</p>}
      {perCategory && !hasCategory && <AddCategoryLine id={id} />}
      {after}
      <SourceLine id={id} slug={slug} rules={rules} sources={sources} extraWording={extraWording} />
    </section>
  );
}

EligibilityBlock.propTypes = {
  id: PropTypes.string.isRequired, title: PropTypes.string.isRequired, slug: PropTypes.string, rules: PropTypes.array,
  rowRules: PropTypes.array, cycleName: PropTypes.string, applied: PropTypes.instanceOf(Set), hasCategory: PropTypes.bool,
  children: PropTypes.node, after: PropTypes.node, emptyText: PropTypes.string, sources: PropTypes.array, extraWording: PropTypes.node,
  tableTestid: PropTypes.string,
};
