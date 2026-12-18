"""Shared helpers for the QRE-ENG-REF-<GROUP> builders (EN-REF-1, English).

Same contract as QA-REF-1 (``qaref_common``), adapted to English:

* bands (QR-d): 1 = foundation L1–L2 · 2 = officer L2–L3 · 3 = officer L3–L4 + ``stretch``
  (L4 only inside a stimulus set); every item carries ``metadata.band``;
* quota: per microtopic 16 band-1 + 16 band-2 + 8 band-3 = 40, MCQ only, 4 options;
* ``metadata.variant_family`` (ENR-d), computed here, never hand-written per item:
  - vocabulary / idiom / phrasal-verb / confused-pair items (built with ``target=``): one family
    per target, so two items never share a family through a stock stem ("Choose the synonym of");
  - error-spotting and improvement items (built with ``rule=``): family = the rule tested;
  - set items: the stimulus group id (passage cloze, one microtopic); an RC set, whose questions sit in
    different microtopics, gets one family per group × microtopic;
  - anything else: the QA-REF template key (stem lower-cased, numbers -> #) within the microtopic;
  no family may exceed 8 items or span two microtopics;
* gates before ``write()``: quota / tiers, the BRIEF length-cue check (0), the QR-f novelty gate
  (rules i–ii from ``novelty_check``), rule (iii) — 3+ of an item's 4 option texts equal the option
  texts of one source question in the same microtopic — VENDORED here until QR-REF-1's
  ``novelty_check.py --options`` lands, and rule (iv) — a vocabulary item whose target word AND
  correct answer both equal a source question's (same microtopic); after it, key positions (≤30 %),
  family sizes (≤8) and RC passage length (250–450 words).

Reference material (``$QRE_REF_EN`` or ``D:/GovtExamAgent/qre-ref/english``) is used for calibration
only: every sentence, passage and option set here is original.
"""
import os as _os
import re
import sys
import random
from collections import Counter

_HERE = _os.path.dirname(_os.path.abspath(__file__))
_REG = _os.path.dirname(_HERE)
sys.path.insert(0, _REG)
sys.path.insert(0, _HERE)
from reglib import Batch  # noqa: E402
from qaref_common import length_cue, template_key, BANDS, QUOTA  # noqa: E402
import novelty_check as NC  # noqa: E402

REF_NOTE = ("EN-REF-1 authored item: topic mix, pattern and difficulty calibrated against coaching material; "
            "original sentences, passages and options — no text, passages, option sets or word lists reproduced.")
DEFAULT_REF = _os.environ.get("QRE_REF_EN", r"D:\GovtExamAgent\qre-ref\english")
FAMILY_CAP = 8
RC_WORDS = (250, 450)
L = "ABCD"
ES_LEAD = ("Read the sentence and find the part that contains a grammatical or usage error. "
           "If there is no error, choose (D) 'No error'.")


def micro_short(slug):
    """'eng-synonyms-6113204e' -> 'synonyms'."""
    body = slug[4:] if slug.startswith("eng-") else slug
    head, _, tail = body.rpartition("-")
    return head if len(tail) == 8 and all(c in "0123456789abcdef" for c in tail) else body


def norm_opt(t):
    """Option text normalised as in QR-f (i): lower-case, numbers -> #, punctuation stripped."""
    return " ".join(NC.tokens(t))


def slugify(t):
    return re.sub(r"[^a-z0-9]+", "-", (t or "").lower()).strip("-")


