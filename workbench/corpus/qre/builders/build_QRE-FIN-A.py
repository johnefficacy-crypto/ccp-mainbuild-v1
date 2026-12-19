"""QRE-FIN-A builder (CNT-BANK-1): Financial Awareness — 12 items per microtopic, >=4 foundation and >=4 officer each.
Static knowledge only (C3); every item carries a basis (C4). Run: python3 builders/build_QRE-FIN-A.py
"""
import os as _os, sys
_REG = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
sys.path.insert(0, _REG)
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from reglib import Batch
from cntb_h import build
import fin_p1, fin_p2

LIST = _os.path.join(_REG, "lists", "QRE-FIN-A.tsv")
B = Batch("QRE-FIN-A", "financial-awareness", "FNA", list_file=LIST)
B.list_file = LIST

# Microtopics allowed below 12, with the reason (reported in REVIEW.md and the PR).
_C3 = "time-bound by nature; left to the current-affairs module (C3)"
SHORT = {
    "fawa-themes-and-findings-of-the-latest-economic-survey-b1a9212a": (0, _C3),
    "fawa-broad-trends-in-the-union-budget-b2c68805": (0, _C3),
}

build(B, [fin_p1, fin_p2], SHORT, "Financial Awareness")
