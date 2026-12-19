"""UPSC CSE Prelims GS topic notes: Science, Technology and Defence; International Relations and World Affairs.
Run: python workbench/drafts/notes/upsc-prelims-sci-ir/build.py
Parts are imported in name order: part1*_ = Science, Technology and Defence; part2*_ = International Relations."""
import sys, pathlib, importlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'notes-gen'))
sys.path.insert(0, str(HERE))
from notes_lib import finalize

notes = []
for f in sorted(HERE.glob('part*.py')):
    notes += importlib.import_module(f.stem).build()

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    print(finalize(notes, HERE / 'notes', today='2026-12-15'))
