"""Shared helpers for the QRE-GIR-REF-<GROUP> builders (QR-REF-1, Reasoning).

Same contract as QA-REF-1 (``qaref_common``, imported, never edited):

* bands (QR-d): 1 = foundation L1–L2 · 2 = officer L2–L3 · 3 = officer L3–L4 + ``stretch``;
* quota (QRR-c): per microtopic 16 band-1 + 16 band-2 + 8 band-3 = 40; type-in only for
  numeric answers, at most 25 % of a microtopic; 4 options everywhere;
* puzzles / arrangements (QRR-d) are sets of 4–5 questions on one original stimulus,
  sharing a ``stimulus_group``; the set is one variant family;
* variant families (QRR-e): computed here, never hand-written. A standalone item's family is
  its microtopic + the rule type the builder records for it (generator + parameters, e.g.
  ``syl-two-32``; reasoning stems differ in names/letters, so the numeric template key of
  QA-REF would leave every item a singleton); no family exceeds ``FAMILY_CAP`` members (larger
  groups are split in build order);
* gates before ``Batch.write()``: quota/levels, length-cue 0, novelty (QR-f rules i–ii plus
  rule iii, option-set echo, i.e. ``novelty_check --options``) against the reasoning reference
  index (outside the repo); after it, key positions (no label above 30 %), family cap and
  set shape (contiguous, 4–5 items).

Reference books calibrate topic mix, pattern and difficulty only: no text, figures, option
sets or arrangements from them appear in any item.
"""
import os as _os
import re
from collections import Counter, OrderedDict

from qaref_common import (Batch, F, n, fr, length_cue, template_key, micro_short, BANDS, QUOTA,  # noqa: F401
                          TITA_CAP, NC, _REG)

REF_NOTE = ("QR-REF-1 authored item: topic mix, pattern and difficulty calibrated against reasoning reference books; "
            "original wording, entities and options — no text, arrangement or option set reproduced.")
DEFAULT_REF = _os.environ.get("QRE_REF_REASONING", r"D:\GovtExamAgent\qre-ref\reasoning")
FAMILY_CAP = 8
SET_SIZES = (4, 5)
SUBJECT = "general-intelligence-reasoning"
# stock question lines of the GIR-A engines, re-worded for this bank
STOCK_STEMS = {"Which of the following statements is true?": "Which one of these statements is correct?",
               "Which of the following statements is NOT true?": "Which one of these statements is incorrect?"}


def nth(k):
    """English ordinal: 1st, 2nd, 3rd, 4th, 11th, 21st, 23rd."""
    return f"{k}th" if 10 <= k % 100 <= 20 else f"{k}" + {1: "st", 2: "nd", 3: "rd"}.get(k % 10, "th")


class EchoError(AssertionError):
    """mcq(clean=True) found no distractor set that clears the novelty gate: regenerate the item."""


