"""Economics topic notes. Run: python workbench/drafts/notes/economics/build.py"""
import sys, pathlib, importlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'notes-gen'))
sys.path.insert(0, str(HERE))
from notes_lib import finalize

notes = []
for mod in ('part1_micro', 'part2_national_income', 'part3_output_employment', 'part4_inflation_cycles', 'part5_money_monetary', 'part6_public_finance', 'part7_external_islm_imf'):
    if (HERE / f'{mod}.py').exists():
        notes += importlib.import_module(mod).build()

if __name__ == '__main__':
    print(finalize(notes, HERE / 'notes', today='2026-12-14'))
