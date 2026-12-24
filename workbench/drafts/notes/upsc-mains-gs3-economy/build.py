"""UPSC CSE Mains GS3: economy, agriculture, industry and infrastructure revision notes (41 units).
Run: python workbench/drafts/notes/upsc-mains-gs3-economy/build.py"""
import sys, pathlib, importlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'notes-gen'))
sys.path.insert(0, str(HERE))
from notes_lib import finalize, write_visuals, units, unit_id
from common import TOPICS, SUBJECT

notes = []
for f in sorted(HERE.glob('part*.py')):
    notes += importlib.import_module(f.stem).build()

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    want = {unit_id(r) for r in units(SUBJECT, topics=TOPICS)}
    got = {n['topic_ref'].get('microtopic_id') or n['topic_ref']['topic_id'] for n in notes}
    print(f"units wanted {len(want)}, written {len(got)}, missing {len(want - got)}, extra {len(got - want)}")
    write_visuals(HERE)
    print(finalize(notes, HERE / 'notes', today='2026-12-24'))
