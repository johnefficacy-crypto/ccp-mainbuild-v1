"""QRE-BANK-A builder (CNT-BANK-1): Banking Awareness — 12 items per microtopic, >=4 foundation and >=4 officer each.
Static knowledge only (C3); every item carries a basis (C4). Run: python3 builders/build_QRE-BANK-A.py
"""
import os as _os, sys
_REG = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
sys.path.insert(0, _REG)
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from reglib import Batch
from cntb_h import build
import bank_p1, bank_p2, bank_p3, bank_p4

LIST = _os.path.join(_REG, "lists", "QRE-BANK-A.tsv")
B = Batch("QRE-BANK-A", "banking", "BKA", list_file=LIST)
B.list_file = LIST

# Microtopics allowed below 12, with the reason (reported in REVIEW.md and the PR).
SHORT = {}

build(B, [bank_p1, bank_p2, bank_p3, bank_p4], SHORT, "Banking Awareness")
