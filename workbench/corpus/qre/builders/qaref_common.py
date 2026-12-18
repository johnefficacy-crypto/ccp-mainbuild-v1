"""Shared helpers for the QRE-QA-REF-<GROUP> builders (QA-REF-1).

Wraps ``reglib.Batch`` (unchanged) with the QA-REF-1 contract:

* bands (QR-d): 1 = foundation L1–L2 · 2 = officer L2–L3 · 3 = officer L3–L4 + ``stretch``;
  every item carries ``metadata.band`` (and ``metadata.stretch=True`` in band 3);
* quota (QR-c): per microtopic 16 band-1 + 16 band-2 + 8 band-3 = 40;
* type-in (TITA) items: integer keys only, at most 25 % of a microtopic;
* gates before ``Batch.write()``: quota/levels, the BRIEF length-cue check (must be 0)
  and the QR-f novelty gate against the reference index (outside the repo,
  ``$QRE_REF`` or ``D:/GovtExamAgent/qre-ref/quant``); after it, key positions
  (no label above 30 %).

Reference material is used for calibration only: no text, figures, option sets or
diagrams from it appear in any item.
"""
import os as _os
import sys
from collections import Counter

_HERE = _os.path.dirname(_os.path.abspath(__file__))
_REG = _os.path.dirname(_HERE)
sys.path.insert(0, _REG)
sys.path.insert(0, _HERE)
from reglib import Batch, inr, R, pct, lakh, crore  # noqa: E402,F401
from qab_common import n, fr, table, F, roots, quad_from_roots, poly, relation, rel_wrongs, XREL, QREL  # noqa: E402,F401
from qab_common import ds_eval, DS, DS_ERR, closest_ok  # noqa: E402,F401
import novelty_check as NC  # noqa: E402
import math, itertools  # noqa: E402,F401

REF_NOTE = ("QA-REF-1 authored item: topic mix, pattern and difficulty calibrated against coaching material; "
            "original wording, figures and distractors — no text, figures or option sets reproduced.")
BANDS = {1: ("foundation", ("L1", "L2")), 2: ("officer", ("L2", "L3")), 3: ("officer", ("L3", "L4"))}
QUOTA = {1: 16, 2: 16, 3: 8}
TITA_CAP = 10  # 25 % of 40
DEFAULT_REF = _os.environ.get("QRE_REF", r"D:\GovtExamAgent\qre-ref\quant")

NAMES = ["Anjali", "Farhan", "Gurpreet", "Lakshmi", "Naveen", "Pooja", "Rohit", "Sana", "Tenzin", "Vikram",
         "Yamini", "Deepak", "Ishaan", "Meher", "Kavya", "Arjun", "Bhavna", "Chirag", "Divya", "Elango",
         "Fatima", "Gautam", "Hema", "Imran", "Jyoti", "Kunal", "Leela", "Manoj", "Nandini", "Omkar"]


class Names:
    """Deterministic rotation of first names so stems do not repeat the same people."""
    def __init__(self, start=0):
        self.i = start

    def __call__(self, k=1):
        out = [NAMES[(self.i + j) % len(NAMES)] for j in range(k)]
        self.i += k
        return out[0] if k == 1 else out


def pc(x, d=2):
    """Percentage text: 12.5 -> '12.5%', F(100,3) -> '33.33%'."""
    return n(x, d) + "%"


def length_cue(q):
    """1 if the correct option is the unique longest by >15 % (BRIEF_QRE length-cue check)."""
    if q.get("question_kind") == "tita":
        return 0
    if "_correct" in q:
        texts = [q["_correct"]] + [w[0] for w in q["_wrongs"]]
        c = len(q["_correct"])
    else:
        texts = [o["text"] for o in q["options"]]
        c = [len(o["text"]) for o in q["options"] if o["is_correct"]][0]
    L = sorted(len(t) for t in texts)
    return int(L[-1] >= 25 and c == L[-1] and c > 1.15 * L[-2])


_NUM_RE = None


def template_key(stem):
    """QRF1-b template key: the stem lower-cased with every number replaced by '#'."""
    import re
    global _NUM_RE
    if _NUM_RE is None:
        _NUM_RE = re.compile(r"\d+(?:[.,]\d+)*")
    return _NUM_RE.sub("#", stem.lower())


def micro_short(slug):
    """'qa-data-sufficiency-0fd64dd8' -> 'data-sufficiency'."""
    body = slug[3:] if slug.startswith("qa-") else slug
    head, _, tail = body.rpartition("-")
    return head if len(tail) == 8 and all(c in "0123456789abcdef" for c in tail) else body


