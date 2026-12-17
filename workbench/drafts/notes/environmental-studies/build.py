"""Environmental studies topic notes (CTET Paper I EVS content). Run: python workbench/drafts/notes/environmental-studies/build.py"""
import sys, pathlib, importlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'notes-gen'))
sys.path.insert(0, str(HERE))
from notes_lib import finalize

notes = []
for f in sorted(HERE.glob('part*.py')):
    notes += importlib.import_module(f.stem).build()

if __name__ == '__main__':
    print(finalize(notes, HERE / 'notes', today='2026-12-17'))