class GirBatch:
    def __init__(self, group):
        self.group = group
        self.B = Batch(f"QRE-GIR-REF-{group}", SUBJECT, f"QRG{group}",
                       list_file=_os.path.join(_REG, "lists", f"GIR-REF-{group}.tsv"))
        self.rule = {}
        self.remap = None  # optional {old option text: new option text}, applied by shim()
        self.stem_remap = None  # optional {old stem substring: new substring}, applied by shim()
        self.text_remap = dict(STOCK_STEMS)  # stock engine stem lines re-worded (mcq() and shim())
        self._ref = None
        self.clean_default = False  # True: every mcq() picks a distractor set that clears rule (iii)

    # ---------- adding ----------
    def _tier(self, band, level, group):
        tier, levels = BANDS[band]
        assert level in levels, f"band {band} takes {levels}; got {level}"
        if level == "L4":
            assert group, "L4 is reserved for case sets (BRIEF_QRE)"
        return tier

    def _tag(self, qid, band, rule, group):
        q = self.B.Q[-1]
        assert q["id"] == qid
        q["metadata"] = {"band": band, **({"stretch": True} if band == 3 else {})}
        assert group or rule, f"{qid}: standalone items record a rule type (QRR-e)"
        self.rule[qid] = rule
        return qid

    def echo(self, micro, stem, options=(), ref_dir=DEFAULT_REF):
        """Novelty pre-check for a prospective item (rules i–iii): True if it would be rejected.
        Set builders call it to regenerate a set (fresh puzzle) instead of failing at finish()."""
        if self._ref is None:
            self._ref = NC._Ref(NC.load_index(ref_dir))
        q = {"id": "?", "microtopic_slug": micro, "stem": _remap_text(stem, self.text_remap),
             "_correct": options[0] if options else "", "_wrongs": [(o, "") for o in options[1:]]}
        return bool(NC.check([q], self._ref, options=len(options) == 4))

    def mcq(self, micro, band, level, stem, key, cands, steps, formula, trap, rule=None, fmt=None, unit="",
            kind="conceptual", group=None, clean=False):
        """cands = [(value, error)]; the first three distinct from the key and each other are used.
        clean=True (closed option vocabularies such as compass points): the first three-distractor
        combination, in candidate order, whose option set clears the novelty gate is used instead."""
        tier = self._tier(band, level, group)
        stem = _remap_text(stem, self.text_remap)
        fmt = fmt or n
        f = (lambda v: v if isinstance(v, str) else fmt(v) + unit)
        kt = f(key)
        seen, pool = {kt}, []
        for v, e in cands:
            t = f(v)
            if t in seen:
                continue
            seen.add(t)
            pool.append((t, e))
        wr = pool[:3]
        if clean or self.clean_default:
            from itertools import combinations
            wr = next((list(c) for c in combinations(pool, 3) if not self.echo(micro, stem, [kt] + [t for t, _ in c])), [])
            if not wr:
                raise EchoError(f"no distractor set clears the novelty gate: {stem[:90]!r}")
        assert len(wr) == 3, f"not enough distinct distractors: {stem[:90]!r} key={kt} got={wr}"
        qid = self.B.add(micro=micro, level=level, stem=stem, correct=kt, wrongs=wr, steps=steps,
                         formula=formula, trap=trap, kind="case" if group else kind, group=group, ref=REF_NOTE, tier=tier)
        return self._tag(qid, band, rule, group)

    def tita(self, micro, band, level, stem, value, steps, formula, trap, rule=None, group=None):
        tier = self._tier(band, level, group)
        assert float(value) == int(float(value)), f"type-in keys are integers; got {value!r}"
        qid = self.B.add_tita(micro=micro, level=level, stem=stem, value=int(float(value)), tolerance=0,
                              steps=steps, formula=formula, trap=trap, tier=tier, group=group)
        return self._tag(qid, band, rule, group)

    def shim(self, band, rule=None):
        """A reglib-``Batch``-shaped adapter for the seeded GIR-A engines (gira_logic / gira_arr /
        gira_misc): they call ``.add(...)``; the item is re-tiered from ``band``, gets the QR-REF note
        (plus the engine's own verification note) and is tagged with band/stretch and ``rule``."""
        X = self

        class _Shim:
            cat = X.B.cat
            Q = X.B.Q

            def add(self, micro, level, stem, correct, wrongs, steps, formula, trap, kind="conceptual", group=None,
                    verify_fact=False, ref=None, tier=None):
                t = X._tier(band, level, group)
                rm = X.remap or {}
                correct = rm.get(correct, correct)
                wrongs = [(rm.get(w, w), e) for w, e in wrongs]
                steps = [_remap_text(s, rm) for s in steps]
                stem = _remap_text(_remap_text(stem, X.stem_remap or {}), X.text_remap)
                note = REF_NOTE + ((" " + ref) if ref else "")
                qid = X.B.add(micro=micro, level=level, stem=stem, correct=correct, wrongs=wrongs, steps=steps,
                              formula=formula, trap=trap, kind=kind, group=group, ref=note, tier=t)
                return X._tag(qid, band, rule or f"engine:{kind}", group)

        return _Shim()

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
        sets = check_sets(Q)
        cue = [q["id"] for q in Q if length_cue(q)]
        print(f"length-cue: {len(cue)}" + (f" {cue}" if cue else ""))
        if cue:
            raise SystemExit(1)
        assign_families(Q, self.group, self.rule)
        hits = NC.check(Q, self._ref or NC.load_index(ref_dir), options=True)
        for h in hits:
            print(f"NOVELTY {h['id']}\t{h['test']}\t{h['file']}\t{h['evidence']}")
        if hits:
            print(f"novelty: {len(hits)} hit(s) — rewrite the items; nothing written")
            raise SystemExit(1)
        print("novelty: 0 hits (rules i–iii)")
        self.B.write()
        kp = Counter(q["correct_label"] for q in Q if "correct_label" in q)
        mcq = sum(kp.values())
        assert max(kp.values()) <= 0.30 * mcq, f"key positions unbalanced: {dict(kp)}"
        lv = Counter((q["metadata"]["band"], q["rubric_level"]) for q in Q)
        fams = Counter(q["metadata"]["variant_family"] for q in Q)
        print(f"bands×levels {dict(sorted(lv.items()))} · MCQ {mcq} · TITA {len(Q) - mcq} · keys {dict(sorted(kp.items()))}")
        print(f"sets {sets} · variant families {len(fams)} · sizes {dict(sorted(Counter(fams.values()).items()))}")
        return Q


