/**
 * NOTES-3 — renderer for `ccp.topic_note/v1` blocks: one component per block
 * type, looked up in BLOCK_COMPONENTS. An unknown type renders nothing and is
 * reported with console.warn.
 *
 * Text goes through MathRenderer → MarkdownSafe (the existing sanitised
 * markdown + lazy KaTeX path). The only other raw HTML is an svg_figure, after
 * sanitizeSvg (its own allowlist; the markdown allowlist is untouched).
 * `mcq_angles.question_refs` are never rendered (the server strips them too).
 * An `image` block (NOTES-IMG-1) is NoteImage.jsx; it needs a NoteMediaContext.
 */
import React from "react";
import PropTypes from "prop-types";
import MathRenderer from "../../../pages/study/mocks/components/questions/shared/MathRenderer";
import { sanitizeSvg } from "./svgSanitize";
import { ImageBlock } from "./NoteImage";

const T = PropTypes.string;
const Md = ({ text, inline = false, className }) =>
  text ? <MathRenderer text={text} inline={inline} className={className} /> : null;
Md.propTypes = { text: T, inline: PropTypes.bool, className: T };

const LABEL = "text-[11px] font-semibold uppercase tracking-wide text-clay-700";

export function ParagraphBlock({ block }) {
  return <Md text={block.text} className="text-[15px] leading-relaxed text-clay-900" />;
}
ParagraphBlock.propTypes = { block: PropTypes.shape({ text: T }).isRequired };

export function BulletsBlock({ block }) {
  return (
    <ul className="list-disc space-y-1 pl-5 text-[15px] text-clay-900">
      {(block.items || []).map((item, i) => (
        <li key={i}>
          {item.label ? <strong className="font-semibold">{item.label}: </strong> : null}
          <Md text={item.text} inline />
        </li>
      ))}
    </ul>
  );
}
BulletsBlock.propTypes = { block: PropTypes.shape({ items: PropTypes.array }).isRequired };

export function KeyTermsBlock({ block }) {
  return (
    <dl className="grid gap-x-4 gap-y-2 sm:grid-cols-[minmax(8rem,auto)_1fr]">
      {(block.items || []).map((item, i) => (
        <React.Fragment key={i}>
          <dt className="font-semibold text-clay-900">{item.term}</dt>
          <dd className="text-clay-800">
            <Md text={item.definition} inline />
          </dd>
        </React.Fragment>
      ))}
    </dl>
  );
}
KeyTermsBlock.propTypes = { block: PropTypes.shape({ items: PropTypes.array }).isRequired };

