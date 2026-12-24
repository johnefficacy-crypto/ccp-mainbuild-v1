"""QRE-TRA-A builder (CNT-NET-NDA-1): Teaching and Research Aptitude for UGC NET Paper 1.
Static knowledge only (N6); numerical, series and syllogism keys are computed. Needs sympy.
Run: python3 builders/build_QRE-TRA-A.py
"""
import os as _os, sys
_REG = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
sys.path[:0] = [_REG, _os.path.dirname(_os.path.abspath(__file__))]
from reglib import Batch
from net_h import build
import tra_p1, tra_p2, tra_p3

LIST = _os.path.join(_REG, "lists", "QRE-TRA-A.tsv")
B = Batch("QRE-TRA-A", "teaching-research-aptitude", "TRA", list_file=LIST)
B.list_file = LIST

build(B, [tra_p1, tra_p2, tra_p3], "Teaching and Research Aptitude, UGC NET Paper 1", False,
      ["Each topic holds a multiple of 10 items: that is the only size at which 30% / 40% / 30%, each rounded up, can add up to the total.",
       "**Comprehension has 0 items.** The catalogue gives this topic no microtopics, and it needs passage sets. Items here are tagged at microtopic level (N1), so none can be placed under it. A topic test on Comprehension stays empty.",
       "Facts were written from general knowledge and were then checked against sources in FACT-NET-1: see `out/FACT-NET-1.verdicts.csv` and the FACT-NET-1 note."], waive_mix=True)
