#!/usr/bin/env python3
"""QA-REF-1 novelty gate (QR-f): an authored item must not echo a reference question.

The reference set lives OUTSIDE the repo (coaching material, calibration only):
``<ref>/index.jsonl``, one record per source question::

    {"file": str, "microtopic_guess": str | [str], "text": str, "numbers": [str]}

An item is REJECTED if either test fails:

(i)  8-gram echo — the item shares any 8-word sequence with a source question.
     Text is lower-cased, every number becomes ``#``, punctuation is stripped.
     Checked texts: the stem and each option separately (what the learner sees).
     A window counts as a word sequence only if it holds at least ``MIN_WORDS``
     word tokens (alphabetic, 2+ letters): a run of placeholders such as a table
     row or a number series (``# # # # and # # is``) carries no wording and would
     otherwise match every DI table and series in the reference set.
(ii) number-multiset echo — within the same microtopic (the item's slug is in the
     source's ``microtopic_guess``), the stem uses exactly the same multiset of
     3 or more numbers as a source question.
(iii) option-set echo (QR-REF-1; only with ``--options`` / ``check(..., options=True)``) —
     within the same microtopic, 3 or more of the item's option texts equal option
     texts of one source question (source records carry ``options``). Options are
     normalised as in (i); an option with no word token (a bare number, letter or
     symbol) is compared literally instead (lower-cased, punctuation stripped, digits
     kept), since masking would make every numeric option the same ``#``.

    python workbench/corpus/qre/builders/novelty_check.py --ref D:/GovtExamAgent/qre-ref/quant \
        --batch workbench/corpus/qre/out/QRE-QA-REF-PCT.json
    python workbench/corpus/qre/builders/novelty_check.py --options --ref D:/GovtExamAgent/qre-ref/reasoning \
        --batch workbench/corpus/qre/out/QRE-GIR-REF-PUZ.json

Exit 0 when clean, 1 on any hit (each printed as item id, source file, evidence),
2 on a usage error. Builders import ``load_index`` / ``check`` and run the gate on
the in-memory batch before ``Batch.write()``.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

N = 8
MIN_SHARED_NUMBERS = 3
MIN_WORDS = 5
MIN_SHARED_OPTIONS = 3
_WORD = re.compile(r"[a-z]{2,}")

_NUM = re.compile(r"\d+(?:\.\d+)?")
_INDIAN_COMMA = re.compile(r"(?<=\d),(?=\d)")
_NUM_TOKEN = re.compile(r"\d[\d,]*(?:\.\d+)?")
_NON_WORD = re.compile(r"[^a-z0-9#\s]+")


def tokens(text: str) -> list[str]:
    """Lower-case, numbers -> ``#``, punctuation stripped, whitespace-split."""
    t = _NUM_TOKEN.sub(" # ", (text or "").lower())
    return _NON_WORD.sub(" ", t).split()


def ngrams(text: str, n: int = N) -> set[tuple[str, ...]]:
    tk = tokens(text)
    grams = (tuple(tk[i:i + n]) for i in range(len(tk) - n + 1))
    return {g for g in grams if sum(1 for t in g if _WORD.fullmatch(t)) >= min(MIN_WORDS, n)}


def numbers(text: str) -> list[str]:
    """Numbers in ``text`` as canonical strings (``1,20,000`` -> ``120000``, ``2.50`` -> ``2.5``)."""
    out = []
    for x in _NUM.findall(_INDIAN_COMMA.sub("", text or "")):
        out.append(x.rstrip("0").rstrip(".") if "." in x else x.lstrip("0") or "0")
    return out


def option_key(text: str) -> str:
    """Rule (iii) normal form of one option text."""
    tk = tokens(text)
    if any(_WORD.fullmatch(t) for t in tk):
        return " ".join(tk)
    return " ".join(_NON_WORD.sub(" ", (text or "").lower()).split())


def _canon(nums: list) -> Counter:
    return Counter(numbers(" ".join(str(x) for x in nums)))


def load_index(ref_dir: "str | Path") -> list[dict]:
    path = Path(ref_dir) / "index.jsonl"
    if not path.is_file():
        raise FileNotFoundError(f"reference index not found: {path}")
    recs = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            g = r.get("microtopic_guess") or []
            r["_micro"] = {g} if isinstance(g, str) else set(g)
            r["_nums"] = _canon(r.get("numbers") or [])
            r["_opts"] = {option_key(o) for o in r.get("options") or [] if option_key(o)}
            recs.append(r)
    return recs


