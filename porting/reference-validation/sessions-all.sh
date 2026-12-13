#!/bin/bash
# usage: sessions-all.sh -- every scripted session, both sides, runs a and b (b after a), then the comparison
set -u
cd "$(dirname "$0")"
for r in a b; do
	./sessions.sh fork $r &
	./sessions.sh ref $r &
	wait
done
./sessions-compare.sh > out/sessions-compare.txt
