"""QRE-CK-A builder (CNT-BANK-1): Computer Knowledge — 12 items per microtopic, >=4 foundation and >=4 officer each.
Static knowledge only (C3); every item carries a basis (C4). Run: python3 builders/build_QRE-CK-A.py
"""
import os as _os, sys
_REG = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
sys.path.insert(0, _REG)
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from reglib import Batch
from cntb_h import build
import ck_p1, ck_p2, ck_p3, ck_p4, ck_p5

LIST = _os.path.join(_REG, "lists", "QRE-CK-A.tsv")
B = Batch("QRE-CK-A", "computer-knowledge", "CKA", list_file=LIST)
B.list_file = LIST

# Microtopics allowed below 12, with the reason (reported in REVIEW.md and the PR).
SHORT = {}

build(B, [ck_p1, ck_p2, ck_p3, ck_p4, ck_p5], SHORT, "Computer Knowledge")