class _Ref:
    def __init__(self, recs: list[dict]):
        self.grams: dict[tuple[str, ...], dict] = {}
        for r in recs:
            for g in ngrams(r["text"]):
                self.grams.setdefault(g, r)
        self.by_micro: dict[str, list[dict]] = {}
        for r in recs:
            if sum(r["_nums"].values()) >= MIN_SHARED_NUMBERS:
                for m in r["_micro"]:
                    self.by_micro.setdefault(m, []).append(r)
        self.opts_by_micro: dict[str, list[dict]] = {}
        for r in recs:
            if len(r.get("_opts") or ()) >= MIN_SHARED_OPTIONS:
                for m in r["_micro"]:
                    self.opts_by_micro.setdefault(m, []).append(r)


def item_texts(q: dict) -> list[str]:
    """Stem plus each option text, for either the finalised (``options``) or the
    pre-``write()`` (``_correct`` / ``_wrongs``) reglib shape."""
    texts = [q["stem"]]
    if q.get("options"):
        texts += [o["text"] for o in q["options"]]
    elif "_correct" in q:
        texts += [q["_correct"]] + [w[0] for w in q["_wrongs"]]
    return texts


def option_texts(q: dict) -> list[str]:
    if q.get("options"):
        return [o["text"] for o in q["options"]]
    if "_correct" in q:
        return [q["_correct"]] + [w[0] for w in q["_wrongs"]]
    return []


def check(questions: list[dict], recs: "list[dict] | _Ref", options: bool = False) -> list[dict]:
    ref = recs if isinstance(recs, _Ref) else _Ref(recs)
    hits = []
    for q in questions:
        for t in item_texts(q):
            for g in sorted(ngrams(t)):
                if g in ref.grams:
                    hits.append({"id": q["id"], "test": "8-gram", "file": ref.grams[g]["file"],
                                 "evidence": " ".join(g)})
                    break
        mine = Counter(numbers(q["stem"]))
        if sum(mine.values()) >= MIN_SHARED_NUMBERS:
            for r in ref.by_micro.get(q["microtopic_slug"], []):
                if r["_nums"] == mine:
                    hits.append({"id": q["id"], "test": "numbers", "file": r["file"],
                                 "evidence": " ".join(sorted(mine.elements(), key=lambda s: (len(s), s)))})
                    break
        if options:
            ko = {option_key(t) for t in option_texts(q)} - {""}
            if len(ko) >= MIN_SHARED_OPTIONS:
                for r in ref.opts_by_micro.get(q["microtopic_slug"], []):
                    same = ko & r["_opts"]
                    if len(same) >= MIN_SHARED_OPTIONS:
                        hits.append({"id": q["id"], "test": "options", "file": r["file"],
                                     "evidence": " | ".join(sorted(same))})
                        break
    return hits


def nearest(q: dict, recs: list[dict], n: int = N) -> tuple[int, str]:
    """Best n-gram overlap count with any single source question, and its file (spot-check)."""
    mine = set().union(*(ngrams(t, n) for t in item_texts(q)))
    best, f = 0, ""
    for r in recs:
        k = len(mine & ngrams(r["text"], n))
        if k > best:
            best, f = k, r["file"]
    return best, f


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--ref", required=True, help="directory holding index.jsonl")
    ap.add_argument("--batch", required=True, action="append", help="out/<batch>.json (repeatable)")
    ap.add_argument("--options", action="store_true", help="also apply rule (iii), option-set echo")
    a = ap.parse_args(argv)
    try:
        ref = _Ref(load_index(a.ref))
    except FileNotFoundError as e:
        print(e, file=sys.stderr)
        return 2
    total = 0
    for b in a.batch:
        qs = json.loads(Path(b).read_text(encoding="utf-8"))["questions"]
        hits = check(qs, ref, options=a.options)
        for h in hits:
            print(f"{h['id']}\t{h['test']}\t{h['file']}\t{h['evidence']}")
        print(f"{Path(b).name}: {len(qs)} items, {len(hits)} novelty hit(s)")
        total += len(hits)
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
