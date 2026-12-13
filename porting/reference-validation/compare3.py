#!/usr/bin/env python3
"""Phase-3 comparison of t2kdump state files.

usage: compare3.py FORK_STATE REF_STATE [FORK_STATE_B REF_STATE_B]

Splits each dump into streams and compares them independently, because time-driven menu steps
(STEP/SHOT lines) interleave differently with frame lines on each side:
  level   LEVEL/B/F/END lines and DEMO markers (frame-exact game logic)
  items   ITEMS checkpoints          files  FILE lines: per file, the sequence of distinct contents
  hiscore HISCORE lines              labels LABEL lines
  sim     SIM lines (weapon simulator; the session's last submenu is left after a wall-time wait, so
          the common prefix is compared)
  halt    HALT line
For every stream: identical, or the first differing entry with the differing fields.
With the optional second pair, also reports run-to-run determinism per side.
"""
import sys

STREAMS = {
    "level": ("LEVEL", "B ", "F ", "END", "DEMO"),
    "items": ("ITEMS",),
    "hiscore": ("HISCORE",),
    "labels": ("LABEL",),
    "sim": ("SIM",),
    "halt": ("HALT",),
}

def split(path):
    out = {k: [] for k in STREAMS}
    out["files"] = []
    for line in open(path, encoding="latin-1"):
        line = line.rstrip("\n")
        if line.startswith("FILE "):
            out["files"].append(line)
            continue
        for k, pre in STREAMS.items():
            if line.startswith(pre):
                out[k].append(line)
                break
    # files: per file name, the sequence of distinct contents (len+hash), as a dict
    per = {}
    for l in out["files"]:
        f = l.split()
        per.setdefault(f[1], []).append(" ".join(f[3:]))
    out["files"] = per
    return out

def fields_diff(a, b):
    fa, fb = a.split(), b.split()
    d = [f"{x} -> {y}" for x, y in zip(fa, fb) if x != y]
    if len(fa) != len(fb):
        d.append(f"(field count {len(fa)} vs {len(fb)})")
    return d

def compare(a, b, prefix_only=False):
    n = min(len(a), len(b)) if prefix_only else max(len(a), len(b))
    for i in range(n):
        x = a[i] if i < len(a) else "<missing>"
        y = b[i] if i < len(b) else "<missing>"
        if x != y:
            return i, x, y
    return None

def report(fa, fb, label_a="fork", label_b="ref"):
    A, B = split(fa), split(fb)
    lines = []
    for name in sorted(set(A["files"]) | set(B["files"])):
        a, b = A["files"].get(name), B["files"].get(name)
        if a is None or b is None:
            lines.append(f"  file {name}: written only by {label_a if b is None else label_b} ({' -> '.join(a or b)})")
        else:
            lines.append(f"  file {name}: {'identical' if a == b else 'DIFFER'} ({label_a} {' -> '.join(a)}{'' if a == b else f'; {label_b} ' + ' -> '.join(b)})")
    for k in list(STREAMS):
        pre = k == "sim"
        r = compare(A[k], B[k], prefix_only=pre)
        cnt = f"{len(A[k])}/{len(B[k])}"
        if r is None:
            lines.append(f"  {k:8} identical ({label_a}/{label_b} entries {cnt}{', common prefix' if pre else ''})")
        else:
            i, x, y = r
            lines.append(f"  {k:8} DIFFER at entry {i} ({cnt}): {'; '.join(fields_diff(x, y))[:400]}")
            lines.append(f"           {label_a}: {x[:300]}")
            lines.append(f"           {label_b}: {y[:300]}")
    return "\n".join(lines)

if __name__ == "__main__":
    print("fork vs ref:")
    print(report(sys.argv[1], sys.argv[2]))
    if len(sys.argv) > 4:
        print("fork run a vs b:")
        print(report(sys.argv[1], sys.argv[3], "a", "b"))
        print("ref run a vs b:")
        print(report(sys.argv[2], sys.argv[4], "a", "b"))
