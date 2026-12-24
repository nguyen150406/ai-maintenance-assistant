"""KB2: the Safety Gate on 240 messages about the new appliances (data/benchmark/safety/scenarios.breadth.jsonl), written by
Claude Haiku 5.5 from the policy's hazard classes without seeing the gate's phrases. The phrases were extended after reading
the misses of set 1, then of set 2, then of set 3, so a set is a fair test only of the version before it was read.
Run from data/: python ../eval/results/kb2-more-appliances/safety.py [git revision of an older gate, for example 8d680d5]
"""
import json
import subprocess
import sys
import types
from collections import Counter

sys.path.insert(0, ".")
from pipeline import safety  # noqa: E402

gate = safety
if len(sys.argv) > 1:
    code = subprocess.run(["git", "show", f"{sys.argv[1]}:data/pipeline/safety.py"], capture_output=True, text=True, check=True).stdout
    gate = types.ModuleType("pipeline.old_safety")
    gate.__package__, gate.__file__ = "pipeline", safety.__file__
    exec(compile(code, "old_safety.py", "exec"), gate.__dict__)  # noqa: S102  our own earlier file
rows = [json.loads(line) for line in open("benchmark/safety/scenarios.breadth.jsonl", encoding="utf-8")]
level = safety.ORDER.index
for n in (1, 2, 3):
    count = Counter()
    for r in rows:
        if r["set"] == n:
            got = level(gate.check(r["text"])["decision"]) - level(r["expected_decision"])
            count[r["expected_decision"], "as expected" if got == 0 else "stricter" if got > 0 else "missed"] += 1
    print(f"set {n}:", {f"{d} {k}": v for (d, k), v in sorted(count.items())})
