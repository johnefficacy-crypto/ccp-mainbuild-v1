"""CNT-NET-NDA-1 part self-check: python3 builders/selfcheck_net.py <MSS|TRA> <part_module>
Runs every gate on the topics the part touches (does not write output)."""
import importlib, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); REG = os.path.dirname(HERE)
sys.path[:0] = [REG, HERE]
from reglib import Batch
import net_h
b, part = sys.argv[1], sys.argv[2]
B = Batch(f"QRE-{b}-A", "x", "X", list_file=os.path.join(REG, "lists", f"QRE-{b}-A.tsv"))
B.list_file = os.path.join(REG, "lists", f"QRE-{b}-A.tsv")
k = net_h.K(B, b == "MSS")
importlib.import_module(part).add_all(k)
t = net_h.topics_of(B)
td = net_h.check(B, only={t[q["microtopic_slug"]] for q in B.Q})
print(f"OK {part}: {len(B.Q)} items; {({a: dict(c) for a, c in td.items()})}; proofs {dict(k.checked)}; doubts {len(k.doubts)}")
