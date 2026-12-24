"""UPSC CSE Mains GS3 revision notes: Environment, Science and Technology, Internal Security, Disaster Management.
Run: python workbench/drafts/notes/upsc-mains-gs3-env-sci-sec/build.py"""
import sys, pathlib, importlib, json, re
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'notes-gen'))
sys.path.insert(0, str(HERE))
from notes_lib import finalize, write_visuals, units, unit_id, CAT
import part0_kit as kit

TODAY = '2026-12-24'
notes = []
for f in sorted(HERE.glob('part*.py')):
    notes += importlib.import_module(f.stem).build()


def review(out):
    want = {unit_id(r): r for r in units(kit.SUBJECT, topics=kit.TOPICS)}
    wc = dict(re.findall(r'(\S+)\.json words=(\d+)', out))
    wc = {pathlib.Path(k).name: v for k, v in wc.items()}
    js = {n['card_code']: json.loads((HERE / 'notes' / (n['card_code'] + '.json')).read_text(encoding='utf-8')) for n in notes}
    L = ["# UPSC Mains GS3: Environment, Science and Technology, Internal Security, Disaster Management — notes for review", "",
         f"Run `MAINS-GS3-ENV`, drafted {TODAY}. {len(notes)} of {len(want)} catalogue units written; total {sum(int(v) for v in wc.values()):,} words. "
         "All notes are unverified drafts in the fixed Mains shape (guide 9.2).", "",
         "**No web access.** Every dated fact sits in a `figures` block with `stale_by` 2027-05-31 and is listed below. "
         "Rows marked *Prelims* were carried from the neighbouring Prelims notes (which used web research) so the two trees agree; this run could not confirm them.", "",
         "## Notes", "", "| card_code | unit | words | min | visuals |", "|---|---|---|---|---|"]
    for m in kit.META:
        r = CAT[m['id']]
        L.append(f"| {m['code']} | {r['microtopic_name']} | {wc.get(m['code'], '?')} | {js[m['code']].get('est_minutes', '?')} | {m['visuals']} |")
    L += ["", "## Facts to verify", "", "| note | fact | value drafted | as of | where to check | origin |", "|---|---|---|---|---|---|"]
    for c, claim, value, as_of, inst, pre in kit.FACTS:
        L.append(f"| {c} | {claim} | {value} | {as_of} | {inst} | {'Prelims' if pre else 'this run'} |")
    L += ["", "## Contested units", "", "These need a neutrality read (guide 9.6).", "", "| note | why |", "|---|---|"]
    L += [f"| {m['code']} | {m['contested']} |" for m in kit.META if m['contested']]
    L += ["", "## Catalogue defects and scope notes", "", "| note | note for reviewer |", "|---|---|"]
    L += [f"| {m['code']} | {m['flag']} |" for m in kit.META if m['flag']]
    L += ["", "## Overlaps", "", "| note | neighbour note | angle taken |", "|---|---|---|"]
    for m in kit.META:
        for p in m['pre']:
            L.append(f"| {m['code']} | {p} | {m['angle'] or 'Issues, evidence and answer structure; the Prelims note keeps the lists and provisions.'} |")
    L += ["", "## Not written", ""]
    miss = [r for i, r in want.items() if i not in {m['id'] for m in kit.META}]
    L += ["None."] if not miss else ["| unit | reason |", "|---|---|"] + [f"| {r['microtopic_name']} | out of budget |" for r in miss]
    (HERE / 'REVIEW.md').write_text('\n'.join(L) + '\n', encoding='utf-8')


if __name__ == '__main__':
    out = finalize(notes, HERE / 'notes', today=TODAY)
    write_visuals(HERE)
    review(out)
    print('\n'.join(l for l in out.splitlines() if not l.startswith('[OK]') or int(re.search(r'words=(\d+)', l)[1]) < 715 or int(re.search(r'words=(\d+)', l)[1]) > 960))
