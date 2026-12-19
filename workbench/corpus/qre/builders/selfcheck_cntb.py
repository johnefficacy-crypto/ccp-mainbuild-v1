"""CNT-BANK-1 part self-check: python3 builders/selfcheck_cntb.py <BANK|FIN|CK> <part_module>
Runs every C2/C3/C5 gate on the microtopics the part touches (does not write output)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); REG = os.path.dirname(HERE)
sys.path[:0] = [REG, HERE]
from reglib import Batch
import cntb_h, importlib
b, part = sys.argv[1], sys.argv[2]
subj = {"BANK": "banking", "FIN": "financial-awareness", "CK": "computer-knowledge"}[b]
B = Batch(f"QRE-{b}-A", subj, "X", list_file=os.path.join(REG, "lists", f"QRE-{b}-A.tsv"))
importlib.import_module(part).add_all(cntb_h.K(B))
only = sorted({q["microtopic_slug"] for q in B.Q})
cntb_h.check(B, {}, only=only)
print(f"OK {part}: {len(B.Q)} items over {len(only)} microtopics; doubts {sum(1 for q in B.Q if q.get('doubt'))}")