export function TableBlock({ block }) {
  const columns = block.columns || [];
  return (
    <div className="max-w-full overflow-x-auto" data-testid="note-table-scroll">
      <table className="min-w-full border-collapse text-sm">
        {block.caption ? <caption className="mb-1 text-left text-[13px] text-clay-700">{block.caption}</caption> : null}
        <thead>
          <tr>
            {columns.map((c, i) => (
              <th key={i} scope="col" className="border border-gray-300 bg-gray-50 px-2 py-1 text-left font-semibold">
                {c}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {(block.rows || []).map((row, r) => (
            <tr key={r}>
              {(Array.isArray(row) ? row : []).map((cell, c) => (
                <td key={c} className="border border-gray-300 px-2 py-1 align-top">
                  <Md text={cell} inline />
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
TableBlock.propTypes = {
  block: PropTypes.shape({ caption: T, columns: PropTypes.array, rows: PropTypes.array }).isRequired,
};

export function FormulaBlock({ block }) {
  return (
    <div className="rounded-lg border border-[#E7DECB] bg-[#FBF7EF] p-3">
      {block.label ? <div className={LABEL}>{block.label}</div> : null}
      <div className="my-1 overflow-x-auto">
        <Md text={`$$${block.latex}$$`} />
      </div>
      {block.where?.length ? (
        <dl className="mt-2 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-[13px]">
          <span className="sr-only">where</span>
          {block.where.map((w, i) => (
            <React.Fragment key={i}>
              <dt className="font-mono text-clay-900">{w.symbol}</dt>
              <dd className="text-clay-800">{w.meaning}</dd>
            </React.Fragment>
          ))}
        </dl>
      ) : null}
    </div>
  );
}
FormulaBlock.propTypes = {
  block: PropTypes.shape({ label: T, latex: T, where: PropTypes.array }).isRequired,
};

export function WorkedExampleBlock({ block }) {
  return (
    <div className="rounded-lg border border-[#E7DECB] p-3">
      <div className={LABEL}>Worked example</div>
      <Md text={block.prompt} className="mt-1 text-clay-900" />
      <ol className="mt-2 list-decimal space-y-1 pl-5 text-[14px] text-clay-900">
        {(block.steps || []).map((s, i) => (
          <li key={i}>
            <Md text={s} inline />
          </li>
        ))}
      </ol>
      <div className="mt-2 text-[14px]">
        <span className="font-semibold">Answer: </span>
        <Md text={block.answer} inline />
      </div>
    </div>
  );
}
WorkedExampleBlock.propTypes = {
  block: PropTypes.shape({ prompt: T, steps: PropTypes.array, answer: T }).isRequired,
};

export function McqAnglesBlock({ block }) {
  return (
    <div>
      <div className={LABEL}>How it&apos;s asked</div>
      <ul className="mt-1 list-disc space-y-1 pl-5 text-[14px] text-clay-900">
        {(block.items || []).map((item, i) => (
          <li key={i}>
            <Md text={item.angle} inline />
          </li>
        ))}
      </ul>
    </div>
  );
}
McqAnglesBlock.propTypes = { block: PropTypes.shape({ items: PropTypes.array }).isRequired };

function Side({ side, tag }) {
  return (
    <div className="rounded-md border border-[#E7DECB] bg-white p-2">
      <div className={LABEL}>{tag}</div>
      <div className="font-semibold text-clay-900">{side?.term}</div>
      <div className="text-[13px] text-clay-800">{side?.definition}</div>
    </div>
  );
}
Side.propTypes = { side: PropTypes.shape({ term: T, definition: T }), tag: T };

export function ConfusionPairBlock({ block }) {
  return (
    <div className="rounded-lg border border-[#E7DECB] bg-[#FBF7EF] p-3">
      <div className="grid gap-2 sm:grid-cols-2">
        <Side side={block.a} tag="A" />
        <Side side={block.b} tag="B" />
      </div>
      <dl className="mt-2 space-y-1 text-[13px]">
        <div>
          <dt className="inline font-semibold">Difference: </dt>
          <dd className="inline">{block.difference}</dd>
        </div>
        <div>
          <dt className="inline font-semibold">Quick test: </dt>
          <dd className="inline">{block.test}</dd>
        </div>
        <div>
          <dt className="inline font-semibold">Common error: </dt>
          <dd className="inline">{block.common_error}</dd>
        </div>
      </dl>
    </div>
  );
}
ConfusionPairBlock.propTypes = {
  block: PropTypes.shape({
    a: PropTypes.object, b: PropTypes.object, difference: T, test: T, common_error: T,
  }).isRequired,
};

export function FiguresBlock({ block }) {
  return (
    <ul className="space-y-2">
      {(block.items || []).map((f) => (
        <li key={f.key} className="rounded-md border border-[#E7DECB] p-2" data-testid={`note-figure-${f.key}`}>
          <div className="text-[13px] text-clay-800">{f.claim}</div>
          <div className="font-heading text-lg text-clay-900">
            {f.value}
            {f.unit ? <span className="ml-1 text-[13px] text-clay-700">{f.unit}</span> : null}
          </div>
          <div className="text-[12px] text-clay-700">
            As of {f.as_of} · {f.institution}
          </div>
          {f.stale ? (
            <span
              className="mt-1 inline-flex rounded border border-amber-300 bg-amber-50 px-1.5 py-0.5 text-[11px] font-medium text-amber-900"
              data-testid={`note-figure-stale-${f.key}`}
            >
              Re-check: this figure may have changed
            </span>
          ) : null}
        </li>
      ))}
    </ul>
  );
}
FiguresBlock.propTypes = { block: PropTypes.shape({ items: PropTypes.array }).isRequired };

export function FlowBlock({ block }) {
  const steps = block.steps || [];
  return (
    <figure>
      <ol className="flex flex-col gap-1 sm:flex-row sm:flex-wrap sm:items-center">
        {steps.map((s, i) => (
          <li key={i} className="flex flex-col sm:flex-row sm:items-center">
            <div className="rounded-md border border-[#E7DECB] bg-white px-2 py-1">
              <div className="text-[14px] font-semibold text-clay-900">{s.label}</div>
              {s.detail ? <div className="text-[12px] text-clay-700">{s.detail}</div> : null}
            </div>
            {i < steps.length - 1 ? (
              <span aria-hidden="true" className="px-2 text-clay-700">
                <span className="sm:hidden">↓</span>
                <span className="hidden sm:inline">→</span>
              </span>
            ) : null}
          </li>
        ))}
      </ol>
      {block.caption ? <figcaption className="mt-1 text-[12px] text-clay-700">{block.caption}</figcaption> : null}
    </figure>
  );
}
FlowBlock.propTypes = { block: PropTypes.shape({ caption: T, steps: PropTypes.array }).isRequired };

export function FaqBlock({ block }) {
  return (
    <div className="divide-y divide-[#E7DECB] rounded-lg border border-[#E7DECB]">
      {(block.items || []).map((item, i) => (
        <details key={i} className="p-2">
          <summary className="cursor-pointer font-medium text-clay-900">{item.q}</summary>
          <Md text={item.a} className="mt-1 text-[14px] text-clay-800" />
        </details>
      ))}
    </div>
  );
}
FaqBlock.propTypes = { block: PropTypes.shape({ items: PropTypes.array }).isRequired };

export function SvgFigureBlock({ block }) {
  const html = sanitizeSvg(block.svg);
  if (!html) return null;
  return (
    <figure>
      <div
        role="img"
        aria-label={block.alt}
        className="max-w-full overflow-x-auto [&_svg]:h-auto [&_svg]:max-w-full"
        data-testid={`note-svg-${block.key}`}
        // eslint-disable-next-line react/no-danger -- sanitised by sanitizeSvg (own allowlist)
        dangerouslySetInnerHTML={{ __html: html }}
      />
      {block.caption ? <figcaption className="mt-1 text-[12px] text-clay-700">{block.caption}</figcaption> : null}
    </figure>
  );
}
SvgFigureBlock.propTypes = {
  block: PropTypes.shape({ key: T, svg: T, alt: T, caption: T }).isRequired,
};

export function SubsectionBlock({ block }) {
  return (
    <div>
      <h4 className="font-heading text-base text-clay-900">{block.title}</h4>
      <div className="mt-2 space-y-3">
        <NoteBlockList blocks={block.blocks} />
      </div>
    </div>
  );
}
SubsectionBlock.propTypes = { block: PropTypes.shape({ title: T, blocks: PropTypes.array }).isRequired };

export const BLOCK_COMPONENTS = Object.freeze({
  paragraph: ParagraphBlock,
  bullets: BulletsBlock,
  key_terms: KeyTermsBlock,
  table: TableBlock,
  formula: FormulaBlock,
  worked_example: WorkedExampleBlock,
  mcq_angles: McqAnglesBlock,
  confusion_pair: ConfusionPairBlock,
  figures: FiguresBlock,
  flow: FlowBlock,
  faq: FaqBlock,
  subsection: SubsectionBlock,
  svg_figure: SvgFigureBlock,
  image: ImageBlock,
});

export function NoteBlock({ block }) {
  const Component = block && BLOCK_COMPONENTS[block.type];
  if (!Component) {
    // eslint-disable-next-line no-console
    console.warn("topic note: unknown block type", block?.type);
    return null;
  }
  return (
    <div data-block-type={block.type}>
      <Component block={block} />
    </div>
  );
}
NoteBlock.propTypes = { block: PropTypes.shape({ type: T }) };

export function NoteBlockList({ blocks }) {
  return (blocks || []).map((b, i) => <NoteBlock key={i} block={b} />);
}
NoteBlockList.propTypes = { blocks: PropTypes.array };