# ---------------- rule (iii) (vendored) and rule (iv) ----------------
def options_hits(Q, recs, need=3):
    """Rule (iii): >= ``need`` of an item's option texts equal option texts of ONE source question
    in the same microtopic (normalised as in rule (i)). Returns hit dicts like ``NC.check``."""
    by_micro = {}
    for r in recs:
        opts = {norm_opt(o) for o in (r.get("options") or []) if norm_opt(o)}
        if len(opts) >= need:
            for m in r["_micro"]:
                by_micro.setdefault(m, []).append((r, opts))
    hits = []
    for q in Q:
        mine = {norm_opt(t) for t in item_options(q)}
        for r, opts in by_micro.get(q["microtopic_slug"], []):
            shared = mine & opts
            if len(shared) >= need:
                hits.append({"id": q["id"], "test": "options", "file": r["file"], "evidence": f"{len(shared)} shared options"})
                break
    return hits


def pairing_hits(Q, recs):
    """Rule (iv): a vocabulary item (built with ``target=``) is rejected when its target word AND its
    correct answer both equal a source question's target word and answer, in the same microtopic."""
    src = {}
    for r in recs:
        if r.get("target_word") and r.get("answer"):
            for m in r["_micro"]:
                src.setdefault(m, set()).add((norm_opt(r["target_word"]), norm_opt(r["answer"])))
    hits = []
    for q in Q:
        t = q.get("_target")
        if not t:
            continue
        key = norm_opt(item_key(q))
        if (norm_opt(t), key) in src.get(q["microtopic_slug"], set()):
            hits.append({"id": q["id"], "test": "pairing", "file": "", "evidence": f"{t} -> {item_key(q)}"})
    return hits


def item_options(q):
    if q.get("options"):
        return [o["text"] for o in q["options"]]
    return [q["_correct"]] + [w[0] for w in q["_wrongs"]]


def item_key(q):
    if q.get("options"):
        return [o["text"] for o in q["options"] if o["is_correct"]][0]
    return q["_correct"]


# ---------------- families ----------------
def assign_families(Q, group):
    tk_seen = {}
    sg_micros = {}
    for q in Q:
        if q.get("stimulus_group"):
            sg_micros.setdefault(q["stimulus_group"], set()).add(q["microtopic_slug"])
    for q in Q:
        slug, ms = q["microtopic_slug"], micro_short(q["microtopic_slug"])
        if q.get("stimulus_group"):
            # a single-microtopic set (passage cloze) is one family; a set whose questions are tagged to
            # different microtopics (RC) gets one family per microtopic, so no family spans two.
            sg = q["stimulus_group"]
            fam = sg if len(sg_micros[sg]) == 1 else f"{sg}-{ms}"
        elif q.get("_target"):
            fam = f"{group}-{ms}-{slugify(q['_target'])}"
        elif q.get("_rule"):
            fam = f"{group}-{q['_rule']}"
        else:
            k = (slug, template_key(q["stem"]))
            if k not in tk_seen:
                tk_seen[k] = f"{group}-{ms}-t{1 + sum(1 for s, _ in tk_seen if s == slug)}"
            fam = tk_seen[k]
        q["metadata"]["variant_family"] = fam
    owner = {}
    for q in Q:
        f = q["metadata"]["variant_family"]
        assert owner.setdefault(f, q["microtopic_slug"]) == q["microtopic_slug"], f"family {f} spans two microtopics"
    size = Counter(q["metadata"]["variant_family"] for q in Q)
    big = {f: n for f, n in size.items() if n > FAMILY_CAP}
    assert not big, f"families above {FAMILY_CAP}: {big}"
    return size


