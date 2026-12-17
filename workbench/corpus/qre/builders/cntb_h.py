"""CNT-BANK-1 authoring helper shared by QRE-BANK-A, QRE-FIN-A and QRE-CK-A.

Part files call, after ``k.mt("<slug prefix>")``:

    k.f(stem, correct, [w1, w2, w3], why, basis="concept", trap=None, lv="L1", doubt=None)   # foundation (clerk)
    k.o(stem, correct, [w1, w2, w3], why, basis="concept", trap=None, lv="L3", doubt=None)   # officer (PO / Grade A)

* ``wrongs``: three strings, or ``(text, why_it_is_wrong)`` tuples.
* ``why``: the 1-3 sentence explanation.
* ``basis`` (C4): "concept", or the statute + section ("Banking Regulation Act, 1949, s. 5(b)"),
  or the RBI master direction name. A non-"concept" basis sets ``verify_fact``.
* ``doubt``: optional ``(score 1-3, reason)`` - the item's least-certain point, for REVIEW.md.

``check(B, short)`` asserts C2 counts / tier minimums and the automatable C3 / C5 rules;
``review(B, path, short, title)`` writes the per-batch REVIEW.md.
"""
import json
import re
from collections import Counter, defaultdict

PER_MICRO = 12
FACT_MIN = 6  # FACT-BANK-1: per-microtopic floor after dropped items (reported, never padded)
TIER_MIN = 4

# C5: no catch-all options.
BANNED_OPT = re.compile(r"\b(all|none|both|neither) of (the )?(above|these)\b|\bboth \(?[a-d1-4]\)? and \(?[a-d1-4]\)?", re.I)
# C3: wording that ties an item to a moment in time. Settled terms that merely contain the word are exempt.
TIME_EXEMPT = re.compile(
    r"current (account|accounts|deposit|deposits|assets|liabilities|ratio|expenditure|transfers?|prices|"
    r"account deficit|liabilit\w*|year price|flowing|electric\w*)|electric current|alternating current|direct current|"
    r"at current|presentation|present value|represent\w*", re.I)
TIME_WORDS = re.compile(r"\b(current(ly)?|latest|at present|presently|recent(ly)?|as of|this year|today|"
                        r"incumbent|newly launched|so far)\b", re.I)
# C5: British spelling. UI labels / official names that keep US spelling are listed here.
US_OK = ["World Trade Organization", "World Health Organization", "Font Color", "Fill Color", "Color Picker",
         "Center Across Selection", "Merge & Center", "Merge and Center", "Align Center", "Center Tab",
         "Data Center", "Federal Reserve", "Program Files", "Defense Advanced Research Projects Agency",
         "Recycle Bin", "Labor"]
US_SPELL = re.compile(
    r"\b\w*(iz(e|es|ed|ing|ation|ations)|yz(e|es|ed|ing))\b|\b(color\w*|favor\w*|behavior\w*|center|centers|centered|"
    r"labor\w*|honor\w*|catalog|catalogs|analog|defense|license[ds]?\b(?= to)|program(me)?s? (?=of the government)|"
    r"enroll|enrollment|fulfill|traveled|traveling|canceled|canceling|modeled|modeling|labeled|labeling|"
    r"jewelry|check(?= payable)|cheque book)\b", re.I)
SIZE_OK = re.compile(r"\b(size[ds]?|sizing|seize[ds]?|prize[ds]?|resize[ds]?|maize|citizen\w*|capsize\w*|"
                     r"bronze[ds]?|ooze[ds]?|gaze[ds]?|graze[ds]?|haze|maze[ds]?|blaze[ds]?|freeze[ds]?|breeze|"
                     r"squeeze[ds]?|snooze[ds]?|analyse\w*|oxidize\w*|Analyzer|Tanzania|Belize|Ize)\b", re.I)


