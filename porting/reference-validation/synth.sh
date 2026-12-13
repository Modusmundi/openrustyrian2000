#!/bin/bash
# usage: synth.sh [RUNS]  -- generate the synthetic demos and play every batch on both sides
#   RUNS: run labels (default "a b": two runs per side for the determinism check)
#   Each batch is played twice per run label: as generated ("nat") and with T2K_DEMO_INVUL=1
#   ("inv": the ship cannot be damaged, so the demo reaches the late, Tyrian 2000-specific events).
set -u
cd "$(dirname "$0")"
data=${T2K_DATA:-$(cd "$(dirname "$0")/../.." && pwd)/data}
runs=${1:-a b}
python3 gen/mkdemos.py "$data" out/synth
for d in out/synth/batch*/; do
	b=$(basename "$d")
	for side in fork ref; do
		for r in $runs; do
			T2K_DATA="$d" T2K_DEMO_DIFF="$(cat out/synth/$b.diff)" ./run.sh "$side/opentyrian2000" "out/synth-nat-$side-$b-$r" 5 >/dev/null &
			T2K_DATA="$d" T2K_DEMO_DIFF="$(cat out/synth/$b.diff)" T2K_DEMO_INVUL=1 ./run.sh "$side/opentyrian2000" "out/synth-inv-$side-$b-$r" 5 >/dev/null &
		done
	done
done
wait
echo synth done
