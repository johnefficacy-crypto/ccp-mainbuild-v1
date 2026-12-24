"""QRE-MSS-A builder (CNT-NET-NDA-1): Mathematics (Senior Secondary) for NDA. Every key is computed in code (N5).
Needs sympy. Run: python3 builders/build_QRE-MSS-A.py
"""
import os as _os, sys
_REG = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
sys.path[:0] = [_REG, _os.path.dirname(_os.path.abspath(__file__))]
from reglib import Batch
from net_h import build
import mss_p1, mss_p2, mss_p3, mss_p4

LIST = _os.path.join(_REG, "lists", "QRE-MSS-A.tsv")
B = Batch("QRE-MSS-A", "mathematics-senior-secondary", "MSS", list_file=LIST)
B.list_file = LIST

# Every key is proved, so these are doubts about convention, wording or level, not about the arithmetic.
DOUBTS = [
    ("At how many real points is f(x)", 3, "Convention: some texts call f discontinuous only at points of its domain; the key counts the points where f is undefined"),
    ("[1 + (dy/dx)²]^(3/2)", 3, "Degree after clearing a fractional power: standard school convention, but some texts leave the degree undefined"),
    ("d²y/dx² = √(1 + (dy/dx)²)", 2, "Same degree convention as the fractional-power item"),
    ("How many arbitrary constants are there in the particular solution", 2, "Very short recall item; may be too easy even for the easy band"),
    ("Which of these relations on {1, 2, 3, 4}", 2, "Options are long ordered-pair lists; check that they are readable on a phone"),
    ("How many non-empty relations", 2, "Rests on reading the empty relation as a relation, which the stem then removes"),
    ("is written as P + Q", 2, "Matrices are typed as rows separated by semicolons; confirm that learners read this notation easily"),
    ("what is the sum of all the entries of A + A²", 2, "Semicolon matrix notation, and the longest working in the topic"),
    ("What is the inverse of [4 7; 2 6]", 2, "Semicolon matrix notation with fractional entries"),
    ("In triangle ABC, a = 2b", 2, "Probably above the usual NDA level for this microtopic"),
    ("What is the principal value of cos⁻¹(cos(7π/6))", 1, "Depends on the principal range [0, π], which is the standard convention"),
    ("In a histogram with unequal classes", 1, "Height is taken as frequency density (frequency divided by width)"),
    ("What is the coefficient of variation", 1, "Key is rounded to one decimal place"),
    ("how many digits does 2⁵⁰ have", 1, "Uses the rounded value 0.3010; the exact count agrees"),
    ("At which two points on the x-axis is the polygon closed", 1, "Assumes the usual school convention of adding an empty class on each side"),
    ("A die is thrown twice. How many outcomes", 1, "Set-counting item placed under sample space; it could also sit under probability"),
]
build(B, [mss_p1, mss_p2, mss_p3, mss_p4], "Mathematics (Senior Secondary), NDA", True,
      ["Each topic holds a multiple of 10 items: that is the only size at which 30% / 40% / 30%, each rounded up, can add up to the total.",
       "Matrices are typed as rows separated by semicolons, and each stem says so."], DOUBTS)
