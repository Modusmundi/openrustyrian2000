#!/bin/bash
# usage: sessions-compare.sh -- compare the scripted sessions (fork vs ref, a vs b) stream by stream
cd "$(dirname "$0")"
for s in $(cd sessions && ls s[0-9]*.txt | sed 's/\.txt$//'); do
	echo "=== $s"
	python3 compare3.py out/sess-$s-fork-a/state.txt out/sess-$s-ref-a/state.txt out/sess-$s-fork-b/state.txt out/sess-$s-ref-b/state.txt | grep -v "(0/0"
	for side in fork ref; do for r in a b; do echo "  exit $side-$r: $(cat out/sess-$s-$side-$r/exit.txt)"; done; done
done
