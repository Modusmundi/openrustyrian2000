#!/bin/bash
# usage: sessions.sh SIDE RUNLABEL [SESSION...]  -- play scripted sessions (default: all sessions/s*.txt)
#   Output: out/sess-SESSION-SIDE-RUNLABEL. Timed-battle sessions start from sessions/userdir-lowscores.
set -u
cd "$(dirname "$0")"
side=$1; r=$2; shift 2
list=("$@"); [ ${#list[@]} -eq 0 ] && list=($(cd sessions && ls s[0-9]*.txt | sed 's/\.txt$//'))
for s in "${list[@]}"; do
	seed=; case $s in s2-*) seed=sessions/userdir-lowscores ;; esac
	(T2K_SCRIPT=$PWD/sessions/$s.txt T2K_TIMEOUT=${T2K_TIMEOUT:-900} ./run.sh "$side/opentyrian2000" "out/sess-$s-$side-$r" - $seed >/dev/null
	 ./shots2png.sh "out/sess-$s-$side-$r"; ./grid.py "out/sess-$s-$side-$r" >/dev/null) &
done
wait
