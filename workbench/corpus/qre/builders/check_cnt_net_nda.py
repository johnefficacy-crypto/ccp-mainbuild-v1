"""CNT-NET-NDA-1 gate over QRE-MSS-A and QRE-TRA-A as written to out/: 0 duplicate stems (within the two
batches and against every other QRE batch), length-cue 0, one key and four distinct options per item, N2 / N3
per topic, and the subject x difficulty x tier table. Run after both builders: python3 builders/check_cnt_net_nda.py"""
import csv, glob, json, math, os, re
from collections import Counter, defaultdict
Q = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(Q, "out")
NEW = ("QRE-MSS-A", "QRE-TRA-A")
norm = lambda s: re.sub(r"\s+", " ", s.lower()).strip()
seen = {}
for p in sorted(glob.glob(os.path.join(OUT, "QRE-*.json"))):
    if os.path.basename(p)[:-5] not in NEW:
        for x in json.load(open(p, encoding="utf-8"))["questions"]:
            seen.setdefault(norm(x["stem"]), x["id"])
others, dups, cues = len(seen), [], 0
print("| Subject | Easy | Medium | Hard | Total | Tier |\n|---|---:|---:|---:|---:|---|")
for b in NEW:
    d = json.load(open(os.path.join(OUT, f"{b}.json"), encoding="utf-8"))
    topic = {r["slug"]: r["topic"] for r in csv.DictReader(open(os.path.join(Q, "lists", f"{b}.tsv"), encoding="utf-8"), delimiter="\t")}
    per, mic = defaultdict(Counter), Counter()
    for x in d["questions"]:
        o = [y["text"] for y in x["options"]]
        assert len(set(o)) == 4 and sum(y["is_correct"] for y in x["options"]) == 1, x["id"]
        assert x["review_status"] == "draft" and x["basis"] and x["exam_tier"] is None, x["id"]
        L, c = sorted(map(len, o)), [len(y["text"]) for y in x["options"] if y["is_correct"]][0]
        cues += L[-1] >= 25 and c == L[-1] and c > 1.15 * L[-2]
        per[topic[x["microtopic_slug"]]][x["difficulty"]] += 1; mic[x["microtopic_slug"]] += 1
        k = norm(x["stem"])
        if k in seen:
            dups.append((seen[k], x["id"]))
        seen[k] = x["id"]
    assert set(mic) == set(topic), b
    short = [f"{m}: {n} < 3" for m, n in mic.items() if n < 3]
    for t, c in per.items():
        n = sum(c.values())
        if not (n >= 15 and all(c[l] >= math.ceil(s * n / 100) for l, s in (("easy", 30), ("medium", 40), ("hard", 30)))):
            short.append(f"{t}: {dict(c)}")
    # FACT-NET-1: QRE-TRA-A items dropped by the fact-check are not padded, so its mix shortfalls are reported only
    assert not short or b == "QRE-TRA-A", (b, short)
    for s_ in short:
        print(f"mix shortfall (reported) {b}: {s_}")
    s = sum(per.values(), Counter())
    print(f"| {d['subject']} | {s['easy']} | {s['medium']} | {s['hard']} | {sum(s.values())} | untiered |")
print(f"length cue {cues} · duplicate stems {len(dups)} (also checked against {others} stems in the other QRE batches)")
assert not cues and not dups, (cues, dups)
