"""UPSC CSE Mains GS1 revision notes: Geography (run MAINS-GS1-GEO, 49 units).
Run: python workbench/drafts/notes/upsc-mains-gs1-geography/build.py"""
import sys, pathlib, importlib, json
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'notes-gen'))
sys.path.insert(0, str(HERE))
from notes_lib import finalize, write_visuals, units, unit_id, VISUALS
import part0_common as C
import check_mains as CM

TODAY = '2026-12-24'
notes = []
for f in sorted(HERE.glob('part[1-9]*.py')):
    notes += importlib.import_module(f.stem).build()


def review(notes):
    want = units('upsc-cse-mains-gs1', topics=C.TOPICS)
    names = {unit_id(r): r['microtopic_name'] for r in want}
    got = {n['topic_ref']['microtopic_id'] for n in notes}
    req = {}
    for v in VISUALS:
        req[v['card_code']] = req.get(v['card_code'], 0) + 1
    L = ["# UPSC CSE Mains GS1, Geography (run MAINS-GS1-GEO): review sheet", "",
         f"Drafted on {TODAY} without web access. {len(notes)} of {len(want)} units written. "
         "Every dated or yearly-changing value sits in a `figures` block and is listed under \"Facts to verify\".", "",
         "## Notes", "", "| card_code | unit | words | min | visuals (drawn + requested) |", "|---|---|---|---|---|"]
    facts = []
    for n in notes:
        d = json.loads((HERE / 'notes' / f"{n['card_code']}.json").read_text(encoding='utf-8'))
        words = sum(len(t.split()) for t in CM.texts([d['one_line'], d['remember'], d['sections']]))
        blocks = [b for s in d['sections'] for b in s['blocks']]
        drawn = sum(b['type'] == 'svg_figure' for b in blocks)
        L.append(f"| `{d['card_code']}` | {d['topic_ref']['microtopic_name']} | {words} | {d['est_minutes']} | {drawn} + {req.get(d['card_code'], 0)} |")
        for b in blocks:
            if b['type'] == 'figures':
                facts += [(d['card_code'], i) for i in b['items']]
    L += ["", "## Facts to verify", "",
          "No web access in this run: each value below is written from memory of the named official source and must be checked against it before publishing.", "",
          "| note | fact | value written | as of | check with |", "|---|---|---|---|---|"]
    L += [f"| `{c}` | {i['claim']} | {i['value']} | {i['as_of']} | {i['institution']} |" for c, i in facts]
    L += ["", "Also check (not in a figures block):", ""] + [f"- {x}" for x in C_EXTRA]
    L += ["", "## Contested units", "", "Notes that need John's neutrality read (guide 9.6):", "", "| note | what is contested |", "|---|---|"]
    L += [f"| `{c}` | {w} |" for c, w in C.CONTESTED]
    L += ["", "## Overlaps", "", "| note | neighbour note | angle taken here |", "|---|---|---|"]
    L += [f"| `{a}` | `{b}` | {c} |" for a, b, c in C.OVERLAPS]
    L += ["", "## Not written", ""]
    miss = [names[i] for i in names if i not in got]
    L += [f"- {m}: not reached in this run." for m in miss] or ["None. All 49 units are written."]
    (HERE / 'REVIEW.md').write_text("\n".join(L) + "\n", encoding='utf-8')
    return len(facts)


C_EXTRA = [
    "Recent-developments notes: no event after mid-2026 is included; add any major 2026 cyclone, earthquake, eruption, monsoon outcome or policy change from IMD, NCS, NDMA and PIB before publishing.",
    "Ganga Water Sharing Treaty (1996, 30-year term ending December 2026): the outcome of renewal talks is not stated in the notes; check Ministry of External Affairs and Ministry of Jal Shakti releases.",
    "Census of India 2027: the notes give the notified schedule only; check the Office of the Registrar General for any change and for early results.",
    "Earthquakes note gives four seismic zones (II to V) under IS 1893 (Part 1):2016; check with the Bureau of Indian Standards whether the 2025 revision with a new highest zone is in force, and update.",
    "Recent-developments notes carry some dated items in tables outside figures blocks (Sela, Sonamarg and Sairang links, 2024-25; Katghora lithium block; rare-earth magnet scheme, 2025; Operation Brahma, 2025; Kunar earthquake, 2025; Urban Challenge Fund, 2025-26; SDG India Index State scores): check each against PIB releases of the Ministry named in the note's sources.",
    "Death tolls (Turkiye-Syria 2023, Wayanad 2024) are given as lower bounds; check NDMA, State government and UN OCHA final figures.",
    "Drawn figures are schematic and not to scale; check labels against the NCERT chapter named in each note's sources.",
]

if __name__ == '__main__':
    out = finalize(notes, HERE / 'notes', today=TODAY)
    print(out[-300:])
    write_visuals(HERE)
    print('facts to verify:', review(notes), '| visual requests:', len(VISUALS))
    for n in notes:
        d = json.loads((HERE / 'notes' / f"{n['card_code']}.json").read_text(encoding='utf-8'))
        w = sum(len(t.split()) for t in CM.texts([d['one_line'], d['remember'], d['sections']]))
        if not 715 <= w <= 990:
            print('WORDS', w, n['card_code'])
