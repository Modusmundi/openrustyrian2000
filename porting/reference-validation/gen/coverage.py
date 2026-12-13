#!/usr/bin/env python3
"""usage: coverage.py DATA_DIR STATE... -- per demo: frames played and the T2K event types executed
(event records before the highest eventLoc reached, from the level file)."""
import collections, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import t2kdata
T2K = (58, 59, 68, 83, 84, 85, 99)
data = sys.argv[1]
for path in sys.argv[2:]:
    cur = None
    def flush():
        if cur:
            ev = t2kdata.level_events(data, cur["ep"], cur["file"])
            done = collections.Counter(e[1] for e in ev[:max(cur["ev"] - 1, 0)])
            t2k = {k: done[k] for k in T2K if done[k]}
            print(f"{os.path.dirname(path)} {cur['name']:10} ep{cur['ep']} file{cur['file']:<3} frames={cur['frames']:<5} events {cur['ev']-1}/{len(ev)} t2k={t2k} alive_at_end={cur['alive']}")
    for line in open(path, encoding="latin-1"):
        if line.startswith("LEVEL "):
            flush()
            f = dict(x.split("=", 1) for x in line.split()[1:5])
            cur = dict(ep=int(f["ep"]), file=int(f["file"]), name=f["name"], frames=0, ev=1, alive="?")
        elif line.startswith(("F ", "END")) and cur:
            p = line.split()
            cur["frames"] = int(p[1])
            cur["ev"] = max(cur["ev"], int(p[5].split("=")[1]))
            cur["alive"] = p[8].split("=")[1]
    flush()