def _remap_text(s, rm):
    for a, b in rm.items():
        s = s.replace(a, b)
    return s


def check_sets(Q):
    """QRR-d: every stimulus group is contiguous, has 4–5 items and stays in one microtopic."""
    seen, order = OrderedDict(), []
    for i, q in enumerate(Q):
        g = q.get("stimulus_group")
        if g:
            seen.setdefault(g, []).append(i)
    for g, ix in seen.items():
        assert ix == list(range(ix[0], ix[0] + len(ix))), f"set {g} is not contiguous"
        assert len(ix) in SET_SIZES, f"set {g} has {len(ix)} items"
        assert len({Q[i]["microtopic_slug"] for i in ix}) == 1, f"set {g} spans microtopics"
    return len(seen)


def assign_families(Q, group, rules):
    """QRR-e. Set items -> their stimulus group id. Standalone items -> one family per
    (microtopic, rule type), split into chunks of at most FAMILY_CAP in build order."""
    keyed, count, per_slug = {}, Counter(), Counter()
    for q in Q:
        if q.get("stimulus_group"):
            q["metadata"]["variant_family"] = q["stimulus_group"]
            continue
        slug = q["microtopic_slug"]
        k = (slug, rules[q["id"]])
        if k not in keyed or count[keyed[k]] >= FAMILY_CAP:
            per_slug[slug] += 1
            keyed[k] = f"{group}-{micro_short(slug)}-{per_slug[slug]}"
        fam = keyed[k]
        count[fam] += 1
        q["metadata"]["variant_family"] = fam
    owner = {}
    for q in Q:
        f = q["metadata"]["variant_family"]
        assert owner.setdefault(f, q["microtopic_slug"]) == q["microtopic_slug"], f"family {f} spans two microtopics"
    sizes = Counter(q["metadata"]["variant_family"] for q in Q)
    assert max(sizes.values()) <= FAMILY_CAP, f"family above {FAMILY_CAP}: {sizes.most_common(1)}"
    return Q


def questions_clean(X, micro, geo, w, clues, rng, prefs, k):
    """``gira_arr.questions_for`` (unchanged engine) with a novelty filter: a question whose stem or
    option set would echo a reference question (rules i–iii) is dropped and the next preferred /
    fallback question type is tried. Weekday names, person letters and small counts are closed
    vocabularies, so a fresh puzzle alone does not clear rule (iii)."""
    from gira_arr import QFUN, FALLBACK
    from gira_engine import length_cue as _lc
    stim = geo.intro() + "\n\n" + "\n".join(f"- {c.text}" for c in clues)
    out, seen = [], set()
    for t in list(prefs) + FALLBACK:
        if len(out) >= k:
            break
        if t in seen and t not in ("odd_pairs", "rel"):
            continue
        for _ in range(12):
            q = QFUN[t](geo, w, rng, clues)
            if q is None:
                break
            texts = [q["correct"]] + [x[0] for x in q["wrongs"]]
            if len(q["wrongs"]) != 3 or len(set(texts)) != 4 or _lc(texts, q["correct"]):
                continue
            if any(q["q"] == o["q"] for o in out):
                continue
            if X.echo(micro, stim + "\n\n" + q["q"], texts):
                continue
            out.append(q)
            seen.add(t)
            break
    assert len(out) == k, f"only {len(out)} questions"
    return out