def assign_variant_families(Q, group):
    """QRF1-b: computed, never hand-written. Set items take their stimulus group id; standalone
    items share '<GROUP>-<microtopic short>-<n>' with every sibling whose template key matches
    within the same microtopic (n counts templates in order of first appearance)."""
    seen = {}
    for q in Q:
        if q.get("stimulus_group"):
            fam = q["stimulus_group"]
        else:
            slug = q["microtopic_slug"]
            k = (slug, template_key(q["stem"]))
            if k not in seen:
                seen[k] = f"{group}-{micro_short(slug)}-{1 + sum(1 for s, _ in seen if s == slug)}"
            fam = seen[k]
        q["metadata"]["variant_family"] = fam
    owner = {}
    for q in Q:
        f = q["metadata"]["variant_family"]
        assert owner.setdefault(f, q["microtopic_slug"]) == q["microtopic_slug"], f"family {f} spans two microtopics"
    return Q


class RefBatch:
    def __init__(self, group):
        self.group = group
        self.B = Batch(f"QRE-QA-REF-{group}", "quantitative-aptitude", f"QRF{group}",
                       list_file=_os.path.join(_REG, "lists", f"QA-REF-{group}.tsv"))

    # ---------- adding ----------
    def _tag(self, qid, band):
        q = self.B.Q[-1]
        assert q["id"] == qid
        q["metadata"] = {"band": band, **({"stretch": True} if band == 3 else {})}
        return qid

    def _tier(self, band, level, group):
        tier, levels = BANDS[band]
        assert level in levels, f"band {band} takes {levels}; got {level}"
        if level == "L4":
            assert group, "L4 is reserved for case sets (BRIEF_QRE)"
        return tier

    def mcq(self, micro, band, level, stem, key, cands, steps, formula, trap, fmt=None, unit="",
            kind="numerical", group=None):
        """key / candidate values are formatted via fmt (+unit) unless given as str. cands = [(value, error)];
        the first three distinct from the key and each other are used (extras are fall-backs)."""
        tier = self._tier(band, level, group)
        fmt = fmt or n
        f = (lambda v: v if isinstance(v, str) else fmt(v) + unit)
        kt = f(key)
        seen, wr = {kt}, []
        for v, e in cands:
            t = f(v)
            if t in seen:
                continue
            seen.add(t)
            wr.append((t, e))
            if len(wr) == 3:
                break
        assert len(wr) == 3, f"not enough distinct distractors: {stem[:90]!r} key={kt} got={wr}"
        qid = self.B.add(micro=micro, level=level, stem=stem, correct=kt, wrongs=wr, steps=steps,
                         formula=formula, trap=trap, kind=kind, group=group, ref=REF_NOTE, tier=tier)
        return self._tag(qid, band)

    def tita(self, micro, band, level, stem, value, steps, formula, trap, group=None):
        tier = self._tier(band, level, group)
        v = F(value) if not isinstance(value, float) else value
        assert float(v) == int(float(v)), f"type-in keys are integers here; got {value!r}"
        qid = self.B.add_tita(micro=micro, level=level, stem=stem, value=int(float(v)), tolerance=0,
                              steps=steps, formula=formula, trap=trap, tier=tier, group=group)
        return self._tag(qid, band)

    # ---------- gates ----------
    def finish(self, ref_dir=DEFAULT_REF):
        Q = self.B.Q
        bad = []
        for slug in self.B.cat:
            mine = [q for q in Q if q["microtopic_slug"] == slug]
            bands = Counter(q["metadata"]["band"] for q in mine)
            tita = sum(1 for q in mine if q["question_kind"] == "tita")
            if any(bands[b] != QUOTA[b] for b in QUOTA) or tita > TITA_CAP:
                bad.append((slug, dict(bands), tita))
        for q in Q:
            b = q["metadata"]["band"]
            tier, levels = BANDS[b]
            assert q["exam_tier"] == tier and q["rubric_level"] in levels, q["id"]
            assert (q["metadata"].get("stretch") is True) == (b == 3), q["id"]
        if bad:
            for x in bad:
                print("QUOTA MISMATCH:", x)
            raise SystemExit(1)
        cue = [q["id"] for q in Q if length_cue(q)]
        print(f"length-cue: {len(cue)}" + (f" {cue}" if cue else ""))
        if cue:
            raise SystemExit(1)
        assign_variant_families(Q, self.group)
        hits = NC.check(Q, NC.load_index(ref_dir))
        for h in hits:
            print(f"NOVELTY {h['id']}\t{h['test']}\t{h['file']}\t{h['evidence']}")
        if hits:
            print(f"novelty: {len(hits)} hit(s) — rewrite the items; nothing written")
            raise SystemExit(1)
        print("novelty: 0 hits")
        self.B.write()
        kp = Counter(q["correct_label"] for q in Q if "correct_label" in q)
        mcq = sum(kp.values())
        assert max(kp.values()) <= 0.30 * mcq, f"key positions unbalanced: {dict(kp)}"
        lv = Counter((q["metadata"]["band"], q["rubric_level"]) for q in Q)
        print(f"bands×levels {dict(sorted(lv.items()))} · MCQ {mcq} · TITA {len(Q) - mcq} · keys {dict(sorted(kp.items()))}")
        fams = Counter(q["metadata"]["variant_family"] for q in Q)
        print(f"variant families {len(fams)} · sizes {dict(sorted(Counter(fams.values()).items()))}")
        return Q
