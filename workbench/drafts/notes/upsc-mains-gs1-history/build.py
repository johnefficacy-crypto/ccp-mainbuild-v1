"""UPSC CSE Mains GS1 notes, run MAINS-GS1-HIS: history (65 units, six topics).
Run: python workbench/drafts/notes/upsc-mains-gs1-history/build.py"""
import sys, pathlib, importlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'notes-gen'))
sys.path.insert(0, str(HERE))
from notes_lib import finalize, write_visuals

notes = []
for f in sorted(HERE.glob('part*.py')):
    notes += importlib.import_module(f.stem).build()

if __name__ == '__main__':
    print(finalize(notes, HERE / 'notes', today='2026-12-24'))
    write_visuals(HERE)
