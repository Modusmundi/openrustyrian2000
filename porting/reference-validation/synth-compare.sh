#!/bin/bash
# usage: synth-compare.sh -- compare the synthetic demo runs (fork vs ref, a vs b) and list event coverage
cd "$(dirname "$0")"
for v in nat inv; do
	for d in out/synth/batch*/; do
		b=$(basename "$d")
		echo "=== $v $b"
		python3 compare3.py out/synth-$v-fork-$b-a/state.txt out/synth-$v-ref-$b-a/state.txt \
			out/synth-$v-fork-$b-b/state.txt out/synth-$v-ref-$b-b/state.txt | grep -v "(0/0"
		python3 gen/coverage.py "${T2K_DATA:-$(cd ../.. && pwd)/data}" out/synth-$v-fork-$b-a/state.txt
	done
done
