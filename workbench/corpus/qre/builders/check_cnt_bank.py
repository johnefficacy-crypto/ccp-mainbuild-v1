"""CNT-BANK-1 cross-batch gate: no duplicate stems across QRE-BANK-A / QRE-FIN-A / QRE-CK-A,
length-cue check (BRIEF_QRE) = 0 per batch, and totals by subject and tier.
Run after the three builders: python3 builders/check_cnt_bank.py"""
import json, os, re
from collections import Counter
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out")
seen, dups, total = {}, [], Counter()
for b in ("QRE-BANK-A", "QRE-FIN-A", "QRE-CK-A"):
    p = os.path.join(OUT, f"{b}.json")
    if not os.path.exists(p):
        print(f"{b}: not built"); continue
    q = json.load(open(p, encoding="utf-8"))["questions"]
    cue = sum(1 for x in q if (lambda L, c: L[-1] >= 25 and c == L[-1] and c > 1.15 * L[-2])(
        sorted(len(o["text"]) for o in x["options"]), [len(o["text"]) for o in x["options"] if o["is_correct"]][0]))
    t = Counter(x["exam_tier"] for x in q)
    print(f"{b}: {len(q)} items · foundation {t['foundation']} · officer {t['officer']} · length-cue {cue}")
    assert cue == 0, b
    total.update(t)
    for x in q:
        k = re.sub(r"\W+", " ", x["stem"].lower()).strip()
        if k in seen:
            dups.append((seen[k], x["id"]))
        seen[k] = x["id"]
print(f"TOTAL {sum(total.values())} · foundation {total['foundation']} · officer {total['officer']} · duplicate stems {len(dups)}")
assert not dups, dups