def _sentences(t):
    return [s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9'\"(])", t.strip()) if s]


def cue(lengths, c):
    L = sorted(lengths)
    return L[-1] >= 25 and c == L[-1] and c > 1.15 * L[-2]


class K:
    def __init__(self, B):
        self.B, self.m = B, None

    def mt(self, key):
        hits = [s for s in self.B.cat if s.startswith(key)]
        assert len(hits) == 1, (key, hits)
        self.m = hits[0]

    def _add(self, tier, lv, stem, correct, wrongs, why, basis, trap, doubt):
        assert self.m, "call k.mt() first"
        w = [x if isinstance(x, tuple) else (x, "plausible confusion with a related concept") for x in wrongs]
        if trap is None:
            trap = f"Do not confuse the answer with '{w[0][0]}': {w[0][1]}."
        basis = (basis or "concept").strip()
        qid = self.B.add(micro=self.m, level=lv, stem=stem, correct=correct, wrongs=w, steps=[why],
                         formula=f"Basis: {basis}", trap=trap, kind="conceptual",
                         verify_fact=basis.lower() != "concept", ref=basis, tier=tier)
        q = self.B.Q[-1]
        q["basis"] = basis
        if doubt:
            assert isinstance(doubt, tuple) and doubt[0] in (1, 2, 3) and doubt[1], (qid, doubt)
            q["doubt"] = {"score": doubt[0], "reason": doubt[1]}
        return qid

    def f(self, stem, correct, wrongs, why, basis="concept", trap=None, lv="L1", doubt=None):
        assert lv in ("L1", "L2", "L3"), lv
        return self._add("foundation", lv, stem, correct, wrongs, why, basis, trap, doubt)

    def o(self, stem, correct, wrongs, why, basis="concept", trap=None, lv="L3", doubt=None):
        assert lv in ("L2", "L3", "L4"), lv
        return self._add("officer", lv, stem, correct, wrongs, why, basis, trap, doubt)


def _texts(q):
    return [q["stem"], q["_correct"], *[w for w, _ in q["_wrongs"]], q["explanation"]["steps"][0]]


def check(B, short=None, only=None):
    """C2 / C3 / C5 gates. ``short`` = {slug: (count, reason)} for microtopics allowed below 12."""
    short = short or {}
    errs = []
    cnt = Counter(q["microtopic_slug"] for q in B.Q)
    tier = Counter((q["microtopic_slug"], q["exam_tier"]) for q in B.Q)
    for slug in (only or B.cat):
        want = short.get(slug, (PER_MICRO, ""))[0]
        # FACT-BANK-1: items DROPPED by the fact-check leave a microtopic short of 12; the authored
        # count may fall but never rise, and the tier minimums become a report (not padded).
        if cnt[slug] > want or (want == PER_MICRO and cnt[slug] < FACT_MIN) or (want < PER_MICRO and cnt[slug] != want):
            errs.append(f"C2 count {slug}: {cnt[slug]} vs {want}")
        for t in ("foundation", "officer") if want else ():
            if tier[(slug, t)] < TIER_MIN:
                print(f"note: {slug} {t} {tier[(slug, t)]} < {TIER_MIN} after FACT-BANK-1 drops")
    seen = {}
    for q in B.Q:
        qid = q["id"]
        opts = [q["_correct"], *[w for w, _ in q["_wrongs"]]]
        if any(BANNED_OPT.search(o) for o in opts):
            errs.append(f"C5 catch-all option {qid}")
        ls = [len(o) for o in opts]
        if cue(ls, ls[0]):
            errs.append(f"C5 length cue {qid}: {q['_correct']!r}")
        why = q["explanation"]["steps"][0]
        if not 1 <= len(_sentences(why)) <= 3:
            errs.append(f"C5 explanation {qid}: {len(_sentences(why))} sentences")
        for t in _texts(q):
            if TIME_WORDS.search(TIME_EXEMPT.sub("", t)):
                errs.append(f"C3 time-bound wording {qid}: {TIME_WORDS.search(TIME_EXEMPT.sub('', t)).group(0)!r}")
            u = t
            for ok in US_OK:
                u = u.replace(ok, "")
            for m in US_SPELL.finditer(u):
                if not SIZE_OK.fullmatch(m.group(0)):
                    errs.append(f"C5 US spelling {qid}: {m.group(0)!r}")
        key = re.sub(r"\W+", " ", q["stem"].lower()).strip()
        if key in seen:
            errs.append(f"duplicate stem {qid} = {seen[key]}")
        seen[key] = qid
    assert not errs, "\n".join(errs)


CONFIDENT_MIN = 6  # CNT-BANK-1-FIX1: per-microtopic minimum of confident (not held) items


def split_held(B):
    """FIX1: every doubt-flagged item is held back (``hold_reason`` = its REVIEW.md note)."""
    held = [q for q in B.Q if q.get("doubt")]
    for q in held:
        q["hold_reason"] = q["doubt"]["reason"]
    return [q for q in B.Q if not q.get("doubt")], held


def below_min(B, confident):
    c = Counter(q["microtopic_slug"] for q in confident)
    return {s: c[s] for s in B.cat if c[s] < CONFIDENT_MIN}


def review(B, path, short, title, confident, held, low):
    """Per-batch REVIEW.md: confident vs held counts, microtopics below the confident minimum,
    every statute/number-basis item, the 15 least-certain items and the full held list."""
    import csv
    topic_of = {r["slug"]: r["topic"] for r in csv.DictReader(open(B.list_file, encoding="utf-8"), delimiter="\t")}
    hid = {q["id"] for q in held}
    by_topic = defaultdict(Counter)
    for q in B.Q:
        by_topic[topic_of[q["microtopic_slug"]]][(q["exam_tier"], q["id"] in hid)] += 1
    ct = Counter(q["exam_tier"] for q in confident)
    ht = Counter(q["exam_tier"] for q in held)
    md = [f"# {B.batch} — {title} — REVIEW", "",
          "Status: authored, `ai_drafted`, `draft`. Nothing here is live until the operator imports, verifies and activates it.",
          f"Held items (every item flagged uncertain) are in `{B.batch}.HELD.json` and are **not imported**; "
          f"`{B.batch}.json` keeps only the confident items.", "",
          f"**{len(B.Q)} authored** · confident {len(confident)} (foundation {ct['foundation']}, officer {ct['officer']}) · "
          f"held {len(held)} (foundation {ht['foundation']}, officer {ht['officer']}) · "
          f"microtopics {len({q['microtopic_slug'] for q in B.Q})}/{len(B.cat)}", "",
          "## Items per topic", "",
          "| Topic | Foundation confident | Foundation held | Officer confident | Officer held | Confident total |",
          "|---|---:|---:|---:|---:|---:|"]
    for t, c in by_topic.items():
        md.append(f"| {t} | {c[('foundation', False)]} | {c[('foundation', True)]} | {c[('officer', False)]} | "
                  f"{c[('officer', True)]} | {c[('foundation', False)] + c[('officer', False)]} |")
    md += ["", "## Short of target (12 authored per microtopic)", ""]
    md += [f"- `{s}` — {n} items: {why}" for s, (n, why) in short.items()] or ["- None."]
    md += ["", f"## Microtopics below {CONFIDENT_MIN} confident items (not padded)", ""]
    md += [f"- `{s}` — {n} confident" + (f" ({short[s][1]})" if s in short else "") for s, n in low.items()] or ["- None."]
    combo = re.compile(r"^(\d(, \d)*( and \d)?( only)?|\d only)$")  # statement-combination keys are not numbers
    stat = [q for q in B.Q if q["basis"].lower() != "concept"
            or (re.search(r"\d", q["_correct"]) and not combo.match(q["_correct"]))]
    md += ["", f"## Items whose basis is a statute / direction or whose key is a number ({len(stat)})", "",
           "| ID | Microtopic | Tier | Basis | Key | Held |", "|---|---|---|---|---|---|"]
    for q in stat:
        k = q["_correct"].replace("|", "/")
        md.append(f"| {q['id']} | {q['microtopic_name']} | {q['exam_tier']} | {q['basis'].replace('|', '/')} | {k} | "
                  f"{'held' if q['id'] in hid else ''} |")
    doubt = sorted(held, key=lambda q: (-q["doubt"]["score"], q["id"]))
    md += ["", "## 15 least-certain items", "", "| ID | Microtopic | Why uncertain |", "|---|---|---|"]
    md += [f"| {q['id']} | {q['microtopic_name']} | {q['doubt']['reason'].replace('|', '/')} |" for q in doubt[:15]]
    md += ["", f"## Held items ({len(held)}) — `{B.batch}.HELD.json`", "", "| ID | Microtopic | Tier | Score | Hold reason |",
           "|---|---|---|---:|---|"]
    md += [f"| {q['id']} | {q['microtopic_name']} | {q['exam_tier']} | {q['doubt']['score']} | "
           f"{q['hold_reason'].replace('|', '/')} |" for q in sorted(held, key=lambda q: q["id"])]
    open(path, "w", encoding="utf-8").write("\n".join(md) + "\n")


def build(B, parts, short, title):
    """Authored set must pass C2 (12 per microtopic, tier minimums) and C3/C5; then FIX1 splits it into the
    imported confident batch (``<batch>.json``) and the held batch (``<batch>.HELD.json``, never imported)."""
    import os
    from reglib import Batch
    k = K(B)
    for p in parts:
        p.add_all(k)
    check(B, short)
    confident, held = split_held(B)
    low = below_min(B, confident)
    for s, n in low.items():
        print(f"{B.batch}: below {CONFIDENT_MIN} confident — {s}: {n}")
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    review(B, os.path.join(here, "out", f"{B.batch}.REVIEW.md"), short, title, confident, held, low)
    B.Q = confident
    B.write()
    H = Batch(f"{B.batch}.HELD", B.subject, B.prefix, list_file=B.list_file)
    H.Q = held
    H.write()
    return low