class _FixedBatch(Batch):
    """reglib Batch whose error-spotting items keep the printed (A)(B)(C)(D) order; every other item
    is key-balanced exactly as reglib does."""

    def _finalise(self):
        free = [q for q in self.Q if "_seq" not in q]
        n = len(free)
        pos = ([0, 1, 2, 3] * (n // 4 + 1))[:n]
        random.Random(self.batch + "-keys").shuffle(pos)
        pmap = {q["id"]: p for q, p in zip(free, pos)}
        for q in self.Q:
            if "_seq" in q:
                seq = q.pop("_seq"); q.pop("_wrongs"); q.pop("_correct")
                opts = [{"text": t, "is_correct": c, "error": e} for t, c, e in seq]
                p = [i for i, o in enumerate(opts) if o["is_correct"]][0]
            else:
                p = pmap[q["id"]]
                wrong = list(q.pop("_wrongs")); random.Random(q["id"]).shuffle(wrong)
                c = q.pop("_correct")
                opts = [{"text": t, "is_correct": False, "error": e} for t, e in wrong]
                opts.insert(p, {"text": c, "is_correct": True, "error": None})
            for i, o in enumerate(opts):
                o["label"] = L[i]
            q["options"] = opts
            q["correct_label"] = L[p]


def wc(text):
    return len(re.findall(r"[A-Za-z’'-]+", text))


class EnBatch:
    def __init__(self, group):
        self.group = group
        self.B = _FixedBatch(f"QRE-ENG-REF-{group}", "english-language", f"ENR{group}",
                             list_file=_os.path.join(_REG, "lists", f"ENG-REF-{group}.tsv"))
        self.passages = {}

    # ---------- adding ----------
    def _tier(self, band, level, group):
        tier, levels = BANDS[band]
        assert level in levels, f"band {band} takes {levels}; got {level}"
        if level == "L4":
            assert group, "L4 is reserved for stimulus sets (BRIEF_QRE)"
        return tier

    def _tag(self, band, target=None, rule=None):
        q = self.B.Q[-1]
        q["metadata"] = {"band": band, **({"stretch": True} if band == 3 else {})}
        if target:
            q["_target"] = target
        if rule:
            q["_rule"] = rule
        return q["id"]

    def mcq(self, micro, band, level, stem, key, wrongs, why, formula, trap, target=None, rule=None,
            group=None, kind="conceptual"):
        """wrongs = [(text, why it fails)]. Steps = the reasoning, then one line per distractor."""
        tier = self._tier(band, level, group)
        steps = ([why] if isinstance(why, str) else list(why)) + [f"Not “{w}”: {e}." for w, e in wrongs]
        self.B.add(micro=micro, level=level, stem=stem, correct=key, wrongs=list(wrongs), steps=steps,
                   formula=formula, trap=trap, kind=kind if not group else "case", group=group, ref=REF_NOTE, tier=tier)
        return self._tag(band, target, rule)

    def es(self, micro, band, level, segs, err, fix, why, formula, trap, rule, lead=ES_LEAD):
        """Segment error spotting: segs = 3 parts -> (A)(B)(C) + (D) No error; err = 0..2 or None.
        Option order is fixed to the printed marks."""
        tier = self._tier(band, level, None)
        assert len(segs) == 3 and (err is None or err in (0, 1, 2))
        body = " ".join(f"({L[i]}) {s}" for i, s in enumerate(segs)) + " (D) No error"
        seq = []
        for i in range(3):
            ok = err == i
            seq.append((f"({L[i]}) {segs[i]}", ok, None if ok else "this part is correct as written"))
        seq.append(("(D) No error", err is None, None if err is None else f"misses the error in part ({L[err]})"))
        corr = [t for t, c, _ in seq if c][0]
        wr = [(t, e) for t, c, e in seq if not c]
        steps = [why, ("Corrected: " if err is not None else "Correct as written: ") + fix,
                 "Other parts: " + ", ".join(f"({L[i]})" for i in range(3) if i != err) + " are correct as written."]
        self.B.add(micro=micro, level=level, stem=lead + "\n\n" + body, correct=corr, wrongs=wr, steps=steps,
                   formula=formula, trap=trap, kind="conceptual", ref=REF_NOTE, tier=tier)
        self.B.Q[-1]["_seq"] = seq
        return self._tag(band, rule=rule)

    SLOTS = [(1, "L1")] * 8 + [(1, "L2")] * 8 + [(2, "L2")] * 8 + [(2, "L3")] * 8 + [(3, "L3")] * 8

    def run(self, micro, rows, rules, lead=None):
        """40 rows in slot order (8 B1-L1, 8 B1-L2, 8 B2-L2, 8 B2-L3, 8 B3-L3). Row shapes:
        ("E", rule, "seg A | seg B | seg C", err 0-2 or None, corrected segment, why)   segment error spotting
        ("M", rule, stem, key, [(wrong, why it fails) x3], why)                          4-option MCQ
        ("V", target, stem, key, [(wrong, why) x3], why)                                  vocabulary-type MCQ
        rules[rule] = (formula, trap); for "V" rows the microtopic's rules["*"] is used."""
        assert len(rows) == 40, (micro, len(rows))
        for (band, level), r in zip(self.SLOTS, rows):
            if r[0] == "E":
                _, rule, segs, err, cor, why = r
                segs = [s.strip() for s in segs.split("|")]
                fix = " ".join(cor if i == err else s for i, s in enumerate(segs))
                self.es(micro, band, level, segs, err, fix, why, rules[rule][0], rules[rule][1], rule)
            elif r[0] == "M":
                _, rule, stem, key, wrongs, why = r
                self.mcq(micro, band, level, (lead + "\n\n" + stem) if lead else stem, key, wrongs, why,
                         rules[rule][0], rules[rule][1], rule=rule)
            else:
                _, target, stem, key, wrongs, why = r
                f, t = rules["*"]
                self.mcq(micro, band, level, (lead + "\n\n" + stem) if lead else stem, key, wrongs, why, f, t, target=target)

    def passage(self, gid, text):
        n = wc(text)
        self.passages[gid] = n
        return n

    # ---------- gates ----------
    def finish(self, ref_dir=DEFAULT_REF, rc_groups=()):
        Q = self.B.Q
        bad = []
        for slug in self.B.cat:
            mine = [q for q in Q if q["microtopic_slug"] == slug]
            bands = Counter(q["metadata"]["band"] for q in mine)
            if any(bands[b] != QUOTA[b] for b in QUOTA):
                bad.append((slug, dict(bands)))
        for q in Q:
            b = q["metadata"]["band"]
            tier, levels = BANDS[b]
            assert q["exam_tier"] == tier and q["rubric_level"] in levels, q["id"]
            assert (q["metadata"].get("stretch") is True) == (b == 3), q["id"]
        if bad:
            for x in bad:
                print("QUOTA MISMATCH:", x)
            raise SystemExit(1)
        for gid in rc_groups:
            n = self.passages[gid]
            assert RC_WORDS[0] <= n <= RC_WORDS[1], f"{gid}: passage has {n} words"
        cue = [q["id"] for q in Q if length_cue(q)]
        print(f"length-cue: {len(cue)}" + (f" {cue}" if cue else ""))
        if cue:
            raise SystemExit(1)
        sizes = assign_families(Q, self.group)
        recs = NC.load_index(ref_dir)
        hits = NC.check(Q, recs) + options_hits(Q, recs) + pairing_hits(Q, recs)
        for h in hits:
            print(f"NOVELTY {h['id']}\t{h['test']}\t{h['file']}\t{h['evidence']}")
        if hits:
            print(f"novelty: {len(hits)} hit(s) — rewrite the items; nothing written")
            raise SystemExit(1)
        print("novelty: 0 hits (rules i, ii, iii-vendored, iv)")
        for q in Q:
            q.pop("_target", None)
            q.pop("_rule", None)
        self.B.write()
        kp = Counter(q["correct_label"] for q in Q)
        assert max(kp.values()) <= 0.30 * len(Q), f"key positions unbalanced: {dict(kp)}"
        lv = Counter((q["metadata"]["band"], q["rubric_level"]) for q in Q)
        print(f"bands×levels {dict(sorted(lv.items()))} · MCQ {len(Q)} · keys {dict(sorted(kp.items()))}")
        print(f"variant families {len(sizes)} · sizes {dict(sorted(Counter(sizes.values()).items()))}")
        return Q
