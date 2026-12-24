"""UPSC CSE Mains GS1 notes, topics: Indian Culture (30 units) and Indian Society (22 units).
Run: python workbench/drafts/notes/upsc-mains-gs1-society/build.py"""
import sys, pathlib, importlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'notes-gen'))
sys.path.insert(0, str(HERE))
from notes_lib import finalize, write_visuals

notes = []
for f in sorted(HERE.glob('part*.py')):
    notes += importlib.import_module(f.stem).build()

if __name__ == '__main__':
    write_visuals(HERE)
    print(finalize(notes, HERE / 'notes', today='2026-12-24'))
