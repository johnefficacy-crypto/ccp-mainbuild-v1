"""UPSC CSE Mains GS2 revision notes (84 units, five topics).
Run: python workbench/drafts/notes/upsc-mains-gs2/build.py"""
import sys, pathlib, importlib, json, re
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'notes-gen'))
sys.path.insert(0, str(HERE))
from notes_lib import finalize, write_visuals, units, unit_id, VISUALS
import part0_helpers as H

TODAY = '2026-12-24'
notes = []
for f in sorted(HERE.glob('part*.py')):
    notes += importlib.import_module(f.stem).build()


def review(out):
    """REVIEW.md from the built notes and the registries filled while building."""
    want = {unit_id(r): r for r in units(H.SUBJECT, topics=H.TOPICS)}
    words = dict(re.findall(r'([\w-]+)\.json words=(\d+)', out))
    vis = {}
    for v in VISUALS:
        vis[v['card_code']] = vis.get(v['card_code'], 0) + 1
    L = ["# REVIEW: UPSC Mains GS2 revision notes (run MAINS-GS2)", "",
         f"Built {TODAY}. {len(notes)} of {len(want)} units written. No web access in this run: every fact is from memory or carried from the Prelims neighbour notes, as marked below.", "",
         "## Notes", "", "| card_code | unit | words | min | visuals |", "|---|---|---|---|---|"]
    for n in notes:
        d = json.loads((HERE / 'notes' / f"{n['card_code']}.json").read_text(encoding='utf-8'))
        drawn = sum(1 for s in d['sections'] for b in s['blocks'] if b['type'] == 'svg_figure')
        req = vis.get(n['card_code'], 0)
        v = ", ".join(x for x in [f"{drawn} drawn" if drawn else "", f"{req} requested" if req else ""] if x) or "0"
        L.append(f"| `{n['card_code']}` | {n['topic_ref'].get('microtopic_name', n['topic_ref']['topic_name'])} | {words.get(n['card_code'], '?')} | {d['est_minutes']} | {v} |")
    L += ["", "## Facts to verify", "",
          "### A. Figure blocks", "",
          f"{len(H.REG['figs'])} entries, each with `as_of` and `stale_by`. Rows marked **(P)** repeat a value already asserted in a Prelims neighbour note and need the same check; they were not independently confirmed here.", "",
          "| note | claim | value written | as_of | stale_by | check with |", "|---|---|---|---|---|---|"]
    for code, claim, value, as_of, stale, inst in H.REG['figs']:
        L.append(f"| `{code}` | {claim} | {value} | {as_of} | {stale} | {inst} |")
    L += ["", importlib.import_module('part9_review_text').REVIEW_EXTRA.strip(), "",
          "## Contested units", "", "Notes that need John's neutrality read (guide 9.6).", "", "| note | what is contested |", "|---|---|"]
    L += [f"| `{c}` | {w} |" for c, w in H.REG['contested']]
    L += ["", "## Overlaps", "", "| note | neighbour note | angle taken |", "|---|---|---|"]
    L += [f"| `{a}` | `{b}` | {c} |" for a, b, c in H.REG['overlap']]
    L += ["", "## Catalogue defects handled (guide 9.7)", "", "| note | handling |", "|---|---|"]
    L += [f"| `{c}` | {w} |" for c, w in H.REG['defect']]
    done = {n['topic_ref'].get('microtopic_id') for n in notes}
    L += ["", "## Not written", ""]
    missing = [r for k, r in want.items() if k not in done]
    L += [f"- {r['microtopic_name']} ({k}): not reached in this run." for k, r in want.items() if k not in done] or ["None. All 84 units have a note."]
    (HERE / 'REVIEW.md').write_text("\n".join(L) + "\n", encoding='utf-8')


if __name__ == '__main__':
    out = finalize(notes, HERE / 'notes', today=TODAY)
    write_visuals(HERE)
    review(out)
    print("\n".join(l for l in out.splitlines() if not l.startswith('[OK]')))
