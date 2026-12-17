"""CNT-BANK-1 cross-batch gate over the imported batches AND the held files (CNT-BANK-1-FIX1):
no duplicate stems across QRE-{BANK,FIN,CK}-A.json + QRE-{BANK,FIN,CK}-A.HELD.json, BRIEF_QRE length-cue
check = 0 in every file, and the subject x tier x {confident, held} table.
Run after the three builders: python3 builders/check_cnt_bank.py"""
import json, os, re
from collections import Counter
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out")
seen, dups, tab = {}, [], Counter()
for b in ("QRE-BANK-A", "QRE-FIN-A", "QRE-CK-A"):
    for kind, f in (("confident", f"{b}.json"), ("held", f"{b}.HELD.json")):
        p = os.path.join(OUT, f)
        if not os.path.exists(p):
            print(f"{f}: not built"); continue
        q = json.load(open(p, encoding="utf-8"))["questions"]
        cue = sum(1 for x in q if (lambda L, c: L[-1] >= 25 and c == L[-1] and c > 1.15 * L[-2])(
            sorted(len(o["text"]) for o in x["options"]), [len(o["text"]) for o in x["options"] if o["is_correct"]][0]))
        assert cue == 0, (f, cue)
        if kind == "held":
            assert all(x.get("hold_reason") for x in q), f
        else:
            assert not any(x.get("doubt") or x.get("hold_reason") for x in q), f
        for x in q:
            tab[(b, x["exam_tier"], kind)] += 1
            k = re.sub(r"\W+", " ", x["stem"].lower()).strip()
            if k in seen:
                dups.append((seen[k], x["id"]))
            seen[k] = x["id"]
print("| Batch | Foundation confident | Foundation held | Officer confident | Officer held | Confident | Held |")
print("|---|---:|---:|---:|---:|---:|---:|")
for b in ("QRE-BANK-A", "QRE-FIN-A", "QRE-CK-A", "TOTAL"):
    g = (lambda t, k: sum(v for (bb, tt, kk), v in tab.items() if tt == t and kk == k and b in (bb, "TOTAL")))
    print(f"| {b} | {g('foundation','confident')} | {g('foundation','held')} | {g('officer','confident')} | "
          f"{g('officer','held')} | {g('foundation','confident') + g('officer','confident')} | "
          f"{g('foundation','held') + g('officer','held')} |")
print(f"length-cue 0 in all 6 files · duplicate stems across main + held: {len(dups)}")
assert not dups, dups
